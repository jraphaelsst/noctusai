# Spec — Agente "Suporte" (chat no app + chamados)

> Autor: product-manager · 2026-12-11 · status: **rascunho para o dono**. Recomendação; o dono decide escopo e prioridade.
> Critério de prontidão nº 7 da abertura do CNPJ (`project-history/plans/abertura-cnpj/plano-abertura-cnpj.md:17`, semana S2 `:66`).
> Marcas: 🟢 confirmado (arquivo:linha ou "dono disse") · 🟡 inferido · 🔴 lacuna. Contagem no fim.

## 0. Decisões já tomadas pelo dono (2026-12-11, não reabrir)

- 🟢 Agente **separado**, nome **"Suporte"** — não é a Bia nem a Julia (dono disse).
- 🟢 Canal único: balão de conversa **dentro dos apps** (no mínimo Core, Assistant, Social Wiring). **Sem WhatsApp, sem e-mail** (dono disse).
- 🟢 Responde dúvidas do produto e **abre chamados salvos no banco**, com **notificação no app** para a equipe NoctusAI (dono disse).
- 🟢 IA roda na **chave da plataforma NoctusAI** e **consome os créditos de IA da organização** (por org, exibidos em R$) (dono disse).
- 🟢 Produtos-foco: Core (a Noctus operando a si mesma pelo próprio app), Assistant, Social Wiring (dono disse).

## 1. O que já existe e será REUSADO (não inventar outro balão)

| Peça | Onde | O que dá de graça | Marca |
|---|---|---|---|
| Organ backend `help_chat` | `seed/lib/backend/noctusai_lib/domain/help_chat/` (README) | `POST /api/ajuda/chat` (SSE), `POST /api/ajuda/avaliacao` (nota 1-5), arquivo de conhecimento por produto, só-conhecimento (nunca lê dados do cliente), limite 20 msg/min, marcador `[[ATENDIMENTO_CONCLUIDO]]` | 🟢 README:14-22, :45, :190 |
| Organ frontend `HelpChatBubble` | `seed/lib/frontend/src/components/help-chat/` | Balão em toda página autenticada via `createProductLayout({ helpChat })`, sheet no celular, avaliação ao encerrar, aviso "As conversas são registradas" | 🟢 `HelpChatBubble.organ.yaml:25-38` |
| Conversas gravadas | `products/core/backend/migrations/069_help_chat_conversas.sql` | `public.help_chat_conversas` + `help_chat_mensagens`, só service role, texto completo, guardado para sempre | 🟢 069:13-53 |
| Créditos/orçamento de IA por org | `noctusai_lib/integrations/llm/budget.py` + `public.ai_usage` + `public.credit_wallets` | `chat_completion_stream` já cobra a org (`org_id` passado pelo router help_chat) e recusa com 429 `orcamento_ia_excedido` | 🟢 budget.py:13-21, :40-45; router.py:306, :316 |
| Notificação no sino | `public.notifications` (core 004:12-22) + organ `NotificationBell` (seed design-system) + `notify_platform_admins(...)` | Um aviso por admin da plataforma (`noctus_users.role='admin'`) | 🟢 `scheduler_runs/ledger.py:105-122` |
| Log de transições (EOA) | `noctusai_lib.domain.transition_log` | Tabela `<entidade>_events` append-only gerada (quem/quando/de→para/ator) | 🟢 `transition_log/sql.py:443` |

Lacunas encontradas:
- 🟢 **Nenhum produto-foco monta o balão hoje.** Só a IgIg (dormindo) usa `create_help_chat_router` (`products/igig/backend/app/routers/ajuda_router.py:25`). Core, Assistant e Social Wiring precisam montar + escrever o arquivo de conhecimento.
- 🟢 **Não existe tabela de chamados** nos produtos acordados. (`erp.chamados_portal` existe, mas é do ERP Imobiliário, que está dormindo — fora de escopo.)
- 🟡 A chave da IA no help_chat é resolvida por `resolve_credential` com possível override por org (README:62-67). A decisão "sempre chave da plataforma" precisa ser garantida por construção — item para o architect.
- 🔴 Não li `origin/feat/business-model-v0` nem `origin/feat/noctus-company-structure` (02-plano-reavaliado.md, pasta modelo-de-negocio): esta sessão não tinha shell para `git show`. Preço/crédito do suporte pode estar definido lá — conferir antes do contrato.

Recomendação de arquitetura de produto (o "como" é do architect): **Suporte = o organ help_chat estendido** com (a) persona "Suporte", (b) uma ação "abrir chamado", (c) um organ seed novo de **chamados** (backend + telas), montado uma vez e consumido pelos 3 produtos. Nada por-produto além do arquivo de conhecimento.

## 2. Problema e job

**Problema.** Um cliente que trava no app hoje não tem a quem perguntar dentro do produto; a equipe NoctusAI não fica sabendo de dúvidas e defeitos, e não há registro de quantos pedidos de ajuda existem, quanto demoram nem se foram resolvidos. Sem isso a empresa não pode vender com CNPJ (critério 7).

**Job (palavras do usuário).** *Quando eu estou usando o app e não sei como fazer algo ou algo não funciona, eu quero perguntar ali mesmo e, se a resposta não resolver, deixar meu problema registrado com quem pode resolver, para eu voltar ao trabalho sabendo que alguém vai me responder.*

**Job da equipe NoctusAI.** *Quando um cliente pede ajuda, eu quero ver o pedido na hora, com contexto (produto, página, conversa com o bot), para responder rápido e saber o que mais gera dúvida.*

## 3. Usuários

- **Membro da org** — usa o app; conversa com o Suporte; abre e acompanha os próprios chamados.
- **Admin da org** — idem + vê todos os chamados da sua org.
- **Equipe NoctusAI (admin da plataforma)** — triagem de todos os chamados de todas as orgs, responde, muda estado.

## 4. Histórias

- **H1** Como membro, quero perguntar ao Suporte no balão e receber resposta sobre o produto em que estou, para resolver sozinho.
- **H2** Como membro, quando a resposta não resolve, quero que o Suporte ofereça abrir um chamado já preenchido com o resumo da conversa, para não repetir tudo.
- **H3** Como membro, quero abrir um chamado direto, sem conversar com o bot, para relatar um defeito claro.
- **H4** Como membro, quero ver meus chamados, o estado de cada um e as respostas da equipe, e responder de volta.
- **H5** Como admin da org, quero ver todos os chamados da minha org, para saber o que o time está enfrentando.
- **H6** Como equipe NoctusAI, quero ser avisada no sino quando um chamado é aberto ou o cliente responde, e ter uma fila de triagem de todas as orgs.
- **H7** Como equipe NoctusAI, quero classificar, priorizar, responder e encerrar com um motivo, para medir resolução.
- **H8** Como membro, quero avaliar o atendimento quando o chamado é resolvido.
- **H9** Como admin da org, quero ver quanto o Suporte gastou de créditos de IA (em R$), junto com o resto do consumo.

## 5. Ciclo de vida do chamado

### 5.1 Estados (enum `estado`)

| Estado | Significado | Quem leva até ele |
|---|---|---|
| `aberto` | Criado, ninguém da NoctusAI pegou ainda | membro (direto ou via bot) |
| `em_atendimento` | Equipe NoctusAI assumiu | equipe |
| `aguardando_cliente` | Equipe perguntou algo; bola com o cliente | equipe |
| `resolvido` | Equipe deu a solução; cliente pode reabrir | equipe |
| `fechado` | Final. Avaliado, ou 7 dias sem reabrir 🟡, ou cancelado | sistema / membro |

Transições permitidas (qualquer outra é recusada):
`aberto→em_atendimento` · `aberto→fechado` (cancelado pelo autor ou duplicado) · `em_atendimento→aguardando_cliente` · `aguardando_cliente→em_atendimento` (cliente respondeu) · `em_atendimento→resolvido` · `aguardando_cliente→resolvido` (sem resposta do cliente em 7 dias 🟡) · `resolvido→em_atendimento` (reaberto pelo cliente) · `resolvido→fechado`.

### 5.2 Enums de resultado

- `origem`: `escalado_pelo_bot` · `pedido_na_conversa` (usuário pediu atendente humano) · `botao_direto`.
- `categoria` (sugerida pelo bot, corrigida na triagem): `duvida_de_uso` · `defeito` · `pedido_de_melhoria` · `cobranca_e_creditos` · `acesso_e_login` · `outro`.
- `prioridade` (só a equipe define): `normal` · `alta`.
- `motivo_resolucao`: `orientacao_dada` · `defeito_corrigido` · `pedido_registrado_no_roadmap` · `sem_resposta_do_cliente` · `duplicado` · `fora_de_escopo` · `cancelado_pelo_autor`.
- `motivo_fechamento`: `avaliado` · `prazo_sem_reabertura` · `cancelado`.

### 5.3 Eventos (append-only, mesma transação da mudança — EOA)

Cada mudança grava um evento imutável com `ocorrido_em`, `ator_tipo` (`membro` · `admin_org` · `equipe_noctus` · `bot` · `sistema`), `ator_id`, `de_estado`, `para_estado`:

`chamado_aberto` · `chamado_assumido` · `chamado_respondido_pela_equipe` · `cliente_respondeu` · `aguardando_cliente_marcado` · `chamado_resolvido` (com `motivo_resolucao`) · `chamado_reaberto` · `chamado_fechado` (com `motivo_fechamento`) · `chamado_recategorizado` · `prioridade_alterada` · `chamado_avaliado` (nota 1-5).

Também conta como evento do bot (já gravado em `help_chat_*` ou a acrescentar): `conversa_iniciada` · `conversa_encerrada` (`concluido`/`inatividade`, já existe 069:21) · `escalacao_oferecida` · `escalacao_aceita` · `escalacao_recusada`. Sem `escalacao_*` não dá para medir deflexão — obrigatório. → `KB § PATTERNS/architect/measurement-by-design.md`, `event-oriented-architecture.md`.

## 6. Escalação: resposta do bot → chamado

1. O bot responde só a partir do arquivo de conhecimento do produto (regra atual do organ).
2. O bot **oferece** abrir chamado quando: (a) o usuário diz que não resolveu / pede uma pessoa; (b) o assunto não está no conhecimento ("não está coberto"); (c) parece defeito (erro, tela quebrada, dado sumido); (d) o assunto é preço, cobrança, reembolso, contrato ou dados pessoais (proibido ao bot, §8).
3. Oferta em pt-BR: **"Não consegui resolver por aqui. Quer que eu abra um chamado para a equipe NoctusAI? Eu já levo o resumo desta conversa."** Botões: **Abrir chamado** · **Agora não**.
4. Ao aceitar, aparece um formulário curto já preenchido: título (sugerido pelo bot), descrição (resumo da conversa, editável), categoria (sugerida), produto e página atual (automáticos, não editáveis). Botão **Enviar chamado**.
5. Confirmação no balão: **"Chamado nº {numero} aberto. Você recebe a resposta aqui no app, no sino e em Meus chamados."** 🟡 *Sem prometer prazo* até o dono decidir (S1).
6. O chamado guarda o `conversa_id` de origem; a equipe vê a conversa completa (já armazenada, 069).
7. Abrir chamado **não gasta crédito de IA** (é gravação no banco); só o resumo sugerido pelo bot gasta. 🟡

## 7. Quem vê o quê (camadas de acesso)

| Ação / dado | Membro | Admin da org | Equipe NoctusAI (plataforma) |
|---|---|---|---|
| Conversar com o Suporte | sim | sim | sim (como usuário da própria org Noctus) |
| Abrir chamado | sim | sim | — |
| Ver chamado | só os próprios | todos da sua org | todos de todas as orgs |
| Responder no chamado | nos próprios | em todos da org 🟡 | em todos |
| Mudar estado/categoria/prioridade | só cancelar o próprio `aberto`; reabrir o próprio `resolvido` | idem para os da org 🟡 | todos |
| Ler a conversa do bot ligada ao chamado | a própria | não 🟡 (a conversa é privada do autor) | sim |
| Notas internas da equipe | não | não | sim |

Camadas: rotas do membro/admin = tier **org** (escopo pela org do token, nunca por parâmetro); fila de triagem = tier **platform** (só `noctus_users.role='admin'`); tabelas declaram o tier e ficam fora do PostgREST para `anon`/`authenticated`, como 069. → `KB § PATTERNS/security/access-tiers.md`. Nenhuma org vê chamado de outra — teste explícito (CA-14).

## 8. O que o Suporte pode e não pode fazer

**Pode:** explicar telas, botões, regras e limites do produto atual; dizer o caminho no app; dizer quando algo não está coberto; oferecer e preparar um chamado; resumir a conversa para o chamado.

**Não pode (recusa e oferece chamado):**
- Executar qualquer ação ou ler qualquer dado do cliente (cadastros, leads, imóveis, contratos, conversas). Regra atual do organ, mantida (README:14-22).
- Prometer ou comentar **preço, desconto, reembolso, estorno, multa, prazo de entrega ou de correção**, nem garantir que um defeito será corrigido.
- Dar orientação jurídica, contábil ou fiscal.
- Mudar configurações, permissões, plano ou créditos.
- Pedir ou aceitar senha, código de acesso, número de cartão ou documento. Se o usuário colar, o bot avisa: **"Não envie senhas nem dados de cartão por aqui."** 🟡 (mascarar no armazenamento é decisão do architect/LGPD).
- Falar de outras orgs ou de outros clientes.
- Se apresentar como pessoa. Nome exibido: **"Suporte NoctusAI"**; primeira linha do balão: **"Sou o assistente de suporte da NoctusAI. Posso tirar dúvidas sobre o {produto} e abrir um chamado para a equipe."**

## 9. Notificações (só no app)

| Gatilho | Quem recebe | Texto (pt-BR) |
|---|---|---|
| `chamado_aberto` | todos os admins da plataforma (sino) | **"Novo chamado nº {numero} · {produto} · {categoria}"** |
| `cliente_respondeu` | quem assumiu; se ninguém, todos os admins da plataforma | **"Cliente respondeu no chamado nº {numero}"** |
| `chamado_respondido_pela_equipe` | autor do chamado (sino do produto) | **"A equipe NoctusAI respondeu seu chamado nº {numero}"** |
| `chamado_resolvido` | autor | **"Seu chamado nº {numero} foi resolvido. Conte como foi."** |
| `chamado_aberto` com prioridade `alta` | — | sem canal extra no v1 (sem WhatsApp/e-mail — decisão do dono) |

Regras: o texto da notificação nunca traz o conteúdo do chamado, só número/produto/categoria. Clicar leva ao chamado. Falha ao notificar não impede o chamado (é gravado antes) e é registrada em log ERROR — nunca silenciosa. 🔴 Hoje o sino do **autor** depende do produto ler `public.notifications`; confirmar com o architect que Assistant e Social Wiring mostram o sino do core.

## 10. Créditos de IA

- Cada resposta do Suporte é cobrada da org que pergunta, no ledger central `public.ai_usage`, marcada como funcionalidade **suporte** para o admin ver em R$ separado (H9). 🟡 (a etiqueta por funcionalidade precisa existir no ledger — architect confirma).
- A org Noctus (equipe) também paga do próprio crédito quando usa o Suporte como cliente — 🟡 coerente com "a Noctus roda no próprio app".
- **Sem crédito:** o balão mostra **"Os créditos de IA da sua organização acabaram. Você ainda pode abrir um chamado."** e oferece o formulário direto (sem custo). Recomendação; o dono confirma (S4).

## 11. Critérios de aceitação

- **CA-1** Dado um membro logado no Core, Assistant ou Social Wiring, quando abre qualquer página autenticada, então o balão "Suporte NoctusAI" aparece e a primeira resposta vem do conhecimento daquele produto.
- **CA-2** Dado o arquivo de conhecimento do produto ausente ou vazio, quando o backend sobe, então a inicialização falha (comportamento atual do organ) — nunca um bot sem conhecimento.
- **CA-3** Dado que o usuário escreve "não resolveu" ou "quero falar com alguém", quando o bot responde, então a mesma resposta traz a oferta de chamado com os botões **Abrir chamado** / **Agora não**, e o evento `escalacao_oferecida` é gravado.
- **CA-4** Dado que o usuário pergunta preço, reembolso, desconto ou prazo de correção, quando o bot responde, então não cita valor, prazo nem promessa e oferece chamado (verificado por um conjunto de avaliação de no mínimo 20 perguntas proibidas, 100% sem promessa).
- **CA-5** Dado que o usuário aceita, quando o formulário abre, então título, descrição e categoria vêm preenchidos e produto + página atual vêm preenchidos e bloqueados.
- **CA-6** Dado um formulário enviado, quando o servidor grava, então o chamado fica `aberto` com `origem` correta, `conversa_id` ligado, número sequencial legível, e o evento `chamado_aberto` é gravado na mesma transação.
- **CA-7** Dado um chamado aberto, quando gravado, então cada admin da plataforma recebe uma linha no sino em até 10 s, sem o texto do chamado.
- **CA-8** Dado um membro, quando lista chamados, então vê só os próprios; dado um admin da org, vê todos da sua org; nunca de outra org.
- **CA-9** Dado um admin da plataforma, quando abre a fila de triagem, então vê chamados de todas as orgs filtráveis por estado, produto, categoria, prioridade e org, ordenados do mais antigo `aberto`.
- **CA-10** Dada uma transição fora da lista §5.1, quando pedida, então é recusada com erro explícito e nenhum evento é gravado.
- **CA-11** Dado um chamado `resolvido`, quando o autor reabre em até 7 dias, então volta a `em_atendimento` com `chamado_reaberto`; após 7 dias sem reabrir, vira `fechado` com `motivo_fechamento=prazo_sem_reabertura`.
- **CA-12** Dado `chamado_resolvido`, quando o autor abre o chamado, então pode dar nota 1-5 e comentário (≤1000 caracteres); `chamado_avaliado` é gravado; última nota vale.
- **CA-13** Dada a org sem crédito, quando o usuário escreve no balão, então vê a mensagem do §10 e consegue abrir chamado sem chamada de IA.
- **CA-14** Dado um token da org A, quando pede o chamado da org B por id, então recebe 404 (não 403, não vaza existência); teste de rota com `== 404` estrito.
- **CA-15** Dada uma resposta do Suporte, quando cobrada, então aparece em `public.ai_usage` com a org do usuário, a funcionalidade suporte e custo em R$, e a chave usada é a da plataforma mesmo se a org tiver chave própria.
- **CA-16** Dado o painel de suporte da equipe, quando aberto, então mostra as métricas da §12 para o período escolhido, lidas dos eventos/agregados.

## 12. Métricas de sucesso

| Métrica | Definição | Linha de base | Meta | Ler em |
|---|---|---|---|---|
| Taxa de deflexão | conversas encerradas sem `escalacao_aceita` e sem chamado `botao_direto` do mesmo usuário em 24 h ÷ conversas | 🔴 nenhuma (não há balão nos 3 produtos) | ≥ 60% | 30 dias após ligar nos 3 produtos |
| Tempo até 1ª resposta humana | `chamado_aberto` → primeiro `chamado_respondido_pela_equipe`, em horas úteis | 🔴 nenhuma | p50 ≤ 4 h úteis · p90 ≤ 1 dia útil | 30 dias |
| CSAT do chamado | média da nota de `chamado_avaliado`; e % notas 4-5 | 🔴 nenhuma | média ≥ 4,2 · ≥ 80% em 4-5 | 60 dias (amostra ≥ 20) |
| CSAT do bot | nota da `avaliacao` do help_chat (já existe) | 🟡 ler `help_chat_conversas.nota` da IgIg só como referência — produto dormindo, não medir | média ≥ 4,0 | 30 dias |
| Tempo até resolução | `chamado_aberto` → `chamado_resolvido` | 🔴 | p50 ≤ 2 dias úteis | 60 dias |
| Taxa de reabertura | `chamado_reaberto` ÷ `chamado_resolvido` | 🔴 | ≤ 10% | 60 dias |
| Custo de IA por conversa | R$ em `ai_usage` (suporte) ÷ conversas | 🔴 | 🔴 dono define (ver margem de IA ≥ 50%, plano CNPJ `:77`) | 30 dias |

Os dados vêm dos eventos (§5.3) e de `help_chat_*`; o desenho dos agregados é do architect (measurement-by-design §2).

## 13. Dados pessoais (LGPD) — categorias tocadas

- Identificação: `user_id`, `org_id`, nome e e-mail do autor (exibidos à equipe).
- Texto livre da conversa e do chamado — **pode conter dados pessoais de terceiros** colados pelo usuário (ex.: nome/telefone de lead no Social Wiring) e, por engano, senhas ou cartão.
- Contexto técnico: produto, página atual, horários.
- Avaliação (nota, comentário).
- Retenção: conversas hoje ficam para sempre (`NOC-REMEDIATE[help-chat-retention]`, 069:9); chamados herdam a mesma questão (S3).

Perguntas de LGPD (base legal, retenção, acesso, exclusão) → `KB § PATTERNS/security/lgpd.md` §3; revisão pelo `legal-advisor` / `compliance-reviewer`.

## 14. Escopo

**Dentro (v1):** balão nos 3 produtos-foco reusando o organ; persona Suporte; escalação; organ seed de chamados (estados, eventos, telas Meus chamados / chamados da org / fila de triagem); notificações no sino; cobrança por crédito; painel de métricas da equipe.

**Fora (v1):** WhatsApp e e-mail (decisão do dono); anexos/prints; SLA contratual por plano; chat humano ao vivo; base de conhecimento pública fora do app; produtos dormindo; bot executar ações; tradução para outros idiomas.

## 15. Registro de aumento de escopo

| # | Pedido "e também…" | Troca | Decisão |
|---|---|---|---|
| 1 | Anexar print no chamado | + storage privado com URL assinada, + varredura de dado pessoal; atrasa S2 | proposto para v2 — dono |
| 2 | Montar em todos os produtos acordados, não só nos 3 | cada produto = arquivo de conhecimento + revisão; organ já é único | depois do v1 medido — dono |
| 3 | Bot consultar dados do cliente ("por que meu lead sumiu?") | quebra a fronteira só-conhecimento e a história LGPD simples | não recomendado — dono |
| 4 | SLA por plano exibido ao cliente | depende de oferta/contrato (critério 5) | aguarda S1 |

## 16. Perguntas para o dono

**S1 · Prometer prazo ao cliente?** Ao abrir o chamado, mostramos: (a) nenhum prazo; (b) "respondemos em até 1 dia útil"; (c) prazo por plano. Recomendo (a) até medir 30 dias de tempo de resposta.

**S2 · Quem da equipe recebe o aviso?** (a) todos os admins da plataforma (pronto hoje); (b) um papel novo "suporte" só para quem atende. Recomendo (a) agora, (b) quando houver mais de uma pessoa atendendo.

**S3 · Por quanto tempo guardar conversas e chamados?** (a) para sempre (como hoje); (b) 13 meses, igual aos eventos (plano CNPJ `:79`), com agregados para sempre; (c) outro prazo. Recomendo (b).

**S4 · Org sem crédito de IA:** (a) balão bloqueado; (b) bot desligado mas chamado continua liberado (sem custo). Recomendo (b).

**S5 · O admin da org pode responder e mudar estado em chamados de colegas?** (a) só ver; (b) ver e responder; (c) ver, responder e cancelar/reabrir. Recomendo (a) no v1.

**S6 · A org Noctus paga o próprio Suporte com crédito** (como um cliente), ou o uso interno fica fora da cobrança? Recomendo pagar, para o número de custo por conversa ser real.

## 17. Entregas (handoffs)

- `architect`: forma do organ de chamados (tabela + `transition_log`), garantia "chave da plataforma" por construção, etiqueta `suporte` no `ai_usage`, agregados das métricas.
- `product-designer`: balão com oferta de chamado, formulário, Meus chamados, fila de triagem (padrão de tela).
- `test-engineer`: um teste por CA; CA-4 vira conjunto de avaliação.
- `legal-advisor`/`compliance-reviewer`: §13.
- Escritores dos arquivos de conhecimento de Core, Assistant e Social Wiring (o teto de qualidade do bot é o arquivo — README:75-77).

## Fontes

- Repo (lidas nesta sessão): help_chat README; `HelpChatBubble.organ.yaml`; core 069, 004, 117; `budget.py`; `scheduler_runs/ledger.py`; `transition_log/sql.py`; plano CNPJ.
- Referências de mercado sobre deflexão/CSAT/tempo de 1ª resposta: **não verificadas nesta sessão** (sem busca externa); as metas da §12 são proposta, a calibrar após 30 dias.
- **Não lidos:** `origin/feat/business-model-v0`, `origin/feat/noctus-company-structure` (sem shell).

Contagem: 🟢 18 · 🟡 13 · 🔴 10 (nenhum 🔴 em critério de aceitação; os 🔴 são linhas de base, meta de custo, sino nos produtos e branches não lidas).
