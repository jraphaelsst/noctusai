# Módulo 15 — Projetando sistemas de ponta a ponta

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno projeta um sistema conhecido de ponta a ponta com o roteiro da entrevista (o que o problema testa, perguntas, estimativa do que machuca, entidades, API, um fluxo por requisito, aprofundar, trade-offs), sempre do desenho ingênuo para as correções, e justifica cada peça com números; e sabe se avaliar pela **rubrica da entrevista** da 15.1 (uma linha por etapa, de 0 a 3, mais o critério "justificado com um número"), a mesma da prova do Nível 3. |
| Pré-requisito | Módulos 5 a 14 |
| Aulas | 9 (a 15.4 foi dividida em 15.4a e 15.4b) |
| Duração total de narração | ≈ 34 min de roteiro (6.025 palavras a ~175 palavras/min, soma das fichas), mais as pausas de interação |
| Aplicações de referência | YouTube, Google Drive e placar ao vivo (15.1) · Bitly · Twitter/X e Instagram · placar ao vivo da Copa · WhatsApp e Discord · Mercado Livre e Amazon na Black Friday · Sympla e a abertura de vendas de grandes shows · YouTube (exercício: Google Drive / Dropbox) · API do GitHub e o projeto-espinha — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | vídeos de casos do Renato Augusto (lista no fim) · DDIA cap. 1 (feed) · RFC 6455, 6585, 9110, 8216 · MDN e WHATWG (SSE) · docs do Redis, do Postgres e do Amazon S3 · blogs públicos de engenharia do Discord, do Stripe e da Cloudflare · Alex Xu, *System Design Interview* vol. 1 · S3 L05 §4 e insights I1-81, I2-42, I2-59, I2-73 a I2-77 |
| Fio condutor | o **trilho de etapas** da 15.1 no topo de toda aula (P15) e o **quadro que cresce** com a lista de problemas do desenho ingênuo (P1 + P16). Fios que atravessam o curso, reforçados aqui: "todo padrão assíncrono termina com um consumidor idempotente" (15.4a, 15.4b, 15.5); "decida por números" (15.1, 15.2, 15.3, 15.7, 15.8); as escadas de tempo real (15.4a) e de escala (15.5); a escada da saga, que fecha na 15.5: transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8); "decisão lê a fonte da verdade, tela lê cópia" (15.6). |
| Projeto-espinha | a capacidade nova do módulo é um **limitador de taxa medido** (exercício da 15.8): 429 + `Retry-After` provados por teste e limite somado entre instâncias; fecha com uma frase de decisão e o limite por cliente por janela. O status do pedido ao vivo por SSE é extensão opcional no exercício da 15.4a. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 16 · Projeto final |
| Status | roteiros v0 das 9 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [15.1](aula-15.1-o-roteiro-da-entrevista-de-system-design/roteiro.md) | O roteiro da entrevista de system design | o que testa → perguntas → estimar o que machuca → entidades → API → fluxos → aprofundar → trade-offs; ingênuo primeiro | ~4,3 min | v0 | não produzida |
| [15.2](aula-15.2-encurtador-de-url/roteiro.md) | Projeto: encurtador de URL | tabela 62ⁿ; contador em base 62 × aleatório com insert condicional; 301 × 302 | ~4,1 min | v0 | não produzida |
| [15.3](aula-15.3-feed-de-rede-social/roteiro.md) | Projeto: feed de rede social | fan-out na escrita × na leitura; o caminho híbrido para celebridades | ~3,5 min | v0 | não produzida |
| [15.4a](aula-15.4a-tempo-real-por-difusao-placar-ao-vivo/roteiro.md) | Projeto: tempo real por difusão (placar ao vivo) | escada polling → long polling → SSE → WebSocket; Pub/Sub com estado completo; conexões por nó | ~4,1 min | v0 | não produzida |
| [15.4b](aula-15.4b-chat/roteiro.md) | Projeto: chat | WebSocket ou POST + SSE; os três tiques; ordem por conversa; histórico e reconexão | ~3,6 min | v0 | não produzida |
| [15.5](aula-15.5-checkout-na-black-friday/roteiro.md) | Projeto: checkout de e-commerce na Black Friday | pré-escalar; reservar no banco; aceitar agora e processar por fila; idempotência; saga com pivô | ~3,6 min | v0 | não produzida |
| [15.6](aula-15.6-venda-de-ingressos/roteiro.md) | Projeto: venda de ingressos | sala de espera em lotes; trava com TTL fora do banco; o banco como barreira final | ~3,6 min | v0 | não produzida |
| [15.7](aula-15.7-plataforma-de-video/roteiro.md) | Projeto: plataforma de vídeo (YouTube) | média × teto; banda; multipart direto ao armazenamento; segmentos, ABR e CDN; exercício do Drive | ~3,8 min | v0 | não produzida |
| [15.8](aula-15.8-rate-limiter/roteiro.md) | Projeto: rate limiter | janela fixa, deslizante, balde de fichas; 429 + `Retry-After`; contador compartilhado e atômico | ~3,7 min | v0 | não produzida |

## Termos que o módulo introduz

roteiro da entrevista · rubrica da entrevista · "o que este problema testa?" · metadado × blob · desenho ingênuo ·
base 62 · tabela 62ⁿ · enumerável · ofuscação · insert condicional · paradoxo do
aniversário · feed (timeline) · fan-out na escrita × na leitura · caminho híbrido ·
distribuição de seguidores · polling · long polling · SSE · WebSocket · difusão ·
Pub/Sub · estado completo (*snapshot*) · `Last-Event-ID` · batimento · confirmação de
entrega · identificador do cliente · número de sequência · ordem por conversa · presença ·
pré-escalar · atraso do auto-scaling · escrita condicional · pivô · sala de espera
virtual · trava com TTL · `NX` · liberar conferindo o dono · barreira final · estorno ·
Sentinel × Cluster · upload em partes (*multipart*) · URL pré-assinada · retomada ·
conversão (*transcoding*) · segmento · manifesto · bitrate adaptativo · teto de pior caso ·
rate limiter · janela fixa · janela deslizante · balde de fichas · `Retry-After` ·
descarte de carga. A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: **numeração.** Valem as mudanças G1–G4 e G6–G15 do mapa v2 (§3); no
  módulo 15, G1 divide a 15.4 em **15.4a** (difusão, placar) e **15.4b** (chat), G8 dá o
  novo objetivo da 15.1 e G13 põe o caso do armazenamento de arquivos como exercício da
  15.7. Numeração final: 15.1, 15.2, 15.3, 15.4a, 15.4b, 15.5, 15.6, 15.7, 15.8 (9 aulas).
  As referências cruzadas usam a grade v2: idempotência é a **7.5**, saga é a **12.8**,
  CQRS e event sourcing são **13.6** e **13.7**.
- 2026-12-04: **o roteiro da 15.1 é o do especialista**, com uma correção: o banco é
  escolhido **depois** do padrão de acesso. A contradição dele (banco distribuído por
  padrão em dois casos, desclassificado por números no terceiro) é ensinada como regra:
  decida pelos números.
- 2026-12-04: **versões precisas ensinadas** (flags ⚠ do mapa):
  - 15.2: aleatório + insert condicional dá ~1,1 tentativa após 10 anos; Hashids ofusca,
    não protege; contador em memória com réplica assíncrona pode repetir no failover;
    base 62 vem do requisito (existe base 64 segura para URL); 302 por medição e
    controle, com `Cache-Control` e 307/308 citados; o motivo de particionar é o
    armazenamento, não a vazão.
  - 15.4a: long polling é legítimo; com a conexão aberta, SSE e WebSocket têm latência
    parecida (a diferença é direção, binário e infraestrutura); Pub/Sub perde no
    reconectar, e o placar tolera por mandar estado completo; 6 conexões por origem no
    HTTP/1.1, buffer de proxy, batimento, `id:` + `Last-Event-ID`; conexões por nó com
    conta; nunca token na URL.
  - 15.5: o auto-scaling tem atraso (pré-escalar pico conhecido); o estoque é reservado
    na requisição com escrita condicional, nunca no worker.
  - 15.6: `SET NX PX` + liberar conferindo o dono; a corrida TTL × pagamento se resolve
    com escrita condicional no banco + estorno; Sentinel ≠ Cluster; o failover pode perder
    uma trava, e o banco continua sendo a barreira.
  - 15.7: estimar pela média (256 PB/dia é teto); banda como hipótese nossa (~5 Tbps);
    parte ≥ tamanho ÷ 10.000; o cliente conclui o multipart e o backend confirma por
    evento; o armazenamento junta as partes (não comprime).
  - 15.8: o GitHub pode responder 403 ou 429 ao estourar o limite; a aula recomenda 429.
- 2026-12-04: **"solução dele × alternativa"**: na 15.2, os dois caminhos de código, com a
  regra "link privado → aleatório"; na 15.4a/b, SSE para difusão e WebSocket (ou POST +
  SSE) para conversa; no exercício da 15.7, a sincronização troca o horário do cliente por
  um cursor dado pelo servidor, com marcas de exclusão.
- 2026-12-04: **15.4b e 15.8 são lacunas do especialista**: o núcleo vem de fonte
  substituta (RFC 6455, blog do Discord, Alex Xu; RFC 6585 e 9110, docs do GitHub, blogs
  do Stripe e da Cloudflare). O "Da prática" dessas aulas cita a fonte pública ou é
  marcado como experiência nossa.
- 2026-12-04: **projeto-espinha (G14)**: a capacidade do módulo 15 é o limitador de taxa
  medido, no exercício da 15.8, com teste que prova o 429 e o limite somado entre
  instâncias.
- 2026-12-04: **rubrica do Nível 3 (O4, B2)**, aplicada por recomendação (dono avalia): a
  15.1 ganha a "Rubrica da entrevista" como artefato de fechamento, uma linha por etapa do
  roteiro (o que testa, perguntas, estimativa, entidades, API, fluxos, ingênuo → problemas
  → correções, aprofundar, trade-offs), cada uma de 0 a 3, mais o critério transversal
  "justificado com um número" (decisão sem número não passa de 2). É a rubrica que a
  `GRADE.md` e o Módulo 16 já citam para a prova do Nível 3. O limiar de aprovação
  (nenhuma etapa com 0 e 18 de 27 pontos) é proposta nossa, para o dono avaliar.
- 2026-12-04: **S8, projeto-espinha**: a capacidade do módulo 15 é só o rate limiter
  medido; o status do pedido ao vivo por SSE vira extensão opcional no exercício da 15.4a
  (e o upload de fotos em partes sai da escada).

## Peças novas propostas

Nenhuma. O módulo usa só peças registradas ou já propostas na linha de design v1.4, com os
mesmos nomes: Banco de dados, Cache, Busca (não usada aqui), Fila, Armazenamento de
arquivos, Cliente, Servidor (API), Rede, **Balanceador**; e as variantes da mesma cor:
**Gateway** (15.8), **réplica** (15.6, a réplica do cache no failover), **partição**
(15.2, 15.3, 15.4b), **CDN** (15.7), **log/tópico** (15.4a, 15.4b), **worker** (15.3,
15.4a, 15.5, 15.7).

Papéis desenhados com peça existente e rótulo (sem cor nova):
- "sala de espera" (15.6) e "Pub/Sub" (15.4a) = peça **Fila** com rótulo;
- "provedor de pagamento" (15.5) = **Servidor (API)** com rótulo;
- "contador" (15.2) = peça **Cache** ou **Banco de dados**, conforme o caminho;
- a celebridade (15.3) = tile genérico de "usuário-estrela" (regra "evitar" do mapa §4).

## Aplicações de referência

| Aula | Aplicação | Tipo |
|---|---|---|
| 15.1 | YouTube, Google Drive e placar ao vivo (três "faros" diferentes); qualquer app do catálogo no exercício | real |
| 15.2 | Bitly (domínio de exemplo na tela) | real |
| 15.3 | Twitter/X (números públicos de 2012, via DDIA) e Instagram | real |
| 15.4a | placar ao vivo de uma Copa do Mundo | real |
| 15.4b | WhatsApp (os tiques) e Discord (o armazenamento do histórico) | real |
| 15.5 | Mercado Livre e Amazon na Black Friday | real |
| 15.6 | Sympla (o app) e a abertura de vendas de grandes shows (a estrutura) | real |
| 15.7 | YouTube; exercício: Google Drive / Dropbox | real |
| 15.8 | API REST do GitHub + o limite medido no projeto-espinha | real + caso próprio |

## Fontes do Renato

Vídeos usados (só id e timestamp nas fichas; nenhuma citação): `JBivKeZVex0` (YT) ·
`qMPfjCH3qQU` (DRIVE) · `m_anIoKW7Jg` (URL) · `GwK9hxNS7l4` (PLACAR) · `uiT4oK19hu4`
(SSE) · `3XSijmIZxXU` (TICKET) · `FfigYiI2fKc` (SOLUC) · `8xFBQc1A4B8` (EDA) ·
`9g7twJrXqoY` (1M) · `wfcEM5GNOaE` (SAGA) · `xJllDyCIyws` (SHARD) · `hhy6EDDjy-o` (LB).
