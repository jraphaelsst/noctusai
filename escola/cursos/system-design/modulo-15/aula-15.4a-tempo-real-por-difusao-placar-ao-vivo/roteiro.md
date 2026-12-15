# Aula 15.4a — Projeto: tempo real por difusão (placar ao vivo)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~5,5 min de narração (≈ 960 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno empurra o mesmo estado para milhões de telas: sobe a escada polling → long polling → SSE → WebSocket escolhendo pela direção da conversa, usa Pub/Sub sabendo que ele perde mensagem no reconectar (e por que o placar tolera), calcula conexões por nó e a banda de um gol, e reconhece SSE que virou polling sem querer. |
| Pré-requisito | Aula 15.1 · 1.6 (HTTP, 101) · 6.5 (balanceador) · 6.6 (cache) · 7.5 (idempotência) · 13.2 (fila × log) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V11` [01:31–11:30] (os quatro transportes) e [33:31–35:01] (uma conexão com o Pub/Sub por processo, não por cliente) · `E1:V12` [00:31–01:30], [16:01–16:30], [40:31–46:00] (placar: estado completo no cache, Pub/Sub por partida, mapa de conexões na memória do servidor) · MDN, "Using server-sent events" e `EventSource` (formato `data:`/`event:`/`id:`/`retry:`, `Last-Event-ID`, limite de 6 conexões por origem no HTTP/1.1) · WHATWG HTML Living Standard, seção Server-sent events · RFC 6455 (WebSocket, `101 Switching Protocols`) · docs do Redis Pub/Sub (entrega no máximo uma vez) · docs do nginx (`X-Accel-Buffering`) · mapa v2, decisões #1, #36 e flags da 15.4 · revisão 2026-12-05: caixa de ferramentas #44 (SSE que vira polling sem querer); conta de banda do gol nossa |
| Aplicação de referência | placar ao vivo de uma Copa do Mundo (real); na tela, placar genérico "Time A × Time B", sem marcas (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" A1–A5 (anatomia do stream SSE e como olhar com `curl -N` e DevTools; o que o `Last-Event-ID` faz e não faz, `204` encerra; a conta de cada degrau e do reconectar; abertura do WebSocket pela RFC 6455 e o proxy; buffer, tempo de silêncio e batimento); glossário +5; teste com ponteiros; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um placar genérico "Time A 0 × 0 Time B" em dez celulares, depois em cem, depois numa nuvem de pontinhos com o rótulo "10 milhões de telas". Um gol: o placar muda para "1 × 0" em todos os pontinhos quase ao mesmo tempo.

**NARRAÇÃO:**
Final de Copa. Dez milhões de pessoas com o placar aberto no celular. Sai um gol, e o placar muda em todas as telas em um ou dois segundos, sem ninguém recarregar nada.
Como o servidor avisa dez milhões de telas? Primeiro, uma escada.

### 2. A escada dos transportes (≈ 1 min 30 s)

**TELA:** padrão P19 (escada) com o padrão P13 (linhas de vida) em cada degrau: **Cliente** e **Servidor (API)** como duas verticais, só as setas mudam (P3). Degrau 1, "polling": o cliente pergunta a cada 5 s; a maioria das respostas é "nada novo" em cinza. Degrau 2, "long polling": o cliente pergunta e o servidor segura a resposta até o gol; responde, e o cliente pergunta de novo. Degrau 3, "SSE": uma requisição só; a resposta nunca termina, e cada gol desce por ela como uma linha `data: {...}`; seta só para baixo. Degrau 4, "WebSocket": uma requisição com `Upgrade`, resposta `101`, e daí setas nos dois sentidos. Embaixo da escada, a régua: "só servidor → cliente: SSE · os dois lados falam: WebSocket · enviar por POST e receber por SSE também vale".

**NARRAÇÃO:**
Degrau um: **polling**. O app pergunta a cada cinco segundos: tem novidade? Quase sempre a resposta é não, e cada pergunta carrega cabeçalhos inteiros. Para um painel interno com poucas pessoas, é perfeito: simples e suficiente.
Degrau dois: **long polling**. O app pergunta, e o servidor segura a resposta até ter novidade. Responde, e o app pergunta de novo. Muita gente diz que isso não escala, mas produtos grandes funcionaram assim por anos, e ele ainda é a reserva quando o resto falha.
Degrau três: **SSE**, eventos enviados pelo servidor. O app faz uma requisição, e a resposta nunca termina. Cada gol desce por ela como uma linha de texto. O navegador reconecta sozinho se a conexão cair.
Degrau quatro: **WebSocket**. A requisição pede uma troca de protocolo, o servidor responde cento e um, e a conexão passa a ser uma via de mão dupla, que aceita até dado binário.
Uma precisão: depois que a conexão está aberta, SSE e WebSocket entregam com latência parecida. A diferença não é velocidade. É **direção**, tipo de dado e o que cada um exige da infraestrutura.
A regra: se só o servidor fala, SSE. Se os dois lados falam o tempo todo, WebSocket. E enviar por POST comum e receber por SSE é um desenho válido.

### 3. O desenho do placar (≈ 1 min 15 s)

**TELA:** quadro "arquitetura atual" (P1). Um evento "gol" entra num **log/tópico** (fila em slots numerados, P12). Um **worker** lê o slot, recalcula o placar completo com "versão 42" e faz duas coisas: grava na peça **Cache** e publica num canal "partida 123" da peça **Fila** rotulada "Pub/Sub". Três **Servidor (API)** de SSE assinam o canal; dentro de cada um, uma tabelinha "partida 123 → conexões A, B, C". A mensagem desce pelas conexões. Depois, um celular perde o sinal, volta, e primeiro lê o placar do Cache, depois reabre o SSE.

**NARRAÇÃO:**
Agora o desenho. O gol entra num log, em ordem. Um worker lê o evento e **recalcula o placar inteiro**: resultado, minuto, autores dos gols, com um número de versão.
Ele faz duas coisas. Grava o placar pronto no cache, para quem abrir o app agora. E publica o mesmo placar num canal da partida, num serviço de **Pub/Sub**, publicar e assinar.
Os servidores de SSE assinam esse canal. Cada um guarda na memória quais conexões estão olhando qual partida. Chegou mensagem da partida cento e vinte e três, ele empurra para essas conexões.
E aqui mora um detalhe que separa este caso do próximo: é o **publicar e esquecer** da aula treze ponto dois. **Um Pub/Sub sem retenção, como o do Redis, não guarda mensagem**. Quem estava desconectado no momento do gol simplesmente não recebe.
O placar tolera isso porque cada mensagem é o **estado completo**. Perdeu uma, a próxima já traz tudo. E quem reconecta lê o placar do cache primeiro.
O número de versão fecha a conta: a tela só aplica um placar mais novo do que o que já tem. Mensagem repetida ou atrasada não estraga nada. Como todo padrão assíncrono, este termina com **quem consome sendo idempotente**.

### 4. Conexões por nó e os detalhes que derrubam (≈ 1 min 20 s)

**TELA:** um guardanapo (valores de exemplo): "10 milhões de conexões ÷ 50 a 100 mil por nó ≈ 100 a 200 nós". Os nós aparecem atrás de um **Balanceador**. Uma segunda linha no guardanapo: "1 gol × 10 milhões × 1 KB ≈ 10 GB em ~2 s ≈ 40 Gbps no total ≈ 270 Mbps por nó"; do Pub/Sub saem só 150 setas, uma por nó, e cada nó se abre em milhares. Depois, uma lista de quatro etiquetas acende uma a uma: "HTTP/2 (6 conexões por origem no HTTP/1.1)" · "proxy sem buffer" · "batimento a cada 15 s" · "`id:` + `Last-Event-ID`". Por fim, uma URL com `?token=...` recebe um ✗ grande (P14), e ao lado aparecem "cookie HttpOnly" e "ticket curto de uso único".

**NARRAÇÃO:**
Quantos servidores? Faça a conta. Cada conexão aberta ocupa memória e um descritor. Um nó bem ajustado segura dezenas de milhares, talvez cem mil. Dez milhões de conexões dão algo como **cem a duzentos nós**. E cada nó assina o canal de toda partida que alguém nele está olhando.
E a banda do gol? Dez milhões de mensagens de um quilobyte são dez gigabytes em um ou dois segundos: uns **quarenta gigabits por segundo** no total, menos de trezentos megabits por nó. Repare onde a multiplicação acontece: o Pub/Sub entrega só cento e cinquenta cópias, uma por nó. Quem multiplica por milhares são os nós.
Quatro detalhes que derrubam SSE em produção. No HTTP um ponto um, o navegador abre no máximo seis conexões por origem; use HTTP dois. Proxies costumam segurar a resposta num buffer; desligue o buffer nessa rota. Mande um batimento de tempos em tempos, para a conexão não ser cortada por inatividade. E numere os eventos: ao reconectar, o navegador informa o último que recebeu.
Por fim, autenticação: **nunca coloque o token na URL**. URL vaza em log e em histórico. Use cookie seguro, um ticket curto de uso único, ou um cliente de SSE que mande cabeçalho.

### 5. O que você abre mão (≈ 35 s)

**TELA:** os 150 nós de SSE (valores de exemplo); um deploy derruba um deles, e ~66 mil pontinhos (10 milhões ÷ 150) tentam reconectar ao mesmo tempo, com o halo de alerta. Depois, os reconectes se espalham no tempo (etiqueta "retry com espera aleatória"), e a leitura do placar ao reconectar passa por uma pasta tracejada de **CDN** com a etiqueta "estado completo, cache de 1 s".

**NARRAÇÃO:**
Conexão aberta não é de graça. Você paga em memória e em operação: cada deploy derruba milhares de conexões, que voltam juntas. Espalhe a reconexão no tempo, ou o reconectar vira o próximo pico.
E quem reconecta lê o placar primeiro. Se milhões fazem isso juntos, são milhões de leituras da mesma chave. Como o estado completo é igual para todos, ele pode sair de uma URL comum, guardada por um segundo na CDN.

### 6. Da prática (≈ 50 s)

**TELA:** um mapa simples de entregador se movendo, com uma seta só para baixo, e a etiqueta "servidor → cliente". Depois, um processo de servidor com mil conexões de clientes e uma única linha saindo para o Pub/Sub. Por fim, um log de acesso rolando: a mesma rota `/stream` aparece dezenas de vezes seguidas com `200` e duração de poucos segundos (halo de alerta, etiqueta "virou polling sem querer"), ao lado da linha certa: uma requisição só, aberta há 40 minutos.

**NARRAÇÃO:**
Quem constrói isso na prática insiste: a maioria das necessidades de tempo real é de mão única. Placar, posição do entregador, status de pedido. SSE resolve, com menos infraestrutura que WebSocket.
E um cuidado de implementação: cada processo abre **uma** conexão com o Pub/Sub e reparte as mensagens entre os seus clientes. Uma conexão por cliente esgota o Pub/Sub antes do servidor.
E um sintoma para procurar no log: a rota do stream aparecendo dezenas de vezes seguidas, cada uma durando poucos segundos. É SSE que **virou polling sem querer**: um proxy corta a conexão, o navegador reconecta, e a tela parece funcionar. Uma aba aberta deveria ser uma requisição só, longa.

### 7. Com a IA (≈ 35 s)

**TELA:** uma janela de chat genérica, sem marca, devolve um servidor SSE. Três pontos ganham marca de falha (P14), um por vez: "`new EventSource('/stream?token=…')`" · "sem batimento, sem `id:`" · "uma assinatura no Pub/Sub por cliente". Ao lado, as correções: "cookie ou ticket curto" · "batimento + `id:`" · "uma assinatura por processo".

**NARRAÇÃO:**
Peça à IA que você usa o servidor SSE do placar, e revise três pontos.
Como o EventSource do navegador não manda cabeçalho, a IA costuma resolver a autenticação com o **token na URL**. Troque por cookie, ticket curto ou cliente que mande cabeçalho.
Ela costuma esquecer o batimento e o `id:` em cada evento: funciona na sua máquina e cai atrás do proxy.
E costuma abrir uma assinatura no Pub/Sub para cada cliente. Peça uma por processo.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escolha o transporte pela direção; para difusão, SSE com estado completo e versão; Pub/Sub perde no reconectar, e o placar tolera.
Na próxima aula: o chat, onde perder uma mensagem não é tolerável.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app só precisa mostrar o status do pedido mudando, e a equipe quer WebSocket "porque é mais rápido". O que você responde? (→ §2)
2. Por que o placar pode usar um Pub/Sub sem retenção mesmo sabendo que uma tela desconectada perde a mensagem? (→ §3)
3. Por que não colocar o token de acesso na URL da conexão SSE? (→ §4, §7, A1)

<details><summary>Respostas</summary>

1. (§2) Com a conexão aberta, a latência dos dois é parecida; a diferença é a direção. Aqui só o servidor fala, então SSE resolve com menos infraestrutura. WebSocket entra quando os dois lados falam o tempo todo.
2. (§3) Porque cada mensagem é o placar completo, com versão (e um Pub/Sub sem retenção, como o do Redis, não guarda nada para quem está fora): a próxima mensagem conserta a perdida, e quem reconecta lê o placar do cache.
3. (§4, §7; A1 explica por que o `EventSource` não manda cabeçalho) Porque a URL vaza em logs, no histórico e em cabeçalhos de referência; quem tem o token age como o usuário. Use cookie seguro, ticket curto de uso único ou cabeçalho.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Desenhe o placar para 2 milhões de telas: quantos nós de SSE, com 50 mil conexões por nó? Inclua fator de pico para o minuto do gol.
2. Peça à IA que você usa (no piloto, o Claude Code) um servidor SSE mínimo que empurre um contador a cada segundo, com `id:` em cada evento. Abra no navegador, derrube o servidor, suba de novo e veja o `Last-Event-ID` chegando. Explique o que aconteceu antes de seguir.
3. Liste dois casos do seu dia a dia que são difusão (servidor → cliente) e um que é conversa de verdade (os dois lados).

**Extensão opcional no projeto-espinha (≈ 30 min):** o status do pedido ao vivo. Na loja do aluno (ou no seu projeto), a tela do pedido recebe "pago → separado → enviado" por SSE, com `id:` em cada evento e retomada pelo `Last-Event-ID`. Feche com uma frase de decisão e um número: quantas conexões abertas o pico da sua loja pede, e por que SSE e não WebSocket. Não é o passo do módulo: a capacidade do módulo 15 é o rate limiter medido, na 15.8.

## Frase-resumo

> **Escolha o transporte pela direção: difusão é SSE com estado completo e versão; Pub/Sub perde no reconectar, e só quem manda o estado inteiro tolera.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Polling | o cliente pergunta de tempos em tempos se há novidade |
| Long polling | o servidor segura a pergunta até ter novidade; legítimo e bom como reserva |
| SSE (*Server-Sent Events*) | uma resposta HTTP que não termina, por onde o servidor envia eventos de texto |
| WebSocket | conexão de mão dupla aberta a partir de uma requisição HTTP com `101 Switching Protocols` |
| Difusão (*broadcast*) | o mesmo dado empurrado para muitas telas |
| Pub/Sub | publicar num canal e entregar a quem está assinando agora; o sem retenção (como o do Redis) não guarda para quem está fora; Kafka, Redis Streams e Google Cloud Pub/Sub guardam |
| Estado completo (*snapshot*) | a mensagem traz tudo, não só a mudança; perder uma não estraga a tela |
| `Last-Event-ID` | o número do último evento recebido, enviado pelo navegador ao reconectar |
| Batimento (*heartbeat*) | mensagem vazia periódica que mantém a conexão viva |
| Polling sem querer | SSE cortado e reaberto em sequência; no log, muitas requisições curtas no lugar de uma longa |
| `text/event-stream` | o tipo de conteúdo da resposta SSE; sem ele, o navegador não trata a resposta como stream |
| `retry:` | campo do SSE que diz ao navegador quantos milissegundos esperar antes de reconectar |
| Comentário SSE (`: ping`) | linha que começa com dois-pontos; o navegador ignora, e ela serve de batimento |
| `Upgrade` | cabeçalho com que o cliente pede para trocar de protocolo (de HTTP para WebSocket); o proxy precisa repassá-lo |
| *Jitter* | sorteio somado à espera antes de tentar de novo, para que milhares de clientes não voltem no mesmo instante (aula 7.4) |

## Para aprofundar (leitura, fora do vídeo)

**A1. Por dentro de um stream SSE, e como olhar um.** A resposta SSE é texto puro. O servidor responde `200` com o cabeçalho `Content-Type: text/event-stream` (e, em geral, `Cache-Control: no-cache`) e não fecha mais a resposta. Cada evento são algumas linhas `campo: valor`, e uma **linha em branco** encerra o evento:

```
retry: 5000
id: 7
event: placar
data: {"versao":7,"timeA":2,"timeB":1,"minuto":63}

: ping

```

- `data:` é o conteúdo (pode haver várias linhas `data:`; o navegador junta com quebra de linha);
- `event:` dá um nome ao evento (no navegador, `fonte.addEventListener('placar', …)`; sem nome, cai em `onmessage`);
- `id:` numera o evento; o navegador guarda o último;
- `retry:` diz quantos milissegundos esperar antes de reconectar;
- linha que começa com `:` é **comentário**: o navegador ignora, e por isso ela serve de batimento.

No navegador, o objeto é o `EventSource`: `new EventSource('/stream')`. Ele só faz `GET` e **não deixa você pôr cabeçalhos** (por isso a tentação do token na URL); cookies vão junto (em outra origem, com `withCredentials: true`).

**Como olhar:** no terminal, `curl -N https://seu-servidor/stream` (o `-N` desliga o buffer do curl, e os eventos aparecem à medida que chegam). No Chrome, abra as ferramentas do desenvolvedor, aba **Network**, clique na requisição do stream: a aba **EventStream** lista cada evento com id, tipo e dado. Duas coisas para conferir: o `Content-Type` certo e a requisição continuar **pendente** (aberta). Se ela termina em segundos e reaparece, é o "polling sem querer" do §6.

**A2. O que o `Last-Event-ID` faz, e o que ele não faz.** Quando a conexão cai, o navegador espera o tempo do `retry:` (ou um padrão dele) e reabre a requisição, mandando o cabeçalho `Last-Event-ID` com o último `id:` que recebeu. **E só.** Quem decide o que reenviar é o servidor:
- no placar, o servidor ignora o número e manda o estado completo atual: nada a reenviar, porque o estado novo já contém o velho;
- num stream de **mudanças** (cada evento é diferente, como uma lista de lances), o servidor precisa ter guardado os eventos recentes, num log com retenção (aula 13.2 §3), para reenviar do id seguinte em diante. Sem esse buffer, o `Last-Event-ID` chega e não serve para nada.
Dois detalhes do padrão: se o servidor responder `204 No Content`, o navegador **para** de reconectar (é o jeito de encerrar o stream); e uma resposta com erro ou com outro `Content-Type` também faz o `EventSource` desistir.

**A3. A conta de cada degrau, e a do reconectar.** Com valores de exemplo de 1 milhão de telas:
- **polling** a cada 10 s: 1.000.000 ÷ 10 = **100 mil requisições por segundo**, quase todas respondendo "nada novo", com cabeçalhos inteiros em cada uma;
- **SSE**: 1 milhão de conexões abertas e **uma mensagem por tela por evento**; entre os gols, só o batimento;
- **reconectar em massa**: um nó com 50 mil conexões cai. Se todas voltam no mesmo segundo, são 50 mil conexões novas e 50 mil leituras do placar nesse segundo. Com espera aleatória (*jitter*, aula 7.4 §3) espalhada por 20 s: 50.000 ÷ 20 = **2.500 por segundo**. E a leitura do placar, igual para todos, pode vir da CDN (aula 6.7).
A conta mostra por que o polling serve para poucos e por que a reconexão precisa ser espalhada.

**A4. Como o WebSocket abre, e o que ele pede da infraestrutura (RFC 6455).** O cliente manda um `GET` com os cabeçalhos `Upgrade: websocket`, `Connection: Upgrade`, `Sec-WebSocket-Key` (um valor sorteado) e `Sec-WebSocket-Version: 13`. O servidor responde `101 Switching Protocols` com `Sec-WebSocket-Accept` (calculado a partir da chave, para provar que entendeu o pedido). Dali em diante, não é mais HTTP: são quadros (*frames*) de texto ou binário nos dois sentidos. O que isso pede:
- o **proxy** precisa repassar `Upgrade` e `Connection`; no nginx, `proxy_set_header Upgrade $http_upgrade;` e `proxy_set_header Connection "upgrade";`. Sem isso, o servidor recebe um `GET` comum e responde erro (muitas vezes `400`), e o WebSocket funciona direto no servidor mas falha atrás do proxy;
- a API `WebSocket` do navegador também **não deixa pôr cabeçalhos** próprios: a autenticação segue a mesma regra do SSE (cookie ou ticket curto, nunca token na URL);
- para olhar: Chrome, aba **Network**, filtro **WS**, aba **Messages** da conexão.

**A5. Buffer e tempo de silêncio: por que o batimento existe.** Entre o servidor e o navegador há proxies e balanceadores. Dois comportamentos padrão quebram o SSE:
- **buffer**: o proxy junta a resposta antes de repassar, e os eventos chegam atrasados ou em blocos. No nginx, desligue na rota do stream com `proxy_buffering off;` ou mandando, da aplicação, o cabeçalho `X-Accel-Buffering: no`;
- **tempo de silêncio**: conexão sem nenhum byte por um tempo é cortada. No nginx, o `proxy_read_timeout` padrão é 60 s; o balanceador de aplicação da AWS também corta, por padrão, depois de 60 s ocioso. Um comentário `: ping` a cada 15 s fica bem abaixo disso.
O sintoma no log de acesso: requisições do stream terminando todas com a **mesma duração** (por exemplo, 60 s). Duração redonda e repetida é o tempo limite de alguém no caminho.
