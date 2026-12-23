# Nós no Limiar

CRM do consultório de psicanálise de **Mônica Tangerino** (psicanalista; fala sobre os assuntos importantes da vida pelas lentes da psicanálise; Instagram `@psimonicatangerino` profissional, `@monicatangerino` pessoal). Primeiro produto da organização "Mônica Tangerino"; hoje CRM, no futuro ERP (o financeiro já está montado; a página `financeiro` é semeada como `producao` na 013 e a visibilidade é controlada por `status_pagina`; 023 renames the schema `monica` → `nosnolimiar`). UI em pt-BR. Tudo é órgão da seed — o produto só liga os órgãos.

## Telas

| Rota | O que é | Órgão da seed |
|---|---|---|
| `/` | Início: quantos leads em cada etapa do funil | `useLeadsBoard` |
| `/leads` (Funil) · `/leads/lista` (Lista) | Kanban de leads (arrastar muda a etapa; clicar abre o lead; "abrir conversa") e a tabela com filtros (etapa, origem, data do 1º contato, busca). **Funil e Lista compartilham os filtros.** CRUD completo (a Mônica apaga números que não são leads) | `LeadsBoard`, `LeadsList`, `LeadDetailModal` |
| `/conversas` | Conversas de WhatsApp: ler e responder, `?chat=` abre uma conversa, "Ver lead" no cabeçalho, "Apagar dados" (LGPD, admin: apaga a conversa e o lead automático dela) | `WhatsAppInbox` |
| `/contexto` | Quem a Mônica é, em palavras dela (abordagem, serviços, tom de voz…) — a base do futuro agente de leads | `OrgSpecsForm` via proxy `/api/contexto` |
| `/configuracoes/conexoes` | Conexão do WhatsApp por QR (só administradores). Abas como sub-rotas; cresce com uma linha em `sections` | `SectionTabsPage`, `WhatsAppConnectionsPage` |
| `/pacientes` (Lista) · `/pacientes/agenda` (Agenda) · `/pacientes/remarcacoes` · `/pacientes/:id` | Pacientes: lista (busca, status, tags, próxima sessão, valor em aberto), **Agenda** (todos os horários da Mônica: sessão marcada, sessão prevista e horário livre; semana, dia, lista ou mês; no celular, sem a semana de sete colunas; clicar num horário abre, clicar no vazio cria um horário livre ou de uma paciente, uma vez ou toda semana; num horário livre: colocar paciente, mudar, retirar; + o resumo do mês: sessões, realizadas, faltas, cobrado, recebido, em aberto), **Pedidos de remarcação** (confirmar, propor outro horário, recusar; aviso por link do WhatsApp com texto neutro) e a página do paciente com abas Sessões · **Atendimento semanal** · Financeiro · Dados · **Acesso da paciente** (convite de uso único, confirmar a conta, suspender, apagar anotações e acesso) · **Anotações da paciente** (só leitura, só quem foi autorizada). **Atendimento semanal** = o horário fixo (ex.: segunda 14h): a sessão da semana seguinte é criada sempre **com uma semana de antecedência** (definido numa terça para segunda 14h, a segunda que vem já existe; depois, toda segunda é criada a seguinte), nunca para hoje; cada paciente tem a opção "cobrar faltas" (padrão sim); pausar, retomar, encerrar; editar pode (ou não) mexer na sessão já criada; cancelar ou remarcar UMA sessão não quebra a série. Situações da sessão: agendada · realizada · falta · cancelada pela paciente · cancelada pela terapeuta · remarcada. **Detalhe da sessão**: situação, remarcar, *observações* (administrativas: "remarcou", "chegou atrasada" — quem cuida da agenda vê), *anotações clínicas* (**só a terapeuta**, ver LGPD abaixo), pagamento da sessão (pendente · pago · isento · cancelado; "Registrar pagamento" — Pix, dinheiro, cartão, transferência, sem gateway) e o histórico (quem mudou o quê e quando). Sessão realizada, ou falta cobrada, com valor vira conta a receber no Financeiro (o órgão financeiro da seed — nenhum livro paralelo); as faltas só deixam de ser cobradas se o horário diz que não. `?lead=` abre o paciente de um lead | `ClientsList`, `TimeGrid` / `MonthView` / `ScheduleView` (`@noctusai/lib/calendar`), kit de telas de trabalho, `ClientsMonthSummary`, `SessionDetailDialog`, `ClientDetailPage` |
| `/configuracoes/leitura` | Quem lê as anotações das pacientes: autorização pessoa por pessoa (só administradores; administrar não basta para ler) | `SectionTabsPage`, kit de telas de trabalho |
| `/equipe` · `/financeiro` | Equipe e financeiro (organs da seed) | `TeamPage`, `FinanceRoutedPage` |

Funil: **Lead → Atendimento → Negociação → Fechado**. Cada etapa tem uma etiqueta colorida no cartão e no lead: vermelha "Lead", amarela "Em atendimento" (Atendimento e Negociação), verde "Paciente" (Fechado). **Mover um lead para Fechado cria o paciente** (uma vez só; falha aparece como aviso, não desfaz a mudança) e o lead ganha "Ver paciente". Origens: WhatsApp, Instagram, Indicação, Outro (`backend/app/crm.py` — são dados, mudar não pede migration). Todo número novo que escreve (não-grupo) vira lead em "Lead" com origem WhatsApp; apagar o lead **não** o traz de volta (a conversa persiste — é o desejado). Toda mensagem, recebida ou enviada, atualiza a prévia do cartão.

**Liga/desliga por app (fase de testes)**: cada conexão tem um interruptor (`PUT /api/whatsapp/connections/{id}/enabled`). Desligado, o Nós no Limiar ignora a linha (o webhook responde `disabled` e não grava nada; enviar dá 409) — outros apps no mesmo número continuam respondendo. Uma conexão `borrower` usa a sessão de WhatsApp de outro app: parear/reiniciar/desconectar ficam bloqueados. Com o app desligado, "Apagar dados de teste" (`POST .../purge`, digitando o nome da conexão) apaga conversas, mensagens e os leads automáticos que ninguém editou; leads editados são mantidos, sem o vínculo com a conversa. Detalhes: `KB § INTEGRATIONS/whatsapp.md`.

## Entre Sessões (o app da paciente)

Segundo app ASGI sobre a mesma imagem e o mesmo schema: `app.portal_main:app`. Monta **só** `/api/portal/*` + health e o seu próprio bundle (`frontend/dist-portal`); o boot falha se a tabela de rotas não for exatamente a lista permitida. Nada da equipe existe ali. Contrato: `projects/entre-sessoes/CONTRACT.md`. Órgão da seed: `noctusai_lib.domain.client_portal` (migration `027_client_portal.sql`); textos e nomes em `backend/app/portal/`.

- **Convite → conta → confirmação.** A equipe gera um link de uso único (72 h; o banco guarda só o sha256). Quem usa o link fica em `aguardando_confirmacao` e não vê **nada** até a clínica confirmar que a conta é da paciente (`/api/portal-admin/clients/{id}/access/confirm`). Uma conta por paciente, uma paciente por conta. Pelo e-mail, só uma entrada com **senha** abre o convite (`ENTRE_COM_SENHA`). Login anterior ao convite perde todas as outras formas de entrar (senha, sessões, links, segundo fator, troca de e-mail pendente). Convidar, confirmar, recusar, suspender e reativar exigem administrador da própria clínica.
- **Isolamento.** Paciente e organização vêm sempre da linha da conta (`require_patient`), nunca do pedido. Até 3 contas ativas enquanto o termo não tiver versão aprovada por advogado.
- **Agenda.** `/api/portal-admin/calendar`: sessões, horários semanais previstos e horários livres num só lugar; a Mônica publica um horário livre e coloca uma paciente dentro dele. Quem ocupa um horário compara e move a versão da agenda na mesma transação, então duas pessoas nunca ficam com a mesma hora. A paciente vê só as sessões dela e, ao pedir para remarcar, até 6 horários livres.
- **Remarcação.** Pedido → confirmação, contraproposta ou recusa (`/api/portal-admin/reschedule`); a sessão antiga, a nova e o pedido mudam juntos ou não mudam. Se a equipe mexe na sessão, o pedido aberto é encerrado.
- **Texto cifrado.** O que a paciente escreve só entra no banco cifrado, com uma chave por paciente (`backend/campos_sensiveis.json` lista as colunas; tabelas em `028_field_crypto.sql`). Sem o arquivo de chaves-mestras as rotas com texto respondem 503.
- **Diário.** Rascunho só dela; ao concluir, quem tem autorização lê. Editar depois guarda uma versão pendente, também só dela, até publicar de novo. O que ela escreve **e o que ela marca** é cifrado (as escolhas têm todas o mesmo tamanho) (`app/portal/diary.py`, `030_diary.sql`).
- **Apagar tudo.** `DELETE /api/portal-admin/clients/{id}/portal-data` apaga textos, foto e acesso e destrói a chave dela; cadastro, sessões e financeiro ficam. Excluir o cadastro antes disso responde 409 `TEM_DADOS_NO_PORTAL`.
- **Financeiro dela.** `GET /api/portal/finance`, só consulta; `open_cents` inclui o atrasado.
- **Avisos à clínica.** Sino e WhatsApp, sem nome nem conteúdo (`app/portal/notices.py`, job a cada minuto); falha fica gravada em `portal_notices` com o motivo (`linha_desconectada`, `sem_numero`…).
- **Quem lê.** Autorização nominal (`clinician_grants`, `/api/portal-admin/clinicians`); ser administrador não basta e o suporte da NoctusAI não entra. Cada autorização nova avisa a clínica (`leitura_autorizada`).

## Stack

- **Backend**: FastAPI via `create_product_app()` (porta 8020); `mount_leads` (gancho `on_stage_entered` → paciente), `mount_clients` (pacientes, sessões, horários, pagamentos, resumo do mês, histórico, anotação clínica) e a tarefa diária `app/scheduler.py` (`nosnolimiar_sessoes_materializar`, 00:10 + ao subir: cria a sessão da semana seguinte, idempotente, recupera dias perdidos), conexões + caixa de entrada do WhatsApp (`app/routers/whatsapp_router.py`), proxy `/api/contexto`, `mount_finance`.
- **Frontend**: React via `createProductApp()` + `createProductLayout()` (porta 8240).
- **Banco**: Supabase, schema `nosnolimiar` (migrations 001–030: leads, pacientes (`clients`, `client_sessions`, `client_schedules`, `client_payments`, `client_events` — log imutável, só INSERT/SELECT —, `client_session_notes` — anotação clínica, só service role; 025 revisão do órgão `clients`; 026 `cancelada` → `cancelada_paciente`), `whatsapp_connections|chats|messages`, finance (012 + rev2 020: `fin_ledger_signed_sum`, tables service-role only), `status_pagina`; 023 renames the schema `monica` → `nosnolimiar`).

## Configuração (nomes; valores só no `.env` do servidor)

| Chave | Para quê |
|---|---|
| `ENCRYPTION_KEY` | Fernet: a chave da API do WAHA fica cifrada em `whatsapp_connections` (sem ela o boot em produção falha) |
| `NOSNOLIMIAR_WAHA_BASE_URL` | URL do WAHA **próprio da Mônica**. Sem default; vazio ⇒ criar conexão responde 503 claro. **Nunca** o WAHA compartilhado (single-session, número da linha da Julia, nome legado "One Chat") |
| `NOSNOLIMIAR_WAHA_SESSION` | sessão do WAHA (default `default`) |
| `NOSNOLIMIAR_WAHA_WEBHOOK_HMAC_SECRET` | igual ao `WHATSAPP_HOOK_HMAC_KEY` do WAHA, se ele assinar |
| `REDIS_URL` | tempo real da caixa de entrada (SSE entre workers). Sem Redis e sem a opção abaixo, o boot em produção recusa |
| `NOSNOLIMIAR_INBOX_REALTIME_IN_PROCESS` | `true` declara 1 worker (sem Redis) |
| `AGENTS_URL` / `PRODUCT_URL_AGENTS` | onde fica o produto `agents` (Contexto); `AGENTS_ALLOW_FAKE=true` só em dev |
| `NOSNOLIMIAR_NOTICE_PHONE` | WhatsApp (E.164) que recebe os avisos do Entre Sessões; vazio = aviso registrado como falho, o sino continua |
| `NOSNOLIMIAR_PORTAL_URL` | endereço público do app da paciente (links de convite); default `https://entresessoes.noctusai.com` |
| `NOSNOLIMIAR_PORTAL_SPA_DIR` | bundle do app da paciente (default `frontend/dist-portal`) |
| `NOCTUS_FIELD_CRYPTO_KEYS_FILE` | arquivo das chaves-mestras que cifram o que a paciente escreve (os dois apps; criar, conferir e recuperar: `app/portal/key_ops.py`, roteiro em `projects/entre-sessoes/RELEASE.md`; default `/run/secrets/noctus_field_crypto_keys`) |
| `NOSNOLIMIAR_AGENT_KEY` | chave da definição de agente do Contexto (default `nosnolimiar-leads`) |

## Rodando

```bash
uvicorn app.main:app --reload --port 8020 --app-dir products/nosnolimiar/backend
uvicorn app.portal_main:app --reload --port 8022 --app-dir products/nosnolimiar/backend   # Entre Sessões
cd products/nosnolimiar/frontend && npm run dev
```

## Testes

```bash
cd products/nosnolimiar/backend && pytest          # 122: 401 estrito, inbox -> lead, lead fechado -> paciente, contexto, finance, migrations
cd products/nosnolimiar/frontend && npx vitest run # 10 CRM + finance route
cd products/nosnolimiar/frontend && npx vite build
```

## Dados pessoais (LGPD)

As conversas são dados pessoais ligados à saúde (consultório de psicanálise). **A anotação clínica de cada sessão é dado sensível de saúde (LGPD art. 11)**: fica em tabela própria (`client_session_notes`, sem leitura pelo `authenticated`), só é lida/escrita pelas rotas `GET|PUT /api/clients/sessions/{id}/clinical-note` restritas à terapeuta (administradora da organização; qualquer outro papel recebe 403 antes de qualquer consulta), nunca aparece em lista, agenda, histórico (o log guarda só o fato "anotação salva"), exportação ou contexto de agente/WhatsApp, e a tela a descarta do cache ao fechar. Quem cuida da agenda deve ser membro **não administrador**. As *observações* da sessão são administrativas — não escreva conteúdo clínico nelas. Registro e pendências em `LGPD-WARNINGS.md` (entrada `products/nosnolimiar`) e `KB § PATTERNS/security/lgpd.md`. O contexto da Mônica (`agents.agent_org_specs`) é conteúdo dela, não de pacientes.

## Operação

`ops/agents/` — definição do agente `nosnolimiar-leads` (campos do Contexto) e o script de pré-preenchimento (preparado, não aplicado). Passos de go-live em `ops/agents/README.md`.
