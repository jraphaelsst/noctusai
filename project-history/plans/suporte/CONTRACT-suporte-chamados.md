# Contrato — Suporte v1 (chamados + escalação do balão de ajuda)

> Slice `suporte-tickets-v1`. Spec: `origin/feat/suporte-agent-spec:project-history/plans/suporte/spec-agente-suporte.md`.
> Escrito ANTES do código (skill noc-contract-first); as duas metades (organ backend `noctusai_lib.domain.suporte`
> e organ frontend `components/suporte`) constroem contra este arquivo.

## Decisões das perguntas abertas (padrão recomendado; cada uma é UMA constante em `suporte/config.py`)

| Pergunta | Valor v1 | Constante |
|---|---|---|
| S1 prazo mostrado ao cliente | nenhum | `PRAZO_RESPOSTA_EXIBIDO = None` |
| S2 quem recebe o aviso | todos os admins da plataforma | `NOTIFICAR_TODOS_ADMINS_PLATAFORMA = True` |
| S3 retenção | 13 meses (purga fica como follow-up) | `RETENCAO_MESES = 13` |
| S4 sem crédito de IA | bot desligado, chamado liberado (abrir chamado nunca chama IA) | `ABRIR_CHAMADO_SEM_CREDITO = True` |
| S5 admin da org | só VÊ chamados de colegas | `ADMIN_ORG_PODE_RESPONDER = False` |
| S6 org Noctus paga o próprio uso | sim (cobrada como qualquer org) | sem tratamento especial |
| reabertura | até 7 dias após resolvido | `PRAZO_REABERTURA_DIAS = 7` |

## Records / Metrics (measurement-by-design)

Grava: `public.suporte_chamados` (linha datada, estado enum), `public.suporte_chamado_mensagens` (cada resposta, datada),
`public.suporte_chamado_events` (append-only, seed `transition_log`; um evento por mudança, mesma transação do estado).
Eventos (`event_type`): `created`, `chamado_assumido`, `chamado_respondido_pela_equipe`, `cliente_respondeu`,
`aguardando_cliente_marcado`, `chamado_resolvido` (data.motivo_resolucao), `chamado_reaberto`,
`chamado_fechado` (data.motivo_fechamento), `chamado_recategorizado`, `prioridade_alterada`, `chamado_avaliado` (data.nota).
Atores: `membro`, `admin_org`, `equipe_noctus`, `bot`, `sistema`. Enums de saída: `origem`, `categoria`, `prioridade`,
`motivo_resolucao`, `motivo_fechamento`.
Métricas habilitadas: tempo até 1ª resposta humana (created → chamado_respondido_pela_equipe), tempo até resolução,
taxa de reabertura, CSAT do chamado, mix por categoria/produto/origem.

## Estados e transições (única fonte: `suporte/lifecycle.py`)

`aberto→em_atendimento` · `aberto→fechado` · `em_atendimento→aguardando_cliente` · `aguardando_cliente→em_atendimento` ·
`em_atendimento→resolvido` · `aguardando_cliente→resolvido` · `resolvido→em_atendimento` (reabrir) · `resolvido→fechado`.
Qualquer outra: 409 `transicao_invalida`, nenhum evento gravado.

## Tier de acesso

| Superfície | Tier | Quem |
|---|---|---|
| `/api/suporte/*` | `org` | membro da org do token (org vem do token, nunca de parâmetro) |
| `/api/admin/suporte/*` (só Core) | `platform` | `noctus_users.role='admin'` |
| tabelas `suporte_*` + eventos | service-role only (`tier:org` / sem grant a `anon`/`authenticated`, RLS ligada sem política) | API |

## Envelope e erros

Respostas `{ "data": ... }`; listas `{ "data": [...], "total": n }`. Erro: `{ "detail": "<pt-BR>", "code": "<slug>" }` (a forma de erro plana do seed, `http_exception_handler`).
Chamado de outra org ou de outro autor (sem ser admin da org): **404 `chamado_nao_encontrado`** (nunca 403, não vaza existência).
Sem token: 401.

## Endpoints do membro — `/api/suporte` (montado em Core, Assistant, Social Wiring)

| Método e caminho | Corpo | Sucesso | Erros |
|---|---|---|---|
| `POST /chamados` | `{titulo 3-200, descricao 1-4000, categoria?, pagina_atual?, conversa_id?, origem?}` | 201 `{data: Chamado}`; estado `aberto`, `produto` = produto do mount, evento `created`, aviso aos admins da plataforma | 422 validação |
| `GET /chamados?escopo=meus\|org&estado=&limit=&offset=` | — | 200 `{data:[Resumo], total}` | 403 `apenas_admin_da_organizacao` (escopo=org sem ser admin) |
| `GET /chamados/{id}` | — | 200 `{data: Detalhe}` (mensagens públicas + eventos) | 404 |
| `POST /chamados/{id}/mensagens` | `{conteudo 1-4000}` | 201 `{data: Mensagem}`; se `aguardando_cliente` vai a `em_atendimento` (`cliente_respondeu`) e avisa a equipe | 404, 403 `somente_autor`, 409 `chamado_encerrado` / `chamado_resolvido_reabra` |
| `POST /chamados/{id}/cancelar` | — | 200 `{data: Chamado}`; só `aberto`→`fechado` (`cancelado_pelo_autor`) | 404, 403 `somente_autor`, 409 `transicao_invalida` |
| `POST /chamados/{id}/reabrir` | — | 200 `{data: Chamado}`; `resolvido`→`em_atendimento` | 409 `prazo_reabertura_expirado`, 409 `transicao_invalida` |
| `POST /chamados/{id}/avaliacao` | `{nota 1-5, comentario? ≤1000}` | 200 `{data: Chamado}`; `chamado_avaliado`; se `resolvido` fecha (`avaliado`) | 409 `ainda_nao_resolvido` |

`Chamado`: `id, numero, org_id, produto, titulo, descricao, estado, origem, categoria, prioridade, pagina_atual, conversa_id,
motivo_resolucao, motivo_fechamento, nota, atribuido_a, autor_id, autor_nome, created_at, updated_at, resolvido_em`.
`Detalhe` = `Chamado` + `mensagens:[{id, autor_tipo, autor_nome, conteudo, created_at}]` + `eventos:[{seq, event_type, from_state, to_state, actor_kind, occurred_at}]`.
Resumo = `Chamado` sem mensagens/eventos.

## Endpoints da equipe — `/api/admin/suporte` (só Core)

| Método e caminho | Corpo | Efeito |
|---|---|---|
| `GET /chamados?estado=&produto=&categoria=&prioridade=&org_id=&limit=&offset=` | — | todas as orgs, mais antigo primeiro |
| `GET /chamados/{id}` | — | `Detalhe` + notas internas + `conversa:[{papel, conteudo, created_at}]` (a conversa do balão) |
| `POST /chamados/{id}/assumir` | — | `aberto→em_atendimento`, `atribuido_a` = quem assumiu |
| `POST /chamados/{id}/mensagens` | `{conteudo, interna?}` | resposta pública (evento `chamado_respondido_pela_equipe`, aviso ao autor; assume se `aberto`) ou nota interna (só linha) |
| `POST /chamados/{id}/aguardar-cliente` | `{conteudo?}` | `em_atendimento→aguardando_cliente` |
| `POST /chamados/{id}/resolver` | `{motivo_resolucao, conteudo?}` | → `resolvido`; aviso ao autor |
| `POST /chamados/{id}/fechar` | `{motivo_resolucao}` | `aberto→fechado` com `duplicado`/`fora_de_escopo`; `resolvido→fechado` com `prazo_sem_reabertura` |
| `PATCH /chamados/{id}` | `{categoria?, prioridade?}` | eventos `chamado_recategorizado` / `prioridade_alterada` |

## Balão de ajuda (escalação)

O balão (`HelpChatBubble`) ganha a ação **Abrir chamado**: abre um formulário com título e descrição pré-preenchidos do fim da
conversa, `pagina_atual` e produto automáticos; envia `POST /api/suporte/chamados` com `conversa_id` e
`origem: "pedido_na_conversa"`. Confirmação: "Chamado nº {numero} aberto. Você recebe a resposta aqui no app, no sino e em Meus chamados."
Abrir chamado nunca chama IA. A IA do balão roda na chave da plataforma e é cobrada da org por `public.ai_usage`
(`feature="suporte.chat"`).

## Fora deste slice (follow-ups nomeados)

Job de fechamento automático (resolvido há 7 dias) e de purga de 13 meses; oferta proativa do bot (`escalacao_oferecida`) e
conjunto de avaliação CA-4; painel de métricas CA-16; persona "Suporte NoctusAI" no preâmbulo do help_chat.
