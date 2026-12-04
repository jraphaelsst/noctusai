# Aplicações de referência — qual app real ilustra cada parte do curso

> v0, 2026-12-04 (decisão do dono). **Só o mapa**: qual aplicação serve de exemplo para
> qual conteúdo. Ainda **não** mapeamos o funcionamento interno de nenhum app nem
> começamos a construir os clones. Isso vem depois, aula por aula, nas aulas práticas.
>
> Regra do passo (`../../METODOLOGIA.md` §7, `../../PROCEDIMENTO.md` passo 4):
> todo conteúdo teórico tem pelo menos um exemplo prático, que pode ser:
> - um **app real** que o aluno conhece, que serve de reflexo do conteúdo e mais tarde vira
>   aula prática do tipo "construa um clone de X com IA";
> - uma **solução simulada**, pequena e local, quando nenhum app grande mostra bem o
>   conteúdo. Ela tem que ser verossímil: um problema que existiria de verdade.
>
> **Como as aulas práticas usam os apps:** o tipo de projeto é o dos vídeos "clone do
> Instagram / YouTube / Twitter" que existem no YouTube. O roteiro, o código e o visual
> são nossos. Não reproduzimos tutoriais de terceiros nem usamos marca, logo ou layout do
> app original. O clone é um exercício de arquitetura, não uma cópia do produto.

## Legenda

- **Tipo:** `real` = app real · `sim` = solução simulada.
- **Força:** ★★★ = o conteúdo é o problema central daquele app (exemplo canônico);
  ★★ = aparece com clareza; ★ = serve, mas outro exemplo é melhor.
- **Clone prático?** indica se o app é um bom candidato a projeto "construa com IA" no
  curso (escala de aluno, sem infraestrutura cara).

## Catálogo de apps (um ou mais por tipo de aplicação e de arquitetura)

| Tipo de aplicação | App(s) de referência | O problema de arquitetura que ele ensina melhor | Clone prático? |
|---|---|---|---|
| Rede social / feed | Twitter/X, Instagram | leitura muito maior que escrita; fan-out na escrita vs na leitura; celebridades (hot keys) | sim (feed simples) |
| Vídeo sob demanda | YouTube, Netflix | upload vs reprodução; armazenamento e banda; CDN; transcodificação em lote | sim (upload + player, sem transcodificação em escala) |
| Mensagens em tempo real | WhatsApp, Slack, Discord | conexões abertas, entrega garantida, ordem das mensagens, status online | sim (chat com WebSocket) |
| Marketplace / e-commerce | Mercado Livre, Amazon, Shopee | catálogo e busca, carrinho, estoque, checkout, pico de Black Friday | sim (loja com checkout) |
| Delivery / logística | iFood, Rappi, Uber Eats | pedido com vários atores, estados do pedido, localização em tempo real | sim (exemplo recorrente do Módulo 0) |
| Mobilidade | Uber, 99 | matching em tempo real, geolocalização, preço dinâmico | parcial (matching simplificado) |
| Pagamentos / banco | Pix, Nubank, Stripe | idempotência, consistência forte, auditoria, transações | sim (carteira simulada) |
| Ingressos / reservas | Ticketmaster, Sympla, Airbnb | concorrência extrema por um item, reserva com tempo de expiração | sim (venda de ingressos) |
| Encurtador de URL | Bitly, TinyURL | geração de IDs, leitura muito pesada, cache | sim (o primeiro clone do Nível 3) |
| Busca | Google, busca do Mercado Livre | índice invertido, ranking, banco de busca separado do banco principal | parcial (busca em catálogo) |
| Armazenamento de arquivos | Google Drive, Dropbox | blobs, sincronização, versões, deduplicação | parcial |
| Colaboração em tempo real | Google Docs, Figma, Notion | edição concorrente, conflitos, multi-líder | parcial (editor simples) |
| Streaming de música | Spotify | catálogo, recomendação, CDN de áudio | parcial |
| Mapas | Google Maps, Waze | dados geoespaciais, tiles, dados de fluxo em tempo real | não (só como exemplo) |
| SaaS B2B multi-cliente | Slack (workspaces), Shopify, a própria NoctusAI | multi-tenancy, isolamento, planos | sim |

## Mapa por módulo e aula

### Módulo 00 — Antes de começar

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 00.1–00.3 | o próprio curso e a escola (como o app da escola é construído) | real | ★★ | o aluno vê a arquitetura do lugar onde está estudando |

### Módulo 0 — Como pensar em sistemas

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 0.1 O que é system design | iFood (app de delivery) | real | ★★★ | já é o exemplo recorrente dos roteiros |
| 0.2 Toda aplicação é um sistema de dados | iFood · Instagram (foto entra, é guardada, vira feed) | real | ★★★ | |
| 0.3 Arquitetura é comportamento | iFood no almoço de domingo · Pix fora do ar | real | ★★ | crescer, falhar, sofrer pressão, evoluir |
| 0.4 Trade-off | WhatsApp (entrega rápida vs garantia) · Twitter (feed pré-calculado vs na hora) | real | ★★ | |
| 0.5 KISS, YAGNI | agenda de uma clínica pequena | sim | ★★★ | over-engineering fica claro num sistema pequeno |

### Módulo 1 — Como o computador e a rede funcionam

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 1.1 Memória vs disco | Google Search (respostas vindas da memória) · script que lê um CSV grande | real · sim | ★★ | |
| 1.2 Processos e threads | servidor web local recebendo muitas conexões | sim | ★★★ | o aluno mede no próprio computador |
| 1.3 Concorrência vs paralelismo | WhatsApp (milhões de conexões abertas) | real | ★★ | |
| 1.4 Cliente e servidor | o clique em "curtir" no Instagram | real | ★★★ | |
| 1.5 IP, DNS, TCP, UDP | abrir youtube.com · chamada de vídeo (UDP) | real | ★★★ | |
| 1.6 HTTP | API pública de um app (ex.: lista de vídeos do YouTube) | real | ★★ | |
| 1.7 Latência é física | Netflix/YouTube servindo do Brasil vs dos EUA | real | ★★★ | |

### Módulo 2 — APIs

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 2.1 API como contrato | Stripe / Mercado Pago (APIs públicas estáveis) | real | ★★★ | |
| 2.2 REST na prática | API do clone de Twitter (posts, seguidores) | real (clone) | ★★★ | primeiro contato com o clone |
| 2.3 Paginação | feed infinito do Instagram · lista de produtos do Mercado Livre | real | ★★★ | |
| 2.4 Versionamento | API do Stripe (versão por data) | real | ★★★ | |
| 2.5 REST, gRPC, GraphQL | GitHub (REST + GraphQL) · comunicação interna entre serviços | real | ★★ | |

### Módulo 3 — Dados: o básico

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 3.1 Onde mora o estado | carrinho do Mercado Livre (banco, sessão, cache) | real | ★★ | |
| 3.2 Relacional e SQL | pedidos do iFood (cliente, restaurante, itens) | real | ★★★ | |
| 3.3 Transações e ACID | transferência via Pix | real | ★★★ | |
| 3.4 Índices | busca de usuário por @ no Instagram | real | ★★ | |
| 3.5 N+1 | tela de feed listando posts com autor e curtidas (clone de Instagram) | real (clone) | ★★★ | o aluno provoca e corrige |

### Módulo 4 — Segurança básica

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 4.1 Autenticação vs autorização | Google Drive (login vs "quem pode ver este arquivo") | real | ★★★ | |
| 4.2 HTTPS e TLS | app de banco | real | ★★ | |
| 4.3 Senhas, sessões, tokens | "Entrar com Google" · login do clone | real | ★★ | |
| 4.4 CORS | front-end do clone chamando a API em outro domínio | real (clone) | ★★★ | |

### Módulo 5 — Requisitos e estimativas

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 5.1–5.2 Perguntas e requisitos | Uber (o que ele faz vs quão rápido precisa achar o motorista) | real | ★★★ | |
| 5.3 Perfil de carga | Twitter (leituras/s) · WhatsApp (conexões) · YouTube (banda) | real | ★★★ | um app por parâmetro de carga |
| 5.4 Capacity planning | checkout de e-commerce na Black Friday | real | ★★★ | |
| 5.5 Estimativas de guardanapo | quanto armazenamento o YouTube recebe por dia | real | ★★★ | |
| 5.6 Leitura vs escrita | Twitter (o caso clássico do fan-out) | real | ★★★ | |
| 5.7 Custo é requisito | startup pequena na nuvem vs servidor próprio | sim | ★★ | |

### Módulo 6 — Desempenho

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 6.1 Throughput e latência | Pix (quantas por segundo vs quanto demora cada uma) | real | ★★ | |
| 6.2 Percentis | tempo de abertura do app do iFood | real | ★★ | o aluno mede o p95 no clone |
| 6.3 Gargalos | clone sob teste de carga | real (clone) | ★★★ | |
| 6.4 Vertical vs horizontal | crescimento do Instagram nos primeiros anos | real | ★★ | |
| 6.5 Balanceador e stateless | qualquer app grande com várias instâncias | real | ★★ | |
| 6.6 Cache | perfil de celebridade no Instagram · página de produto | real | ★★★ | |
| 6.7 CDN | Netflix / YouTube | real | ★★★ | |
| 6.8 Trabalho assíncrono | e-mail de confirmação de pedido · processamento de vídeo no YouTube | real | ★★★ | |
| 6.9 Anti-padrões | painel administrativo lento de um sistema interno | sim | ★★ | um anti-padrão por cena |

### Módulo 7 — Confiabilidade e operação

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 7.1 Falha vs defeito | quedas públicas conhecidas (WhatsApp, AWS) | real | ★★ | só o fato público, sem detalhes internos |
| 7.2 Redundância e failover | banco com réplica no clone | real (clone) | ★★ | |
| 7.3 Disponibilidade e SLA | página de status de um serviço de nuvem | real | ★★★ | |
| 7.4 Degradação, retry, circuit breaker | Netflix (recomendação some, vídeo continua) | real | ★★★ | |
| 7.5 Observabilidade | logs e métricas do clone | real (clone) | ★★★ | |
| 7.6 Deploy sem parar | lançamento gradual de recurso em app grande | real | ★★ | |
| 7.7 Chaos engineering | Netflix (Chaos Monkey) | real | ★★★ | |

### Módulo 8 — Modelos de dados

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 8.1 Relacional vs documento | perfil do LinkedIn (currículo como documento) | real | ★★★ | exemplo do próprio DDIA |
| 8.2 Chave-valor, grafos, busca | sessão (chave-valor) · "pessoas que você talvez conheça" (grafo) · busca do Mercado Livre | real | ★★★ | |
| 8.3 Dados no disco | app que grava eventos muito rápido (métricas) | sim | ★★ | |
| 8.4 OLTP vs análise | iFood: pedido (operação) vs relatório do restaurante (análise) | real | ★★★ | |
| 8.5 Escolher um banco | três apps do catálogo, um banco para cada | real | ★★ | |

### Módulo 9 — Evolução

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 9.1 Manutenibilidade | sistema interno de uma empresa que ninguém quer tocar | sim | ★★ | |
| 9.2 Formatos e compatibilidade | app antigo no celular falando com a API nova | real | ★★★ | |
| 9.3 Dívida técnica e legado | sistema bancário antigo convivendo com o app novo | real | ★★ | |
| 9.4 Monólito → microsserviços | Shopify (monólito modular) vs Netflix (microsserviços) | real | ★★★ | |

### Módulo 10 — Domínio e fronteiras

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 10.1 Subdomínios | iFood: pedido (core), pagamento (genérico), cadastro de restaurante (suporte) | real | ★★★ | |
| 10.2 Bounded contexts | "pedido" para o cliente, o restaurante e o entregador | real | ★★★ | |
| 10.3 Event Storming | workshop com o fluxo do delivery | sim | ★★★ | |
| 10.4 Context map e anticorrupção | integração com um gateway de pagamento | real | ★★ | |
| 10.5 Hexagonal | clone com banco trocável | real (clone) | ★★ | |

### Módulo 11 — Replicação e particionamento

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 11.1 Por que distribuir | Instagram passando de um banco só para vários | real | ★★ | |
| 11.2 Réplicas e atraso | "postei e não apareceu no meu perfil" | real | ★★★ | |
| 11.3 Síncrona vs assíncrona | banco (síncrona) vs contador de curtidas (assíncrona) | real | ★★ | |
| 11.4 Multi-líder e quórum | Google Docs offline · bancos como Cassandra no Discord | real | ★★ | |
| 11.5 Sharding | mensagens do Discord particionadas por canal | real | ★★★ | |
| 11.6 Hot spots | post de celebridade · produto da Black Friday | real | ★★★ | |

### Módulo 12 — Consistência e transações distribuídas

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 12.1 Race conditions | dois compradores, último ingresso (Sympla) | real | ★★★ | |
| 12.2 Isolamento | saldo da carteira simulada | sim | ★★ | |
| 12.3 Idempotência | botão "pagar" apertado três vezes (Stripe idempotency key) | real | ★★★ | |
| 12.4 O que dá errado | relógios diferentes entre servidores | sim | ★★ | |
| 12.5 Consistência por tipo de dado | vitrine do e-commerce (pode atrasar) vs saldo (não pode) | real | ★★★ | |
| 12.6 CAP e PACELC | WhatsApp sem rede · banco sem rede | real | ★★ | |
| 12.7 ACID vs BASE | contador de curtidas vs transferência | real | ★★ | |
| 12.8 Saga | pedido de viagem: voo + hotel + carro | real | ★★★ | |
| 12.9 Raft | eleição de líder num cluster de 3 nós | sim | ★★★ | simulação visual |

### Módulo 13 — Dados derivados

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 13.1 Original vs derivado | pedido (original) vs índice de busca e relatório (derivados) | real | ★★★ | |
| 13.2 Fila vs log | fila de e-mails vs histórico de eventos do pedido | real | ★★ | |
| 13.3 Lote | "Retrospectiva" anual do Spotify | real | ★★★ | |
| 13.4 Fluxo | detecção de fraude no cartão · posição do entregador | real | ★★★ | |
| 13.5 Orientada a eventos | "pedido criado" avisando cozinha, entregador e cliente | real | ★★★ | |
| 13.6 Event sourcing e CQRS | extrato bancário (o saldo é a soma dos eventos) | real | ★★★ | |

### Módulo 14 — Nuvem, custo e segurança

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 14.1 Mapa da nuvem | o desenho do clone traduzido em serviços de nuvem | real (clone) | ★★★ | |
| 14.2 Auto-scaling | e-commerce na Black Friday | real | ★★★ | |
| 14.3 Serverless | gerar miniatura quando uma foto é enviada | sim | ★★★ | |
| 14.4 Segurança de infraestrutura | ataque DDoS conhecido a um serviço grande | real | ★★ | |
| 14.5 Microsserviços na prática | Uber / Netflix (gateway, descoberta) | real | ★★ | |

### Módulo 15 — Projetos de ponta a ponta (as aulas práticas grandes)

| Aula | App de referência e clone prático | Tipo | Força |
|---|---|---|---|
| 15.1 Roteiro da entrevista | qualquer app do catálogo | real | ★★ |
| 15.2 Encurtador de URL | Bitly | real | ★★★ |
| 15.3 Feed de rede social | Twitter/X e Instagram | real | ★★★ |
| 15.4 Chat | WhatsApp, Discord | real | ★★★ |
| 15.5 Checkout na Black Friday | Mercado Livre, Amazon | real | ★★★ |
| 15.6 Venda de ingressos | Ticketmaster, Sympla | real | ★★★ |
| 15.7 Plataforma de vídeo | YouTube | real | ★★★ |
| 15.8 Rate limiter | limite de requisições da API do GitHub / Twitter | real | ★★★ |

### Módulo 16 — Projeto final

| Aula | Exemplo prático | Tipo | Nota |
|---|---|---|---|
| 16.1 ADR | uma decisão do projeto final | sim | |
| 16.2 Projeto final | o aluno escolhe um app do catálogo (ou o sistema em que trabalha) | real | redesenho com perfil de carga, desenho, trade-offs e ADRs |

## Lacunas e próximos passos

- Conteúdo sem bom app real (usa solução simulada): 0.5, 1.2, 5.7, 6.9, 8.3, 9.1, 10.3,
  12.2, 12.4, 12.9, 14.3, 16.1.
- Ainda não pesquisado: quais vídeos de "clone de X" no YouTube existem para cada app e o
  que cada um cobre. Isso é o próximo passo, antes de escrever as aulas práticas.
- Fatos públicos sobre a arquitetura de cada app (blogs de engenharia, palestras) entram
  quando a aula for escrita, com fonte, e só o que é público.
