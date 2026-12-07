# ONE — Processos de venda + sucessão do Gilson · LOG

> Diário de retomada. Se a sessão cair, leia este arquivo primeiro, depois `SPEC.md` (decisões D1–D37)
> e `SUCCESSION-PLAN.md` (plano de sucessão). Entrada nova no TOPO de "Diário"; "Estado atual" é
> reescrito a cada entrada. Sem nomes de clientes, CPFs, telefones ou transcrições (gate ledger-pii).

## Estado atual (2026-12-05, ~23h)

> **Atualização 2026-12-06:** o MVP está em produção e a rev6 está em publicação; vale a entrada mais nova do Diário. As tabelas abaixo são de antes do deploy.

### Frentes

| Frente | Onde | Estado | Próximo passo |
| --- | --- | --- | --- |
| SPEC (D1–D37) | `SPEC.md`, branch `docs/one-processos-venda` | Pushed (c4198d08a) | Registrar decisões novas como D38+ |
| Mockup v4 | `mockup/index.html`; artifact público (versão 1796512764-9380) | Publicado | Atualizar para D34–D36 (NF sem valor; corretor vê valores; financeiro R$/%, alíquota, outros custos) |
| Contrato endpoint | `products/social-wiring/projects/processos-venda-CONTRACT.md`, branch `feat/sw-processos-venda-contract` | rev5, pushed (7f3710361); ACs até AC46 | Fechar Q2, Q4, Q5, Q6, Q9 |
| Seed Wave 1a (record_access, read_cursor) | branch `feat/one-seed-wave1a` | Pushed (b6aa0d22d) | Rebase após o freeze; Wave 1b (`NOC-REMEDIATE[pack-events-keeper]`) |
| MVP backend (SW processo_venda) | branch `feat/sw-processo-venda-mvp` | Completo, pushed (4f88c7e1b) | Na fila do steward (pedido `one-processos-venda-mvp`) |
| MVP frontend + BFF assistant | branch `feat/assistant-processos-mvp` | Completo, pushed (d95a7c1f1) | Mesmo pedido; depois as configurações de produção |
| Importação do legado `processos_venda` | — | Não despachado | Slice separado após o MVP |
| Plano de sucessão | Claude Doc https://claude.ai/artifact/RPKnedtbBPR9NR3dYXmCJA ; snapshot `SUCCESSION-PLAN.md` | rev 11, completo | Decisões do João; conversa com o Gilson |
| Refresh Instagram | Chrome logado como perfil PESSOAL do João | Feito para posts/comentários públicos (Gilson, 10 reels); DMs não legíveis | DMs exigem logar como @one_consultoria ou @gilson_tangerino |
| WhatsApp pessoal do João | — | Não conectado (só a sessão `default` = número da ONE) | Aguardando o .zip exportado ou WhatsApp Web |

### Freeze do dev e rebase

- O `dev` está congelado: o force-push do steward é bloqueado por uma regra do repositório que só o dono libera.
- Depois do DONE do steward, rebasear cada branch: `git rebase --onto <novo-dev> cf10dc47d <branch>` (dev-clean = 6abb915b8).
- Enfileirar sempre via `release_steward action=request` (enqueue de `task_branch` é só do steward).

### Restrições permanentes (do dono)

- Nunca assumir: toda dúvida vira pergunta, em rodadas de AskUserQuestion.
- Nomes de clientes, CPFs e transcrições nunca entram no git nem em relatórios.
- Nada é enviado à Mônica, ao Gilson ou a corretores sem o João aprovar o texto.
- Vista: só sandbox, nunca escrita em produção.
- Deploy em prod autorizado: "eu autorizo deploy para produção de tudo" (registrar prod_consent com a frase).
- Nunca `--no-verify`. Nunca parear o número real do Gilson nem enviar pela linha dele sem perguntar.
- A triagem (WhatsApp/priorizações) é fechada: só Gilson e João. Negociações/contratos: todos, com filtro por corretor.
- Fontes da ONE incluem SEMPRE os estudos do Instagram e dossiês (`_private-studies/gilson-avatar/`, `_private-studies/psimonicatangerino/agente/`, `~/Downloads/Dossie_Gilson…pdf`, `Super Auditoria do Gilson.html`, `ONE-atribuicoes-Tamires-Josi.pdf`).

### Perguntas abertas ao dono

Q2 (devolver exige AAL2?), Q6 (recusada como estado próprio?), Q9 (zip de caso aberto?), papel do João na org ONE, Status compartilhável por link, migração da esteira do Vista, validação das adições ao pack (renovação volta a `recebida`; ITBI na T4; eventos dos sub-passos da T1; `ccv_enviado_para_assinatura`; mapeamento modalidade→trilha), permuta/parcelado direto, previsão de registro de 30 dias, itens jurídicos (guarda, COFECI, DPA), e as 14 decisões do `SUCCESSION-PLAN.md`.

## Diário

### 2026-12-06: MVP em produção, teste ao vivo e rev6

- MVP publicado (prod cfcffcf9b; migrations SW 392 a 401, assistant 024, agents 098). Chaves do canal entre assistant e social-wiring instaladas só no servidor.
- **Dado escrito em produção fora do fluxo normal:** licença do assistant para a ONE, `public.licenses` b2504978-b9cc-45eb-b385-e835cf1c4e79, ativa, manual, 21:04 UTC. Feita por SQL, sem aviso aos usuários ("Conceder sem avisar", decisão do João), por isso não gerou linha de auditoria: este registro é a auditoria.
- Teste ao vivo: 15 defeitos (`products/social-wiring/projects/processos-venda-REV6.md`, seção 0). Os dois graves: não registrava proposta com valor de tabela e não aceitava proposta. Causa: servidor e telas testados cada um contra o seu próprio fake.
- rev6: telas testadas com respostas gravadas do servidor real (171), botões vindos do servidor, três telas, confirmação antes de aceitar.
- Decisões do João: Gilson entra como admin; Marina com acesso de equipe; Financeiro só Gilson e João; UX para pessoas de mais idade; pelo menos 30 vendas de teste em produção (`CENARIOS-LIVE.md`), e os dados de teste FICAM.
- Atenção: uma venda de teste aceita ou encerrada bloqueia o aceite de proposta real no mesmo imóvel. Cancelar libera; se estiver encerrada, reabrir e cancelar.
- Processo de teste já existente em produção: c84f30d2-871b-5886-a423-96e7eb135bf8 (imóvel ONE10514, estado `recebida`).
- Publicação da rev6: a primeira verificação reprovou 895b530dd por falhas nos testes (fuso horário, declaração `CONTRACT_OF`, tipos); reenviada em 2480b8cd3.
- Pendências: conta do Gilson na Equipe; código do celular (MFA) de quem aprova contrato; liberações `processos.dono` (Gilson) e `minuta.aprovar` (Marina, a confirmar); letra pequena no menu e no topo, que são do seed.

### 2026-12-06 (~23h BRT) — MVP completo, pedido de deploy único na fila

- Backend SW `feat/sw-processo-venda-mvp` @ 4f88c7e1b. Suíte completa: 16.806 passaram, 0 falharam (rodada local); módulo processos: 146 testes. Migrations 394–401.
- Frontend + BFF `feat/assistant-processos-mvp` @ d95a7c1f1. BFF: 39 testes; vitest: 38; seed-lib: 47. `vite build` feito do zero numa cópia limpa: OK. Migration 024.
- Revisão de segurança: nenhum P0/P1. As P2 (F1 idempotência por usuário; F2 grant por org) e F3–F8 foram corrigidas, cada uma com teste de prova.
- Pedido de deploy único `one-processos-venda-mvp`, branches em ordem [SW, assistant], status `queued_for_steward`. Os pedidos avulsos anteriores foram retirados.
- Configurações de produção pendentes (sem elas o módulo responde 401/503):
  - no SW: `ASSISTANT_BFF_PUBLIC_KEYS` e `PROCESSOS_AVISOS_MODE` (padrão dry_run);
  - no assistant: `ASSISTANT_SW_BASE_URL`, `ASSISTANT_SW_PROCESSOS_TOKEN` (processos:*), `ASSISTANT_SW_ASSERTION_PRIVATE_KEY` e `ASSISTANT_SW_ASSERTION_KID`.
- Adiados com NOC-REMEDIATE: apagar e vincular documento, apontamentos e pdf da minuta, pasta zip, resumo diário, canal de e-mail, probe do CHECK de status, jti no Redis (SW roda 1 worker) e a projeção da lista (até 200 processos).

### 2026-12-05 (~22h) — conhecimento de system design aplicado ao MVP

- Pergunta do João: as lições do curso do especialista estavam nos blocos de implementação? Não estava. Passa a estar.
- Checklist enviado aos dois agentes (fontes: `system-design/01-knowledge/s3-insights-part{1,2}.md` e `KB § PATTERNS/architect/database-selection.md`):
  - perfil de carga primeiro e YAGNI: ~15 processos e ~10 usuários, então só Postgres, sem cache e sem fila;
  - consistência por operação: aprovação, financeiro e transições usam o primário; o cliente lê o que acabou de gravar;
  - avisos como consumidores dos eventos (outbox), nunca gravação dupla;
  - mutações idempotentes;
  - autenticação não é autorização;
  - filtro, ordenação e paginação na API;
  - núcleo livre de framework;
  - uma linha de "o que abrimos mão" por escolha não óbvia.
- Gate antes do deploy: a revisão de segurança e arquitetura confere esse checklist no relatório dos agentes.
- Pendente (fix durável): promover os candidatos de `system-design/02-methodologies/README.md` (intake por requisitos, perfil de carga, registro de trade-off) a padrões do KB que pertencem ao `architect`.

### 2026-12-05 (~21h45) — decisões D38–D40 (WhatsApp com a Mônica, 20:49–20:56; confirmadas pelo João)

- D38: o Gilson não preenche nada; as secretárias e a Marina preenchem tudo. O Gilson vê e decide. As telas precisam ser simples e "afiadinhas" para ele.
- D39: a liberação para a equipe é feita em pequenas etapas, e depois se conecta tudo ("vai liberando pequenas etapas").
- D40: a entrada é em alto nível: primeiro a lista de processos e a etapa atual de cada um.
- Entrega: o João prometeu o MVP inteiro para a manhã de 06/12, então vai tudo junto para prod. Os agentes commitam por etapa (1: lista, caso, trilha, upload e histórico; 2: versões e aprovação; 3: financeiro e avisos) como fallback se o tempo acabar.
- Andamento: o backend tem as migrations em 794bc5eca; o frontend tem MoneyInput, DateField e MaskedInput em 590000ac5 (os dois ainda não foram enviados ao remoto).

### 2026-12-05 (noite) — sucessão + refresh do Instagram

- Plano de sucessão escrito no Claude Doc (9 seções) e enriquecido com os estudos do Instagram e dossiês (regras do Gilson, checklist antes do sinal, cláusulas obrigatórias, gaps novos, contradições). Snapshot em `SUCCESSION-PLAN.md`.
- Correção: o financiamento é da Marina de ponta a ponta; a Mônica é reserva (a parte de financiamento do questionário da Mônica foi respondida pela Marina). Memória do checkpoint corrigida.
- O questionário do Gilson está SEM resposta; a parte da Mônica no dela também.
- Refresh do Instagram (Chrome logado como perfil pessoal do João → DMs fora de alcance):
  - @gilson_tangerino: 10 reels de 17/11 a 01/12. Destaque: 30/11 (juros baixos x momento de comprar) com ~20,7 mil plays, 638 curtidas, 37 comentários. Comentários: 245 no total, 114 do público (top-level); 85 respondidos pela equipe (~75%, melhor que na auditoria de 22/11). Duas dúvidas reais sem resposta:
    renegociar/portar o financiamento se os juros caírem em 2027; e multa de 2% na promessa de compra se a Caixa não aprovar o crédito.
    A segunda confirma a cláusula de condição de crédito do modelo da ONE (SUCCESSION-PLAN.md) como dor recorrente do público.
  - @psimonicatangerino: 12 reels de 17/11 a 03/12. Destaque: 30/11 "Por que tão longe???" com ~72 mil plays, ~4 mil curtidas e ~2,8 mil comentários (fora do padrão; checar se é CTA por palavra-chave). Pouco relevante para a operação da ONE.
- MVP: agentes de backend e frontend rodando; steward segue ligado e entrega em prod quando verde.
- Servidor MCP `noctusai` desconectado: usar `python mcp/noctusai/cli.py` como fallback.

### 2026-12-05 (dia) — decisões D28–D37 e mockup v4

- Ver `SPEC.md` (D28–D37) e o histórico de commits desta branch.
