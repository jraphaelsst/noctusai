# Módulo 7 — Confiabilidade e operação

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 2 · Sistemas que aguentam |
| Objetivo do módulo | Ao final, o aluno projeta um sistema que cai sem levar tudo junto e prova isso com dados: separa defeito de falha, tira os pontos únicos de falha sem cair no modo comum, mede a disponibilidade com SLO e orçamento de erro, contém a cascata (timeout, retry com backoff e jitter, disjuntor, plano B), repete sem duplicar efeito (idempotência), observa o sistema (métricas, logs, traces), entrega sem parar (rollout gradual e rollback) e quebra de propósito para confiar na recuperação. |
| Pré-requisito | Módulo 6 (desempenho: percentis, balanceador, fila e worker, anti-padrões); Módulo 3 (transações) e Módulo 2 (métodos HTTP) para a 7.5 |
| Aulas | 8 (a idempotência entrou como 7.5, vinda da antiga 12.3; mudança G4 da grade) |
| Duração total de narração | ≈ 87,5 min de roteiro (soma das fichas: 1.865 + 2.162 + 1.918 + 2.026 + 1.946 + 1.863 + 1.920 + 1.615 = 15.315 palavras a ~175 palavras/min, com a seção narrada "Aprofundando" e o "Com a IA" como demonstração), mais as pausas de interação; sem teto por aula (decisão do dono, 2026-12-15); era ≈ 79,7 min antes do "Com a IA" como demonstração, ≈ 40,0 min antes do "Aprofundando" narrado, e ≈ 29,5 min antes da revisão de conteúdo de 2026-12-05 |
| Aplicações de referência | Ariane 5 · Therac-25 · Patriot (7.1) · réplica do banco no clone e Ariane 5 (7.2) · página de status e contrato com SLA (7.3) · Netflix e marketplace com nota fiscal (7.4) · Stripe e webhook do Pix (7.5) · clone e Therac-25 (7.6) · lojas de aplicativo com lançamento em fases (7.7) · Netflix Chaos Monkey (7.8) — ver `../APLICACOES-DE-REFERENCIA.md`; onde ele difere do mapa v2, vale o mapa v2 |
| Fontes principais | E1 (canal no YouTube, ids abaixo) como primeira fonte · DDIA cap. 1 "Reliability" (S1) · Google, *Site Reliability Engineering* (caps. 1, 3, 4, 6, 8, 22) · AWS Builders' Library (timeouts, retries, jitter) · Nygard, *Release It!* · relatório Lions (Ariane 5, 1996) · Leveson e Turner (Therac-25, 1993) · GAO/IMTEC-92-26 (Patriot) · Stripe (requisições idempotentes) · RFC 9110 §9.2.2 · rascunho IETF `Idempotency-Key` · API Pix do Banco Central · OpenTelemetry e W3C Trace Context · *Accelerate* (DORA) · *Principles of Chaos Engineering* · S3 insights I2-59, I2-61 a I2-68, I1-88, I1-93 |
| Fontes do especialista (E1) | `E1:V30` (ARIANE) · `E1:V22` (THERAC) · `E1:V35` (FLOAT) · `E1:V13` (LB) · `E1:V32` (1M) · `E1:V12` (PLACAR) · `E1:V31` (SOLUC) · `E1:V21` (EDA) · `E1:V53` (ISP, só o gancho do webhook do Pix) · `E1:V07` (DUAL) · `E1:V01` (SAGA, só como furo citado) · `E1:V25` (LIVROS) · `E1:V08` (ESTUDO) |
| Fio condutor | o quadro "arquitetura atual" do clone, que ganha uma defesa por aula (réplica, segunda região, SLO, disjuntor e fila, chave de idempotência, painel e trace, esteira de deploy) até a 7.8 tentar derrubá-lo de propósito |
| Fios entre módulos | a 7.5 **define** os termos do fio aberto na 6.8, "todo padrão assíncrono termina com 'e quem consome é idempotente'" (chave de idempotência, consumidor idempotente; já anunciado na 7.4); reforça "decidir com números" (7.3: noves em minutos, dependências em série; 7.4: 3 × 3 × 3 = 27); **projeto-espinha** (G14): a 7.8 fecha com a capacidade "o projeto aguenta uma queda e prova com dados" |
| Próximo módulo | 8 · Modelos de dados e armazenamento |
| Status | roteiros v0 das 8 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [7.1](aula-7.1-falha-vs-defeito/roteiro.md) | Falha vs defeito: falhas vão acontecer | defeito → erro → falha; hardware, software e humano, e o tratamento de cada um; condição de corrida do Therac (teste em paralelo) | ~10,7 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [7.2](aula-7.2-redundancia-e-failover/roteiro.md) | Redundância e failover | réplica promovida, segunda região por DNS, folga N+1, cérebro dividido, checagem de saúde rasa, e a redundância que falha junto (modo comum) | ~12,4 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [7.3](aula-7.3-disponibilidade-noves-e-slas/roteiro.md) | Disponibilidade, "noves" e SLAs | noves em minutos; SLI, SLO, SLA; SLO como cláusula; orçamento de erro, velocidade de gasto e política; dependências em série | ~11,0 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [7.4](aula-7.4-degradacao-retry-e-circuit-breaker/roteiro.md) | Degradação graciosa, retry com backoff e circuit breaker | timeout, anteparo e prazo propagado; retry com backoff e jitter numa camada só; disjuntor; plano B exercitado | ~11,6 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [7.5](aula-7.5-idempotencia/roteiro.md) | Idempotência | chave de idempotência com restrição de unicidade, impressão do pedido e chave presa; consumidor idempotente e escrita condicional; teste em paralelo | ~11,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [7.6](aula-7.6-observabilidade-logs-metricas-e-tracing/roteiro.md) | Observabilidade: logs, métricas e tracing | quatro sinais de ouro (latência de sucesso × erro, idade da fila, cardinalidade), log estruturado com causa e ação, trace ligado por identificador, alerta com o que fazer | ~10,6 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [7.7](aula-7.7-deploy-sem-parar-o-sistema/roteiro.md) | Deploy sem parar o sistema | construir uma vez; rolling, blue-green, canário, feature flag; modo comum no deploy e a conta do canário; expandir e contrair; configuração é deploy; rollback | ~11,0 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [7.8](aula-7.8-chaos-engineering/roteiro.md) | Chaos engineering | experimento com hipótese, raio de impacto e condição de parada; falha cinza; backup restaurado com RTO e RPO; projeto-espinha | ~9,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Numeração final (mudança G4)

| Antes (GRADE v1) | Agora |
|---|---|
| 7.1–7.4 | 7.1–7.4 (sem mudança) |
| 12.3 Idempotência | **7.5 Idempotência** |
| 7.5 Observabilidade | 7.6 |
| 7.6 Deploy sem parar | 7.7 |
| 7.7 Chaos engineering | 7.8 |

## Termos que o módulo introduz

defeito · erro · falha · tolerância a defeitos · defeito sistemático · estouro (*overflow*) ·
exceção · ponto único de falha (SPOF) · redundância · failover · checagem de saúde ·
réplica · promoção · redundância geográfica · TTL do DNS · falha de modo comum ·
disponibilidade · "noves" · SLI · SLO · SLA · orçamento de erro · dependência em série ·
falha em cascata · timeout · retry · backoff exponencial · jitter · circuit breaker
(disjuntor) · degradação graciosa · plano B (*fallback*) · idempotente · chave de
idempotência · restrição de unicidade · webhook · entrega pelo menos uma vez · consumidor
idempotente · "exatamente uma vez" · observabilidade · métrica · quatro sinais de ouro ·
saturação · profundidade da fila · log estruturado · tracing · identificador de rastreio ·
OpenTelemetry · invariante · deploy · imagem de container · CI · CD · rolling update ·
blue-green · canário · rollback · expandir e contrair · feature flag · chaos engineering ·
Chaos Monkey · estado normal · hipótese · raio de impacto · condição de parada · game day.
Acrescentados na revisão de conteúdo de 2026-12-05: condição de corrida (7.1) · folga N+1 ·
cérebro dividido (7.2) · velocidade de gasto (*burn rate*) · política do orçamento de erro (7.3) ·
anteparo (*bulkhead*) · prazo propagado (7.4) · impressão do pedido · escrita condicional (7.5) ·
idade da mensagem mais velha · cardinalidade (7.6) · falha cinza · tempo de recuperação (RTO) ·
ponto de recuperação (RPO) (7.8).
A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: a idempotência sai do nível 3 (antiga 12.3) e entra como **7.5**, logo depois do retry (mudança G4, decisão #5 do mapa v2): retry sem idempotência duplica efeito, e todo padrão assíncrono do nível 2 já depende dela. O restante do módulo renumera (ver tabela acima).
- 2026-12-04: a 7.5 **abre o fio** "todo padrão assíncrono termina com 'e quem consome é idempotente'" (mapa v2 §6, regra 3). A 7.4 já o anuncia no "Da prática"; os módulos 12, 13 e 15 o retomam.
- 2026-12-04: a 7.2 segue o objetivo novo G11 e traz a **ressalva obrigatória do modo comum**, tirada do relatório oficial do Ariane 5 (as duas unidades de navegação com o mesmo software; a reserva caiu ~72 ms antes), não do vídeo do especialista.
- 2026-12-04: a 7.1 troca as "quedas públicas" genéricas do mapa de aplicações pelos casos Therac-25, Ariane 5 e Patriot (mapa v2, decisão #16), com os números refeitos das investigações públicas.
- 2026-12-04: flags de precisão ensinadas (onde o vídeo simplifica, a aula dá a versão precisa e diz por quê em uma frase):
  - 7.1: Therac-25 com 6 acidentes conhecidos e 3 mortes; Patriot com registrador de **ponto fixo de 24 bits** (não float), ~0,34 s em 100 h, ~687 m, 28 mortos; Ariane 5: a política de exceção e a interface transformaram o erro em falha.
  - 7.2: failover entre data centers é por DNS ou balanceador global, não pelo balanceador do data center que caiu; banco primário exige promoção e pode perder as últimas escritas.
  - 7.3: 99,5% dá **7 min 12 s por dia** (não 18 s); o mensal de ~3 h 39 min está certo.
  - 7.5: a guarda é a restrição de unicidade no banco, não um `if`; fila e webhook entregam pelo menos uma vez; grupo de consumidores não deduplica.
  - 7.6: em arquitetura de eventos, rastrear fica mais difícil, não mais fácil; correlacionar por horário só vale dentro de um relógio.
  - 7.8: chaos engineering é experimento com hipótese, raio de impacto e condição de parada, não "derrubar ao acaso".
- 2026-12-04: "solução dele × alternativa" na 7.4: o especialista defende tirar o núcleo da comunicação entre serviços do HTTP e passar para eventos (contexto de empresa grande). A aula ensina a regra do curso: o que precisa de resposta agora vai por chamada com timeout e disjuntor; o que pode esperar vai para a fila; quem consome é idempotente.
- 2026-12-04: a 7.5 é lacuna **fina** do especialista (mapa v2 §1): o núcleo vem das fontes substitutas (Stripe, RFC 9110, rascunho IETF, API Pix); dele vêm só o gancho do webhook do Pix e os furos de outbox, placar e saga, citados sem nomear o autor na narração.
- 2026-12-04: a 7.7 não tem material do especialista (mapa v2 §1); o "Da prática" é **experiência nossa** e das pesquisas DORA, marcado como tal na narração.
- 2026-12-04: exemplos de casos reais sensíveis removidos; o curso usa exemplos genéricos (decisão do dono).
- 2026-12-04: a 7.8 fecha o módulo com o exercício do **projeto-espinha** (G14): SLO, painel e trace, uma dependência protegida, chave de idempotência, deploy e rollback de propósito e um primeiro experimento de caos.
- 2026-12-05: **revisão de conteúdo e enriquecimento** das 8 aulas (aplicada por recomendação, dono avalia): passe de precisão, 1 a 3 acréscimos de profundidade por aula, "Da prática" mais rico, testes reescritos como cenários de decisão. Narração do módulo de ≈ 29,5 para ≈ 40,0 min; nenhuma aula passa de 5,4 min.
- 2026-12-05: **bloco "Com a IA" (≈ 30 s)** em todas as 8 aulas, entre o "Da prática" e o fechamento (aplicada por recomendação, dono avalia): o que pedir à IA naquele tema e os 1 a 3 erros típicos dela que o aluno precisa pegar (engolir exceção e devolver valor padrão; retry em erro permanente, em POST sem chave e sobre o retry da biblioteca; idempotência sem unicidade no banco ou sem o tenant na chave; métrica com id como etiqueta e log com dado pessoal; migração de um passo só; script de caos sem trava de ambiente).
- 2026-12-05: fios novos entre aulas: o **modo comum** da 7.2 volta na 7.7 ("réplicas da mesma imagem não protegem contra um deploy ruim; canário e rollback protegem"); o **teste de concorrência em paralelo** nasce no Therac (7.1), volta na 7.5 e é retomado na 12.1; o **SLO como cláusula** (7.3) é a condição de parada da 7.8.
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 7.3 chama de volta a conta dos 99,5% da 5.2 (a 5.2 mantém a aritmética; a 7.3 fica com o tratamento completo do SLO); 7.4 refere à 6.9 para a tempestade de retries e a conta 3³ = 27; 7.8 nomeia RTO e RPO na narração (primeira aula que os define), e a 11.3 refere a ela.
- 2026-12-15: **revisão 2 (destrinchar antes de perguntar)** das 8 aulas (skill `escola-conteudo-e-perguntas`; aplicada por recomendação, dono avalia): mapa do assunto em 7 camadas, objetivos e `banco-de-perguntas.md` ao lado de cada roteiro (13 + 13 + 13 + 13 + 16 + 15 + 15 + 14 = 112 perguntas, com gabarito e erro típico); "Para aprofundar" A-itens em todas (7.1 A1–A4 · 7.2 A1–A7 · 7.3 A1–A4 · 7.4 A1–A6 · 7.5 A1–A5 · 7.6 A1–A6 · 7.7 A1–A6 · 7.8 A1–A4), sobretudo o *como fazer* que exercícios e testes cobravam sem ensinar (achar o tratamento que engole o erro, achar o retry embutido, ler um trace, onde ficam os segredos, backup contínuo, livro de lançamentos); teste da aula com ponteiro em cada pergunta; nenhum ponteiro para aula posterior (a resposta 2 do teste da 7.3 cobrava o canário da 7.7 e foi ajustada). Narração e objetivos das aulas sem mudança. Correção: a 7.5 não **abre** o fio do consumidor idempotente (decisão de 2026-12-04 acima); ele já aparece na 6.8 §4, e a 7.5 o aprofunda.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** em todas as 8 aulas (decisão do dono: nada de leitura fora do vídeo; a aula tem o básico e depois o aprofundamento, tudo narrado; sem teto de 6 min). Cada A-item virou uma parte `#### An` com TELA e NARRAÇÃO, antes do "Da prática"; ponteiros `→ An` mantidos; diário do aluno pergunta se o "Aprofundando" ficou claro. Palavras de narração, antes → depois: 7.1 900 → 1675 · 7.2 912 → 2022 · 7.3 862 → 1738 · 7.4 927 → 1858 · 7.5 943 → 1777 · 7.6 800 → 1671 · 7.7 839 → 1752 · 7.8 814 → 1459. Módulo de ≈ 40,0 para ≈ 79,7 min. Produção: não produzida (fase de conteúdo, sem mídia).
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o "Com a IA" virou demonstração** em todas as 8 aulas (decisão do dono; METODOLOGIA §3): **IA1, o básico com a IA** (o pedido na tela, uma resposta plausível e o que conferir nela) e **IA2, aprofundando com a IA** (partes do Aprofundando aplicadas com a IA, com os erros típicos dela; os erros da versão de 30 s foram mantidos). O exemplo de assistente é o Claude Code; a IA executa, o aluno julga. Cada banco ganhou 1 pergunta de interpretar a saída da IA (total 14 + 14 + 14 + 14 + 17 + 16 + 16 + 15 = 120). Narração do módulo de ≈ 79,7 para ≈ 87,5 min (13.952 → 15.315 palavras). Nenhuma parte A dependia do "Com a IA" antigo.

## Peças novas propostas

**Nenhuma.** O módulo usa só peças registradas ou já aprovadas na linha de design v1.4:
Cliente · Servidor (API) · **Balanceador** (nova na v1.4, estreia na 6.4/6.5) · DNS · Rede ·
Banco de dados · **réplica** (variante do banco, tracejada; 7.2 é uma das estreias previstas) ·
Cache · Fila · **worker** (variante do servidor, com engrenagem).

Elementos de cena que **não** são peças (usam só as cores que já existem na linha):
- **região / data center** (7.2): moldura cinza com rótulo em volta de um grupo de peças;
- **disjuntor** (7.4): ícone de traço em tinta sobre a seta, com os três estados;
- **caixas externas** (sistema da prefeitura, provedor de pagamento, unidades de navegação do Ariane): caixa cinza com rótulo, como o "provedor de identidade" do Módulo 4;
- **feature flag** (7.7): interruptor em tinta; **imagem de container** (7.7): caixa fechada cinza com rótulo;
- **macaco do Chaos Monkey** (7.8): traço simples genérico, sem logo;
- padrões de tela usados: P1 (quadro que cresce: 7.2, 7.8), P3 (mesmo molde, N variantes: 7.7), P7 (lado a lado: 7.4, 7.5), P9 (linha do tempo com etiquetas de horário: 7.5, 7.6), P13 (linhas de vida: 7.5), P14 (marca de falha com nome: 7.1, 7.2, 7.4, 7.5), P20 (moldura de transação: 7.5), P21 (anel de contagem regressiva: TTL do DNS na 7.2).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 7.1 | Ariane 5 · Therac-25 · Patriot | real | a cadeia defeito → erro → falha (Ariane); defeito de software que cresce com o tempo ligado (Patriot); travas físicas trocadas por software e mensagem críptica (Therac) |
| 7.2 | réplica do banco no clone · Ariane 5 | real (clone) · real | promoção da réplica e as últimas escritas; as duas unidades de navegação com o mesmo software (modo comum) |
| 7.3 | página de status de um serviço de nuvem · contrato com SLA | real | a régua de dias verdes e vermelhos; a cláusula de 99,5% e o crédito na fatura |
| 7.4 | Netflix · marketplace com nota fiscal | real | a fileira personalizada vira lista genérica e o vídeo continua; a prefeitura cai e a nota vai para a fila |
| 7.5 | Stripe · webhook do Pix | real | a chave de idempotência guardada por pelo menos 24 h; o identificador único de cada Pix no consumidor |
| 7.6 | logs e métricas do clone · Therac-25 | real (clone) · real | os quatro sinais e o trace da rota "criar pedido"; "Malfunction 54" como contraexemplo de mensagem |
| 7.7 | lojas de aplicativo com lançamento em fases | real | a atualização que chega aos usuários em fases ao longo de uma semana, e pode ser pausada |
| 7.8 | Netflix (Chaos Monkey) | real | servidores desligados ao acaso em horário comercial, para forçar serviços que sobrevivem |

Nenhuma marca ou tela real é desenhada: os apps são citados na narração e desenhados como formas genéricas.
