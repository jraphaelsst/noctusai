# Aplicações de referência — qual app real ilustra cada parte do curso

> **v1, 2026-12-04: numeração da [`GRADE.md`](GRADE.md) v2 (105 aulas) e exemplos revistos depois do
> canal do especialista (E1)** (`MAPA-DE-NECESSIDADES.md` §2.2). As trocas foram aplicadas por
> recomendação; o dono avalia depois. Nos módulos 0–4 as trocas marcadas *(passo 6)* entram nos
> roteiros na adaptação desses módulos.
>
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
| 0.5 KISS, YAGNI | agenda de uma clínica pequena · "todos os meios de pagamento no dia 1" (8 conectores, 1 usado) | sim | ★★★ | over-engineering fica claro num sistema pequeno; o 2º exemplo entra no passo 6 |

### Módulo 1 — Como o computador e a rede funcionam

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 1.1 Memória vs disco | Google Search (respostas vindas da memória) · script que lê um CSV grande | real · sim | ★★ | |
| 1.2 Processos e threads | servidor web local recebendo muitas conexões | sim | ★★★ | o aluno mede no próprio computador |
| 1.3 Concorrência vs paralelismo | WhatsApp (milhões de conexões abertas) | real | ★★ | |
| 1.4 Cliente e servidor | o clique em "curtir" no Instagram | real | ★★★ | |
| 1.5 IP, DNS, TCP, UDP | abrir youtube.com · chamada de vídeo (UDP) | real | ★★★ | |
| 1.6 HTTP: ler uma requisição e uma resposta | API pública de um app (ex.: lista de vídeos do YouTube) · encurtador (301 × 302) · upload grande (413/408/504) | real | ★★ | 2º e 3º exemplos *(passo 6)* |
| 1.7 Latência é física | Netflix/YouTube servindo do Brasil vs dos EUA · marketplace com cadeia síncrona até a nota fiscal · fila de ingressos | real | ★★★ | cadeia somando latência *(passo 6)* |

### Módulo 2 — APIs

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 2.1 API como contrato | marketplace: um serviço que conhece três contratos · Stripe / Mercado Pago (fecho) | real | ★★★ | troca parcial *(passo 6)* |
| 2.2 REST na prática | API do clone de Twitter (posts, seguidores) | real (clone) | ★★★ | primeiro contato com o clone |
| 2.3 Paginação | feed infinito do Instagram · lista de produtos do Mercado Livre · sincronização de arquivos (cursor do servidor × horário do cliente) | real | ★★★ | 3º exemplo *(passo 6)* |
| 2.4 Versionamento | API do Stripe (versão por data) | real | ★★★ | |
| 2.5 REST, gRPC, GraphQL | GitHub (REST + GraphQL) · comunicação interna entre serviços | real | ★★ | |

### Módulo 3 — Dados: o básico

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 3.1 Onde mora o estado | carrinho do Mercado Livre (banco, sessão, cache) | real | ★★ | |
| 3.2 Relacional e SQL | pedidos do iFood (cliente, restaurante, itens) · carteira: dinheiro em centavos | real · sim | ★★★ | dinheiro como tipo de coluna *(passo 6)* |
| 3.3 Transações e ACID | transferência via Pix · checkout do monólito numa transação (e o broker fora dela) | real | ★★★ | 2º exemplo *(passo 6)* |
| 3.4 Índices | busca de usuário por @ no Instagram · busca de produto (EXPLAIN antes e depois) | real | ★★ | *(passo 6)* |
| 3.5 N+1 | tela de feed listando posts com autor e curtidas (clone de Instagram) | real (clone) | ★★★ | o aluno provoca e corrige |

### Módulo 4 — Segurança básica

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 4.1 Autenticação vs autorização | Google Drive (login vs "quem pode ver este arquivo"; o dono vem do token verificado) | real | ★★★ | |
| 4.2 HTTPS e TLS | app de banco · notebook ou servidor com disco cifrado, desligado × ligado (fecho de 30 s) | real · genérico | ★★ | *(passo 6)* |
| 4.3 Senhas, sessões, tokens | base vazada com hash rápido (genérica, sem marca) · "Entrar com Google" · login do clone | real · sim | ★★ | escada de ataque *(passo 6)* |
| 4.4 CORS | front-end do clone chamando a API em outro domínio | real (clone) | ★★★ | |

### Módulo 5 — Requisitos e estimativas

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 5.1–5.2 Perguntas e requisitos | Uber (o que ele faz vs quão rápido precisa achar o motorista) | real | ★★★ | |
| 5.3 Perfil de carga | Twitter (leituras/s) · WhatsApp (conexões) · YouTube (banda) | real | ★★★ | um app por parâmetro de carga |
| 5.4 Capacity planning | checkout de e-commerce na Black Friday | real | ★★★ | |
| 5.5 Estimativas de guardanapo | YouTube (armazenamento e banda) · encurtador · armazenamento de arquivos (tráfego de fundo) | real | ★★★ | todo número com pico e fundo |
| 5.6 Leitura vs escrita | Twitter (o caso clássico do fan-out) · encurtador (10:1) | real | ★★★ | |
| 5.7 Custo é requisito | startup pequena na nuvem vs servidor próprio | sim | ★★ | |

### Módulo 6 — Desempenho

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 6.1 Throughput e latência | Pix (quantas por segundo vs quanto demora cada uma) | real | ★★ | |
| 6.2 Percentis | tempo de abertura do app do iFood | real | ★★ | o aluno mede o p95 no clone |
| 6.3 Gargalos | clone sob teste de carga · busca com LIKE multiplicada pelo tráfego | real (clone) | ★★★ | halo de gargalo que se move |
| 6.4 Vertical vs horizontal | crescimento do Instagram nos primeiros anos | real | ★★ | |
| 6.5 Balanceador e stateless | qualquer app grande com várias instâncias | real | ★★ | |
| 6.6 Cache | perfil de celebridade no Instagram · vitrine de e-commerce (laboratório de cache-aside) | real | ★★★ | |
| 6.7 CDN | Netflix / YouTube | real | ★★★ | |
| 6.8 Trabalho assíncrono | e-mail de confirmação de pedido · relatório em PDF · transcodificação no YouTube | real | ★★★ | quem consome é idempotente (7.5) |
| 6.9 Anti-padrões | painel administrativo lento de um sistema interno | sim | ★★ | um anti-padrão por cena |

### Módulo 7 — Confiabilidade e operação

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 7.1 Falha vs defeito | Therac-25 · Ariane 5 · míssil Patriot | real | ★★★ | números refeitos das investigações públicas |
| 7.2 Redundância e failover | banco com réplica no clone · Ariane 5 (dois sistemas iguais caindo juntos) | real (clone) · real | ★★ | modo comum |
| 7.3 Disponibilidade e SLA | página de status de um serviço de nuvem | real | ★★★ | |
| 7.4 Degradação, retry, circuit breaker | Netflix (recomendação some, vídeo continua) · marketplace com nota fiscal (cascata de timeouts) | real | ★★★ | |
| 7.5 Idempotência *(era 12.3)* | botão "pagar" apertado três vezes (chave de idempotência do Stripe) · webhook do Pix que chega duas vezes | real | ★★★ | |
| 7.6 Observabilidade | logs e métricas do clone · Therac-25 (mensagem críptica) | real (clone) · real | ★★★ | |
| 7.7 Deploy sem parar | lançamento gradual de recurso em app grande | real | ★★ | |
| 7.8 Chaos engineering | Netflix (Chaos Monkey) | real | ★★★ | |

### Módulo 8 — Modelos de dados

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 8.1 Relacional vs documento | perfil do LinkedIn (currículo como documento) · catálogo com atributos variados (JSONB) | real | ★★★ | exemplo do próprio DDIA |
| 8.2 Chave-valor, wide-column, grafos e busca | sessão (chave-valor) · "pessoas que você talvez conheça" (grafo) · busca do Mercado Livre (escada da busca) · venda de ingressos (degrau de escala) | real | ★★★ | |
| 8.3 Dados no disco | app que grava eventos muito rápido (métricas) | sim | ★★ | |
| 8.4 OLTP vs análise | iFood: pedido (operação) vs relatório do restaurante (análise) | real | ★★★ | |
| 8.5 Escolher um banco | armazenamento de arquivos · YouTube · encurtador (o mesmo critério, três respostas) | real | ★★ | decidir por números |

### Módulo 9 — Evolução

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 9.1 Manutenibilidade | sistema interno de uma empresa que ninguém quer tocar | sim | ★★ | |
| 9.2 Formatos e compatibilidade | app antigo no celular falando com a API nova · Ariane 5 (componente velho, faixa de entrada nova) | real | ★★★ | |
| 9.3 Dívida técnica e legado | sistema bancário antigo convivendo com o app novo | real | ★★ | |
| 9.4 Monólito → microsserviços | Shopify (monólito modular) vs Netflix (microsserviços) · Prime Video (um componente com a granularidade errada, na versão precisa) | real | ★★★ | |

### Módulo 10 — Domínio e fronteiras

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 10.1 Subdomínios | iFood: pedido (core), pagamento (genérico), cadastro de restaurante (suporte) | real | ★★★ | |
| 10.2 Bounded contexts | "pedido" para o cliente, o restaurante e o entregador | real | ★★★ | |
| 10.3 Event Storming | workshop com o fluxo do delivery | sim | ★★★ | |
| 10.4 Context map e anticorrupção | integração com um gateway de pagamento | real | ★★ | |
| 10.5 Hexagonal | troca de gateway de pagamento (principal) · banco trocável (segundo) | real (clone) | ★★★ | |

### Módulo 11 — Replicação e particionamento

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 11.1 Por que distribuir | Instagram passando de um banco só para vários | real | ★★ | |
| 11.2 Réplicas e atraso | "postei e não apareceu no meu perfil" | real | ★★★ | |
| 11.3 Síncrona vs assíncrona | banco (síncrona) vs contador de curtidas (assíncrona) | real | ★★ | |
| 11.4 Multi-líder e quórum | Google Docs offline · bancos como Cassandra no Discord | real | ★★ | |
| 11.5 Sharding | mensagens do Discord particionadas por canal · SaaS multi-tenant (tenant como chave) | real | ★★★ | |
| 11.6 Hot spots | post de celebridade (usuário-estrela genérico) · produto da Black Friday | real | ★★★ | |

### Módulo 12 — Consistência e transações distribuídas

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 12.1 Race conditions | Therac-25 (abertura) · dois compradores, último ingresso (Sympla) | real | ★★★ | |
| 12.2 Isolamento | saldo da carteira simulada · escala de plantão médico (write skew) | sim | ★★ | |
| 12.3 O que dá errado | relógios diferentes entre servidores · sincronização de arquivos (relógio do cliente) · gerador de IDs que repete no failover | sim · real | ★★ | |
| 12.4 Consistência por tipo de dado | vitrine do e-commerce (pode atrasar) vs saldo (não pode) | real | ★★★ | |
| 12.5 CAP e PACELC | WhatsApp sem rede · saldo bancário | real | ★★ | |
| 12.6 ACID vs BASE | contador de curtidas vs transferência | real | ★★ | |
| 12.7 Dual write e outbox | checkout que grava o pedido e publica "pedido criado" | real | ★★★ | nova |
| 12.8 Saga | checkout de e-commerce: compensável, pivô (pagamento), reexecutável (nota, aviso) | real | ★★★ | a viagem (voo + hotel + carro) fica como visual opcional |
| 12.9 Raft | eleição de líder num cluster de 3 nós | sim | ★★★ | simulação visual |

### Módulo 13 — Dados derivados

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 13.1 Original vs derivado | pedido (original) vs índice de busca e relatório (derivados) · sincronização de arquivos (LOCAL × REMOTO) | real | ★★★ | |
| 13.2 Fila vs log | fila de e-mails vs histórico de eventos do pedido · placar ao vivo (contraste) | real | ★★★ | |
| 13.3 Lote | "Retrospectiva" anual do Spotify · fechamento mensal de uma loja | real · sim | ★★★ | |
| 13.4 Fluxo | detecção de fraude no cartão · posição do entregador | real | ★★★ | |
| 13.5 Orientada a eventos | marketplace: "pedido criado" → "nota emitida" → entrega (o gatilho é a pré-condição) | real | ★★★ | |
| 13.6 CQRS: a escada | página de produto · painel de BI que derrubava o banco | real | ★★★ | |
| 13.7 Event sourcing | extrato bancário (o saldo é a soma dos eventos) | real | ★★★ | |

### Módulo 14 — Nuvem, custo e segurança

| Aula | Exemplo prático | Tipo | Força | Nota |
|---|---|---|---|---|
| 14.1 Mapa da nuvem | o desenho do clone traduzido em serviços de nuvem | real (clone) | ★★★ | |
| 14.2 Auto-scaling | e-commerce na Black Friday | real | ★★★ | |
| 14.3 Serverless | gerar miniatura quando uma foto é enviada · callback de transcodificação | sim · real | ★★★ | |
| 14.4 Segurança de infraestrutura | sala de espera contra robôs · ataque DDoS público · conta excluída que segue em backup, logs e cache (genérico) | real · real · genérico | ★★ | |
| 14.5 Microsserviços na prática | Uber / Netflix (gateway, descoberta) | real | ★★ | |

### Módulo 15 — Projetos de ponta a ponta (as aulas práticas grandes)

| Aula | App de referência e clone prático | Tipo | Força |
|---|---|---|---|
| 15.1 Roteiro da entrevista | qualquer app do catálogo (desenho ingênuo → problemas → correções) | real | ★★ |
| 15.2 Encurtador de URL | Bitly | real | ★★★ |
| 15.3 Feed de rede social | Twitter/X e Instagram | real | ★★★ |
| 15.4a Tempo real por difusão | placar ao vivo de um jogo | real | ★★★ |
| 15.4b Chat | WhatsApp, Discord | real | ★★★ |
| 15.5 Checkout na Black Friday | Mercado Livre, Amazon (fila de entrada + idempotência + saga) | real | ★★★ |
| 15.6 Venda de ingressos | Sympla (o app) · estrutura do caso de grandes shows (reserva em duas camadas + sala de espera) | real | ★★★ |
| 15.7 Plataforma de vídeo | YouTube · **exercício:** Google Drive / Dropbox (multipart e retomada) | real | ★★★ |
| 15.8 Rate limiter | limite de requisições da API do GitHub · o limite da API do clone, medido | real · sim | ★★★ |

### Módulo 16 — Projeto final

| Aula | Exemplo prático | Tipo | Nota |
|---|---|---|---|
| 16.1 ADR | uma decisão do projeto-espinha · o ADR que faltou (Ariane 5) | sim · real | |
| 16.2 Projeto final | o projeto-espinha do aluno (ou um app do catálogo, ou o sistema em que trabalha) | real · sim | redesenho com perfil de carga, desenho, trade-offs e ADRs |

## Fio: o projeto-espinha (G14, aplicada por recomendação; dono avalia)

Além dos apps de referência, cada aluno tem um projeto próprio que ganha uma capacidade por
módulo. Padrão para quem não tem um: **a loja do aluno**, um app de pedidos de uma loja
pequena. É uma solução simulada e verossímil, e é de propósito pequena: a régua "a que carga,
medida, isto responde?" vale para ela também.

**Escada canônica** (revisão de estrutura de 2026-12-04; esta tabela vence qualquer outra
cópia, e os READMEs dos módulos apontam para cá). Cada passo leva de 30 a 60 min, fica no
exercício da última aula do módulo e termina com **uma frase de decisão e um número**. Nos
módulos 11, 13 e 14 o passo é um plano **no papel**: a loja pequena não ganha réplica,
broker nem nuvem gerenciada só porque o módulo ensinou.

| Módulo | Aula | O projeto ganha | Número |
|---|---|---|---|
| 00 | 00.3 (a escolha é na 00.1) | o projeto escolhido: nome, uma frase, quem usa, 3 funções principais | chute do número de usuários |
| 0 | 0.5 | a primeira "arquitetura atual" (P1), com as cinco peças acesas ou apagadas; um corte de YAGNI escrito como "não entrou, e por quê" | peças mantidas |
| 1 | 1.7 | o caminho da requisição "ver produto" (DNS → TCP/TLS → HTTP → servidor → banco), com orçamento de latência | ida e volta em ms |
| 2 | 2.5 | o contrato da API do catálogo e do pedido: recursos, métodos, códigos de status, paginação por cursor, uma mudança aditiva | tamanho da página / máximo por chamada |
| 3 | 3.5 | o esquema, a transação do pedido, os índices e nenhum N+1 na página do produto | consultas por página (1–2) |
| 4 | 4.4 | login seguro de ponta a ponta: Argon2id, autorização por dono, CORS, fronteira de confiança | custo do hash / tempo por login |
| 5 | 5.7 | a ficha de números: requisitos, perfil de carga, guardanapo e custo do mês | pico em req/s e R$/mês |
| 6 | 6.9 | o orçamento de desempenho: p95, gargalo, cache-aside na vitrine, e-mail por fila e worker (consumidor idempotente) | p95 antes/depois |
| 7 | 7.8 | aguenta uma falha e prova: SLO, retry com backoff, chave de idempotência no checkout e no webhook, trace, deploy com rollback | SLO / orçamento de erro |
| 8 | 8.5 | a decisão de dados pela árvore, mais a busca no degrau da busca de texto do próprio banco (degrau 2 da escada da 8.2; o LIKE é o degrau 1) | volume que faria subir ao degrau 3 |
| 9 | 9.4 | monólito modular com fronteiras verificadas, registro de dívida, uma mudança de esquema por expandir e contrair | violações de fronteira = 0 |
| 10 | 10.5 | subdomínios e mapa de contextos; porta do pagamento com Fake + Real | número de contextos |
| 11 | 11.6 (no papel) | réplica para as leituras de exibição, leituras de decisão no primário, plano de partição por loja | atraso tolerado |
| 12 | 12.9 (com a frase de entrada) | estoque sem venda dupla (escrita condicional), outbox no checkout, saga com o pagamento como pivô | máximo de compradores simultâneos testado |
| 13 | 13.7 (no papel) | a linha do tempo do pedido: log de transições, uma projeção (CQRS, degrau 2), consumidor idempotente; relatório em lote opcional | eventos por pedido / atraso da projeção |
| 14 | 14.5 (no papel) | o desenho em serviços de nuvem com custo, auto-scaling (mínimo, máximo, alvo), segurança de infraestrutura e a decisão módulo × serviço | R$/mês no pico |
| 15 | 15.8 | rate limiter medido: 429 + `Retry-After` provados por teste, limite somado entre instâncias (o status do pedido ao vivo por SSE é extensão opcional no exercício da 15.4a) | limite por cliente por janela |
| 16 | 16.2 | ADRs (com premissa e gatilho de revisão) e o redesenho completo pelo roteiro da 15.1, com o checklist dos fios e "não entrou, e por quê" | um número por peça |

## Lacunas e próximos passos

- Conteúdo sem bom app real (usa solução simulada): 0.5, 1.2, 5.7, 6.9, 8.3, 9.1, 10.3,
  12.2, 12.3, 12.9, 14.3, 16.1.
- Ainda não pesquisado: quais vídeos de "clone de X" no YouTube existem para cada app e o
  que cada um cobre. Isso é o próximo passo, antes de escrever as aulas práticas.
- Fatos públicos sobre a arquitetura de cada app (blogs de engenharia, palestras) entram
  quando a aula for escrita, com fonte, e só o que é público.
