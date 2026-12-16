# Aula 14.3 — Serverless

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~10,0 min de narração (≈ 1.755 palavras a ~175 palavras/min, das quais 764 na seção "Aprofundando" e 222 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando funções sob demanda são a peça certa: trabalho curto disparado por evento, carga esporádica ou imprevisível, cola entre serviços; conhece os limites (tempo máximo, início a frio, sem estado, conexões com o banco) e sabe que a função consumidora precisa ser idempotente. |
| Pré-requisito | Aulas 14.1 e 14.2 · Aula 6.8 (fila e worker) · Aula 7.5 (idempotência) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V20` [39:02–40:01] (a função como retorno do conversor de vídeo, que atualiza o status no banco), [47:01–47:30] (função "fácil, barata e rápida" que escala muito) · S3 L05 (lacuna G21) · docs da AWS Lambda (cotas: tempo máximo de 30 min em dez. 2026 — antes eram 15 —, memória até 10.240 MB, concorrência padrão por região; modelo de preço por requisição e por duração; invocação assíncrona com novas tentativas; aviso de invocação recursiva com gatilho do S3) · docs do Amazon S3 (notificações de evento podem chegar mais de uma vez) · caso Prime Video, ver aula 9.4 · página de preços do AWS Lambda (por requisição e por GB-segundo; reconferir antes da produção) · docs do Lambda (destinos e fila de mensagens mortas para invocações assíncronas) · checagem de fatos 2026-12-15: tempo máximo do Lambda **corrigido de 15 para 30 min**: "up to a maximum value of 1,800 seconds (30 minutes)", https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html e https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html (também: memória 128 a 10.240 MB; concorrência padrão 1.000 por região) · preços: https://aws.amazon.com/lambda/pricing/; todos lido 2026-12-15 |
| Aplicação de referência | gerar miniatura quando uma foto é enviada, simulado · retorno do conversor de vídeo, real (caso da plataforma de vídeo) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): fila de eventos que falharam; conta do ponto de empate função × contêiner; bloco novo "Com a IA"; teste 1 vira cenário com números · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A5 (conta do GB-segundo e do ponto de empate, ler a linha `REPORT` e o `Init Duration`, três defesas de conexão com o banco, filtro de prefixo, nome determinístico e tentativas assíncronas, trabalho longo); preços de exemplo marcados como não verificados em 2026-12; ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · checagem de fatos, 2026-12-15: preços conferidos; tempo máximo do Lambda corrigido de 15 para 30 min (narração §4 e A5, TELA, ficha) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o clone recebe uma foto. Um **Servidor (API)** com uma engrenagem (worker) fica ligado num relógio que gira 24 horas. Um contador mostra "fotos por dia: 300" e "tempo de trabalho real: 300 × 0,5 s = 150 s = 2,5 min" (valores de exemplo). O resto do relógio fica cinza, com o rótulo "pago, parado".

**NARRAÇÃO:**
Toda vez que alguém envia uma foto, o seu clone precisa gerar uma miniatura. Trezentas fotos por dia, meio segundo de trabalho cada.
São poucos minutos de trabalho real por dia. Vale manter um servidor ligado as vinte e quatro horas para isso?

### 2. O conceito: código que acorda com um evento (≈ 1 min 10 s)

**TELA:** uma lâmpada com sensor de presença acende quando um ponto de dado passa e apaga logo depois. Ao lado, quatro gatilhos em cartões: "arquivo enviado", "mensagem na fila", "requisição HTTP", "horário". Cada um acende uma caixa pequena com o rótulo **função**. Um medidor embaixo: "paga por chamada e por milissegundo".

**NARRAÇÃO:**
**Serverless**, ou sem servidor, não quer dizer que não existe servidor. Quer dizer que ele não é problema seu.
Você entrega uma **função**: um pedaço de código que roda quando um **evento** chega. Um arquivo enviado, uma mensagem numa fila, uma requisição HTTP, um horário marcado.
O provedor liga um ambiente, roda a função e, depois de um tempo sem uso, desliga. Se chegam mil eventos juntos, ele roda muitas cópias em paralelo. Se não chega nenhum, não roda nada.
E a cobrança acompanha: você paga **por chamada e pelo tempo de execução**, medido em milissegundos e multiplicado pela memória escolhida. Sem evento, a conta é zero.
É como a lâmpada com sensor de presença: só gasta enquanto tem alguém no corredor.

### 3. Exemplo: miniatura e retorno do conversor (≈ 1 min 25 s)

**TELA:** o **Armazenamento de arquivos** com duas pastas, "originais" e "miniaturas". Uma foto entra em "originais", um raio sai da pasta e acende a **função** "gerar miniatura", que grava em "miniaturas". Um ✗ na cor de alerta mostra o desenho errado: a função gravando na mesma pasta que a dispara, com uma seta circular e o rótulo "laço infinito". Depois, um segundo quadro: um conversor de vídeo externo termina e acende uma função "atualizar status", que grava "pronto" no **Banco de dados**. No fim, um evento falha três vezes e cai numa **Fila** separada com o rótulo "eventos que falharam", em vez de sumir.

**NARRAÇÃO:**
No clone, a foto chega na pasta de originais. O próprio armazenamento emite um evento, a função acorda, gera a miniatura e grava na pasta de miniaturas.
Um cuidado que os provedores alertam: se a função grava na mesma pasta que a dispara, cada miniatura dispara outra função. Vira um laço que só para na conta.
O segundo exemplo vem de uma plataforma de vídeo. O serviço de conversão termina de processar um vídeo e avisa. Uma função pequena acorda, troca o status do vídeo para pronto no banco e guarda o endereço do arquivo final.
Repare no padrão: **trabalho curto, disparado por evento, sem horário certo para acontecer**. É aí que a função brilha.
E mais um detalhe: o aviso do evento pode chegar duas vezes, e o provedor repete a chamada quando a função falha. Então a função precisa ser **idempotente**: gerar a mesma miniatura duas vezes, com o mesmo nome, não pode causar nenhum estrago. Todo padrão assíncrono termina assim.
E o evento que falha em todas as tentativas precisa de um destino: uma fila de eventos que falharam, que alguém olha. Sem ela, ele some sem ninguém saber.

### 4. Os limites (≈ 50 s)

**TELA:** quatro cartões com um ícone cada: um relógio "tempo máximo: 30 min (AWS Lambda, dez. 2026)", um floco de gelo "início a frio", uma memória vazia "sem estado entre chamadas", e um **Banco de dados** cercado por dezenas de linhas de conexão, na cor de alerta, "conexões demais".

**NARRAÇÃO:**
A função tem limites que definem onde ela não serve.
Ela tem **tempo máximo**: na AWS, em dezembro de dois mil e vinte e seis, trinta minutos, segundo a documentação. Trabalho longo, como converter um vídeo inteiro, vai para outra peça.
Ela tem **início a frio**: quando não há um ambiente pronto, a primeira chamada espera ele ligar. Pode ser uma fração de segundo ou alguns segundos.
Ela **não guarda estado** entre chamadas. O que precisa durar vai para o banco, o cache ou o armazenamento.
E cada cópia abre a sua conexão com o banco. Mil cópias podem esgotar as conexões de um Postgres. Para isso existem os intermediários de conexão, que reaproveitam poucas conexões para muitas funções.

### 5. O que você abre mão (≈ 1 min 20 s)

**TELA:** um gráfico de custo mensal com duas linhas. "Função" começa em zero e sobe reta com o volume. "Servidor sempre ligado" começa num patamar e sobe devagar. As linhas se cruzam num ponto marcado "faça a conta aqui" (valores de exemplo). A conta aparece embaixo: "função de 0,5 GB × 200 ms ≈ US$ 1,90 por milhão de chamadas" · "300 fotos/dia ≈ centavos por mês" · "contêiner pequeno sempre ligado ≈ US$ 30/mês" · "empate ≈ 16 milhões de chamadas/mês ≈ 6 por segundo, o tempo todo" (valores de exemplo; confira a tabela atual do provedor).

**NARRAÇÃO:**
A função é barata quando o volume é baixo, irregular ou imprevisível. Com volume **alto e constante**, a conta por chamada passa a conta de um servidor ligado o tempo todo.
Faça a conta com o seu caso. Com preços típicos, uma função com meio gigabyte de memória, que roda duzentos milissegundos, custa perto de dois dólares por milhão de chamadas. As trezentas miniaturas por dia custam centavos por mês. Um contêiner pequeno sempre ligado custa, digamos, trinta dólares por mês. A conta empata perto de dezesseis milhões de chamadas por mês, umas seis por segundo, o tempo todo. Acima disso, de forma constante, o contêiner tende a ganhar.
Foi o que aconteceu com um componente de monitoramento do Prime Video, que vimos na aula nove ponto quatro: um caminho de dados de alto volume, picado em funções, ficou caro, e voltou a ser um processo só.
Além do custo, você abre mão de controle: os gatilhos e o formato dos eventos são do provedor, e depurar um fluxo espalhado em várias funções é mais difícil.

### 6. Da prática (≈ 40 s)

**TELA:** o desenho da plataforma de vídeo com o conversor externo, a função pequena e o banco. A função ganha um ✓ e o rótulo "cola entre serviços". Ao lado, um cartão: "escala muito ≠ barato em qualquer volume".

**NARRAÇÃO:**
No desenho de uma plataforma de vídeo, a função cabe exatamente nesse papel de cola: o conversor termina, a função atualiza o banco, e pronto. Poucas linhas de código, nada para manter ligado.
Ele também resume a função como fácil, barata e capaz de escalar para números enormes. As duas primeiras são verdade em volume baixo e irregular, e a escala tem teto: o provedor limita quantas cópias rodam ao mesmo tempo por conta. **Escalar muito não quer dizer sair barato em qualquer volume.**

### 7. Aprofundando (≈ 4 min 20 s)

**TELA:** a função da seção 2 volta, gerando miniaturas a partir de fotos enviadas. Cinco etiquetas se acendem: "A1 a conta", "A2 início a frio no log", "A3 conexões com o banco", "A4 laço e repetição", "A5 trabalho longo". Aviso no rodapé durante a seção: "preços de exemplo · confira a tabela atual".

> Nota interna: preços conferidos em 2026-12-15 na página de preços do AWS Lambda (x86): US$ 0,20 por milhão de chamadas e US$ 0,0000166667 por GB-segundo; a conta ignora a camada gratuita (1 milhão de chamadas e 400 mil GB-s por mês). Reconferir antes da gravação.

**NARRAÇÃO:**
Até aqui, o básico: a função liga quando chega um evento, cobra pelo uso, e tem início a frio e limite de tempo. Agora, a conta completa, onde ver o que acontece, e as configurações que evitam os estragos. Os preços desta parte são de exemplo; confira sempre a tabela atual.

#### A1 — A conta da função, passo a passo

**TELA:** os dois preços de exemplo: "US$ 0,20 por milhão de chamadas" e "US$ 0,0000166667 por GB-segundo". A conta, linha a linha: `uma chamada: 0,5 GB × 0,2 s = 0,1 GB-s` → `1 milhão: 100.000 GB-s × 0,0000166667 ≈ US$ 1,67` → `+ US$ 0,20 das chamadas ≈ US$ 1,87`.

**NARRAÇÃO:**
A função cobra duas coisas: cada **chamada**, e o **gigabyte-segundo**, que é a memória escolhida, em gigabytes, vezes a duração, em segundos.
Uma chamada com meio gigabyte de memória, que dura dois décimos de segundo, usa um décimo de gigabyte-segundo.
Um milhão dessas chamadas: cem mil gigabytes-segundo, que dão um dólar e sessenta e sete. Mais vinte centavos pelas chamadas. Um dólar e oitenta e sete por milhão. É o "perto de dois dólares" da seção cinco.

**TELA:** o ponto de empate com um contêiner sempre ligado: `custo do servidor ÷ custo por milhão = 30 ÷ 1,87 ≈ 16 milhões de chamadas/mês` → `÷ 2,63 milhões de segundos no mês ≈ 6 chamadas/s`. Depois, a mesma função com "1 GB × 1 s = 1 GB-s": o custo por chamada fica 10 vezes maior, e o ponto de empate desce para "≈ 1,7 milhão de chamadas/mês".

**NARRAÇÃO:**
Agora, o **ponto de empate** com um servidor sempre ligado. A conta é: o custo mensal do servidor, dividido pelo custo por milhão de chamadas.
Com um contêiner de trinta dólares: trinta dividido por um e oitenta e sete, cerca de dezesseis milhões de chamadas por mês.
Em chamadas por segundo, divida pelos segundos de um mês, uns dois milhões e seiscentos mil. Dá umas seis por segundo. Acima disso, o servidor sai mais barato.
E repare que duração e memória entram na conta. A mesma função com um gigabyte, durando um segundo, custa dez vezes mais por chamada. E o ponto de empate cai para perto de um milhão e setecentas mil chamadas.

#### A2 — Onde ver o início a frio e a memória usada

**TELA:** uma linha de log do AWS Lambda (CloudWatch Logs):
`REPORT RequestId: … Duration: 182.4 ms Billed Duration: 183 ms Memory Size: 512 MB Max Memory Used: 141 MB Init Duration: 612.3 ms`
Os campos se destacam um a um, conforme a narração. `Memory Size` e `Max Memory Used` ganham uma barra comparativa ("menos de um terço"). `Init Duration` ganha o rótulo "só aparece no início a frio". No fim, um contador: "linhas com Init Duration ÷ total = frequência do início a frio".

**NARRAÇÃO:**
No AWS Lambda, cada chamada termina com uma linha de relatório no log. Leia campo por campo.
"Duration" é quanto o seu código rodou. "Billed duration" é o que foi cobrado.
"Memory size" é a memória que você escolheu. "Max memory used" é a que a chamada usou de fato. Aqui, menos de um terço. Dá para testar com menos memória. Mas lembre que, no Lambda, menos memória também quer dizer menos processador.
E "init duration" só aparece quando houve **início a frio**. É o tempo que o ambiente levou para ligar antes do seu código.
Conte quantas linhas têm esse campo. Isso diz com que frequência os usuários pegam o início a frio.

#### A3 — Conexões com o banco: três defesas

**TELA:** três defesas em cartões. 1. Um código com o cliente do banco criado **fora** do *handler* (✓, "roda uma vez quando o ambiente liga") e outro criando dentro (✗, "uma conexão nova por chamada"). 2. Um teto "concorrência reservada" sobre as cópias da função, com a conta "banco: 100 conexões · API: 20 reservadas · função: ~60 cópias no máximo" (valores de exemplo). 3. Um intermediário "PgBouncer / RDS Proxy" recebendo muitas setas das cópias e mandando poucas ao banco. No canto, `SHOW max_connections;` (aula 6.3).

**NARRAÇÃO:**
Cada cópia ativa da função segura pelo menos uma conexão com o banco. Num pico, são centenas de cópias. Três defesas.
Um: crie o cliente do banco **fora** da função principal. O código fora dela roda uma vez, quando o ambiente liga, e as chamadas seguintes naquele ambiente reaproveitam a conexão. Dentro dela, cada chamada abre uma conexão nova.
Dois: limite as cópias simultâneas. A concorrência reservada põe um teto no número de cópias daquela função. Se o banco aceita cem conexões e você reserva vinte para a API, a função não pode passar de umas sessenta cópias.
Três: passe por um intermediário de conexões, como o PgBouncer, ou, na AWS, o RDS Proxy. Ele reparte poucas conexões reais entre muitas cópias.
E o limite de conexões do banco você confere com o comando da aula seis ponto três.

#### A4 — Laço, repetição e o evento que falha, na configuração

**TELA:** o laço: a função grava a miniatura no mesmo balde, que dispara a função de novo, num círculo que acelera, com o halo de alerta. A correção: a saída vai para `miniaturas/`, e o gatilho ganha um filtro "prefixo `originais/` · sufixo `.jpg`". Depois, `originais/abc123.jpg → miniaturas/abc123.jpg` gerado duas vezes: o mesmo arquivo é sobrescrito, com o selo "nenhum estrago". Ao lado, uma função "soma" e outra "cobra" com o cartão "tabela de processados com unicidade (aula 7.5)".

**NARRAÇÃO:**
Três configurações evitam os estragos clássicos.
A primeira, contra o **laço**: grave a saída num lugar que **não** dispara a função. Outro balde, ou outra pasta com o gatilho filtrado. As notificações do armazenamento aceitam filtro de prefixo e de sufixo: disparar só para a pasta de originais, e só para arquivos ponto jpg, por exemplo.
A segunda: **idempotência pelo nome**. A miniatura do original "abc cento e vinte e três" é sempre a miniatura "abc cento e vinte e três". Gerar duas vezes sobrescreve o mesmo arquivo, com o mesmo conteúdo. Nenhum estrago.
Já uma função que **soma** ou **cobra** precisa da tabela de processados com unicidade, da aula sete ponto cinco.

**TELA:** uma chamada assíncrona falha: "tentativa 1 ✗ → 2 ✗ → 3 ✗" (o padrão: duas tentativas a mais). Dois desfechos: com destino de falha configurado, o evento vai para "fila de mensagens mortas / *on-failure*"; sem destino, ele some com o rótulo "descartado".

**NARRAÇÃO:**
A terceira: as **tentativas**. Quando a função é chamada de forma assíncrona, por um evento do armazenamento por exemplo, e falha, o Lambda tenta de novo. Por padrão, mais duas vezes.
Depois disso, o evento vai para o destino de falha que você configurou: uma fila de mensagens mortas, por exemplo. Sem destino configurado, ele é descartado. Em silêncio.

#### A5 — Trabalho longo: dividir ou trocar de peça

**TELA:** um trabalho maior que o teto "30 min (Lambda, dez. 2026)". Saída 1, "dividir": uma função quebra um PDF em páginas, cada página vira uma mensagem numa fila, e várias chamadas processam uma página cada. Saída 2, "trocar de peça": um worker em contêiner consumindo uma fila (aula 6.8), sem teto por tarefa, convertendo "vídeo de 1 h"; no fim, ele dispara uma função pequena com o aviso "terminou" (seção 3).

**NARRAÇÃO:**
E se o trabalho passa do tempo máximo, que no Lambda é de trinta minutos? Duas saídas.
**Dividir.** A primeira função quebra o trabalho em pedaços e põe cada pedaço numa fila. Outras chamadas processam um pedaço cada. É bom quando os pedaços são independentes, como as páginas de um PDF.
**Trocar de peça.** Um worker em contêiner, consumindo uma fila, como na aula seis ponto oito. Sem limite de tempo por tarefa.
Converter um vídeo inteiro de uma hora costuma ficar na segunda saída. A função entra só no aviso de "terminou", como na seção três.

### 8. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "Trezentas fotos por dia precisam de miniatura, meio segundo cada. Função, worker de fila ou servidor ligado? Por quê, e como cada um é cobrado?" A resposta (exemplo plausível): "Função: trabalho curto, disparado por evento, carga irregular. Cobra por chamada e por tempo × memória; aqui, centavos por mês. Funções são sempre mais baratas que servidores." Cartão "confira": "função ✓" · "cobrança ✓" · "sempre mais baratas ✗ → volume alto e constante: o contêiner ganha (§5)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Descreva as miniaturas da abertura e peça a peça certa e como ela cobra.
A resposta acerta a peça: trabalho curto, disparado por evento, com carga irregular, é o caso da função. E acerta a cobrança: por chamada e por tempo, vezes a memória.
Mas a frase final generaliza: "funções são sempre mais baratas". Não são. Com volume alto e constante, a conta por chamada passa a de um servidor sempre ligado. Peça a conta, não a conclusão.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Escreva a função da miniatura para o AWS Lambda e a configuração do gatilho do armazenamento. Calcule o ponto de empate com um contêiner de US$ 30 por mês, para 0,5 GB e 200 ms." A resposta traz "≈ 16 milhões de chamadas por mês ✓ (A1)". Três marcas se acendem: `conn = psycopg.connect(…)` dentro da função principal: "conexão nova a cada chamada ✗ → fora da função e intermediário de conexões (A3)"; o gatilho no balde inteiro, com a saída em `miniaturas/` no mesmo balde: "laço ✗ → filtro de prefixo e sufixo (A4)"; nenhum destino de falha: "✗ evento descartado em silêncio (A4)".

**NARRAÇÃO:**
Agora, aprofundando. Peça a função, a configuração do gatilho e a conta do ponto de empate.
A conta, ela costuma acertar: perto de dezesseis milhões de chamadas por mês. Refaça com a A1.
No código e na configuração, confira três erros comuns.
Abrir uma conexão nova com o banco dentro de cada chamada, em vez de reaproveitá-la entre chamadas e passar por um intermediário de conexões.
Gravar a saída no mesmo lugar que dispara a função: o laço da conta infinita. Confira o filtro de prefixo e de sufixo do gatilho.
E não configurar o destino dos eventos que falham em todas as tentativas. Sem ele, o evento é descartado em silêncio.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a função é a peça certa para trabalho curto, disparado por evento, com carga irregular. E ela precisa ser idempotente.
Na próxima aula: como proteger a infraestrutura inteira, da rede ao disco.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Uma API recebe cerca de 50 pedidos por segundo, o dia inteiro, todos os dias. Alguém propõe migrar tudo para funções "para economizar". O que você calcula antes de responder, e qual resposta é provável? E em que caso do mesmo sistema a função seria a peça certa? (→ §5, A1)
2. Por que a função que gera miniaturas precisa ser idempotente? (→ §3, A4)
3. Mil cópias de uma função começam a rodar ao mesmo tempo. Que problema isso pode causar no banco, e o que ajuda? (→ §4, A3)

<details><summary>Respostas</summary>

1. O custo por mês nos dois modelos: chamadas × (preço por chamada + memória × duração) contra servidores sempre ligados, com os preços atuais. 50 pedidos por segundo constantes são uns 130 milhões de chamadas por mês, muito acima do ponto de empate do exemplo da aula (~16 milhões): o contêiner tende a sair mais barato. A função é a peça certa para o trabalho curto, por evento e irregular do mesmo sistema: a miniatura quando uma foto chega, o retorno de um serviço externo, uma tarefa diária curta (§5; a conta em A1).
2. Porque o evento pode chegar mais de uma vez e o provedor repete a chamada quando ela falha. Processar duas vezes precisa dar o mesmo resultado (a mesma miniatura, com o mesmo nome) (§3; o nome determinístico em A4).
3. Cada cópia abre a sua conexão e o banco esgota o limite de conexões. Um intermediário de conexões, que reaproveita poucas conexões para muitas funções, ajuda; limitar a concorrência da função também (§4; as três defesas em A3).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o seu projeto-espinha (ou a loja do aluno).

1. Liste os trabalhos do projeto que são **disparados por evento** (arquivo enviado, pagamento confirmado, horário).
2. Para cada um, decida: função, worker consumindo uma fila, ou dentro da própria API. Justifique pelo volume, pela duração e pela latência que o usuário tolera.
3. Para a função que você escolheu, escreva como ela fica idempotente (qual chave ou nome garante que processar duas vezes não estraga nada).
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, o volume a partir do qual um servidor pequeno sai mais barato que a função, com os preços atuais do provedor. Refaça a conta na calculadora oficial (a conta passo a passo está em A1 da seção "Aprofundando"; a calculadora, na aula 14.1, A2).

## Frase-resumo

> **Função é para trabalho curto, disparado por evento, com carga irregular. E ela precisa ser idempotente.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Serverless | modelo em que o provedor cuida dos servidores e você entrega só o código |
| Função (FaaS) | código que roda quando um evento chega e é cobrado por chamada e por tempo |
| Gatilho | o evento que acorda a função (arquivo enviado, mensagem, requisição, horário) |
| Início a frio (*cold start*) | a espera da primeira chamada enquanto o ambiente da função liga |
| Sem estado | nada fica guardado na função entre uma chamada e outra |
| Concorrência | quantas cópias da função rodam ao mesmo tempo; o provedor limita |
| Intermediário de conexões | serviço que reaproveita poucas conexões com o banco para muitos clientes |
| Idempotente | processar a mesma coisa duas vezes dá o mesmo resultado que processar uma |
| Fila de eventos que falharam (*dead-letter queue*) | destino dos eventos que falharam em todas as tentativas, para alguém analisar, em vez de sumirem |
| Ponto de empate | volume a partir do qual um servidor sempre ligado sai mais barato que a função |
| GB-segundo | unidade de cobrança da função: memória escolhida (GB) × duração (s) (A1) |
| Concorrência reservada | teto de cópias simultâneas de uma função; protege o banco e a conta (A3) |
| Linha `REPORT` | linha de log que o Lambda grava ao fim de cada chamada, com duração, memória usada e, no início a frio, `Init Duration` (A2) |
