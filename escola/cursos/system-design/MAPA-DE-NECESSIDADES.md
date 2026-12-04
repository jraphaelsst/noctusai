# Mapa de necessidades — esqueleto, aula por aula

> v0, 2026-12-04. **Esqueleto simples** (pedido do dono): o que cada aula precisa. O
> conteúdo do especialista (Renato Augusto) confirma ou muda este mapa depois; livros e
> documentação preenchem só o que ele não cobrir (`../../METODOLOGIA.md` §4).
> Base: [`GRADE.md`](GRADE.md) v1 (102 aulas), [`APLICACOES-DE-REFERENCIA.md`](APLICACOES-DE-REFERENCIA.md)
> e `../../../system-design/01-knowledge/`.

**Legenda.** *Da prática* = o que procurar nos vídeos dele. *Já temos*: S1 = DDIA cap. 1
(seção) · S2 K1–K9 · S3-P1 §2/§3 #n (fase 1/2) · S3-P2 §n (aula 05) · I1-/I2-xx =
insights · Gn = lacunas. Célula começando com `—` = sem cobertura. *Prioridade* = quanto
a aula depende da experiência do especialista (alta) ou só de livro (baixa). Os bancos de
insights usam a numeração antiga dos módulos; aqui já está na v1.

## Módulo 00 — Antes de começar

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 00.1 Como o curso funciona | níveis, teste, prova de nível | como usar um roteiro denso? | mapa de metrô do curso | a própria escola | I1-02, I1-13, I2-79 | baixa |
| 00.2 Estudar sem travar | pular e voltar; fazer; docs; IA tutor | como ele estudou ao travar? | ciclo fazer→quebrar→consertar | aluno com IA tutora | I1-01–I1-10, I1-92 | alta |
| 00.3 Os papéis | dev × arq. software × arq. soluções | dia a dia e mercado de cada papel? | LLD × HLD lado a lado | e-commerce (mapa de serviços) | S3-P2 §1; I2-01–I2-07; G23 | alta |

## Módulo 0 — Como pensar em sistemas

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 0.1 O que é system design | 5 peças; falha, cresce, muda | cópia de big tech que deu errado? | 5 peças montando o app | iFood | S1 "The frame"; S2 K1, K4, K8; I2-38 | média |
| 0.2 Sistema de dados | ciclo do dado; original × derivado | fluxo de dados como o problema real? | rio com afluentes | iFood · Instagram | S2 K1, K9; I2-30 | média |
| 0.3 Arquitetura é comportamento | crescer, falhar, pressão, evoluir | pico real que ele enfrentou? | mesmo desenho, 4 situações | iFood domingo · Pix fora | S1 "Three concerns"; S2 K2; I2-06 | média |
| 0.4 Trade-off | ganho × custo; "baseado em quê?" | escolha que trocou uma dor por outra? | balança | Twitter · WhatsApp | S2 K6, K7; I2-47, I2-58 | alta |
| 0.5 KISS e YAGNI | over-engineering; carga real | pior over-engineering que viu? | portão antes do muro | clínica pequena (sim) | I1-56, I1-62, I1-63, I2-10, I2-31 | alta |

## Módulo 1 — Computador e rede

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 1.1 Memória e processador | RAM × disco; ordens de grandeza | ganho por mover dado à memória? | escada de latências | Google Search · CSV (sim) | S3-P1 §2 #1–3; I1-17, I1-20 | baixa |
| 1.2 Processos e threads | processo, thread, limite de conexões | conexões esgotadas em produção? | SO como porteiro | servidor local (sim) | S3-P1 §2 #2–4; I1-18, I1-21; G5 | média |
| 1.3 Concorrência × paralelismo | alternar × simultâneo; laço de eventos | bug de concorrência real? | 1 cozinheiro × vários | WhatsApp | S3-P1 §3 #8c; I1-22 | média |
| 1.4 Cliente e servidor | papéis; não confiar no cliente | validação só no front que falhou? | caminho da curtida | Instagram | S3-P1 §2 #11; I1-26 | média |
| 1.5 IP, DNS, TCP, UDP | endereço, DNS, TCP × UDP, QUIC | como avalia "o que acontece no Enter"? | envelope, lista telefônica | youtube.com · chamada | S3-P1 §2 #11; I1-31, I1-33, I1-45 | baixa |
| 1.6 HTTP | métodos, status, cabeçalhos, cache | GET × POST em entrevista? | requisição como formulário | API de vídeos | S3-P1 §2 #13; I1-32, I1-39, I1-110 | média |
| 1.7 Latência é física | ida e volta; banda ≠ latência | tela lenta que era viagem? | mapa SP→EUA | Netflix/YouTube no Brasil | S1 "Describing performance"; I1-20 | média |

## Módulo 2 — APIs

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 2.1 API como contrato | fronteira; comportamento visível | integração quebrada por mudança? | porta com contrato | Stripe / Mercado Pago | S3-P1 §2 #13; G1 | média |
| 2.2 REST na prática | recursos, métodos, status, HATEOAS | erros de modelagem comuns? | substantivos × verbos | clone de Twitter | I1-39, I1-40, I1-111 | média |
| 2.3 Paginação | limite; offset × cursor | endpoint "lista tudo" que caiu? | lista cortada em páginas | Instagram · Mercado Livre | I1-41, I1-42 | média |
| 2.4 Versionamento | compatível × incompatível; v1 ao lado de v2 | quanto tempo mantém v1? | v1 e v2 lado a lado | Stripe | I1-43 | média |
| 2.5 REST, gRPC, GraphQL | estilo pelo problema | onde usou gRPC/GraphQL de fato? | 3 jeitos de pedir | GitHub | I1-44 | média |

## Módulo 3 — Dados básicos

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 3.1 Onde mora o estado | guardado, calculado, temporário | sessão em memória ao escalar? | "se sumir, o que se perde?" | carrinho do Mercado Livre | S1 "The frame"; I1-78, I1-79 | média |
| 3.2 Relacional e SQL | chaves, cardinalidade, JOIN | sintomas de quem só usa ORM? | tabelas ligadas | pedidos do iFood | S3-P1 §2 #9; I1-28, I1-46, I1-47 | média |
| 3.3 Transações e ACID | commit/rollback; cada letra | dinheiro duplicado por transação? | caixa com 4 cartões | Pix | I1-23, I1-48; S3-P2 §8 | média |
| 3.4 Índices | árvore B; custo na escrita | consulta lenta resolvida? | índice de livro | busca por @ | S3-P1 §3 #8d; I1-52 | média |
| 3.5 N+1 | consultas crescendo com a lista | N+1 achado em produção? | log de consultas crescendo | clone de Instagram | I1-24, I1-53 | média |

## Módulo 4 — Segurança básica

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 4.1 Autenticação × autorização | 401 × 403; BOLA | vazamento por checar só login? | crachá × chave | Google Drive | S3-P1 §2 #12; I1-36 | média |
| 4.2 HTTPS e TLS | sigilo, integridade, identidade | sistema sem HTTPS que viu? | envelope × postal | app de banco | I1-34 | baixa |
| 4.3 Senhas, sessões, tokens | Argon2id; sessão × JWT; OAuth | base em MD5 encontrada? | moedor com sal | "Entrar com Google" | I1-35 | média |
| 4.4 CORS | origem; preflight; protege o usuário | conserto errado mais comum? | porteiro do navegador | front do clone | I1-37, I1-111, I2-69 | média |

## Módulo 5 — Requisitos e estimativas

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 5.1 Perguntas primeiro | clarificar antes de desenhar | perguntas do 1º dia com cliente? | checklist antes do quadro | Uber | S2 K4; I2-71, I2-74; G22 | alta |
| 5.2 RF × RNF | o que faz × como se comporta | "tem que ser rápido" em número? | duas colunas | Uber | S1 "Requirements vocabulary"; I2-01 | média |
| 5.3 Escalar o quê? | parâmetros de carga | escalou a coisa errada? | 4 mostradores | Twitter · WhatsApp · YouTube | S1 "Describing load"; S2 K3 | média |
| 5.4 Capacity planning | RPS, utilização, saturação, instâncias | Black Friday real com números? | copo enchendo | checkout Black Friday | S3-P2 §3 #1; I2-41–I2-44 | alta |
| 5.5 Guardanapo | contas rápidas; ordens de grandeza | estimativa que errou feio? | guardanapo | armazenamento do YouTube | S3-P2 §4; I2-74 | alta |
| 5.6 Leitura × escrita | fan-out; celebridades | leitura ≫ escrita, como resolveu? | carteiro × correio | Twitter | S1 "Describing load"; S2 K3 | média |
| 5.7 Custo é requisito | nuvem × próprio; elástico × fixo | conta de nuvem que explodiu? | duas curvas de custo | startup (sim) | I1-90, I2-45; G3, G16 | alta |

## Módulo 6 — Desempenho

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 6.1 Throughput × latência | vazão × demora; taxa de erro | vazão boa com erros? | estrada: faixas × velocidade | Pix | S1 "Describing performance"; S2 K5; I2-43 | baixa |
| 6.2 Percentis | p50/p95/p99; cauda | média boa, cliente reclamando? | histograma com cauda | app do iFood | S1 "Describing performance"; S2 K5 | média |
| 6.3 Gargalos | recurso que satura primeiro | escalou o app e o banco caiu? | ampulheta | clone sob carga | S3-P2 §3 #1–2; I2-44, I2-48 | alta |
| 6.4 Vertical × horizontal | máquina maior × mais máquinas | quando a maior foi certa? | prédio alto × vários | Instagram | S1 "Coping with load"; I2-48 | média |
| 6.5 Balanceador e stateless | distribuir; estado fora | sessão presa quebrando login? | recepcionista | app com várias instâncias | S3-P2 §3 #2; I2-46 | média |
| 6.6 Cache | cache-aside, TTL, invalidação | cache dando errado em produção? | sem cache × cache-aside | perfil de celebridade | S3-P1 §3 #8; I1-78, I1-79 | alta |
| 6.7 CDN | borda; estáticos | CDN servindo versão velha? | pontos de borda no mapa | Netflix / YouTube | S3-P1 §3 #8e; I1-85 | baixa |
| 6.8 Trabalho assíncrono | fila, worker, 202 | checkout síncrono que travou? | espera × recibo | e-mail de pedido | S3-P1 §3 #8b; I1-80–I1-84 | alta |
| 6.9 Anti-padrões | Busy DB, Chatty I/O, Retry Storm… | qual ele mais encontra? | uma cena por anti-padrão | painel lento (sim) | S3-P2 §3 #2; I2-49, I2-50; G17 | alta |

## Módulo 7 — Confiabilidade e operação

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 7.1 Falha × defeito | hardware, software, humano | pior incidente que viveu? | 3 tipos de raio | quedas públicas | S1 "Reliability" | média |
| 7.2 Redundância e failover | réplica promovida; geográfica | failover que não funcionou? | data center pegando fogo | réplica no clone | S3-P2 §3 #4; I2-63, I2-65 | alta |
| 7.3 Noves e SLA | % em minutos; SLO | SLA com multa? | tabela de noves | página de status | S3-P2 §3 #4, §8; I2-61 | média |
| 7.4 Degradação, retry, disjuntor | backoff; circuit breaker | tempestade de retries vivida? | disjuntor de casa | Netflix | S3-P2 §3 #2, #4; I2-66; G18 | alta |
| 7.5 Observabilidade | logs, métricas, tracing | incidente achado por tracing? | trace como linha do tempo | clone | S3-P2 §3 #4; I2-68; G19 | alta |
| 7.6 Deploy sem parar | CI/CD, canário, rollback | deploy que derrubou produção? | trocar pneu andando | lançamento gradual | S3-P1 §3 #10; I1-88, I1-93, I2-64; G4 | alta |
| 7.7 Chaos engineering | quebrar de propósito | já fez? por onde começar? | macaco desligando servidores | Chaos Monkey | S1 "Reliability"; I2-67 | média |

## Módulo 8 — Modelos de dados

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 8.1 Relacional × documento | localidade; joins; esquema | Mongo por moda, arrependimento? | ficha única × tabelas | LinkedIn | I1-50, I2-36 | média |
| 8.2 KV, grafo, busca | problema de cada tipo | Redis, Elasticsearch na prática? | 4 gavetas | sessão · PYMK · busca | S3-P1 §3 #1; I1-50; G10 | média |
| 8.3 Dados no disco | log, árvore B × LSM | motor pesou na escolha? | caderno × fichário | métricas (sim) | — (S2 só nomeia) | baixa |
| 8.4 OLTP × análise | operacional × analítico | relatório derrubou produção? | caixa × contador | iFood | S2 K9 (de passagem) | média |
| 8.5 Escolher um banco | consistência e acesso | critérios dele? | árvore de decisão | 3 apps do catálogo | I2-33, I2-36, I2-56 | alta |

## Módulo 9 — Evolução

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 9.1 Manutenibilidade | operar, simplificar, evoluir | sistema que ninguém toca? | quadro de luz bagunçado | sistema interno (sim) | S1 "Maintainability"; I1-57 | média |
| 9.2 Formatos e compatibilidade | compat. para trás/frente | app antigo quebrado? | duas versões convivendo | app antigo × API nova | I1-38, I1-43 | média |
| 9.3 Dívida e legado | dívida registrada; refatorar | dívida que virou bug? | juros compostos | banco antigo + app novo | S3-P1 §3 #7; I1-71–I1-73; G9 | alta |
| 9.4 Monólito → microsserviços | modular primeiro; extrair | volta ao monólito? | caixa → divisórias → caixas | Shopify × Netflix | S3-P2 §2 #3–4; I2-31–I2-35; G14 | alta |

## Módulo 10 — Domínio e fronteiras

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 10.1 Subdomínios | core, suporte, genérico | como achou o core num cliente? | ilhas de tamanhos diferentes | iFood | S3-P2 §2 #1; I2-10–I2-12 | alta |
| 10.2 Bounded contexts | mesma palavra, sentidos diferentes | o caso do "limite"? | "pedido" em 3 salas | iFood | I2-13; G11 | alta |
| 10.3 Event Storming | eventos, comandos, políticas | como conduz o workshop? | parede de post-its | delivery (sim) | S3-P2 §2 #1a; I2-15, I2-16, I2-19; G12 | alta |
| 10.4 Context map e ACL | relações; anticorrupção | gateway contaminando o domínio? | tradutor na fronteira | gateway de pagamento | I2-14, I2-20 | alta |
| 10.5 Limpa e hexagonal | dependência para dentro | já trocou banco graças a isso? | hexágono com adaptadores | clone com banco trocável | S3-P2 §2 #2; I2-24–I2-29; G13 | média |

## Módulo 11 — Replicação e particionamento

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 11.1 Por que distribuir | quando 1 máquina não basta | até onde vai 1 Postgres? | máquina saturada → várias | Instagram | I2-48, I2-51 | alta |
| 11.2 Réplicas e atraso | primária + réplicas; atraso | bug "postei e sumiu"? | réplicas com relógio | perfil do Instagram | S3-P2 §3 #2; I2-52, I2-54 | média |
| 11.3 Síncrona × assíncrona | durabilidade × latência | dado perdido no failover? | carta registrada × simples | banco × curtidas | I2-55 | baixa |
| 11.4 Multi-líder e quórum | conflitos; quórum | operou Cassandra? | votação | Google Docs · Discord | — (S2 só nomeia) | baixa |
| 11.5 Sharding | chave de partição | chave escolhida errado? | arquivo por letra | Discord | I2-51 | média |
| 11.6 Hot spots | chave quente; rebalancear | partição derrubada na BF? | um caixa com fila | celebridade · BF | S1 "Describing load" (de passagem) | média |

## Módulo 12 — Consistência e transações

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 12.1 Race conditions | atualização perdida; travas | último ingresso vendido 2×? | duas mãos, um ingresso | Sympla | — (I1-22 só a base) | alta |
| 12.2 Isolamento | níveis e anomalias | isolamento padrão dele? | escada de níveis | carteira (sim) | — | média |
| 12.3 Idempotência | chave de idempotência | cobrança duplicada real? | botão "pagar" 3× | Stripe | S3-P2 §3 #3; I2-59 | alta |
| 12.4 O que dá errado | rede, relógios, pausas | bug de relógio entre servidores? | relógios descompassados | relógios (sim) | — | média |
| 12.5 Consistência por dado | forte, fraca, eventual | como classifica os dados? | vitrine × saldo | e-commerce × saldo | S3-P2 §3 #3; I2-52, I2-53 | alta |
| 12.6 CAP e PACELC | versão precisa | o erro do "2 de 3"? | rede partida | WhatsApp sem rede | S3-P2 §8; I2-57 | média |
| 12.7 ACID × BASE | o que cada um promete | BASE como escolha certa? | balança | curtidas × transferência | I1-23, I2-60 | baixa |
| 12.8 Saga | compensação; outbox | saga que doeu? | viagem com "desfazer" | voo + hotel + carro | S3-P2 §2 #4 (nomeada); I2-05 | alta |
| 12.9 Raft | líder, maioria, log | onde aparece (etcd)? | eleição de 3 nós | cluster (sim) | — (S2 só nomeia) | baixa |

## Módulo 13 — Dados derivados

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 13.1 Original × derivado | fonte da verdade; projeções | derivado tratado como fonte? | rio e reservatórios | pedido × relatório | S2 K9 | média |
| 13.2 Fila × log | apagar × reter e reler | RabbitMQ × Kafka na vida real? | esteira × livro-razão | e-mails × histórico | I1-83, I1-84 | alta |
| 13.3 Lote | processar depois, em volume | job noturno que estourou? | caminhão | Retrospectiva do Spotify | — (S2 só nomeia) | baixa |
| 13.4 Fluxo | tempo real; janelas | antifraude que viu de perto? | esteira contínua | fraude · entregador | — (S2 só nomeia) | média |
| 13.5 Orientada a eventos | pub/sub; custo | eventos que viraram espaguete? | alto-falante | "pedido criado" | S3-P2 §2 #5; I2-16–I2-18 | alta |
| 13.6 Event sourcing e CQRS | eventos como fonte; CQRS real | custo do event sourcing? | extrato bancário | extrato | S3-P2 §2 #5, §8; I2-21, I2-58 | alta |

## Módulo 14 — Nuvem, custo e segurança

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 14.1 Mapa da nuvem | serviços e equivalências | gerenciado × auto-hospedado? | caixas viram serviços | clone na nuvem | S3-P1 §3 #9; I1-90–I1-92; G3 | alta |
| 14.2 Auto-scaling | mínimo, pico, margem | auto-scaling que atrasou? | sanfona de servidores | Black Friday | I2-45; G16 | alta |
| 14.3 Serverless | funções sob demanda | quando a conta assustou? | luz com sensor | miniatura de foto (sim) | S3-P2 §2 #6; G21 | média |
| 14.4 Segurança de infra | rede privada, WAF, DDoS | incidente que acompanhou? | castelo com muralhas | DDoS conhecido | S3-P2 §3 #5; I2-69; G20 | alta |
| 14.5 Microsserviços na prática | gateway, descoberta | custos que ninguém conta? | portaria + lista telefônica | Uber / Netflix | S3-P2 §2 #4; I2-34–I2-40; G15 | alta |

## Módulo 15 — Projetos de ponta a ponta

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 15.1 Roteiro da entrevista | etapas e rubrica | o que ele avalia? | trilha de 6 etapas | qualquer app | S3-P2 §4; I2-73–I2-77; G22 | alta |
| 15.2 Encurtador de URL | IDs, leitura pesada, cache | como resolveria? | fluxo encurtar/redirecionar | Bitly | — (só listado no S3) | média |
| 15.3 Feed | fan-out híbrido | feed que construiu? | fan-out | Twitter · Instagram | S1 "Describing load"; S2 K3 | alta |
| 15.4 Chat | WebSocket, entrega, ordem | tempo real que fez? | tiques de entrega | WhatsApp · Discord | — (só listado no S3) | alta |
| 15.5 Checkout Black Friday | capacidade + fila + idempotência | BF vivida por dentro? | fila de entrada | Mercado Livre | I1-81, I2-42, I2-59 | alta |
| 15.6 Ingressos | concorrência extrema; reserva | como seguraria o pico? | sala de espera | Sympla | — (só "reserva de hotel" no S3) | alta |
| 15.7 Vídeo | upload × reprodução; CDN | a resolução do YouTube? | duas esteiras | YouTube | S3-P2 §4; I2-74 | alta |
| 15.8 Rate limiter | balde de fichas; 429 | limite que salvou o sistema? | balde de fichas | API do GitHub | — (só nomeado) | média |

## Módulo 16 — Projeto final

| Aula | Conceito | Da prática | Visual | Exemplo real | Já temos | Prioridade |
|---|---|---|---|---|---|---|
| 16.1 ADR | contexto, opções, custo, dívida | ele registra decisões? | ficha de ADR | decisão do projeto (sim) | S2 (registro de trade-off); I1-72, I2-03 | média |
| 16.2 Projeto final | redesenho completo | como revisa um desenho? | desenho em camadas | app à escolha | I2-03, I2-71, I2-76 | alta |

---

## 1 · Lacunas

**102 aulas; 12 sem cobertura**, por prioridade:

- **alta:** 15.4 chat · 15.6 ingressos · 12.1 race conditions
- **média:** 12.4 o que dá errado · 13.4 fluxo · 15.8 rate limiter · 15.2 encurtador · 12.2 isolamento
- **baixa:** 8.3 disco · 11.4 multi-líder/quórum · 13.3 lote · 12.9 Raft

**Cobertura fina em aula alta** (um insight ou só o nome): 12.8 saga · 12.3 idempotência ·
7.4 retry/disjuntor · 7.5 observabilidade · 6.6 cache · 14.4 segurança de infra · 15.3
feed · 13.2 fila × log · 14.2 auto-scaling · 7.2 failover · 11.1 por que distribuir · 5.5
guardanapo.

## 2 · Termos de busca no canal (pt-BR)

| Módulo | Termos |
|---|---|
| 00 | como estudar programação · roadmap · carreira · júnior pleno sênior · arquiteto de software · arquiteto de soluções · certificação AWS |
| 0 | system design · arquitetura de software · trade-off · over-engineering · KISS · YAGNI · DDIA |
| 1 | como o computador funciona · processo e thread · concorrência e paralelismo · como a internet funciona · DNS · TCP UDP · HTTP |
| 2 | API REST · HATEOAS · status code · GET vs POST · paginação · versionamento · gRPC · GraphQL |
| 3 | banco relacional · SQL · ACID · transação · índice · N+1 · ORM |
| 4 | autenticação e autorização · JWT · sessão · OAuth · hash de senha · HTTPS · CORS |
| 5 | requisitos não funcionais · capacity planning · estimativa · RPS · Black Friday · custo de nuvem |
| 6 | performance · escalabilidade · load balancer · nginx · cache · Redis · CDN · fila · assíncrono · RabbitMQ · anti-patterns |
| 7 | alta disponibilidade · SLA · failover · resiliência · circuit breaker · retry · observabilidade · monitoramento · deploy · CI/CD · Docker · chaos engineering |
| 8 | NoSQL · MongoDB · tipos de banco · Elasticsearch · qual banco escolher |
| 9 | dívida técnica · legado · refatoração · monólito modular · microsserviços · "microsserviços, não caia nessa" |
| 10 | DDD · bounded context · linguagem ubíqua · Event Storming · anticorrupção · arquitetura limpa · hexagonal |
| 11 | replicação · réplica de leitura · sharding · particionamento |
| 12 | consistência · teorema CAP · ACID vs BASE · idempotência · race condition · lock · saga · transação distribuída |
| 13 | event-driven · mensageria · Kafka · pub/sub · event sourcing · CQRS · streaming · batch |
| 14 | AWS · Solutions Architect · auto scaling · serverless · Lambda · API gateway · WAF · DDoS · VPC |
| 15 | entrevista system design · design do YouTube · encurtador de URL · chat · feed · rate limiter · pagamentos · ByteByteGo |
| 16 | ADR · registro de decisão · diagrama de arquitetura · C4 |

## 3 · Aulas já escritas (módulos 0–4): o que ganhariam

- **Módulo 0:** já usa os insights dele no "Da prática"; ganharia **histórias concretas**.
- **Módulos 1–4:** núcleo vindo de RFC, OWASP, MDN e livros; ele aparece só como "o que
  cai em entrevista". Ganhariam casos reais (conexões esgotadas, N+1 em produção, MD5,
  CORS mal configurado).
- **"Da prática" que hoje é nosso, não dele** (primeiros a trocar): 1.7, 2.1, 2.3, 2.4,
  3.4, 4.1, 4.2 e metade da 3.3.
