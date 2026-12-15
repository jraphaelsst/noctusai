# Aula 12.3 — O que dá errado em sistemas distribuídos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~13,2 min de narração (≈ 2313 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno lista o que dá errado quando o sistema vira várias máquinas (rede que perde ou atrasa, relógios que discordam, processos que pausam ou morrem) e diz, para cada um, a defesa de projeto. |
| Pré-requisito | Aula 12.1 · Aula 11.3 (replicação síncrona × assíncrona) · Aula 7.4 (retry e timeout) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V07` [07:00–13:01] (o processo que morre entre gravar e publicar), [15:00] (a inconsistência que não aparece no código) · E1, vídeo `E1:V15` [38:30–40:00] (sincronização pelo horário do arquivo) · E1, vídeo `E1:V27` [41:30–43:00] (contador de IDs num cache replicado) · DDIA cap. 8 (falha parcial, rede não confiável, relógio de parede × monotônico, pausas de processo, token de cerca) · Release It! (Nygard), cap. sobre timeouts e respostas lentas · **Checagem de fatos 2026-12-15:** Snowflake (Twitter, 2010): 41 bits de ms com época própria (≈ 69 anos), 10 bits de máquina (1.024), 12 bits de sequência (4.096 por ms): https://github.com/twitter-archive/snowflake/tree/snowflake-2010 (lido 2026-12-15) |
| Precisão ensinada (⚠) | sincronizar pelo horário do cliente perde alterações: o cursor vem do servidor e só cresce; um contador num cache com réplica assíncrona pode **reemitir** IDs depois de um failover (sequência durável, blocos de IDs ou IDs estilo Snowflake) |
| Aplicação de referência | sincronização de arquivos de um drive (real; desenho genérico) · gerador de IDs de um encurtador de URL (real; desenho genérico) · relógios de servidores diferentes (simulado) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): como escolher o prazo (p99 com folga; lento dói mais que caído); terceira pergunta de revisão ("e se rodar duas vezes?") e injeção de falha no teste; bloco novo "Com a IA"; teste 3 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (lento × caído pela Lei de Little; prazo pelo p99), A2 (relógio de parede × monotônico no código), A3 (cursor de sincronização e a transação que confirma atrasada), A4 (token de cerca em SQL), A5 (sequência durável, blocos, Snowflake, UUID), A6 (injeção de falha: morrer, atrasar, `kill -STOP`); glossário + 3 termos; teste 2 vira interpretar; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a falha pela metade (≈ 30 s)

**TELA:** à esquerda, uma peça **Servidor (API)** sozinha, que alterna entre "funciona" e "parou" (dois estados, padrão P7). À direita, quatro peças ligadas por linhas de **Rede**: duas acesas, uma apagada, uma com um ponto de interrogação.

**NARRAÇÃO:**
Num computador só, as coisas costumam funcionar ou parar. Quando ele trava, você percebe.
Quando o sistema vira várias máquinas conversando pela rede, aparece um tipo novo de problema: a **falha parcial**. Uma parte funciona, outra não, e você não sabe qual.
São três fontes de problema: a rede, os relógios e os processos. Vamos ver uma de cada vez.

### 2. A rede: silêncio não diz nada (≈ 1 min 35 s)

**TELA:** linhas de vida (padrão P13): **Servidor (API)** à esquerda, um "serviço de pagamento" (caixa cinza) à direita. Um pedido sai e não volta resposta. Quatro quadros, um por possibilidade: "o pedido se perdeu" · "o serviço caiu" · "o serviço fez e a resposta se perdeu" · "o serviço está lento". Os quatro parecem iguais do lado esquerdo: um relógio contando até "timeout". Depois, uma régua de tempo de resposta do serviço com o marcador "p99 = 800 ms" e, logo à direita, "prazo = 1,2 s" (valores de exemplo); à esquerda da régua, "curto demais: desiste do que ia dar certo"; à direita, "longo demais: servidores presos esperando".

**NARRAÇÃO:**
Você manda um pedido para outro serviço e não chega resposta. O que aconteceu?
Quatro possibilidades. O pedido se perdeu no caminho. O serviço caiu. O serviço **fez o trabalho** e a resposta se perdeu. Ou o serviço só está lento.
Do seu lado, as quatro parecem iguais: silêncio. A única ferramenta é o **timeout**, um prazo para desistir de esperar. Mas o timeout não diz o que aconteceu do outro lado. Se o pagamento foi feito e a resposta se perdeu, tentar de novo cobra duas vezes. É por isso que a idempotência, da aula sete ponto cinco, não é opcional.
E como escolher o prazo? Pelo tempo que o serviço leva nos piores casos normais, o p noventa e nove da aula seis ponto dois, com uma folga. Curto demais, você desiste de pedidos que iam dar certo e repete trabalho. Longo demais, um serviço lento prende os seus servidores esperando. Por isso um serviço lento costuma doer mais que um caído: o caído pelo menos responde erro rápido.
E existe o caso parecido dentro do seu próprio código: o processo **morre entre dois efeitos**. Gravou no banco, morreu antes de avisar o outro sistema. O primeiro efeito aconteceu, o segundo não. Esse problema ganha uma aula inteira daqui a pouco.

### 3. Os relógios: cada máquina tem o seu (≈ 1 min)

**TELA:** três relógios de parede genéricos, cada um com um horário um pouco diferente: "14:32:45", "14:32:47", "14:32:41" (valores de exemplo). Depois, um cliente de sincronização pergunta ao servidor "o que mudou depois de 14:32:45?", usando o horário do próprio aparelho, que está adiantado. Um arquivo criado "14:32:43" pelo relógio do servidor fica de fora, em alerta. No quadro seguinte, o horário vira um número que só cresce: "cursor 1041 → 1042 → 1043".

**NARRAÇÃO:**
Cada máquina tem o próprio relógio, e eles **discordam**. Um adianta, outro atrasa. Um serviço de rede corrige, mas a correção pode até fazer o relógio voltar para trás.
Um caso que aparece em projetos de sincronização de arquivos: o aplicativo pergunta ao servidor "o que mudou depois da minha última sincronização?", usando o horário do aparelho. Se o relógio do aparelho estiver adiantado, os arquivos criados nesse intervalo **nunca chegam**, e ninguém vê erro nenhum.
A defesa: não use o horário de uma máquina para ordenar o que aconteceu em outra. Use um **cursor** que o servidor entrega e que só cresce, como um número de versão. E, para medir duração, use o relógio monotônico, que nunca volta.

### 4. Os processos: pausam e morrem (≈ 1 min 10 s)

**TELA:** uma peça **Servidor (API)** com o rótulo "dono da trava até 10:00:10". Um ícone de pausa cobre a peça por "15 s" (valor de exemplo). Enquanto isso, outra peça Servidor assume a trava. A primeira volta, ainda achando que é dona, e grava: ✗ em alerta. No quadro seguinte: cada dono recebe um número crescente, "token 33" e "token 34", e a peça **Banco de dados** recusa a escrita com o token 33.
Depois, um segundo exemplo: a peça **Cache** com o rótulo "contador de IDs: 1001", e a sua réplica tracejada em "1000". A peça principal cai, a réplica assume e entrega "1001" de novo, em alerta.

**NARRAÇÃO:**
Um processo pode **pausar** sem aviso: a máquina virtual congelou, o coletor de lixo parou tudo. Por alguns segundos ele não faz nada, e depois volta como se nada tivesse acontecido.
Imagine que ele era o dono de uma trava com prazo. Durante a pausa, o prazo venceu e outro processo assumiu. Ele volta e grava, achando que ainda é o dono. A defesa tem nome: **token de cerca**. Cada novo dono recebe um número maior, e o banco recusa escrita com número velho. É também o jeito de tirar de cena o principal antigo no cérebro dividido da aula sete ponto dois.
E um processo pode **morrer** no meio de uma troca. Exemplo real de projeto de encurtador de URL: um contador num cache gera os identificadores. Para não ter ponto único de falha, ele ganha uma réplica. Só que a réplica copia **depois**. O principal entrega o número mil e um e cai antes de copiar. A réplica assume, ainda no mil, e entrega mil e um de novo. Dois links com o mesmo código.
A defesa: uma sequência durável no banco, blocos de números reservados por servidor, ou identificadores que já nascem únicos por máquina.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "projetar para a falha": "mais código, mais testes, mais raciocínio". Prato "ignorar": "incidentes raros e difíceis de reproduzir".

**NARRAÇÃO:**
A troca: projetar para essas falhas custa código, teste e raciocínio. Ignorá-las custa incidentes raros, difíceis de reproduzir e quase sempre caros.

### 6. Da prática (≈ 50 s)

**TELA:** um bloco de código genérico, limpo, com o selo "parece certo". Ao lado, um gráfico de produção com pontos soltos na cor de alerta: "dado no banco, mensagem não enviada". Depois, três perguntas presas à margem de cada linha do código: "e se morrer aqui?" · "e se a resposta não voltar?" · "e se rodar duas vezes?". Por último, um teste com um raio entre duas linhas: "mata o processo aqui, de propósito".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: esse tipo de erro **não aparece lendo o código**. O código parece certo, o teste passa, e em produção surgem dados que não batem, de vez em quando, sem padrão.
Por isso, a revisão faz sempre as mesmas perguntas, linha por linha: **e se o processo morrer aqui? E se a resposta não voltar? E se isto rodar duas vezes?** Quem faz essas perguntas antes de ir para produção economiza noites de investigação depois.
E não confie só na leitura: provoque a falha no teste. Derrube o processo de propósito entre os dois efeitos, ou faça a dependência demorar mais que o prazo, e veja em que estado o sistema fica.

### 7. Aprofundando (≈ 6 min 45 s)

**TELA:** o título "Aprofundando" e os seis rótulos que vêm a seguir: A1 a conta do lento · A2 os dois relógios · A3 o cursor de sincronização · A4 o token de cerca · A5 IDs que não repetem · A6 provocar a falha no teste.

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e os jeitos de fazer: por que o lento dói mais que o caído, os dois relógios do seu código, o cursor, o token de cerca, como gerar IDs que não repetem e como provocar essas falhas num teste.

#### A1 — Por que o lento dói mais que o caído: a conta

**TELA:** a fórmula da aula 6.1: "em andamento = pedidos por segundo × tempo de cada um". Três barras empilhadas, com a mesma entrada de "300 pedidos/s" chamando o serviço de **frete**:
- "normal: 300 × 0,1 s = 30 em andamento" (barra curta, verde);
- "lento (prazo de 20 s): 300 × 20 = 6.000" (barra enorme, na cor de alerta), ao lado de um bloco "400 linhas de execução no total" estourado: "nem quem não usa frete é atendido";
- "caído (recusa em 0,005 s): 300 × 0,005 = 1,5" (barra quase invisível).
Embaixo, a regra: "prazo = p99 da dependência, com folga" · "p99 = 400 ms → prazo ≈ 1 s → pior caso 300 × 1 = 300 em andamento". Rodapé: "a folga é escolha sua".

**NARRAÇÃO:**
A Lei de Little, da aula seis ponto um, diz: pedidos em andamento é igual a pedidos por segundo vezes o tempo de cada um. Use essa conta para ver o que um serviço lento faz com os seus servidores.
No normal, trezentos pedidos por segundo chamam o serviço de frete, que responde em um décimo de segundo. Em andamento: trinta pedidos esperando.
Agora o frete fica lento e passa a demorar até o prazo de vinte segundos. Em andamento: seis mil. Se os seus servidores têm, juntos, quatrocentas linhas de execução, acabou. Nem os pedidos que não usam frete são atendidos.
E se o frete cair de vez? Ele recusa a conexão em cinco milésimos de segundo. Em andamento: um e meio. O caído responde rápido. O lento prende.
Daí a regra do prazo: o **p noventa e nove** da dependência, com folga. O p noventa e nove é o tempo dentro do qual noventa e nove por cento das respostas chegam. Se o do frete é quatrocentos milissegundos, um prazo perto de um segundo segura quase todos os pedidos bons e limita o estrago: no pior caso, trezentos em andamento. A folga é escolha sua, não um número mágico.

#### A2 — Relógio de parede × relógio monotônico, no código

**TELA:** dois relógios.
- "relógio de parede (hora do dia)": `time.time()` (Python) · `Date.now()` (JavaScript); corrigido pelo NTP; um ponteiro que **pula para trás**.
- "relógio monotônico (só anda para frente)": `time.monotonic()` (Python) · `performance.now()` (JavaScript); sem relação com a hora do dia.
Depois, o defeito numa linha do tempo: "início (parede): 14:00:05,000" → "NTP corrige 2 s para trás" → "fim (parede): 14:00:03,300" → "duração = −1,7 s" na cor de alerta → "o timeout nunca dispara".
No fim, três etiquetas: "medir duração → monotônico" · "dizer quando, a um humano → parede (máquinas discordam)" · "ordenar entre máquinas → nenhum dos dois: número de um lugar só (A3)".

**NARRAÇÃO:**
O seu código tem dois relógios, e eles servem para coisas diferentes.
O **relógio de parede** dá a hora do dia. Ele é corrigido pelo serviço de horário da rede, o NTP, e pode **pular**, inclusive para trás.
O **relógio monotônico** só anda para frente e não tem nada a ver com a hora do dia. Na tela estão os nomes de cada um em Python e em JavaScript.
Para medir quanto algo demorou, como um timeout, uma latência ou o prazo de uma trava, use o monotônico. Veja o defeito: você marca o início com o relógio de parede às catorze horas e cinco segundos. O NTP corrige o relógio dois segundos para trás. Ao terminar, a hora é catorze horas e três segundos e trezentos. A duração calculada dá menos um vírgula sete segundos, e um timeout baseado nisso nunca dispara.
Para dizer a um humano **quando** algo aconteceu, use o relógio de parede, sabendo que máquinas diferentes discordam. E para **ordenar** o que aconteceu em máquinas diferentes, nenhum dos dois: use um número dado por um lugar só. É o cursor, que vem agora.

#### A3 — Como funciona um cursor de sincronização

**TELA:** um aparelho e um servidor. O aparelho pergunta `GET /mudancas?depois=1041`; o servidor responde `{"mudancas": […], "cursor": 1043}`; o aparelho guarda `1043` e, na próxima vez, pergunta `?depois=1043`. Etiqueta: "quem numera é o servidor · o horário do aparelho não entra em nenhuma conta".
Depois, a armadilha numa linha do tempo: a transação T1 pega o número 1042 no começo e demora; a T2 pega o 1043 e confirma; o servidor entrega "cursor 1043"; T1 confirma por último, com 1042, e fica para trás do cursor, na cor de alerta: "este cliente nunca a vê". Correção em verde: "só entregar o cursor até o ponto em que todas as transações anteriores já terminaram".

**NARRAÇÃO:**
Um cursor de sincronização funciona assim. O aparelho pergunta ao servidor: "o que mudou depois do mil e quarenta e um?". O servidor responde as mudanças e um cursor novo, por exemplo mil e quarenta e três. O aparelho guarda esse número e, da próxima vez, pergunta a partir dele. Quem numera é sempre o servidor. O horário do aparelho não entra em nenhuma conta.
Uma armadilha para quem implementa. Se o número vem de uma sequência reservada **no começo** da transação, uma transação que pegou o mil e quarenta e dois e demorou para confirmar pode aparecer **depois** de o servidor já ter entregue o cursor mil e quarenta e três. Esse cliente nunca vai vê-la.
Um servidor de sincronização bem feito só entrega o cursor até o ponto em que todas as transações anteriores já terminaram. Os detalhes dependem do banco. E a mesma armadilha volta mais adiante neste módulo, quando falarmos de publicar mensagens.

#### A4 — O token de cerca, em forma de código

**TELA:** um serviço de travas entrega "trava + token 34" ao dono atual. O comando:
`UPDATE pagamentos SET status = 'processado', ultimo_token = 34 WHERE id = 9 AND ultimo_token < 34;` → `UPDATE 1`.
O processo que pausou volta com o token 33: `… WHERE id = 9 AND ultimo_token < 33;` → `UPDATE 0`, na cor de alerta: "perdeu a vez, para". Etiqueta: "é a escrita atômica da aula 12.1 com outra condição".
Embaixo, dois cuidados: "trava com prazo num cache comum não entrega token sozinha" · "o número vem de algo que não repete depois de uma queda (A5)".

**NARRAÇÃO:**
O token de cerca, em código. Quem entrega a trava entrega também um número que nunca se repete, por exemplo, de uma sequência guardada no banco. O dono atual recebeu o trinta e quatro e grava assim: marque o pagamento como processado e anote o token trinta e quatro, **se** o último token anotado for menor que trinta e quatro.
O processo que tinha pausado volta com o token trinta e três e tenta o mesmo comando. A condição "último token menor que trinta e três" é falsa, a resposta é "UPDATE zero", e ele sabe que perdeu a vez e para. Repare: é a escrita atômica da aula doze ponto um, só que com outra condição.
Duas consequências. Uma trava com prazo num cache comum **não** entrega token sozinha. E o número precisa vir de algo que não repete depois de uma queda, senão o problema do contador volta. É o próximo assunto.

#### A5 — Três jeitos de gerar IDs que não repetem

**TELA:** três cartões e um rodapé.
1. "Sequência durável": `GENERATED ALWAYS AS IDENTITY` ou `bigserial` (Postgres). Contador em disco: "depois de uma queda pode **pular**, nunca **repete**". Custo: "toda criação passa pelo banco".
2. "Blocos de IDs": `UPDATE blocos SET proximo = proximo + 1000 RETURNING proximo;` → o servidor distribui a faixa da memória. Servidor morre: "resto do bloco vira buraco, nunca repetição". Conta: "5.000 links/s ÷ blocos de 1.000 = 5 idas ao banco por segundo".
3. "Estilo Snowflake (Twitter, 2010)": uma régua de 64 bits dividida em "41 bits: milissegundos" · "10 bits: máquina" · "12 bits: contador". Etiquetas: "até 1.024 máquinas" · "4.096 IDs por milissegundo em cada uma" · "41 bits ≈ 69 anos". Dois cuidados: "número de máquina único" · "relógio de parede voltou (A2)? esperar ou recusar, senão repete".
Rodapé: "UUID versão 4: 122 bits sorteados · colisão desprezível · sem ordem, longo para link curto".

**NARRAÇÃO:**
Três jeitos de gerar IDs que não se repetem.
O primeiro é a **sequência durável** do banco. O banco grava o contador em disco. Depois de uma queda, ele pode **pular** alguns números, mas nunca **repete**. O custo: toda criação passa pelo banco.
O segundo são os **blocos de IDs**. Cada servidor reserva uma faixa inteira numa só gravação, por exemplo, mil números, e distribui da própria memória. Se o servidor morre, o resto do bloco vira um buraco, nunca uma repetição. Com blocos de mil e cinco mil links criados por segundo, são só cinco idas ao banco por segundo.
O terceiro é o **estilo Snowflake**, que o Twitter publicou em dois mil e dez. O ID tem sessenta e quatro bits: quarenta e um com os milissegundos, dez com o número da máquina e doze com um contador. Isso dá até mil e vinte e quatro máquinas, e até quatro mil e noventa e seis IDs por milissegundo em cada uma, sem perguntar nada a ninguém. Os quarenta e um bits duram cerca de sessenta e nove anos.
Dois cuidados com ele: cada máquina precisa de um número único, e o gerador depende do relógio de parede **não voltar**. Se voltar, ele precisa esperar ou recusar, senão repete.
E uma alternativa sem ordem: o UUID aleatório, a versão quatro, tem cento e vinte e dois bits sorteados. A chance de colisão é desprezível na prática, mas os IDs não saem em ordem e são compridos demais para um link curto.

#### A6 — Como provocar a falha no teste (injeção de falha)

**TELA:** três cartões de teste, cada um com "o que fazer" e "o que conferir".
1. "Morrer entre dois efeitos": um ponto de falha que só existe no ambiente de teste (ligado por uma variável de ambiente) encerra o processo depois de gravar no banco e antes de avisar o outro sistema. Conferir: "pedido no banco, aviso não saiu? → ficou pela metade".
2. "Resposta que não volta ou demora": dependência falsa que dorme mais que o prazo, ou um proxy entre o app e ela que atrasa ou corta respostas (ex.: Toxiproxy). Conferir: "desistiu no prazo?" · "repetiu sem chave de idempotência?" · "respondeu algo honesto?".
3. "Pausa de processo": `kill -STOP <pid>` congela · `kill -CONT <pid>` solta (Linux e macOS). Congele o dono da trava por mais tempo que o prazo dela. Conferir: "o banco recusou a escrita dele na volta? (A4)".

**NARRAÇÃO:**
Por último, como provocar essas falhas de propósito, num teste. Isso se chama **injeção de falha**.
Para morrer entre dois efeitos: ponha no código um ponto de falha que só existe no ambiente de teste, ligado, por exemplo, por uma variável de ambiente. Ele encerra o processo logo depois de gravar no banco e antes de avisar o outro sistema. Depois confira o estado. O pedido está no banco e o aviso não saiu? Então o sistema ficou pela metade.
Para a resposta que não volta ou demora: troque a dependência por uma versão falsa que dorme mais que o prazo, ou ponha entre o app e ela um intermediário que atrasa ou corta as respostas. O Toxiproxy é um exemplo. Confira três coisas: o app desistiu no prazo? Repetiu sem chave de idempotência? Respondeu algo honesto ao usuário?
E para a pausa de processo: no Linux e no macOS, um comando congela um processo e outro solta. Congele o dono de uma trava por mais tempo que o prazo dela, e veja se o banco recusa a escrita dele quando ele volta. É o token de cerca sendo testado.

### 8. Com a IA (≈ 2 min)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto, sobre um trecho de três linhas: `grava_pedido(p)` · `cobra(cartao, valor)` · `envia_email(cliente)`. "Marque cada linha em que uma falha parcial deixaria o sistema pela metade." Embaixo, uma resposta plausível, com três marcas na margem: "entre `grava_pedido` e `cobra`: o processo pode morrer" · "`cobra` sem resposta: não dá para saber se cobrou" · "rodar de novo: dois e-mails". Ao lado, o cartão "confira", com as três perguntas do Da prática: "e se morrer aqui? ✓" · "e se a resposta não voltar? ✓" · "e se rodar duas vezes? ✓".

**NARRAÇÃO:**
Primeiro o básico. Mostre à IA um trecho que grava o pedido, cobra o cartão e manda o e-mail, e peça para ela marcar cada linha em que uma falha parcial deixaria o sistema pela metade.
Uma resposta boa marca três pontos. O processo pode morrer entre gravar e cobrar. A cobrança pode ficar sem resposta, e aí não dá para saber se cobrou. E o e-mail sai duas vezes, se o trecho rodar de novo.
Confira com as três perguntas do Da prática: e se morrer aqui, e se a resposta não voltar, e se rodar duas vezes. Se alguma das três ficou de fora da resposta, peça de novo, linha por linha.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Proteja esse fluxo: prazo na chamada ao pagamento, uma trava para que um só processo faça a cobrança, e um teste que derruba o processo entre gravar e cobrar." O código devolvido, com cinco trechos em alerta: `timeout=30` · "repete 3 vezes se der timeout", sem chave de idempotência · `cache.set("lider-cobranca", eu, nx=True, px=10000)` · `inicio = time.time()` · `?alterado_depois=<hora do aparelho>`. Cinco cartões "pegue na revisão": "prazo pelo p99, com folga? (A1)" · "repete o pagamento sem chave de idempotência? ✗" · "trava com prazo, sem token de cerca? ✗ (A4)" · "duração medida no relógio de parede? ✗ monotônico (A2)" · "sincroniza pelo horário do aparelho? ✗ cursor (A3)". Por último, o teste: "derruba o processo de verdade, ou só lança uma exceção que o código trata? (A6)".

**NARRAÇÃO:**
Agora o aprofundando. Peça para a IA proteger o fluxo: um prazo na chamada ao pagamento, uma trava para que um só processo faça a cobrança, e um teste que derruba o processo entre gravar e cobrar, como na parte A6.
Aqui aparecem os erros típicos deste tema. Confira um por um.
O prazo: ela escolheu trinta segundos sem motivo? Peça o p noventa e nove do serviço e faça a conta da parte A1.
A repetição: quando a chamada estoura o prazo, ela repete o pagamento sem chave de idempotência? Isso cobra duas vezes.
A trava: ela criou uma trava com prazo num cache e confiou nela sem token de cerca? Um processo que pausa volta e grava como se ainda fosse o dono. Peça o token, da parte A4.
Os relógios: ela mediu o prazo com o relógio de parede, ou sincronizou por "alterado depois do horário do aparelho"? Para medir duração, o monotônico. Para ordenar o que aconteceu em outra máquina, um cursor do servidor.
E o teste: ele derruba o processo de verdade entre os dois efeitos, ou só lança uma exceção que o próprio código trata? Rode e veja em que estado o banco ficou.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a rede pode perder ou atrasar, os relógios discordam e os processos pausam ou morrem. Projete cada passo perguntando o que acontece se ele falhar pela metade.
Na próxima aula: consistência. Quando um dado pode chegar atrasado, e quando não pode.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você chamou o serviço de pagamento e estourou o timeout. Dá para saber se a cobrança foi feita? O que isso exige de quem tenta de novo? *(→ §2; aula 7.5)*
2. O app de sincronização pergunta ao servidor `mudancas?depois=09:15:00`, usando o relógio do celular, que está 4 minutos adiantado em relação ao servidor. No servidor, a tabela tem arquivos criados às 09:11:30, 09:12:10 e 09:16:00 (horário do servidor), depois da última sincronização real. Quais chegam ao celular, quais somem, e o que você troca no desenho? *(→ §3, A3)*
3. Um worker pega uma trava de 30 segundos no cache para processar um pagamento. O coletor de lixo pausa o processo por 40 segundos; outro worker assume a trava. O primeiro volta e grava. O que pode dar errado, e qual é a defesa? *(→ §4, A4)*

<details><summary>Respostas</summary>

1. Não. O pedido pode ter se perdido, o serviço pode ter caído, ou ter feito a cobrança e a resposta ter se perdido. Por isso a nova tentativa precisa ser idempotente (aula 7.5): repetir não pode cobrar de novo (§2).
2. Os 09:15:00 do celular correspondem a 09:11:00 no servidor. Chega só o de 09:16:00; os de 09:11:30 e 09:12:10 ficam fora da pergunta e **nunca chegam**, sem erro nenhum. A troca: um cursor entregue pelo servidor, que só cresce, e o horário do aparelho fora de qualquer conta (§3; como funciona o cursor, A3).
3. O primeiro worker ainda se acha dono e grava por cima do trabalho do segundo: dois donos ao mesmo tempo. A defesa é o token de cerca: cada dono novo recebe um número maior, e o banco recusa escrita com número velho. A trava com prazo, sozinha, não basta, porque o processo não percebe que pausou (§4; o comando com o token, A4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue um fluxo do projeto-espinha (ou da loja do aluno) que fala com outro sistema: pagamento, e-mail, nota fiscal. Desenhe os passos numa linha e marque, em cada um, **"e se o processo morrer aqui?"** e **"e se a resposta não voltar?"**.
2. Procure no seu código um lugar que ordena ou filtra por horário vindo de outra máquina (do aparelho, de outro serviço). Troque por um cursor do servidor, no papel.
3. Com a sua IA: cole um trecho do seu código no Claude Code, ou na IA que você usa, e peça para ela apontar cada linha em que uma falha parcial deixaria o sistema pela metade. Confira cada apontamento: ele é real ou a IA inventou um risco que não existe?

## Frase-resumo

> **A rede perde ou atrasa, os relógios discordam, os processos pausam ou morrem. Projete cada passo perguntando o que acontece se ele falhar pela metade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Falha parcial | uma parte do sistema funciona e outra não, sem que você saiba qual |
| Timeout | prazo para desistir de esperar uma resposta; não diz o que aconteceu do outro lado; escolhido a partir do p99 da dependência, com folga |
| Injeção de falha | provocar de propósito, num teste, a queda de um processo ou o atraso de uma dependência, para ver em que estado o sistema fica |
| Relógio de parede | o horário do dia de uma máquina; pode adiantar, atrasar e até voltar |
| Relógio monotônico | contador que só anda para frente; serve para medir duração, não para dizer a hora |
| Cursor | marcador entregue pelo servidor, que só cresce, para pedir "o que mudou depois daqui" |
| Pausa de processo | o processo congela por segundos (máquina virtual, coletor de lixo) e volta sem saber |
| Token de cerca (*fencing token*) | número crescente dado a cada dono de uma trava; o armazenamento recusa números velhos |
| Failover | uma réplica assume quando a principal cai; com cópia assíncrona, o que não foi copiado se perde |
| Sequência durável | contador guardado no banco com gravação em disco; pode pular números depois de uma queda, mas nunca repete |
| Bloco de IDs | faixa de números (ex.: 1.000) que um servidor reserva de uma vez numa sequência durável e distribui da memória |
| ID estilo Snowflake | identificador de 64 bits montado com o horário em milissegundos, o número da máquina e um contador local |
