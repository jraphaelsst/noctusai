# PROJECT — Bia v0: agente interna do assistant (chat, contexto de tela, nota com confirmação)

> **Status:** S0 (spec + contrato) entregue 2026-12-11; S1-S15 a despachar.
> **Dono do projeto:** tech-lead · **Branch do S0:** `feat/bia-v0-s0-contract`
> **Produtos tocados:** `assistant` (primário) · `agents` · `social-wiring` (S13, só rota de comando) · `seed` (S1-S5). **Core:** nenhuma migração.
> **Postura de deploy:** chega à produção só atrás do interruptor geral (padrão desligado) e dos portões de privacidade (AC-69..71).
> **Não tocar:** a pasta antiga de agente de mesmo nome em `products/agents/backend/app/agents/` pertence a produto dormente (BD-17). Produtos dormentes recebem zero trabalho.
> **Onde estão os detalhes:** `spec/` (o quê e por quê, ACs, métricas, dados) e `CONTRACT.md` (a interface). **Este arquivo só planeja.**

---

## 1. Contexto e propósito

A Bia é uma agente **interna e sempre ligada**, irmã da Julia (que atende leads). Na v0 ela é só **chat dentro do sistema**: uma bolinha em toda tela do assistant e uma página **Conversas** em `/bia`. Ela lê dados de Processos com as permissões de quem fala, sabe em que tela a pessoa está, **propõe** uma nota de equipe num processo (gravada só após o "ok" num cartão desenhado pelo servidor) e gera propostas de melhoria que só o dono vê. Não há WhatsApp na v0. O conceito de supervisão interno (observar o processo e reportar ao dono) começa aqui em escala mínima e cresce nas fases seguintes (`spec/01`).

## 2. Restrições confirmadas

- **Runtime em `agents`** (agente do Studio no canal `app`); **o assistant é a porta do usuário** (UI, sessão, leituras e escritas ao SW *como o usuário*); **SW não muda como hospedeiro**. *(Evita reconstruir Studio/evals e mantém a Julia isolada.)*
- **A Bia nunca chama SW.** Ferramentas voltam ao BFF com capability por turno. *(Permissão do usuário, nunca mais ampla.)*
- **Escrita só depois do "ok"; o turno não bloqueia.** Aprovação diferida de 15 min.
- **Streaming** ponta a ponta (agents → BFF → navegador).
- **Teto de custo por agente** (US$ 20/mês) separado da Julia; falha fechado.
- **Conversas fora da retenção automática**; eliminação só a pedido/cascata.
- **Propostas só para o dono**; nunca para avaliar pessoas.
- **Aviso imediato sem teto diário**, só ao dono, com dedupe e anti-loop.
- **Rotinas:** resumo diário 20:00 e consolidação semanal domingo 06:00 (America/Sao_Paulo).

## 3. Princípios

Ver `spec/01-visao-e-escopo.md` §7 e `spec/04-seguranca-e-privacidade.md`. Resumo: texto de fora é dado; o modelo propõe e o servidor executa; lista fechada de campos; falha fechada; tudo gera dado.

## 3a. Seed-first

- **Extensão, não fork:** a bolinha do seed (`HelpChatBubble`) ganha pontos de extensão aditivos e opcionais (transporte, modo de conversa, contexto de tela, cartões, feedback). Ao menos dois órgãos novos e pequenos no seed: `screen-context` (provedor + hook) e `AgentConversationsPage`. Os produtos que usam a bolinha hoje não mudam.
- **Vocabulário de quadros** em módulo compartilhado (Python e TypeScript) gerado do §2 do contrato.
- **Ponte para o sino de notificações** do core via novo destino de envio do `agent_inbox`.
- Ordem: provar nos pilotos (assistant) antes de abrir para outros produtos.

## 4. Contrato

`projects/bia-v0/CONTRACT.md` é a fonte única de endpoints, quadros, capability, confirmação, conversas, eventos e erros. Cada fatia embute o trecho que consome e cada teste cita o AC (`test_acNN_…`). Trace: `noctus.dev.ac_matrix spec=projects/bia-v0/spec/02-funcoes-e-criterios.md`.

## 5. Arquivos (S0)

| Arquivo | Conteúdo |
|---|---|
| `spec/01-visao-e-escopo.md` | problema, JTBD, usuários, escopo e fora de escopo |
| `spec/02-funcoes-e-criterios.md` | ACs por função (AC-01..AC-72) com o teste que prova cada um |
| `spec/03-metricas-e-dados.md` | métricas de sucesso, categorias de dados, retenção |
| `spec/04-seguranca-e-privacidade.md` | requisitos obrigatórios S-nn e L-nn mapeados a AC e contrato |
| `spec/05-decisoes-e-pendencias.md` | decisões travadas e pendências (abertas: P-02, P-04, P-05, P-09..P-13; fechadas por BD-20..BD-25) |
| `CONTRACT.md` | a interface |

## 6. Fases (fatias)

Números de migração sempre de `noctus.dev.scaffold_migration` / `next_migration_number` no momento da fatia, nunca à mão.

- [x] **S0 ✅** spec + contrato (este PR). Paths: `projects/bia-v0/`.
- [ ] **S1** `help_chat` (seed backend): campo opcional `contexto_tela` (só guardado; envio ao modelo opt-in) + módulo de vocabulário de quadros. Deps: S0.
- [ ] **S2** órgão `screen-context` + provedor no layout do framework, com padrão derivado da navegação. Deps: S0.
- [ ] **S3** `HelpChatBubble`: pontos de extensão + extração de transcrição/composer; o teste atual da bolinha passa sem alteração. Deps: S1, S2.
- [ ] **S4** órgão `AgentConversationsPage` (lista, busca por nome, renomear, arquivar, reabrir). Deps: S3.
- [ ] **S5** `agent_inbox`: destino de envio para o sino de notificações. Deps: —.
- [ ] **S6** migrações de `agents`: colunas de conversa/mensagem, `conversa_eventos`, aprovações diferidas + eventos + hash, propostas e eventos, avaliações, `ain_*` renderizado do organ. Dono por linha, `REVOKE`, tier declarado. Deps: S0.
- [ ] **S7** turno da Bia no canal `app`: módulo fora da pasta antiga, executor próprio, ferramentas `propor_*`/`sinalizar_melhoria`, `contexto_app`, streaming. Deps: S6.
- [ ] **S8** `agents /api/channels/bia/*`: conversas, feedback, avaliação, consumir/resultado de confirmação, propostas. Deps: S6.
- [ ] **S9** host sempre ligado: handlers, rotinas 20:00 e domingo 06:00, gatilhos de aviso, lembretes. Deps: S5, S6.
- [ ] **S10** conteúdo do Studio (só rascunhos): agente, seções, ferramentas, conhecimento das telas, evals `mecanismo`/`comportamento`/`injecao`. Deps: S7.
- [ ] **S11** assistant: grant por agente (expandir → migrar → contrair depois). Deps: —. *(Bloqueia conceder grant à Bia sem derrubar o de outra agente.)*
- [ ] **S12** assistant BFF: `/api/bia/*`, ferramentas com capability, checagem de contexto, filtro de saída, projeção de campos, lista de habilitados, interruptor. Deps: S8, S11.
- [ ] **S13** SW: `comentario_adicionado` aceita `origem=bia&confirmacao=…` (somente do BFF, só `equipe`) → metadados e rótulo na linha do tempo. Deps: S0.
- [ ] **S14** assistant frontend: transporte da bolinha, publicação de contexto (ficha, lista, demais telas), `/bia`, `/bia/propostas`. Deps: S3, S4, S12.
- [ ] **S15** portão: evals verdes (taxa de impacto 0), `predeploy_check` (assistant, agents, SW), grant emitido, portões de privacidade (AC-69..71), interruptor ligado pelo dono. Deps: todas.

**Paralelismo:** S1+S2+S5+S6+S11+S13 não colidem entre si; depois S3 → S4; S7+S8 (após S6); S9; S10; S12; S14.

**Evals antes de publicar:** ver contrato §12 (mecanismo, comportamento, injeção).

## 7. Perguntas abertas

`spec/05-decisoes-e-pendencias.md` §2 (abertas: P-02, P-04, P-05, P-09..P-13; fechadas por BD-20..BD-25), cada uma com quem decide e o impacto.

## 8. Riscos

1. Re-chave do grant mal feita derruba a agente que já usa o grant do assistant (S11 é pré-requisito).
2. Custo maior que o teto: a Bia para no mês aos 100% (BD-21).
3. Conhecimento das telas derivar da tabela de rotas (P-10).
4. Falso conforto do cartão: o risco residual é aprovação cansada de conteúdo enganoso; mitigado por marca de origem e baixo volume de confirmações.

## 11. Change log

| Data | Mudança |
|---|---|
| 2026-12-11 | S0: spec público e contrato v1.0 criados. |
| 2026-12-11 | Respostas do dono incorporadas (BD-20..BD-25): lembrete incondicional, 80%/100% do teto, links permitidos, primeiro nome, saída de pessoa; contrato v1.1. |
