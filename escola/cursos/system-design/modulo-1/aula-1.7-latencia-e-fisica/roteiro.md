# Aula 1.7 — Latência é física

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~4,6 min de narração (≈ 803 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno entende por que distância e número de idas e voltas custam tempo, calcula o piso físico de uma ida e volta e sabe as duas saídas: aproximar o dado de quem usa e cortar viagens. |
| Pré-requisito | Aulas 1.4 a 1.6 |
| Fontes (internas, não narradas) | DDIA cap. 1 (pp. 12–14: latência × tempo de resposta, filas, medir do lado do cliente) · S3 insight I1-20 (memória → cache, como raciocínio de física) · física da fibra óptica (luz a ~200.000 km/s, cerca de 2/3 de c) · distância geodésica São Paulo → norte da Virgínia, ~7.600 km · RFC 9293 (TCP) e RFC 8446 (TLS 1.3: 1 ida e volta no aperto de mão completo) · páginas públicas do Netflix Open Connect e do Google Global Cache (servidores de cache dentro dos provedores) · Renato Augusto, YouTube `8xFBQc1A4B8` [06:30–07:31] (cadeia síncrona estoque → aviso → nota fiscal; o vídeo arredonda a soma para ~3,5 s, a conta dá 380 + 420 + 2.500 = 3.300 ms; a saída "em paralelo / depois da resposta" é nossa) · Renato Augusto, YouTube `3XSijmIZxXU` [45:31–46:30] (fila virtual: quem está perto do servidor chega antes) · documentação pública de filas virtuais (ex.: Cloudflare Waiting Room: posições sorteadas para quem chega antes da abertura) |
| Aplicação de referência | marketplace fechando pedido com nota fiscal, simulado · fila de venda de ingressos, simulada · Netflix e YouTube servindo do Brasil vs dos EUA, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado: cadeia síncrona somando latência (corrigida para 3,3 s) e a vantagem de quem mora perto na fila de ingressos; fechamento nomeia as duas saídas · revisão de precisão (arquiteto), 2026-12-04 (nota fiscal de mercadoria: SEFAZ, não prefeitura) |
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

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança. Num prato, "perto do usuário: rápido". No outro, "mais lugares para pagar e operar" e "cópias que podem ficar velhas". Embaixo, dois exemplos: "vídeo: quase nunca muda ✓" e "saldo bancário: muda o tempo todo ?".

**NARRAÇÃO:**
Chegar perto tem preço. Mais lugares com servidor custam mais dinheiro e mais trabalho de operação. E toda cópia perto do usuário é só uma cópia: quando o original muda, ela pode ficar velha por um tempo.
Para vídeo, que quase nunca muda, a troca é ótima. Para o saldo da sua conta, a conversa é outra, e ela volta no nível três do curso.

### 6. Da prática (≈ 1 min)

**TELA:** um marketplace fechando um pedido. O Servidor (API) chama, uma depois da outra, três caixas: "estoque" (etiqueta "380 ms"), "aviso ao cliente" ("420 ms") e "nota fiscal → SEFAZ" ("2.500 ms"). Um relógio grande soma em cima da cadeia: "0,38 s" → "0,80 s" → **"3,3 s"**, e o Cliente fica com uma ampulheta. Depois, o mesmo desenho reorganizado: estoque e aviso saem lado a lado, ao mesmo tempo; a nota fiscal sai do caminho do usuário e vai para depois da resposta, tracejada. O relógio marca "≈ 0,42 s". Por fim, um mapa simples com a abertura de uma venda de ingressos: pontos perto do servidor chegam primeiro à fila; depois, as posições de quem chegou antes da abertura são embaralhadas. Nota: "valores de exemplo".

**NARRAÇÃO:**
Dois casos de quem trabalha com isso mostram as duas saídas na prática.
O primeiro é uma cadeia de chamadas. Um marketplace, ao fechar o pedido, consulta o estoque, que leva uns trezentos e oitenta milissegundos. Depois manda o aviso ao cliente, mais quatrocentos e vinte. Depois emite a nota fiscal, que depende da autorização da SEFAZ: dois segundos e meio. Uma atrás da outra, as esperas somam: mais de três segundos com o usuário parado.
A saída é **cortar viagens do caminho**. O que é independente sai ao mesmo tempo, e o que é lento e não precisa acontecer antes da resposta vai para depois. A espera cai para menos de meio segundo.
O segundo caso é a abertura de uma venda de ingressos. Quem mora perto do servidor tem a ida e volta mais curta e chega primeiro à fila. É a física escolhendo quem compra. Por isso, filas virtuais costumam sortear a posição de quem chegou antes da abertura.
E, nos dois casos, meça do lado de quem usa: o servidor não enxerga a espera do caminho.

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, as peças do módulo se alinham: Processador, Memória, Disco, Cliente, Rede, DNS, Servidor (API), Banco de dados.

**NARRAÇÃO:**
Resumindo: a latência tem um piso físico. Distância e número de idas e voltas custam tempo, e nenhuma máquina mais rápida compra esse tempo de volta. Por isso existem só duas saídas: aproximar os dados de quem usa e cortar viagens.
Com isso, você já sabe o que acontece por baixo de um clique. No próximo módulo: as APIs, o contrato que o servidor oferece a quem chama.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Contratar uma internet com o dobro da banda reduz a latência até um servidor do outro lado do mundo? Por quê?
2. Por que a primeira requisição a um servidor distante, numa conexão segura nova, é lenta mesmo antes de o servidor fazer qualquer trabalho?
3. Uma página faz 30 consultas ao banco, uma depois da outra, cada uma com 2 ms de rede. Quanto tempo de espera isso soma, e como reduzir?

<details><summary>Respostas</summary>

1. Não. Banda é quanto passa por segundo; latência é quanto demora para chegar, e ela depende da distância e do caminho.
2. Porque são várias idas e voltas antes da resposta (aperto de mão do TCP, do TLS e o pedido), e cada uma paga a distância inteira.
3. 30 × 2 ms = 60 ms só de espera. Reduz trazendo tudo numa consulta só (ou em poucas), em vez de uma por item.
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
| Fila virtual | sala de espera que admite as pessoas aos poucos numa venda concorrida |
