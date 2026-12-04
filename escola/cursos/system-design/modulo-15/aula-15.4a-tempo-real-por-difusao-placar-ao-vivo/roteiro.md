# Aula 15.4a — Projeto: tempo real por difusão (placar ao vivo)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~4,1 min de narração (≈ 725 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno empurra o mesmo estado para milhões de telas: sobe a escada polling → long polling → SSE → WebSocket escolhendo pela direção da conversa, usa Pub/Sub sabendo que ele perde mensagem no reconectar (e por que o placar tolera), e calcula conexões por nó. |
| Pré-requisito | Aula 15.1 · 1.6 (HTTP, 101) · 6.5 (balanceador) · 6.6 (cache) · 7.5 (idempotência) · 13.2 (fila × log) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `uiT4oK19hu4` [01:31–11:30] (os quatro transportes) e [33:31–35:01] (uma conexão com o Pub/Sub por processo, não por cliente) · `GwK9hxNS7l4` [00:31–01:30], [16:01–16:30], [40:31–46:00] (placar: estado completo no cache, Pub/Sub por partida, mapa de conexões na memória do servidor) · MDN, "Using server-sent events" e `EventSource` (formato `data:`/`event:`/`id:`/`retry:`, `Last-Event-ID`, limite de 6 conexões por origem no HTTP/1.1) · WHATWG HTML Living Standard, seção Server-sent events · RFC 6455 (WebSocket, `101 Switching Protocols`) · docs do Redis Pub/Sub (entrega no máximo uma vez) · docs do nginx (`X-Accel-Buffering`) · mapa v2, decisões #1, #36 e flags da 15.4 |
| Aplicação de referência | placar ao vivo de uma Copa do Mundo (real); na tela, placar genérico "Time A × Time B", sem marcas (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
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
E aqui mora um detalhe que separa este caso do próximo: **um Pub/Sub sem retenção, como o do Redis, não guarda mensagem**. Quem estava desconectado no momento do gol simplesmente não recebe.
O placar tolera isso porque cada mensagem é o **estado completo**. Perdeu uma, a próxima já traz tudo. E quem reconecta lê o placar do cache primeiro.
O número de versão fecha a conta: a tela só aplica um placar mais novo do que o que já tem. Mensagem repetida ou atrasada não estraga nada. Como todo padrão assíncrono, este termina com **quem consome sendo idempotente**.

### 4. Conexões por nó e os detalhes que derrubam (≈ 1 min)

**TELA:** um guardanapo (valores de exemplo): "10 milhões de conexões ÷ 50 a 100 mil por nó ≈ 100 a 200 nós". Os nós aparecem atrás de um **Balanceador**. Depois, uma lista de quatro etiquetas acende uma a uma: "HTTP/2 (6 conexões por origem no HTTP/1.1)" · "proxy sem buffer" · "batimento a cada 15 s" · "`id:` + `Last-Event-ID`". Por fim, uma URL com `?token=...` recebe um ✗ grande (P14), e ao lado aparecem "cookie HttpOnly" e "ticket curto de uso único".

**NARRAÇÃO:**
Quantos servidores? Faça a conta. Cada conexão aberta ocupa memória e um descritor. Um nó bem ajustado segura dezenas de milhares, talvez cem mil. Dez milhões de conexões dão algo como **cem a duzentos nós**. E cada nó assina o canal de toda partida que alguém nele está olhando.
Quatro detalhes que derrubam SSE em produção. No HTTP um ponto um, o navegador abre no máximo seis conexões por origem; use HTTP dois. Proxies costumam segurar a resposta num buffer; desligue o buffer nessa rota. Mande um batimento de tempos em tempos, para a conexão não ser cortada por inatividade. E numere os eventos: ao reconectar, o navegador informa o último que recebeu.
Por fim, autenticação: **nunca coloque o token na URL**. URL vaza em log e em histórico. Use cookie seguro, um ticket curto de uso único, ou um cliente de SSE que mande cabeçalho.

### 5. O que você abre mão (≈ 20 s)

**TELA:** os 150 nós de SSE (valores de exemplo); um deploy derruba um deles, e ~66 mil pontinhos (10 milhões ÷ 150) tentam reconectar ao mesmo tempo, com o halo de alerta. Depois, os reconectes se espalham no tempo (etiqueta "retry com espera aleatória").

**NARRAÇÃO:**
Conexão aberta não é de graça. Você paga em memória e em operação: cada deploy derruba milhares de conexões, que voltam juntas. Espalhe a reconexão no tempo, ou o reconectar vira o próximo pico.

### 6. Da prática (≈ 35 s)

**TELA:** um mapa simples de entregador se movendo, com uma seta só para baixo, e a etiqueta "servidor → cliente". Depois, um processo de servidor com mil conexões de clientes e uma única linha saindo para o Pub/Sub.

**NARRAÇÃO:**
Quem constrói isso na prática insiste: a maioria das necessidades de tempo real é de mão única. Placar, posição do entregador, status de pedido. SSE resolve, com menos infraestrutura que WebSocket.
E um cuidado de implementação: cada processo abre **uma** conexão com o Pub/Sub e reparte as mensagens entre os seus clientes. Uma conexão por cliente esgota o Pub/Sub antes do servidor.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escolha o transporte pela direção; para difusão, SSE com estado completo e versão; Pub/Sub perde no reconectar, e o placar tolera.
Na próxima aula: o chat, onde perder uma mensagem não é tolerável.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app só precisa mostrar o status do pedido mudando. SSE ou WebSocket? Por quê?
2. Por que o placar pode usar um Pub/Sub sem retenção mesmo sabendo que uma tela desconectada perde a mensagem?
3. Por que não colocar o token de acesso na URL da conexão SSE?

<details><summary>Respostas</summary>

1. SSE: só o servidor fala. WebSocket entra quando os dois lados falam o tempo todo; a latência, com a conexão aberta, é parecida.
2. Porque cada mensagem é o placar completo, com versão (e um Pub/Sub sem retenção, como o do Redis, não guarda nada para quem está fora): a próxima mensagem conserta a perdida, e quem reconecta lê o placar do cache.
3. Porque a URL vaza em logs, no histórico e em cabeçalhos de referência; quem tem o token age como o usuário. Use cookie seguro, ticket curto de uso único ou cabeçalho.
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
