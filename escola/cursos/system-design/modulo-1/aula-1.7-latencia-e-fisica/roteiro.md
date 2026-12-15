# Aula 1.7 — Latência é física

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~11,3 min de narração (≈ 1.972 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno entende por que distância e número de idas e voltas custam tempo, calcula o piso físico de uma ida e volta e sabe as duas saídas: aproximar o dado de quem usa e cortar viagens. |
| Pré-requisito | Aulas 1.4 a 1.6 |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 12–14: latência × tempo de resposta, filas, medir do lado do cliente) · S3 insight I1-20 (memória → cache, como raciocínio de física) · física da fibra óptica (luz a ~200.000 km/s, cerca de 2/3 de c) · distância geodésica São Paulo → norte da Virgínia, ~7.600 km · RFC 9293 (TCP) e RFC 8446 (TLS 1.3: 1 ida e volta no aperto de mão completo) · páginas públicas do Netflix Open Connect e do Google Global Cache (servidores de cache dentro dos provedores) · E1, vídeo `E1:V21` [06:30–07:31] (cadeia síncrona estoque → aviso → nota fiscal; o vídeo arredonda a soma para ~3,5 s, a conta dá 380 + 420 + 2.500 = 3.300 ms; a saída "em paralelo / depois da resposta" é nossa) · E1, vídeo `E1:V17` [45:31–46:30] (fila virtual: quem está perto do servidor chega antes) · documentação pública de filas virtuais (ex.: Cloudflare Waiting Room: posições sorteadas para quem chega antes da abertura) · caso de livro "servidor perto, banco longe" (conta de exemplo nossa) · problema N+1 (documentação de ORMs; aula própria: 3.5) · checagem de fatos 2026-12-15: distâncias por círculo máximo calculadas em 2026-12-15: São Paulo–Ashburn (VA) ≈ 7.664 km, São Paulo–Santiago ≈ 2.586 km · Netflix Open Connect: servidores de cache dentro da rede do provedor, sem custo para o provedor qualificado, https://openconnect.netflix.com/en/ (lido 2026-12-15) · Google Global Cache (YouTube): cache dentro da rede do provedor, https://support.google.com/interconnect/answer/9058809 (lido 2026-12-15) |
| Aplicação de referência | marketplace fechando pedido com nota fiscal, simulado · fila de venda de ingressos, simulada · Netflix e YouTube servindo do Brasil vs dos EUA, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma aponta a seção que a ensina. Banco completo (14 perguntas, com mapa do assunto, objetivos e gabarito): `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado: cadeia síncrona somando latência (corrigida para 3,3 s) e a vantagem de quem mora perto na fila de ingressos; fechamento nomeia as duas saídas · revisão de precisão (arquiteto), 2026-12-04 (nota fiscal de mercadoria: SEFAZ, não prefeitura) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): "O que você abre mão" ganha a armadilha de aproximar só metade (servidor perto, banco longe: 50 × 120 ms); bloco novo "Com a IA" (apertos de mão esquecidos, chamadas paralelas somadas, consulta dentro de laço); teste reescrito com cenários e contas · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" A1–A4 (a conta do piso passo a passo e por que o medido fica acima; medir com `ping` e com os tempos do `curl`, que são acumulados desde o início; banda e latência numa conta só, bits × bytes; em sequência soma, ao mesmo tempo vale a mais lenta, só o independente sai junto); teste com ponteiros; exercício aponta para A2; narração sem mudança; banco de perguntas em `banco-de-perguntas.md` · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** um mapa em formas simples, sem marcas: um ponto "São Paulo", outro "Virgínia (EUA)". Um pulso de luz sai de um, chega ao outro e volta. Ao lado, etiquetas que vão sendo riscadas: "servidor mais rápido", "código melhor", "banco mais caro". Fica só uma, sem risco: "distância".

**NARRAÇÃO:**
Você pode comprar um servidor mais rápido, escrever um código melhor, pagar um banco de dados mais caro. Tem uma coisa que dinheiro nenhum compra: a velocidade da luz.
Se o servidor está longe, cada ida e volta custa tempo. E esse tempo tem um piso, dado pela física.

### 2. O conceito: latência e ida e volta (≈ 1 min)

**TELA:** um ponto sai do Cliente, chega ao Servidor (API) e volta; o percurso ganha o rótulo "ida e volta (RTT)". Depois, a conta aparece passo a passo: "7.600 km ÷ 200.000 km/s ≈ 38 ms (só a ida)" → "× 2 = 76 ms (piso)" → "na prática: ~120 ms". Por fim, uma barra "tempo de resposta" se divide em "rede", "fila" e "trabalho do servidor". Nota: "valores aproximados, de exemplo".

**NARRAÇÃO:**
**Latência** é o tempo que algo leva para chegar. Na rede, a medida que mais importa é a **ida e volta**: o pedido sai, chega ao servidor, e a resposta volta. Em inglês, *round-trip time*, ou RTT.
A luz na fibra óptica viaja a uns duzentos mil quilômetros por segundo, cerca de dois terços da velocidade no vácuo. Parece infinito. Mas São Paulo fica a uns sete mil e seiscentos quilômetros do norte da Virgínia, onde estão muitos dos datacenters dos Estados Unidos.
Só a ida, em linha reta, leva uns trinta e oito milissegundos. Ida e volta, setenta e seis. E isso é o piso: o cabo não vai em linha reta, e cada equipamento no caminho soma um pouco. Na prática, fica perto de cento e vinte milissegundos.
Um cuidado com as palavras: latência não é o mesmo que **tempo de resposta**. O tempo de resposta é tudo o que o usuário espera: a rede, a fila e o trabalho do servidor. A latência da rede é só uma parte dele, mas é a parte que nenhum código consegue encurtar.

### 3. Quantas idas e voltas (≈ 1 min)

**TELA:** barras empilhadas para "primeira requisição numa conexão nova": "TCP: 1 ida e volta" + "TLS: 1 ida e volta" + "HTTP: 1 ida e volta". À esquerda, servidor nos EUA: "3 × 120 ms ≈ 360 ms". À direita, servidor em São Paulo: "3 × 15 ms ≈ 45 ms". Depois, uma página fazendo 50 consultas ao Banco de dados uma atrás da outra: "50 × 2 ms = 100 ms"; ao lado, uma consulta só: "2 ms". Por fim, dois canos: um largo e curto, um largo e comprido; a água sai primeiro do curto. Nota: "valores de exemplo".

**NARRAÇÃO:**
E o que mais pesa: um sistema raramente faz uma ida e volta só.
Lembra do caminho da aula cinco? Para abrir uma conexão segura nova e fazer o primeiro pedido, são umas três idas e voltas: o aperto de mão do TCP, o da criptografia e o pedido em si. Com o servidor nos Estados Unidos, são uns trezentos e sessenta milissegundos antes de chegar o primeiro byte da página, sem o servidor ter feito trabalho nenhum.
Com o servidor em São Paulo, a ida e volta cai para uns quinze milissegundos. As mesmas três viagens somam uns quarenta e cinco.
O mesmo vale dentro do seu sistema. Se uma página faz cinquenta consultas ao banco, uma depois da outra, e cada uma custa dois milissegundos de rede, são cem milissegundos só de espera. Uma consulta que traz tudo de uma vez custa dois.
E repare: **mais banda não resolve isso**. Banda é a largura do cano: quanto passa por segundo. Latência é o comprimento do cano. Uma internet de um gigabit não encurta a distância até a Virgínia.

### 4. Exemplo real: Netflix e YouTube (≈ 25 s)

**TELA:** o mapa volta. Primeiro, todos os vídeos saem de um grande centro nos EUA, com setas longas atravessando o oceano. Depois, caixinhas aparecem dentro das redes dos provedores no Brasil, com o rótulo "servidor de cache do provedor"; as setas ficam curtas. A peça **Cache** pisca dentro de cada caixinha.

**NARRAÇÃO:**
É por isso que Netflix e YouTube não entregam os vídeos do Brasil a partir dos Estados Unidos.
As duas empresas instalam servidores de cache dentro das redes dos provedores de internet, inclusive aqui. Os vídeos mais vistos ficam guardados ali, perto de você. O play começa rápido, e o vídeo nem atravessa o oceano.
É a ideia que você vai ver no módulo seis com o nome de **CDN**: levar cópias do conteúdo para perto de quem consome.

### 5. O que você abre mão (≈ 45 s)

**TELA:** uma balança. Num prato, "perto do usuário: rápido". No outro, "mais lugares para pagar e operar" e "cópias que podem ficar velhas". Embaixo, dois exemplos: "vídeo: quase nunca muda ✓" e "saldo bancário: muda o tempo todo ?". Depois, o mapa: o Servidor (API) vai para São Paulo e o Banco de dados fica na Virgínia; cinquenta setas curtas entre os dois atravessam o oceano e um relógio marca "50 × 120 ms = 6 s", com o halo de alerta no caminho. Por fim, o Banco de dados vai para o lado do Servidor (API) e as setas encolhem. Nota: "valores de exemplo".

**NARRAÇÃO:**
Chegar perto tem preço. Mais lugares com servidor custam mais dinheiro e mais trabalho de operação. E toda cópia perto do usuário é só uma cópia: quando o original muda, ela pode ficar velha por um tempo.
Para vídeo, que quase nunca muda, a troca é ótima. Para o saldo da sua conta, a conversa é outra, e ela volta no nível três do curso.
E uma armadilha de quem aproxima só metade: levar o servidor para São Paulo e deixar o banco de dados nos Estados Unidos. Agora cada uma das cinquenta consultas da página atravessa o oceano: cinquenta vezes cento e vinte milissegundos, seis segundos. Aproxime o servidor do usuário, mas mantenha juntas as peças que conversam muito entre si.

### 6. Da prática (≈ 1 min)

**TELA:** um marketplace fechando um pedido. O Servidor (API) chama, uma depois da outra, três caixas: "estoque" (etiqueta "380 ms"), "aviso ao cliente" ("420 ms") e "nota fiscal → SEFAZ" ("2.500 ms"). Um relógio grande soma em cima da cadeia: "0,38 s" → "0,80 s" → **"3,3 s"**, e o Cliente fica com uma ampulheta. Depois, o mesmo desenho reorganizado: estoque e aviso saem lado a lado, ao mesmo tempo; a nota fiscal sai do caminho do usuário e vai para depois da resposta, tracejada. O relógio marca "≈ 0,42 s". Por fim, um mapa simples com a abertura de uma venda de ingressos: pontos perto do servidor chegam primeiro à fila; depois, as posições de quem chegou antes da abertura são embaralhadas. Nota: "valores de exemplo".

**NARRAÇÃO:**
Dois casos de quem trabalha com isso mostram as duas saídas na prática.
O primeiro é uma cadeia de chamadas. Um marketplace, ao fechar o pedido, consulta o estoque, que leva uns trezentos e oitenta milissegundos. Depois manda o aviso ao cliente, mais quatrocentos e vinte. Depois emite a nota fiscal, que depende da autorização da SEFAZ: dois segundos e meio. Uma atrás da outra, as esperas somam: mais de três segundos com o usuário parado.
A saída é **cortar viagens do caminho**. O que é independente sai ao mesmo tempo, e o que é lento e não precisa acontecer antes da resposta vai para depois. A espera cai para menos de meio segundo.
O segundo caso é a abertura de uma venda de ingressos. Quem mora perto do servidor tem a ida e volta mais curta e chega primeiro à fila. É a física escolhendo quem compra. Por isso, filas virtuais costumam sortear a posição de quem chegou antes da abertura.
E, nos dois casos, meça do lado de quem usa: o servidor não enxerga a espera do caminho.

### 7. Aprofundando (≈ 5 min 03 s)

**TELA:** o ponto que vai do Cliente ao Servidor (API) e volta, da seção 2, com o rótulo "ida e volta (RTT)". Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, quatro partes para fazer as contas e medir: a conta do piso passo a passo, como medir com ping e com os tempos do curl, banda e latência numa conta só, e o que acontece quando o servidor chama várias coisas em sequência ou ao mesmo tempo.

#### A1 — A conta do piso, passo a passo

**TELA:** três passos: "1 · distância em linha reta (km)" · "2 · só a ida: distância ÷ 200.000 km/s → s × 1.000 = ms" · "3 · ida e volta: × 2". Depois, um mapa: "São Paulo → Santiago do Chile ≈ 2.600 km" → "2.600 ÷ 200.000 = 0,013 s = 13 ms" → "× 2 = 26 ms de piso".

**NARRAÇÃO:**
O piso é o tempo que a luz levaria na fibra, em linha reta, sem nenhuma parada. A conta tem três passos.
Um: a distância em linha reta, em quilômetros. Um mapa, ou uma calculadora de distância entre cidades, dá esse número.
Dois: só a ida. A distância dividida por duzentos mil quilômetros por segundo. O resultado sai em segundos; multiplique por mil para ter milissegundos.
Três: a ida e volta. A ida vezes dois.
Um exemplo: de São Paulo a Santiago do Chile, são uns dois mil e seiscentos quilômetros. A ida: dois mil e seiscentos dividido por duzentos mil, zero vírgula zero treze segundo, ou treze milissegundos. Ida e volta: vinte e seis milissegundos de piso.

**TELA:** o cabo real entre as duas cidades: segue a costa, desce ao fundo do mar, passa por roteadores (cada um soma um pouco), dá uma volta por outra cidade. Ao lado: "medido > piso, quase sempre bem acima" e "regra de bolso: 1,5 a 2 × o piso". Em tinta: "o piso = o que nenhuma otimização tira".

> Nota interna (não narrada): [ordem de grandeza, varia muito com o caminho] — vale para a regra de bolso de 1,5 a 2 vezes o piso.

**NARRAÇÃO:**
Na prática, o número medido fica acima do piso, quase sempre bem acima, por três motivos. O cabo não vai em linha reta: segue a costa, o fundo do mar, as estradas. Cada roteador no caminho soma um pouco. E o caminho pode dar voltas, passando por outra cidade ou outro país antes de chegar.
Uma regra de bolso razoável é esperar de uma vez e meia a duas vezes o piso. É uma ordem de grandeza: varia muito com o caminho.
O piso serve para uma coisa: saber o que nenhuma otimização consegue tirar.

#### A2 — Medir: `ping` e os tempos do `curl`

**TELA:** um terminal com `ping -c 4 exemplo.com` (Windows: `ping -n 4 exemplo.com`) e quatro linhas com `time=… ms`. Depois, um servidor com um cadeado na porta do ping: "sem resposta ao ping ≠ site fora do ar".

**NARRAÇÃO:**
Para medir, há duas ferramentas.
O ping mede a ida e volta pura. Ping traço c quatro, seguido do site, ou ping traço n quatro, no Windows, manda quatro pacotes pequenos e mostra o tempo de cada um, em milissegundos.
Um cuidado: alguns servidores não respondem ao ping, por um bloqueio de rede. Então "sem resposta" ali não quer dizer que o site caiu.

**TELA:** o comando do `curl`:
```
curl -o /dev/null -s -w "dns: %{time_namelookup}\nconexao: %{time_connect}\ntls: %{time_appconnect}\nprimeiro byte: %{time_starttransfer}\ntotal: %{time_total}\n" https://exemplo.com
```
Uma saída de exemplo vira uma régua que começa no zero: "dns 0,010 · conexao 0,140 · tls 0,265 · primeiro byte 0,410". Os trechos entre as marcas se destacam: "TCP = conexao − dns (≈ 1 ida e volta)" · "TLS = tls − conexao = 0,265 − 0,140 = 0,125 s (≈ 1 ida e volta no TLS 1.3, aula 1.5)" · "servidor pensando + 1 ida e volta = primeiro byte − tls".

**NARRAÇÃO:**
O curl mede as etapas de uma requisição de verdade. Com o comando da tela, ele mostra o tempo do DNS, da conexão, do TLS, do primeiro byte e o total.
O cuidado na leitura: cada número é contado desde o início, não desde a etapa anterior. Se a saída diz conexão zero vírgula cento e quarenta, e TLS zero vírgula duzentos e sessenta e cinco, o aperto de mão do TLS levou a diferença: zero vírgula cento e vinte e cinco segundo.
A conta de cada etapa é sempre uma subtração. O aperto de mão do TCP é a conexão menos o DNS: mais ou menos uma ida e volta. O aperto de mão do TLS é o TLS menos a conexão: mais ou menos uma ida e volta, no TLS um ponto três. E o primeiro byte menos o TLS é o servidor pensando, mais uma ida e volta.

**TELA:** um site "dos EUA" com a conexão em "10 ms". Uma lupa revela que quem respondeu foi um servidor de cache no Brasil, como na seção 4.

**NARRAÇÃO:**
E um aviso: muitos sites estrangeiros são servidos de um servidor de cache no Brasil, como você viu com a Netflix e o YouTube. Se a conexão até um site dos Estados Unidos levou dez milissegundos, ele provavelmente não estava nos Estados Unidos.

#### A3 — Banda e latência numa conta só

**TELA:** a fórmula: "tempo ≈ idas e voltas × RTT + tamanho ÷ banda". Dois lembretes de unidade: "banda em bits/s · arquivo em bytes · 1 byte = 8 bits" · "M = milhão · G = bilhão".

**NARRAÇÃO:**
Um jeito simples de estimar quanto demora uma transferência: o número de idas e voltas vezes o RTT, mais o tamanho dividido pela banda.
Dois cuidados de unidade. Banda de internet se mede em bits por segundo, e arquivo em bytes; um byte são oito bits. E mega é milhão; giga é bilhão.

**TELA:** dois casos lado a lado, numa internet de 100 Mb/s com RTT de 120 ms. "Resposta de API de 20 KB: 160.000 bits ÷ 100.000.000 ≈ 1,6 ms · idas e voltas: 3 × 120 = 360 ms → a latência é quase tudo · dobrar a banda: < 1 ms". "Arquivo de 2 GB: 16.000.000.000 bits ÷ 100.000.000 = 160 s · idas e voltas < 0,5 s → a banda é quase tudo · dobrar a banda: − 80 s". Pequeno: "o TCP começa devagar e acelera: transferências médias pagam algumas idas e voltas a mais".

**NARRAÇÃO:**
Dois casos, na mesma internet de cem megabits por segundo, com ida e volta de cento e vinte milissegundos.
Uma resposta de API de vinte kilobytes. São cento e sessenta mil bits, divididos por cem milhões de bits por segundo: um vírgula seis milissegundo. As três idas e voltas somam trezentos e sessenta. A latência é quase tudo. Dobrar a banda economiza menos de um milissegundo.
Agora, um arquivo de dois gigabytes. São dezesseis bilhões de bits, divididos por cem milhões: cento e sessenta segundos. As idas e voltas somam menos de meio segundo. A banda é quase tudo. Dobrar a banda economiza oitenta segundos.
A conta é uma simplificação: o TCP começa devagar e acelera, então transferências de tamanho médio pagam algumas idas e voltas a mais. Mas a conclusão vale: coisa pequena depende da latência; coisa grande, da banda.

#### A4 — Em sequência soma, ao mesmo tempo vale a mais lenta

**TELA:** três trilhos: "em sequência: os tempos somam" · "ao mesmo tempo: vale a mais lenta" · "depois da resposta: sai da conta do usuário". Duas condições em tinta: "ao mesmo tempo, só o que é independente (o frete precisa do endereço do cadastro → sequência)" · "depois, só o que o usuário não precisa ver (e-mail de confirmação ✓ · aprovação do pagamento ✗)".

**NARRAÇÃO:**
Por último, quando o servidor chama várias coisas para responder.
Chamadas em sequência, uma esperando a outra: os tempos somam.
Chamadas ao mesmo tempo, que saem juntas, com o servidor esperando todas: vale a mais lenta.
E o que vai para depois da resposta, que o usuário não espera, sai da conta do usuário.
Mas atenção a duas condições. Só pode sair ao mesmo tempo o que é independente: se a chamada B precisa do resultado da A, como o frete que precisa do endereço que o cadastro devolve, as duas continuam em sequência. E só pode ir para depois o que o usuário não precisa ver na resposta. O e-mail de confirmação, sim. A aprovação do pagamento, não.

**TELA:** valores de exemplo. Um diagrama de tempo: "cadastro 200 ms → frete 300 ms" numa linha; em paralelo, "recomendação 350 ms" noutra. A conta: "maior entre (200 + 300 = 500) e 350 = 500 ms".

**NARRAÇÃO:**
Um exemplo. O cadastro leva duzentos milissegundos, e depois dele vem o frete, que depende do cadastro, com trezentos. Em paralelo com os dois, a recomendação de produtos leva trezentos e cinquenta.
A espera é o maior entre duzentos mais trezentos, quinhentos, e trezentos e cinquenta. Quinhentos milissegundos.

### 8. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "O servidor está na Virgínia e o usuário em São Paulo, com ida e volta de uns 120 ms. A página abre numa conexão segura nova e faz um pedido. Quanto tempo até o primeiro byte, só de rede?" A resposta (exemplo): "uma ida e volta para o pedido: ≈ 120 ms". A resposta ganha o halo de alerta e a régua de idas e voltas da seção 3 volta: "TCP + TLS + pedido = 3 idas e voltas ≈ 360 ms".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça o orçamento de latência de uma página e confira a conta.
Ela respondeu uma ida e volta, cento e vinte milissegundos. Falta parte. É um erro típico: esquecer os apertos de mão de uma conexão nova. Antes do pedido vêm o aperto de mão do TCP e o da criptografia. São três idas e voltas, uns trezentos e sessenta milissegundos, como na aula.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "O servidor chama o cadastro (200 ms), depois o frete, que depende do cadastro (300 ms), e, ao mesmo tempo que os dois, a recomendação (350 ms). Quanto o usuário espera? E escreva a página que lista os 50 pedidos com o nome do produto de cada um." A resposta (exemplo): "200 + 300 + 350 = 850 ms" e o código "para cada pedido em pedidos: produto = consultar_banco(pedido.produto_id)". Marcas em tinta: "ao mesmo tempo vale a mais lenta: o maior entre 200 + 300 e 350 = 500 ms (A4)" · "consulta dentro do laço: 50 idas e voltas ao banco → uma consulta que traz tudo (aula 3.5)". Depois, a saída do curl colada, "conexao: 0,140 · tls: 0,265", e a leitura da IA, "o TLS levou 265 ms". Ela ganha ✗: "conta desde o início: 0,265 − 0,140 = 0,125 s (A2)".

**NARRAÇÃO:**
Agora, aprofundando. Dê à IA as chamadas que o servidor faz e peça quanto o usuário espera.
Ela somou tudo: oitocentos e cinquenta milissegundos. É o segundo erro típico: somar chamadas que saem ao mesmo tempo. Pelo A quatro, em sequência soma, ao mesmo tempo vale a mais lenta: o maior entre quinhentos e trezentos e cinquenta. Quinhentos milissegundos.
Peça também que ela leia os tempos do curl. Ela diz que o TLS levou duzentos e sessenta e cinco milissegundos. Pelo A dois, cada número conta desde o início: o TLS levou a diferença, cento e vinte e cinco.
E, no código, procure a consulta ao banco dentro de um laço, uma por item da lista. Funciona com dez itens no seu computador e vira centenas de idas e voltas com dados reais. Isso tem aula própria, a três ponto cinco.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, as peças do módulo se alinham: Processador, Memória, Disco, Cliente, Rede, DNS, Servidor (API), Banco de dados.

**NARRAÇÃO:**
Resumindo: a latência tem um piso físico. Distância e número de idas e voltas custam tempo, e nenhuma máquina mais rápida compra esse tempo de volta. Por isso existem só duas saídas: aproximar os dados de quem usa e cortar viagens.
Com isso, você já sabe o que acontece por baixo de um clique. No próximo módulo: as APIs, o contrato que o servidor oferece a quem chama.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.
>
> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

1. Contratar uma internet com o dobro da banda reduz a latência até um servidor do outro lado do mundo? E reduz o tempo de baixar um arquivo de 2 GB? Por quê? (→ §3, A3)
2. Para ficar mais rápida no Brasil, uma empresa move só os servidores da API de Virgínia para São Paulo; o banco continua em Virgínia. Cada página faz 20 consultas em sequência. A página ficou mais rápida ou mais lenta? Faça a conta com uma ida e volta de 120 ms entre os dois. (→ §5)
3. Ao fechar um pedido, o servidor chama, uma depois da outra, o estoque (300 ms), o frete (400 ms) e o e-mail de confirmação (500 ms). Qual é a espera hoje, e quanto ela pode cair? Diga o que você mudaria. (valores de exemplo) (→ §6, A4)

<details><summary>Respostas</summary>

1. A latência, não: ela depende da distância e do caminho, e banda é só quanto passa por segundo. O arquivo grande, sim: ali o que pesa é o volume, e a banda maior encurta a transferência (§3, A3).
2. Mais lenta. Antes, as 20 consultas eram quase locais (servidor e banco juntos) e só a ida e volta do usuário atravessava o oceano. Agora são 20 × 120 ms = 2,4 s de espera entre servidor e banco. Mantenha juntas as peças que conversam muito (§5).
3. Hoje: 300 + 400 + 500 = 1,2 s. Estoque e frete são independentes e podem sair ao mesmo tempo (vale o mais lento, 400 ms); o e-mail não precisa acontecer antes da resposta e vai para depois. A espera cai para perto de 0,4 s (§6, A4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. **Na ponta do lápis:** com a luz na fibra a 200.000 km/s, calcule o piso da ida e volta entre a sua cidade e Tóquio (uns 18.500 km a partir de São Paulo). Compare com a ida e volta até uma cidade vizinha.
2. **Medindo:** peça à IA que você usa (no piloto, o Claude Code) um comando `curl` que mostre o tempo de conexão, o tempo do aperto de mão TLS e o tempo até o primeiro byte (a parte A2 do "Aprofundando" traz um pronto e ensina a ler: os tempos são contados desde o início). Rode contra um site hospedado no Brasil e contra um site hospedado longe. Anote os números.
3. Explique **com as suas palavras** a diferença entre os dois resultados, usando a ideia de idas e voltas. Depois peça à IA para revisar a sua explicação, e confira o significado de cada medida na documentação do `curl`.

## Exercício: fechamento do módulo no projeto-espinha (≈ 45 min, fora do vídeo)

**Capacidade nova do módulo 1: o caminho de uma requisição, com orçamento de latência.** Use o seu projeto do curso. Se não tem um, use o padrão, a loja do aluno, e a ação "ver produto".

1. **O caminho.** Desenhe a requisição da ação principal do seu projeto, passo a passo: DNS (aula 1.5) → conexão TCP e aperto de mão TLS (1.5) → pedido HTTP (1.6) → servidor (1.4) → banco → resposta.
2. **As idas e voltas.** Para cada passo, anote quantas idas e voltas ele custa e quais se repetem só na primeira visita.
3. **O orçamento.** Escolha onde fica o servidor (uma cidade). Calcule o piso da ida e volta entre o usuário e o servidor e some um tempo para o servidor e o banco (um chute, marcado como chute). Se der, meça com o `curl` do exercício acima.
4. **Onde cortar.** Diga um passo que você cortaria ou aproximaria do usuário, e quanto isso economiza.
5. **A decisão com número.** Feche com uma frase: "ver produto custa ___ ms de ida e volta, e o orçamento da página é ___ ms, porque ___".

Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para conferir a sua soma. Antes de aceitar, explique por que a segunda visita custa menos que a primeira.

## Frase-resumo

> **A latência tem piso físico: distância e idas e voltas custam tempo. Aproxime os dados de quem usa e corte viagens.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Latência | o tempo que algo leva para chegar |
| Ida e volta (RTT, *round-trip time*) | o tempo de um pedido ir e a resposta voltar |
| Tempo de resposta | tudo o que o usuário espera: rede, fila e trabalho do servidor |
| Banda | quanto dado passa por segundo; não encurta a distância |
| Fibra óptica | cabo que leva os dados como luz, a cerca de dois terços da velocidade da luz no vácuo |
| CDN | rede de servidores que guarda cópias do conteúdo perto de quem consome (módulo 6) |
| Medir do lado do cliente | medir o tempo que a pessoa realmente esperou, não só o que o servidor registrou |
| Cadeia síncrona | chamadas feitas uma depois da outra; as esperas se somam |
| Consulta dentro de um laço (N+1) | uma consulta para a lista e mais uma para cada item; cada uma paga uma ida e volta (aula 3.5) |
| Fila virtual | sala de espera que admite as pessoas aos poucos numa venda concorrida |
| Piso (da latência) | o tempo que a luz levaria na fibra em linha reta; nenhuma otimização chega abaixo dele (A1) |
| `ping` | comando que mede a ida e volta até uma máquina com pacotes pequenos (A2) |
| Bit × byte | 1 byte = 8 bits; banda se mede em bits por segundo, arquivo em bytes (A3) |
