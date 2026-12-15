# Aula 13.2 — Fila para aliviar carga vs log de eventos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~11,0 min de narração (≈ 1.933 palavras a ~175 palavras/min, das quais 885 na seção "Aprofundando" e 260 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe que a mesma peça serve a dois propósitos de design diferentes: a **fila**, que entrega cada mensagem a um consumidor e a apaga quando ele confirma, para aliviar carga; e o **log**, que guarda os eventos em ordem e deixa cada leitor andar com o próprio ponteiro e voltar para reprocessar. Sabe também que nos dois a entrega padrão é "pelo menos uma vez", então quem consome é idempotente; escolhe a chave de partição pela entidade cuja ordem importa; sabe que o replay só alcança a retenção; e distingue os dois do "publicar e esquecer" (Pub/Sub simples). |
| Pré-requisito | Aulas 6.8 (trabalho assíncrono com fila e worker), 7.5 (idempotência) e 13.1 |
| Fontes (internas, não narradas) | S3 L04 (insights I1-83, I1-84: começar mensageria pela fila; log é outro propósito) · E1, vídeo `E1:V12` [22:00–28:58] (tópico como fileira de offsets; replay de um consumidor novo desde o início; grupo de consumidores; ordem por partição) · `E1:V21` [20:31] (escolha de serviço de fila para eventos) · DDIA cap. 11 (filas de mensagens × logs particionados; offsets; replay) · documentação do Apache Kafka (grupos de consumidores, commit de offset, semântica de entrega) e do RabbitMQ (confirmação e reentrega) · E1, `E1:V12` [40:31] (Pub/Sub usado no placar; a precisão "publicar e esquecer só serve quando cada mensagem é o estado completo" é nossa) · documentação do Redis (Pub/Sub sem entrega a assinante desconectado) · documentação do Apache Kafka (chave de partição, `retention.ms`) · checagem de fatos 2026-12-15: caso NYT conferido em https://www.confluent.io/blog/publishing-apache-kafka-new-york-times/ (6/9/2017; tudo desde 1851 no log, retido para sempre; tópico de uma partição; consumidores podem começar do início), lido 2026-12-15 |
| Flags de precisão ensinadas | o grupo de consumidores **distribui trabalho, não deduplica**; a entrega padrão continua "pelo menos uma vez" (caiu antes do commit → reentrega); o commit do offset registra progresso, não trava a entrega da próxima mensagem (consumidores buscam lotes); "este serviço de fila não serve para eventos" é uma questão de **topologia** (fila ponto a ponto × tópico com várias filas), não de qualidade; filas FIFO com grupos de mensagens (ex.: SQS FIFO, `MessageGroupId`) mantêm a ordem por grupo mesmo com vários workers; "um consumidor por partição" vale para o grupo de consumidores **clássico**: os *share groups* do Kafka (KIP-932) permitem mais consumidores que partições |
| Aplicação de referência | fila de e-mails de confirmação de uma loja · placar ao vivo de uma partida de futebol (histórico de lances), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A7 (esvaziar a fila com chegada, ver o LAG e a fila no RabbitMQ, custo da retenção, replay e efeitos externos, mensagem envenenada, mudar partições, caso NYT 2017); ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** duas cenas lado a lado com a mesma peça Fila. À esquerda, "e-mails de confirmação" saindo de um checkout. À direita, "lances de uma partida ao vivo": início, gol, cartão. Um ponto de interrogação entre as duas.

**NARRAÇÃO:**
Uma loja precisa mandar e-mails de confirmação sem travar o checkout. Um app de placar precisa guardar cada lance de uma partida e mostrar o resultado ao vivo.
Nas duas conversas, alguém vai dizer: "põe uma fila". E vai estar meio certo. É a mesma palavra para dois desenhos diferentes.

### 2. Fila: entregar e apagar (≈ 1 min)

**TELA:** a peça Fila desenhada como esteira. Mensagens "e-mail #1041, #1042, #1043" entram. Três workers (a peça Servidor (API) com a engrenagem) pegam uma mensagem cada; quando um confirma, a mensagem some da esteira. Um worker fica cinza com ✗ "caiu" no meio da "#1042"; a mensagem volta para a esteira e outro worker a pega.

**NARRAÇÃO:**
A **fila** é uma esteira. Cada mensagem vai para **um** consumidor. Quando ele termina e confirma, a mensagem sai da fila para sempre.
Ela serve para **aliviar carga**. O checkout grava o pedido, deixa na fila "mande o e-mail do pedido mil e quarenta e dois" e responde ao cliente na hora. Lá atrás, os workers tiram mensagens no ritmo deles. Se chega um pico, a fila cresce, e você põe mais workers.
E se um worker morre no meio? Ele não confirmou, então a fila entrega a mesma mensagem de novo, para outro. Isso é a entrega **pelo menos uma vez**. Ótimo para não perder nada, mas o mesmo e-mail pode ser processado duas vezes. Por isso o consumidor tem que ser **idempotente**: antes de enviar, ele confere se aquele pedido já recebeu o e-mail.

### 3. Log: guardar e reler (≈ 1 min 35 s)

**TELA:** a variante log da peça Fila: uma fileira de slots numerados 0, 1, 2, 3, 4, com os eventos "início", "gol", "cartão", "gol anulado", "fim". Embaixo, dois ponteiros de cores diferentes: "placar ao vivo" no slot 4 e "estatísticas" no slot 2. Os eventos não somem quando lidos. Um terceiro ponteiro, "relatório corrigido", nasce no slot 0 e anda até o fim. Depois, a fileira se desdobra em duas fileiras, "partição 0" e "partição 1", e um grupo com cinco consumidores recebe uma partição para cada um de dois deles; os outros três ficam cinza, parados. Depois, pontos com as etiquetas "pedido 7 · criado", "pedido 7 · pago", "pedido 7 · enviado" caem todos na partição 0, rótulo "chave: id do pedido". Por fim, os slots mais antigos da fileira esmaecem e somem, com o rótulo "retenção: 7 dias" (valor de exemplo).

**NARRAÇÃO:**
O **log** é outra coisa. Pense num livro-razão: você só escreve no fim, e nada é apagado quando alguém lê.
Cada evento ganha uma posição numerada, o **offset**. Cada leitor guarda o próprio ponteiro: o placar ao vivo já leu até o quatro, o serviço de estatísticas está no dois. Um não atrapalha o outro.
É por isso que o log combina com eventos de negócio: o mesmo fato, "gol", serve ao placar, às estatísticas e a quem chegar depois.
Como os eventos ficam guardados, você pode criar um leitor novo amanhã e mandá-lo começar do zero. Isso é o **replay**. Achou um erro de cálculo de seis meses atrás? Corrige o código, cria um leitor novo, reprocessa desde o começo e compara.
A ordem vale dentro de cada **partição**, que é uma fileira dessas. Para dividir o trabalho, um **grupo de consumidores** reparte as partições entre os membros, e cada partição fica com um só membro do grupo de cada vez. No grupo de consumidores clássico, com duas partições e cinco consumidores, três ficam parados.
E quem decide a partição de cada evento é a **chave de partição**. Se a chave é o identificador do pedido, todos os eventos do pedido sete caem na mesma fileira e chegam em ordem: criado, pago, enviado. Sem chave, eles se espalham, e o "enviado" pode ser lido antes do "pago".
Um último detalhe: o log guarda, mas não para sempre por padrão. Ele tem um prazo de **retenção**, em dias ou em tamanho. O replay só alcança o que a retenção ainda guarda.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois cartões. "Fila: não dá para reler; com vários workers, a ordem se perde (salvo fila FIFO por grupo)." "Log: guardar custa disco; ordem só por partição; alguém cuida dos ponteiros." Embaixo dos dois, uma faixa única: "pelo menos uma vez → consumidor idempotente".

**NARRAÇÃO:**
A fila não deixa você voltar no tempo, e, com vários workers, a ordem se perde, a menos que ela seja do tipo que mantém a ordem por grupo de mensagens. O log guarda tudo, mas guardar custa disco, a ordem só vale dentro de cada partição, e alguém tem que cuidar dos ponteiros.
Escolha pelo que você precisa depois da leitura: esquecer a mensagem, ou lembrar dela.
E nos dois a regra é a mesma: entrega pelo menos uma vez, consumidor idempotente.

### 5. Da prática (≈ 1 min 20 s)

**TELA:** o ponteiro de um grupo sobre o slot 1, "gol". O consumidor grava "gol" no Banco de dados e cai antes de confirmar a posição (✗ "caiu antes do commit"). O ponteiro continua no 1; o próximo consumidor recebe o "gol" de novo. No placar aparecem "2 gols", na cor de alerta. A cena se repete com uma checagem "evento 1 já aplicado?" antes de gravar, e o placar fica com "1 gol". Depois, um tópico com três filas penduradas embaixo, cada uma com o seu consumidor. Por fim, um terceiro desenho, "publicar e esquecer": um ponto sai e chega a duas telas ligadas; uma terceira tela, desligada, fica cinza e não recebe nada. Lado a lado: "placar: cada mensagem traz o placar inteiro ✓" e "chat: a mensagem perdida some ✗".

**NARRAÇÃO:**
No placar ao vivo, a escolha é o log: cada lance importa, a ordem importa, e poder reprocessar vale muito.
Mas um detalhe costuma ser ensinado errado: que o grupo de consumidores "evita duplicata". Ele não evita. O grupo **distribui o trabalho**. Se o consumidor grava o gol e cai antes de confirmar a posição, o próximo recebe o mesmo gol. A confirmação registra até onde você chegou; ela não trava a entrega.
Quem impede o gol em dobro é o consumidor, guardando o identificador de cada evento que já aplicou.
Outra confusão comum: dizer que um serviço de fila "não serve para eventos". Muitas vezes é topologia. Uma fila entrega para um. Para avisar vários interessados, você põe um tópico na frente de várias filas.
Existe ainda um terceiro desenho, que muita gente chama de fila sem ser: o **publicar e esquecer**, o Pub/Sub simples de alguns serviços em memória. Ele entrega a quem está conectado naquele instante, e só. Quem estava desligado perde a mensagem. No placar, isso é tolerável, porque cada mensagem traz o placar inteiro e a próxima corrige tudo. Num chat, não: a mensagem perdida some.
E, na nossa opinião, para começar com mensageria, comece pela fila, que é mais simples de operar. O log entra quando você precisa de histórico e replay.

### 6. Aprofundando (≈ 5 min 5 s)

**TELA:** a fila e o log lado a lado, como na seção 2. Sete etiquetas se acendem em volta: "A1 esvaziar", "A2 atraso", "A3 disco", "A4 replay", "A5 mensagem envenenada", "A6 partições", "A7 caso".

**NARRAÇÃO:**
Até aqui, o básico: a fila entrega e apaga, o log guarda e deixa reler. Agora, as contas e os cuidados de quem opera os dois.

#### A1 — Quanto tempo a fila leva para esvaziar, se ainda chega mensagem

**TELA:** a peça Fila com o contador "36.000". Uma torneira de saída marcada "200 por s" e uma de entrada marcada "80 por s" (valores de exemplo). A conta: `tempo ≈ fila ÷ (saída − chegada) = 36.000 ÷ (200 − 80) = 300 s = 5 min`. Depois, a entrada sobe para "200 por s": o denominador vira `0`, e o contador fica parado com o halo de alerta. Um botão "+ workers" aparece.

**NARRAÇÃO:**
Na aula seis ponto oito, você fez a conta com a fila parada: mensagens dividido pela vazão. No mundo real, enquanto os workers tiram, continuam chegando mensagens.
A conta certa usa a **diferença**: mensagens na fila, divididas pela vazão de saída menos a vazão de chegada.
Exemplo: trinta e seis mil mensagens. Os workers tiram duzentas por segundo, e chegam oitenta. Sobram cento e vinte por segundo de folga. Trinta e seis mil dividido por cento e vinte: trezentos segundos, cinco minutos.
E se a chegada for igual ou maior que a saída? A fila **nunca** esvazia. A conta dá divisão por zero, ou negativa. A única saída é pôr mais workers, ou reduzir o que chega.

#### A2 — Onde ver o atraso de quem consome

**TELA:** um terminal com `kafka-consumer-groups.sh --bootstrap-server <endereço> --describe --group estatisticas`. A saída mostra uma linha por partição, com as colunas `CURRENT-OFFSET`, `LOG-END-OFFSET` e `LAG`. Na partição 2, o `LAG` é `18.400` e crescendo; nas outras, perto de `0`. A linha da partição 2 ganha o halo de alerta.

**NARRAÇÃO:**
Nos dois desenhos existe um comando que mostra quanto falta ler.
No log, o Kafka, você pede a descrição do grupo de consumidores. A saída tem uma linha por partição, com três números. Até onde o grupo confirmou. O último evento escrito. E o **lag**, a diferença entre os dois: quantos eventos o grupo ainda não leu naquela partição.
Olhe o padrão. Um lag que só cresce numa partição, e fica perto de zero nas outras, costuma indicar um consumidor travado, ou uma chave muito mais movimentada que as outras.

**TELA:** outro terminal: `rabbitmqctl list_queues name messages_ready messages_unacknowledged`. Saída de exemplo: `emails | 12 | 950`. A coluna `messages_unacknowledged` é circulada. Embaixo, dois mostradores lado a lado: "LAG: quantas" e "idade da mais antiga: há quanto tempo".

**NARRAÇÃO:**
Na fila, o RabbitMQ, o comando lista as filas com duas contagens. As prontas, que esperam um worker. E as não confirmadas, que já foram entregues e ainda não voltaram com o "feito".
Muitas não confirmadas e poucas prontas indica workers lentos, ou travados no meio do trabalho.
E não esqueça o número da aula seis ponto oito: a idade da mensagem mais antiga. O lag diz **quantas**. A idade diz **há quanto tempo**. É a idade que o usuário sente.

#### A3 — Quanto disco a retenção custa

**TELA:** a conta: `disco ≈ eventos por s × tamanho × segundos de retenção × cópias` → `500 × 1 KB × 604.800 s (7 dias) × 3 ≈ 907 GB` (valores de exemplo). Um seletor muda "7 dias" para "30 dias", e o resultado salta para "≈ 3,9 TB". No canto, dois parâmetros do tópico: `retention.ms` (tempo) e `retention.bytes` (tamanho, por partição).

**NARRAÇÃO:**
Guardar custa disco. A conta: eventos por segundo, vezes o tamanho médio, vezes os segundos de retenção, vezes o número de cópias.
Exemplo: quinhentos eventos por segundo, um quilobyte cada, sete dias de retenção. E três cópias, porque o Kafka costuma replicar cada partição em três servidores. Dá uns novecentos gigabytes. Quase um terabyte.
Na mesma carga, trinta dias chegam a quase quatro terabytes.
Por isso "guardar para sempre" é uma decisão de custo, não um padrão. No Kafka, a retenção se ajusta por tópico: por tempo, ou por tamanho de cada partição.

#### A4 — Replay na prática, e o cuidado com efeitos externos

**TELA:** dois caminhos para reprocessar. Caminho 1: um grupo novo nasce com `auto.offset.reset=earliest` e começa no offset 0. Caminho 2: o grupo "estatisticas" é parado e o comando `kafka-consumer-groups.sh --reset-offsets --to-earliest --group estatisticas --topic lances --execute` volta o ponteiro para o início.

**NARRAÇÃO:**
Como se faz o replay, na prática? Dois jeitos comuns.
Um: criar um **grupo novo**, configurado para começar do início do log.
Dois: voltar o ponteiro de um grupo que já existe. Com ele parado, um comando leva o ponteiro de volta para o começo.

**TELA:** o mesmo replay chega a dois consumidores. O primeiro, "recalcula estatísticas", termina com a tabela igual: selo "seguro". O segundo, "manda e-mail", dispara uma pilha de envelopes para o mesmo cliente: halo de alerta. Ao lado, as duas defesas: "consumidor idempotente (guarda o id de cada evento aplicado)" e "consumidor separado só para recalcular".

**NARRAÇÃO:**
Antes de apertar o botão, pergunte o que o consumidor **faz** com cada evento.
Se ele recalcula uma tabela, estatísticas, uma projeção, o replay é seguro.
Se ele manda e-mail, cobra cartão ou chama outro sistema, o replay **repete o efeito**, para todos os eventos reprocessados. O cliente recebe seis meses de e-mails de novo.
A defesa é a mesma da aula: o consumidor idempotente, que guarda o id de cada evento já aplicado. Ou um consumidor separado, só para recalcular, sem efeitos externos.

#### A5 — A mensagem que sempre falha

**TELA:** uma mensagem com um campo vazio entra no worker, gera ✗ e volta para a fila; entra de novo, ✗ de novo, num ciclo com contador "tentativa 1, 2, 3…". No log, a mesma mensagem trava o ponteiro da partição, e os eventos atrás dela ficam acinzentados, parados. Depois, ao chegar em "tentativa 5" (valor de exemplo), ela é desviada para uma peça nova: "fila de mensagens mortas", com uma pessoa ao lado analisando.

**NARRAÇÃO:**
Uma mensagem malformada, com um campo faltando ou um valor impossível, faz o worker dar erro. Como ele não confirmou, a fila entrega de novo. Ele dá erro de novo. Para sempre. É a **mensagem envenenada**.
Numa fila, ela gasta workers à toa. Num log, é pior: o ponteiro da partição não avança, e tudo o que vem atrás dela naquela partição para.
A saída é contar as tentativas. Depois de algumas, três a cinco é comum, a mensagem vai para uma **fila de mensagens mortas**, onde alguém a analisa. A aula treze ponto cinco volta a esse assunto.

#### A6 — Mudar o número de partições embaralha a ordem

**TELA:** a conta da aula 11.5: `partição = hash(chave) mod número de partições`. Com 4 partições, "pedido 7" cai na partição 3. O número muda para 6: a mesma conta manda "pedido 7" para a partição 1. Os eventos antigos do pedido 7 ficam numa fileira, os novos em outra, e uma seta de ordem entre eles ganha um ponto de interrogação. Depois, a conta de partida: `partições ≥ vazão desejada ÷ vazão de um consumidor = 2.400 ÷ 300 = 8` → "com folga: 12 ou 16".

**NARRAÇÃO:**
A partição de um evento sai de uma conta: o hash da chave, e o resto da divisão pelo número de partições. Você viu isso na aula onze ponto cinco.
Agora, o tópico passa de quatro para seis partições. O resto muda. O pedido sete, que estava na partição três, pode passar para a um. Os eventos antigos dele ficam numa fileira, os novos em outra. Durante a troca, a ordem entre eles deixa de ser garantida.
Por isso se escolhe o número de partições com folga desde o início. A conta de partida: partições maior ou igual à vazão desejada, dividida pela vazão de um consumidor. Se cada consumidor processa trezentos eventos por segundo e o pico é dois mil e quatrocentos, são pelo menos oito partições. Com folga para crescer, doze ou dezesseis.

#### A7 — Caso real: um jornal guardado num log (The New York Times, 2017)

**TELA:** um cartão de caso: "The New York Times · texto público no blog da Confluent, 2017". Um log longo, com a primeira posição marcada "1851" e a última "hoje", rótulo "retenção sem prazo". Um serviço novo, "busca", começa no offset 0 e monta a própria cópia. Ao lado, a conta da A3 com "texto do jornal: cabe" e, riscado, "cliques de todos os leitores: não cabe".

> Nota interna: caso conferido em 2026-12-15 no texto original (blog da Confluent, 6/9/2017): o log guarda todo o conteúdo publicado desde 1851, "forever", e é um tópico de **uma partição só**, para manter a ordem total. A narração segue sem números de configuração.

**NARRAÇÃO:**
Um caso real. Em dois mil e dezessete, a equipe de engenharia do The New York Times descreveu, num texto público, como passou a publicar o conteúdo do jornal através de um log no Kafka. Com retenção sem prazo: todo o conteúdo publicado desde mil oitocentos e cinquenta e um ficaria guardado no log.
Um serviço novo, uma busca ou uma página de seção, começa lendo do offset zero e monta a própria cópia.
É o replay da seção três usado como desenho principal. E é o custo de disco aceito de propósito: o volume de texto de um jornal cabe com folga. Não seria verdade para, por exemplo, os cliques de todos os leitores.

### 7. Com a IA (≈ 1 min 30 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "Uma loja precisa mandar e-mails de confirmação sem travar o checkout. Um app de placar precisa guardar cada lance e mostrar ao vivo. Para cada caso: fila ou log? Por quê?" A resposta (exemplo plausível): "E-mails: fila; cada mensagem vai para um worker e sai quando ele confirma. Placar: log; guarda os lances em ordem e deixa reler (replay). Nos dois, o grupo de consumidores evita duplicatas." Cartão "confira": "e-mail → fila ✓" · "placar → log ✓" · "grupo evita duplicata ✗ → o grupo distribui; quem evita é o consumidor idempotente (§5)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Descreva os dois casos da abertura e peça a escolha, com o motivo.
A resposta típica acerta: fila para os e-mails, que entrega e apaga; log para o placar, que guarda, mantém a ordem e deixa reler. Confira com a pergunta da aula: depois da leitura, eu preciso esquecer a mensagem, ou lembrar dela?
Agora, a última frase: "o grupo de consumidores evita duplicatas". É o erro que o Da prática avisou que costuma ser ensinado. O grupo distribui o trabalho. Quem impede o gol em dobro é o consumidor idempotente.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Escreva o consumidor Kafka dos eventos do pedido, idempotente. Diga a chave de partição, quantas partições para um pico de 2.400 eventos por s com consumidores de 300 por s, e o que fazer com a mensagem que sempre falha." A resposta traz "chave: id do pedido ✓" e "2.400 ÷ 300 = 8 → com folga, 12 ✓ (A6)". No código, três marcas se acendem: `enable.auto.commit=true`: "confirma antes de terminar ✗"; a duplicata detectada comparando `timestamp` e conteúdo: "✗ → guarde o id do evento"; um `retry` sem limite: "mensagem envenenada trava a partição ✗ → fila de mensagens mortas depois de 3 a 5 tentativas (A5)".

**NARRAÇÃO:**
Agora, aprofundando. Peça o consumidor já idempotente, a chave de partição dos seus eventos, o número de partições e o destino da mensagem que sempre falha.
A conta e a chave, ela costuma acertar. Id do pedido como chave, para manter a ordem. E partições pela vazão desejada dividida pela de um consumidor, com folga, como na A6.
No código, confira três coisas.
Primeiro, quando ele confirma. Um erro comum é confirmar a mensagem, ou deixar a confirmação automática, antes de terminar o trabalho. Se ele cai depois disso, a mensagem se perde.
Segundo, como ele reconhece a repetição. Comparar hora ou conteúdo falha; o certo é guardar o identificador do evento.
Terceiro, a mensagem envenenada. Se ele tenta de novo para sempre, a partição para. Conte as tentativas e mande para a fila de mensagens mortas.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com a esteira à esquerda e a fileira de slots à direita.

**NARRAÇÃO:**
Resumindo: a fila entrega e apaga, para aliviar carga. O log guarda e deixa reler, para manter a linha do tempo. Nos dois, quem consome é idempotente.
Na próxima aula: processar depois, tudo de uma vez. O processamento em lote.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O time de estatísticas achou um erro no cálculo dos últimos seis meses. Os lances passaram por uma fila; o log de outro sistema guarda só trinta dias. O que dá para reprocessar em cada caso, e por quê? (→ §2, §3)
2. No painel da loja, alguns pedidos aparecem como "enviado" antes de "pago". Os eventos vão para um log com quatro partições, sem chave. Qual é a causa provável e a correção? (→ §3)
3. Um consumidor grava um gol no banco e cai antes de confirmar o offset. O que acontece, e quem evita o gol em dobro? (→ §5)

<details><summary>Respostas</summary>

1. Pela fila, nada: a mensagem sai depois de confirmada. Pelo log, só os últimos trinta dias, porque o replay alcança apenas o que a retenção guarda. Para seis meses, o log precisaria de uma retenção maior (ou os eventos precisariam estar guardados em outro lugar) (§2, §3; o custo de reter mais está em A3).
2. Sem chave, os eventos do mesmo pedido caem em partições diferentes, e a ordem só vale dentro de cada partição. A correção é usar o identificador do pedido como chave de partição: todos os eventos dele vão para a mesma fileira, em ordem (§3).
3. O offset não avançou, então o mesmo evento é entregue de novo (pelo menos uma vez). Quem evita a duplicata é o consumidor idempotente, que guarda o identificador dos eventos já aplicados; o grupo de consumidores só distribui o trabalho (§5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para cada caso, escolha **fila** ou **log** (ou, no último, publicar e esquecer) e justifique em uma frase:
   a) enviar o e-mail de confirmação de um pedido;
   b) guardar o histórico de mudanças de preço de um produto, para análise depois;
   c) gerar a miniatura de uma foto enviada;
   d) alimentar, com os mesmos eventos de pedido, o estoque, o relatório e a busca;
   e) enviar notificações push;
   f) atualizar, a cada lance, o placar nas telas de quem está assistindo (aqui vale também **publicar e esquecer**: diga se serve e por quê).
2. Para um dos casos de fila, escreva a checagem que torna o consumidor idempotente (o que ele guarda e o que confere antes de agir).
3. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para simular, passo a passo, um consumidor que cai entre "gravar no banco" e "confirmar a mensagem". Antes de ler a resposta, escreva o que você acha que acontece. Depois compare.

## Frase-resumo

> **Fila entrega e apaga, para aliviar carga. Log guarda e deixa reler, para manter a linha do tempo. Nos dois, quem consome é idempotente.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Fila | estrutura que entrega cada mensagem a um consumidor e a apaga quando ele confirma |
| Log (de eventos) | sequência só de acréscimos, em ordem, que não apaga o que foi lido |
| Offset | a posição numerada de um evento no log |
| Partição | uma das fileiras em que o log se divide; a ordem vale dentro dela |
| Grupo de consumidores | conjunto de consumidores que reparte as partições entre si para dividir o trabalho |
| Replay | voltar o ponteiro e reprocessar eventos já lidos |
| Pelo menos uma vez | garantia de entrega em que nada se perde, mas a mesma mensagem pode chegar mais de uma vez |
| Consumidor idempotente | consumidor que pode receber a mesma mensagem duas vezes sem repetir o efeito |
| Tópico | canal em que um evento publicado chega a vários assinantes (por exemplo, a várias filas) |
| Chave de partição | o valor (por exemplo, o id do pedido) que decide em que partição o evento cai; eventos com a mesma chave ficam em ordem |
| Retenção | por quanto tempo (ou até que tamanho) o log guarda os eventos; o replay só alcança o que ela guarda |
| Publicar e esquecer (Pub/Sub simples) | entrega só a quem está conectado no instante; quem estava desligado perde a mensagem |
| LAG (atraso do grupo) | quantos eventos de uma partição o grupo ainda não leu: último offset escrito menos o último confirmado (A2) |
| Mensagem envenenada | mensagem que falha sempre e volta para a fila sem parar; vai para a fila de mensagens mortas depois de algumas tentativas (A5) |
