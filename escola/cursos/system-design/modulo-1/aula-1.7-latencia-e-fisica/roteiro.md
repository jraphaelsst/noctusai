# Aula 1.7 — Latência é física

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~5,4 min de narração (≈ 947 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno entende por que distância e número de idas e voltas custam tempo, calcula o piso físico de uma ida e volta e sabe as duas saídas: aproximar o dado de quem usa e cortar viagens. |
| Pré-requisito | Aulas 1.4 a 1.6 |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 12–14: latência × tempo de resposta, filas, medir do lado do cliente) · S3 insight I1-20 (memória → cache, como raciocínio de física) · física da fibra óptica (luz a ~200.000 km/s, cerca de 2/3 de c) · distância geodésica São Paulo → norte da Virgínia, ~7.600 km · RFC 9293 (TCP) e RFC 8446 (TLS 1.3: 1 ida e volta no aperto de mão completo) · páginas públicas do Netflix Open Connect e do Google Global Cache (servidores de cache dentro dos provedores) · E1, vídeo `E1:V21` [06:30–07:31] (cadeia síncrona estoque → aviso → nota fiscal; o vídeo arredonda a soma para ~3,5 s, a conta dá 380 + 420 + 2.500 = 3.300 ms; a saída "em paralelo / depois da resposta" é nossa) · E1, vídeo `E1:V17` [45:31–46:30] (fila virtual: quem está perto do servidor chega antes) · documentação pública de filas virtuais (ex.: Cloudflare Waiting Room: posições sorteadas para quem chega antes da abertura) · caso de livro "servidor perto, banco longe" (conta de exemplo nossa) · problema N+1 (documentação de ORMs; aula própria: 3.5) |
| Aplicação de referência | marketplace fechando pedido com nota fiscal, simulado · fila de venda de ingressos, simulada · Netflix e YouTube servindo do Brasil vs dos EUA, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado: cadeia síncrona somando latência (corrigida para 3,3 s) e a vantagem de quem mora perto na fila de ingressos; fechamento nomeia as duas saídas · revisão de precisão (arquiteto), 2026-12-04 (nota fiscal de mercadoria: SEFAZ, não prefeitura) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): "O que você abre mão" ganha a armadilha de aproximar só metade (servidor perto, banco longe: 50 × 120 ms); bloco novo "Com a IA" (apertos de mão esquecidos, chamadas paralelas somadas, consulta dentro de laço); teste reescrito com cenários e contas |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "monte o orçamento de latência desta página, passo a passo". Ao lado, um cartão "confira" com três itens que se acendem um de cada vez: "esqueceu os apertos de mão da conexão nova ✗", "somou chamadas que saem ao mesmo tempo ✗ (vale a mais lenta)" e "consulta dentro de um laço, uma por item ✗".

**NARRAÇÃO:**
Com a IA, peça o orçamento de latência da página, passo a passo, e confira a conta.
É comum ela esquecer os apertos de mão de uma conexão nova, ou somar chamadas que saem ao mesmo tempo, quando o que vale é a mais lenta.
E, no código, procure a consulta ao banco dentro de um laço, uma por item da lista. Funciona com dez itens no seu computador e vira centenas de idas e voltas com dados reais. Isso tem aula própria, a três ponto cinco.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, as peças do módulo se alinham: Processador, Memória, Disco, Cliente, Rede, DNS, Servidor (API), Banco de dados.

**NARRAÇÃO:**
Resumindo: a latência tem um piso físico. Distância e número de idas e voltas custam tempo, e nenhuma máquina mais rápida compra esse tempo de volta. Por isso existem só duas saídas: aproximar os dados de quem usa e cortar viagens.
Com isso, você já sabe o que acontece por baixo de um clique. No próximo módulo: as APIs, o contrato que o servidor oferece a quem chama.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Contratar uma internet com o dobro da banda reduz a latência até um servidor do outro lado do mundo? E reduz o tempo de baixar um arquivo de 2 GB? Por quê?
2. Para ficar mais rápida no Brasil, uma empresa move só os servidores da API de Virgínia para São Paulo; o banco continua em Virgínia. Cada página faz 20 consultas em sequência. A página ficou mais rápida ou mais lenta? Faça a conta com uma ida e volta de 120 ms entre os dois.
3. Ao fechar um pedido, o servidor chama, uma depois da outra, o estoque (300 ms), o frete (400 ms) e o e-mail de confirmação (500 ms). Qual é a espera hoje, e quanto ela pode cair? Diga o que você mudaria. (valores de exemplo)

<details><summary>Respostas</summary>

1. A latência, não: ela depende da distância e do caminho, e banda é só quanto passa por segundo. O arquivo grande, sim: ali o que pesa é o volume, e a banda maior encurta a transferência.
2. Mais lenta. Antes, as 20 consultas eram quase locais (servidor e banco juntos) e só a ida e volta do usuário atravessava o oceano. Agora são 20 × 120 ms = 2,4 s de espera entre servidor e banco. Mantenha juntas as peças que conversam muito.
3. Hoje: 300 + 400 + 500 = 1,2 s. Estoque e frete são independentes e podem sair ao mesmo tempo (vale o mais lento, 400 ms); o e-mail não precisa acontecer antes da resposta e vai para depois. A espera cai para perto de 0,4 s.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. **Na ponta do lápis:** com a luz na fibra a 200.000 km/s, calcule o piso da ida e volta entre a sua cidade e Tóquio (uns 18.500 km a partir de São Paulo). Compare com a ida e volta até uma cidade vizinha.
2. **Medindo:** peça à IA que você usa (no piloto, o Claude Code) um comando `curl` que mostre o tempo de conexão, o tempo do aperto de mão TLS e o tempo até o primeiro byte. Rode contra um site hospedado no Brasil e contra um site hospedado longe. Anote os números.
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
