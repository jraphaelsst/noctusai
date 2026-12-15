# Módulo 15 — Projetando sistemas de ponta a ponta

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno projeta um sistema conhecido de ponta a ponta com o roteiro da entrevista (o que o problema testa, perguntas, estimativa do que machuca, entidades, API, um fluxo por requisito, aprofundar, trade-offs), sempre do desenho ingênuo para as correções, e justifica cada peça com números; e sabe se avaliar pela **rubrica da entrevista** da 15.1 (uma linha por etapa, de 0 a 3, mais o critério "justificado com um número"), a mesma da prova do Nível 3. |
| Pré-requisito | Módulos 5 a 14 |
| Aulas | 9 (a 15.4 foi dividida em 15.4a e 15.4b) |
| Duração total de narração | ≈ 110,1 min de roteiro (19.260 palavras a ~175 palavras/min, contagem das linhas NARRAÇÃO; inclui 9.340 palavras das seções "Aprofundando" e 2.537 das seções "Com a IA"; sem teto de tempo por aula, decisão do dono 2026-12-15), mais as pausas de interação |
| Aplicações de referência | YouTube, Google Drive e placar ao vivo (15.1) · Bitly · Twitter/X e Instagram · placar ao vivo da Copa · WhatsApp e Discord · Mercado Livre e Amazon na Black Friday · Sympla e a abertura de vendas de grandes shows · YouTube (exercício: Google Drive / Dropbox) · API do GitHub e o projeto-espinha — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | vídeos de casos do especialista (E1) (lista no fim) · DDIA cap. 1 (feed) · RFC 6455, 6585, 9110, 8216 · MDN e WHATWG (SSE) · docs do Redis, do Postgres e do Amazon S3 · blogs públicos de engenharia do Discord, do Stripe e da Cloudflare · Alex Xu, *System Design Interview* vol. 1 · S3 L05 §4 e insights I1-81, I2-42, I2-59, I2-73 a I2-77 · revisão 2026-12-05: caixa de ferramentas #10, #19, #20, #26, #31, #44, #46; OWASP (força bruta e *credential stuffing*); docs do Amazon S3 (ciclo de vida de multipart) |
| Fio condutor | o **trilho de etapas** da 15.1 no topo de toda aula (P15) e o **quadro que cresce** com a lista de problemas do desenho ingênuo (P1 + P16). Fios que atravessam o curso, reforçados aqui: "todo padrão assíncrono termina com um consumidor idempotente" (15.4a, 15.4b, 15.5); "decida por números" (15.1, 15.2, 15.3, 15.7, 15.8); as escadas de tempo real (15.4a) e de escala (15.5); a escada da saga, que fecha na 15.5: transação local (3.3) → outbox (12.7) → saga na requisição com estado gravado → orquestrador durável (12.8); "decisão lê a fonte da verdade, tela lê cópia" (15.6). |
| Projeto-espinha | a capacidade nova do módulo é um **limitador de taxa medido** (exercício da 15.8): 429 + `Retry-After` provados por teste e limite somado entre instâncias; fecha com uma frase de decisão e o limite por cliente por janela. O status do pedido ao vivo por SSE é extensão opcional no exercício da 15.4a. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 16 · Projeto final |
| Status | roteiros v0 das 9 aulas prontos (2026-12-04), revisão de conteúdo e enriquecimento em 2026-12-05; aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [15.1](aula-15.1-o-roteiro-da-entrevista-de-system-design/roteiro.md) | O roteiro da entrevista de system design | o que testa → perguntas → estimar o que machuca → entidades → API → fluxos → aprofundar → trade-offs; ingênuo primeiro; números de bolso, tempo por etapa, o número que muda a decisão | ~11,7 min (≈ 4,6 min de "Aprofundando", ≈ 1,9 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.2](aula-15.2-encurtador-de-url/roteiro.md) | Projeto: encurtador de URL | tabela 62ⁿ (e 8 caracteres com 10×); contador em base 62 × aleatório com insert condicional; 301 × 302; clique como evento, sem linha quente | ~14,6 min (≈ 7,9 min de "Aprofundando", ≈ 1,8 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.3](aula-15.3-feed-de-rede-social/roteiro.md) | Projeto: feed de rede social | fan-out na escrita × na leitura; o caminho híbrido para celebridades (e o limite com conta); a conta da memória; a lista como cópia derivada | ~11,5 min (≈ 5,1 min de "Aprofundando", ≈ 1,6 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.4a](aula-15.4a-tempo-real-por-difusao-placar-ao-vivo/roteiro.md) | Projeto: tempo real por difusão (placar ao vivo) | escada polling → long polling → SSE → WebSocket; Pub/Sub com estado completo; conexões por nó e banda do gol; SSE que vira polling sem querer | ~12,1 min (≈ 5,6 min de "Aprofundando", ≈ 1,5 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.4b](aula-15.4b-chat/roteiro.md) | Projeto: chat | a conta do chat; WebSocket ou POST + SSE; os três tiques; ordem por conversa; histórico, cursor por aparelho e queda do nó | ~11,3 min (≈ 5,2 min de "Aprofundando", ≈ 1,6 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.5](aula-15.5-checkout-na-black-friday/roteiro.md) | Projeto: checkout de e-commerce na Black Friday | pré-escalar; reservar no banco (e a linha quente do produto da vitrine); aceitar agora e processar por fila; idempotência; saga com pivô | ~11,2 min (≈ 5,3 min de "Aprofundando", ≈ 1,5 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.6](aula-15.6-venda-de-ingressos/roteiro.md) | Projeto: venda de ingressos | sala de espera em lotes (custo e ritmo do portão, com conta); trava com TTL fora do banco; o banco como barreira final | ~11,7 min (≈ 5,8 min de "Aprofundando", ≈ 1,5 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.7](aula-15.7-plataforma-de-video/roteiro.md) | Projeto: plataforma de vídeo (YouTube) | média × teto; banda; multipart direto ao armazenamento (e envios abandonados); segmentos, ABR e CDN; exercício do Drive | ~12,5 min (≈ 6,4 min de "Aprofundando", ≈ 1,5 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |
| [15.8](aula-15.8-rate-limiter/roteiro.md) | Projeto: rate limiter | janela fixa, deslizante, balde de fichas; a chave certa (CGNAT, proxy de confiança, conta-alvo); 429 + `Retry-After`; contador compartilhado e atômico | ~13,5 min (≈ 7,3 min de "Aprofundando", ≈ 1,6 min de "Com a IA") | v0 | não produzida (fase de conteúdo, sem mídia) |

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
descarte de carga · números de bolso · gerador criptográfico · linha quente · cópia
derivada · ranqueamento · polling sem querer · cursor por aparelho · ficha assinada ·
controle de admissão · regra de ciclo de vida · CGNAT · limite por conta-alvo. A definição de cada um está no glossário da aula que o apresenta.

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

- 2026-12-05: **revisão de conteúdo e enriquecimento das 9 aulas**, aplicada por
  recomendação (dono avalia). Cada caso ganhou as contas que faltavam (números de bolso
  na 15.1; 10× na 15.2; memória das listas na 15.3; banda do gol na 15.4a; volume do
  chat na 15.4b; custo e ritmo da sala de espera na 15.6; ano de originais na 15.7;
  capacidade do próprio limitador na 15.8) e o cenário de falha que um sênior levanta
  (link que vira golpe com 301 e contagem de cliques em linha quente; perda do cache das
  listas; SSE que vira polling sem querer e reconexão em massa servida pela CDN; queda do
  nó de conexão do chat; linha quente do produto da vitrine; envio multipart abandonado;
  IP atrás de CGNAT e `X-Forwarded-For` forjado). Perguntas do teste trocadas por
  cenários de decisão (uma ou mais por aula). Duração total sobe de ≈ 34 para ≈ 46,5 min;
  todas as aulas seguem abaixo de 6 min.
- 2026-12-05: **bloco "Com a IA" (≈ 35 s) em todas as 9 aulas**, entre "Da prática" e
  "Fechamento", aplicado por recomendação (dono avalia): o que pedir à IA naquele caso e
  os 2 ou 3 erros típicos que o aluno precisa pegar (desenho sem número e unidade trocada;
  gerador não criptográfico e ler-antes-de-inserir; fan-out dentro da requisição e
  paginação por deslocamento; token na URL do SSE; ordem pelo relógio do aparelho e avisar
  antes de gravar; chave de idempotência nova a cada tentativa e dinheiro em float; trava
  em dois comandos e venda sem condição; upload pela API e URL de dias; contador na
  memória do processo, IP do cabeçalho e retry sem espera). Na 15.1, o treino com a IA
  como entrevistador saiu do "Da prática" para esse bloco.
- 2026-12-05: **correção**: o fechamento da 15.8 mostrava "as oito aulas do módulo"; são
  nove (15.4a e 15.4b).
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 15.2 refere ao link adivinhável da 4.1; 15.4a nomeia o Pub/Sub sem retenção como o "publicar e esquecer" da 13.2; 15.6 reaproveita, por referência, a corrida prazo × pagamento e o estorno automático da 12.8.

- 2026-12-15: **revisão 2 (destrinchar antes de perguntar)**, aplicada por recomendação (dono avalia; skill `escola-conteudo-e-perguntas`). Cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, 15–16 perguntas com os 7 tipos, ponteiro, gabarito comentado e erro típico; contas de QPS, armazenamento e banda com dado novo; só ponteiros para a própria aula ou aulas anteriores), a seção "Para aprofundar" (A-itens) e o teste da aula com ponteiros. 15.1: A1–A4 (cadeia vazão/armazenamento/banda, conferir números de bolso com `pgbench`/`redis-benchmark`, a pergunta que muda o desenho, frase de trade-off em três partes). 15.2: A1–A6 (base 62 ida e volta, colisão com conta, `secrets` e `ON CONFLICT`, sequência em blocos, 301/302/307/308 com `curl -I`, banda/cache/cliques). 15.3: §4 ganha o limite do híbrido (860 → 898 palavras); A1–A4 (contas com pico e cópias, limite do híbrido, leitura com Redis e cursor, remontar listas); pergunta 2 do teste vira cenário. 15.4a: A1–A5 (stream SSE por dentro, `Last-Event-ID`, contas dos degraus e do reconectar, WebSocket e proxy, buffer e tempo de silêncio). 15.4b: A1–A5 (numerar mensagens, unicidade e envio sem duplicar, reconectar com cursor, presença, grupos). 15.5: A1–A5 (escrita condicional em SQL e 409, conta de instâncias, fila em números, linha disputada, prazo da reserva e dinheiro); **correção**: 2.000 pedidos × 4 chamadas = ~8 mil chamadas internas/s (antes "dez mil"). 15.6: A1–A5 (Little no portão e custo do prazo, ficha assinada, trava no Redis comando a comando, venda com restrição e estorno, Sentinel × Cluster); valor da trava na tela passa a ser único por reserva. 15.7: A1–A5 (contas de vídeo, multipart chamada por chamada, manifesto HLS, banda na origem com a CDN, URL pré-assinada como credencial). 15.8: A1–A5 (balde de fichas e `Retry-After`, cabeçalhos do GitHub, script atômico no Redis, chave certa, medir e provar); **correção** no glossário: `SET NX` + `INCR` não é atômico → `INCR` + `EXPIRE … NX` em `MULTI`/`EXEC`. Objetivos das aulas (tabela acima) inalterados; os objetivos detalhados O1…On ficam em cada banco.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono: nada de leitura fora do vídeo; básico primeiro, depois o aprofundamento, tudo narrado; sem teto de 6 min por aula; fase de conteúdo, sem mídia). Em cada aula, os itens A1… passaram a partes `#### An` com TELA + NARRAÇÃO, na seção logo antes de "Da prática"; ponteiros `→ An` mantidos. Duração total ≈ 46,7 → ≈ 99,9 min (17.474 palavras, das quais 9.297 de "Aprofundando").
- 2026-12-15: **checagem de fatos com fonte**: tempo ocioso de 60 s (ALB e nginx), Snowflake e histórico do Discord, multipart do S3, URL pré-assinada de 7 dias, limites e cabeçalhos do GitHub confirmados. **Corrigido:** objeto máximo do S3, de 5 TB para **48,8 TiB** (15.7); rascunho IETF de cabeçalhos agora nomeado (`RateLimit`, `RateLimit-Policy`, versão 12, ainda sem RFC) (15.8). **Sem fonte, mantidos marcados:** limite real do híbrido nas redes grandes (15.3) e prefixo IPv6 ideal (15.8). URLs nas fichas.
- 2026-12-15: **ordem da aula: Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3). Em cada aula, a seção "Com a IA" passou a duas partes com TELA + NARRAÇÃO: **IA1, o básico com a IA** (o pedido na tela, a resposta da IA e o que conferir contra a aula) e **IA2, aprofundando com a IA** (partes do Aprofundando aplicadas com a IA, com os erros típicos de antes mantidos e um novo por aula). Exemplo de assistente: Claude Code; a IA executa, o aluno julga. Na 15.4a, a ponte do A1 ("o polling sem querer que você vai ver na seção da prática") passou a apontar o conselho da prática, que agora vem antes. Cada banco ganhou uma pergunta de interpretar a saída da IA (→ §n, IA2). Narração total 17.517 → 19.260 palavras (≈ 100,1 → ≈ 110,1 min).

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

## Fontes do especialista (E1)

Vídeos usados (só id e timestamp nas fichas; nenhuma citação): `E1:V20` (YT) ·
`E1:V15` (DRIVE) · `E1:V27` (URL) · `E1:V12` (PLACAR) · `E1:V11`
(SSE) · `E1:V17` (TICKET) · `E1:V31` (SOLUC) · `E1:V21` (EDA) ·
`E1:V32` (1M) · `E1:V01` (SAGA) · `E1:V26` (SHARD) · `E1:V13` (LB).
