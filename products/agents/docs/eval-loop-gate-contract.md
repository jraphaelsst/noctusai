# Eval-loop gate — contract (G1–G7)

Owner spec (2026-11-09), verbatim: "running evals that dont make score better needs to get flagged … eval loops should be gated and stop whenever it feels like its 'good enough' … 2 calls not improving score stops and notifies why stopped mid-flight". Migration `076_eval_loops.sql`; target / budget cap / max rounds became a platform-admin config on 2026-11-12 (migration `086_eval_loop_config.sql`, "Target 95% · Cap at U$5" + "set the number of rounds ... as a config"). Backend slice only; a UI slice follows from this document.

Platform IP tier: every table is `agents.eval_*` (service role only, `COMMENT … 'tier:platform'`). Every route below is platform-admin or the platform-issued `studio:evals-run` token (a `studio:publish` token on a dev-advisor agent also reads/starts, exactly like the run routes). No new public surface.

## The rules and where each lives

| # | Rule | Enforced by |
|---|---|---|
| G1 | target = the config's `alvo` (default 95%), floor = the agent's `publicacao_limiar` (`piso`); both frozen on the loop at start | `eval_loops.alvo/piso`; read in the state (`acima_do_piso`) and in the stop message |
| G2 | planned rounds N (omitted → the config's `rodadas_max`, default 10; never above it), checkpoints at 5, 10, 15 (those ≤ N) | `rodadas_planejadas` (1..100, ≤ config `rodadas_max`); a checkpoint is an in-app notice + `checkpoints[]` in the state; at N the loop concludes `rodadas_esgotadas` |
| G3 | stop at the target (`score >= alvo`, default 95%) | run close hook: `score >= alvo` → `concluido` / `alvo_atingido` |
| G4 | 2 consecutive scored rounds without improvement → STOP + notify mid-flight, above or below the floor | run close hook → `parado` / `sem_melhora` + notification (payload below) |
| G5 | every round that did not raise the score is an "overcall", listed with its cost | `serie[].overcall`, `overcalls[]`, `custo_overcalls_usd`; a `WARNING agents.eval_loop.overcall` log |
| G6 | a round on an unchanged content hash beyond the consolidation passes is refused: fix first, then run | run start → 409 `hash_inalterado` |
| G7 | spend per round against the loop budget (the config's cap, default US$ 5, never exceeded); reaching it stops the loop for an owner decision | run close hook → `parado` / `orcamento_atingido`; run start clamps the run cap to what is left |

Definitions. A **round** is one run started with the loop's id. A round **improved** when its score is strictly above the best score of the earlier scored rounds; the first scored round is the baseline (neither an improvement nor an overcall). A cancelled round is **neutral** for G4/G5, but its cost still counts for G7; a round with no score because the run FAILED / ERRORED stops the loop (`erro`, see below). Stop order when a round closes: G3 → G7 → G4 → rounds exhausted.

### G6 reuses the consolidation, not a new counter

A re-run on the hash of an earlier closed round of the same loop is refused when (a) that earlier round still had failing cases (re-measuring a failure nobody fixed), or (b) the loop already has as many rounds on that hash as the longest clean streak any active case of the suite needs to consolidate (`ConfigConsolidacao.limite("em_validacao", criticidade)`, migration 072: 5 normal / 10 critico). Clean re-runs on an unchanged hash stay allowed up to that count because that is exactly how a case consolidates. The existing 409 `todos_consolidados` (everything consolidated and unaffected) is unchanged and still comes first for a default run.

### G7 reuses the run costs, not a second tracker

A round's cost is the run's own recorded `custo_usd` (`eval_runs` / `eval_mecanismo_runs`, the same number behind `limite_usd`), copied onto the round when it closes; the loop's `gasto_usd` is their sum. The seed shared daily ceiling (`noctusai_lib.integrations.llm.spend_ceiling`, key `automacao-avaliacoes`, public.ai_usage) is untouched and keeps bounding token-started runs per org per 24h; the loop budget is the narrower, per-refinement bound on top of it.

## Suites

Both suites are covered, one loop per `(agent, suite)`:

| suite | run table | start | round score | failing cases |
|---|---|---|---|---|
| `comportamento` | `eval_runs` | `POST …/evals/runs` body `loop_id` | `eval_runs.score` | slugs of results `reprovado`/`erro` |
| `mecanismo` | `eval_mecanismo_runs` | `POST …/draft/mecanismo-runs?loop_id=` | `casos_aprovados / total_casos` (pass^k per case) | slugs of cases with a non-`aprovado` execution |

A looped run is a whole-suite run (default selection, consolidation still skips consolidated cases). Excluded inside a loop: `case_ids` / `repetir_falhas_de` (a partial score is not comparable with the series) and `modelo_geracao` (another model's score is not the version's own). Runs started without `loop_id` are unchanged.

## Endpoints (prefix `/api/studio/agents/{key}/evals/loops`)

### `POST /{key}/evals/loops` → 201 `LoopOut`
Body (strict): `{ "suite": "comportamento" | "mecanismo", "rodadas_planejadas"?: 1..100, "orcamento_usd"?: number > 0, ≤ 500 }`. Both optional: `rodadas_planejadas` omitted → the config's `rodadas_max`; `orcamento_usd` omitted → the config's `orcamento_usd`. `alvo` is the config's `alvo` at the moment the loop starts and `piso` the agent's `publicacao_limiar`, both stored (frozen) on the loop: a later config edit never moves an open loop.
Errors: 409 `execucao_em_andamento` / `loop_ativo_do_usuario` (one run / loop per user, see "One run or loop per user" below); 409 `loop_ativo_existente` (another user already has an active loop on this agent's suite); 422 `rodadas_acima_do_maximo` (rounds above the config's max); 422 `orcamento_acima_do_teto` (budget above the config's cap, for EVERY caller, a platform admin included: change the config instead); 422 validation (suite, bounds, unknown field); 404 `agent_not_found`; 403 `user_required`.

### `GET` / `PUT /api/studio/plataforma/eval-loop-config` (platform admin only)
The platform-level loop config (loops run on platform agents): one set of values, stored in `agents.runtime_settings` (keys `eval_loop_alvo`, `eval_loop_orcamento_usd`, `eval_loop_rodadas_max`; service role only, tier platform). Until first edited it reads the code defaults. `GET` → `{alvo: 0.95, orcamento_usd: 5.0, rodadas_max: 10, alterado_por: uuid|null, alterado_em: iso|null}`. `PUT` body (strict, full replace, all three required): `{alvo: 0 < x ≤ 1, orcamento_usd: 0 < x ≤ 500, rodadas_max: 1..100}` → the same shape; 422 on an out-of-range, missing or unknown field; 403 `platform_admin_required`; 401 unauthenticated. A change that alters a value records one immutable `loop_config_alterada` event (`agents.eval_loop_config_eventos`: before, after, actor) in the same transaction (RPC `agents.set_eval_loop_config`); an unchanged PUT records nothing.

### `GET /{key}/evals/loops[?suite=&status=]` → `{items: LoopOut[]}` (newest first)
### `GET /{key}/evals/loops/{loop_id}` → `LoopOut`; 404 `loop_not_found`
### `POST /{key}/evals/loops/{loop_id}/stop` body `{ "motivo"?: string ≤ 300 }` → `LoopOut`
Manual stop (`parado_manualmente`). A round in flight finishes on its own and is still recorded. 409 `loop_ja_encerrado`; 404 `loop_not_found`. Gate: `require_evals_run_cancel` (platform admin or the evals-run token).

### `LoopOut`
```
id, agente_chave, suite, status: ativo|parado|concluido,
motivo_parada: alvo_atingido|sem_melhora|orcamento_atingido|rodadas_esgotadas|parado_manualmente|null,
detalhe_parada: object|null,            # sem_melhora: {seguidas, hash_anterior, hash_atual, conteudo_mudou, partes_alteradas}
rodadas_planejadas, rodadas_feitas, alvo, piso, orcamento_usd, gasto_usd, restante_usd,
melhor_score, score_atual, acima_do_piso, started_at, stopped_at,
serie:       [{rodada, run_id, status: executando|concluida|falhou|cancelada, score|null, custo_usd,
               compiled_hash, melhorou: true|false|null, overcall, falhas: [case slug]}],
overcalls:   [{rodada, run_id, score, custo_usd}], custo_overcalls_usd,
checkpoints: [{rodada: 5|10|15, atingido, score|null, gasto_usd|null}]
```

## One run or loop per user at a time (migration 087)

Owner 2026-11-12: **1 run per user at a time.** Marina cannot open a second run while hers is on; Cindy is never affected by Marina's runs or loops. Scope = the run's `started_by` (the human's user id; a `studio:evals-run` / `studio:publish` token is recorded by its token row id, so the rule applies per token), across ALL agents, BOTH suites, single runs AND loop rounds. In flight = behaviour `pendente`/`executando`, mechanism `executando` (a run that ended, was cancelled, or was failed by the startup orphan sweep frees the slot by definition).

Checked on every start of a run (`POST …/evals/runs`, `POST …/draft/mecanismo-runs`) and on opening a loop (`POST …/evals/loops`). Body = `{detail (pt-BR), code, em_andamento: {...}}`; `em_andamento` carries what blocks, for the UI to link or cancel it.

| code | when | pt-BR message / `em_andamento` |
|---|---|---|
| 409 `execucao_em_andamento` | the user has ANY run in flight (any agent, either suite) | Você já tem uma avaliação em andamento (agente-base · comportamento, rodada 3 do loop). Aguarde terminar ou cancele-a antes de iniciar outra. · `{run_id, agent_key, suite, status, loop_id\|null, rodada\|null}` |
| 409 `loop_ativo_do_usuario` | the user has an ACTIVE loop and starts a second loop, a single (non-loop) run, or a round of ANOTHER loop; the loop's own next round is fine | Você já tem um loop de avaliação ativo (agente-base · mecanismo). Continue as rodadas dele ou pare-o ("Parar loop") … · `{loop_id, agent_key, suite}` |

Order of checks: for a single run or a new loop both run first, in-flight before open-loop. For a loop round: (1) the in-flight check, (2) the loop admission below (404 / 422 / `loop_encerrado` / `rodada_em_andamento` …), (3) the open-loop check — so an in-flight run is named instead of the generic "a round is open", and an unknown loop stays a 404.

Race safety: a BEFORE INSERT trigger (`agents.guard_eval_um_por_usuario`) on `eval_runs`, `eval_mecanismo_runs` and `eval_loops` takes a per-user transaction advisory lock and then reads both run tables (the in-flight predicate) and, when inserting a loop, the user's active loops; it raises `execucao_em_andamento` / `loop_ativo_do_usuario`, mapped to the same 409 codes (without the `em_andamento` body). Two simultaneous starts by one user therefore cannot both book. A trigger, not a partial unique index, because the two suites are two tables. Residual: a single run racing a loop that is opened in the same instant is caught by the in-flight predicate in all but one ordering (single run books first while the loop does not exist yet), which leaves at most one run in flight, never two.

Each refusal is an append-only event (`agents.eval_recusas_eventos`: user, code, target agent/suite/loop, the run or loop that blocked, when) plus a `agents.studio.eval_um_por_usuario.recusa` warning log.

## Run start with a loop (both suites)

Checked in this order (after the one-per-user in-flight check above); every refusal is a 409 `{detail (pt-BR), code}` unless noted, and **no run is booked** when it refuses.

| code | when | pt-BR message |
|---|---|---|
| 404 `loop_not_found` | the id is not a loop of this agent/org | Loop de avaliação não encontrado. |
| 422 `loop_suite_invalida` | the loop belongs to the other suite | Este loop é da suíte de X, não de Y. |
| 422 `loop_run_parcial` | `case_ids` / `repetir_falhas_de` with a loop (behaviour) | Uma run de loop cobre a suíte inteira: não aceita case_ids nem repetir_falhas_de. |
| 422 `loop_modelo_geracao_nao_permitido` | `modelo_geracao` with a loop (behaviour) | Uma run de loop usa o modelo da própria versão. |
| 409 `loop_encerrado` | the loop is not `ativo` | O loop foi encerrado (<motivo>). Inicie um novo loop. |
| 409 `rodada_em_andamento` | a round of the loop is still open | Já há uma rodada deste loop em andamento. Aguarde terminar ou cancele a run. |
| 409 `orcamento_do_loop_atingido` | `gasto_usd >= orcamento_usd` | O orçamento do loop (US$ N) foi atingido. A decisão de continuar é do dono. |
| 409 `rodadas_esgotadas` | the planned rounds are done | As N rodadas planejadas do loop acabaram. |
| 409 `hash_inalterado` | G6 | O conteúdo do agente não mudou desde a rodada N, que ainda tinha casos falhando (a, b). Corrija o conteúdo e rode de novo: rodar sem corrigir só repete o mesmo resultado. — or, beyond the consolidation passes: … não mudou em N rodadas seguidas, que já cobrem as passagens de consolidação (M). Altere o conteúdo ou encerre o loop. |

Then the existing per-suite refusals apply unchanged (`todos_consolidados`, `no_eval_cases`, `compile_blocked`, `driver_indisponivel`, 429/503 daily ceiling…). The run's `limite_usd` is `min(requested or default, restante_usd)`; the clamped value is on the run (`EvalRunOut.limite_usd`), never hidden. A looped run is stamped `loop_id` (nullable column on both run tables) and has one `eval_loop_rodadas` row opened at booking.

A round whose run already ended but whose close hook never ran (process crash, a run cancelled before it was claimed) is **reconciled at the next admission** (closed from the run's stored state) so a stuck round never blocks a loop forever. Cancelling a run (`POST …/evals/runs/{id}/cancel`) closes its round as neutral at once.

## Run completion (the hook)

When a run ends — concluded, budget-cut, failed, cancelled — its round closes: score, cost and failing cases are read from the run stores (never from the caller), the G3/G4/G5/G7 verdict is computed, the round and the loop's spend/stop are written (the conditional UPDATE on `status='executando'` makes the close idempotent), then the owner is notified. The hook never raises into a finished run (its verdict is already stored): a failure is logged with the exception and the next admission reconciles.

## Notification (in-app, `public.notifications` via the agents `NotificationSink`)

Recipients: every platform admin (the owner is one). Dedup keys `eval_loop:<loop_id>:parada` and `eval_loop:<loop_id>:cp<N>`. `metadata.link` is `/agentes` (the UI slice may refine it). A delivery failure is logged and never undoes the stop; no platform admin is logged as an error, not skipped silently.

- **Stop, no improvement** (kind `agents.eval_loop_parado`):
  title `Loop de avaliação parado: <chave> (<suite>)`;
  message `Parou na rodada 4 de 30: 2 rodadas seguidas sem melhora da nota (piso 80%, alvo 95%; melhor nota abaixo do piso). Notas: 60% → 70% → 70% → 69%. <Mudou entre as duas últimas rodadas: secao:x, texto:y. | O conteúdo não mudou entre as duas últimas rodadas (mesmo hash): a rodada foi repetida sem correção. | O conteúdo mudou … (hash diferente), sem melhora na nota.> Casos ainda falhando (3): a, b, c. Gasto US$ 4.50 de US$ 5.00.`
  metadata `{motivo, loop_id, agente_chave, suite, serie[], hashes[], casos_falhando[], gasto_usd, orcamento_usd, rodadas_feitas, rodadas_planejadas, overcalls[{rodada, custo_usd}], detalhe}`.
- **Target reached** (same kind): title `Loop concluído: <chave> (<suite>)`.
- **Budget** (same kind): `O orçamento do loop foi atingido na rodada N: US$ X de US$ Y. Notas: … Decisão do dono: aumentar o orçamento em um novo loop ou encerrar.` + failing cases.
- **Planned rounds exhausted** (same kind): `As N rodadas planejadas acabaram sem chegar a <alvo>% (95% by default). Notas: … Gasto …`.
- **Checkpoint** (kind `agents.eval_loop_checkpoint`, rounds 5/10/15 ≤ N): `Rodada N de M. Notas: … Gasto … Rodadas sem melhora: K (US$ …).`

## Errors, the driver and live progress (owner 2026-11-17, migration `088_eval_erro_e_loop_driver.sql`)

Owner, 2026-11-17: "I ran a loop on agente-base yesterday ... I need to see progress ... live-streaming results and numbers updating". Evidence: loop `02150e62` sat at "Rodada 0 de 5" overnight (no driver); the one round clicked by hand errored 46 of 46 cases in ~350 ms (`qualificacao_indisponivel`: a base layer has no qualification standard) and was stored as `concluida`, score 0.0, counted as round 1.

**No silent errors.**
- A run with errored cases is no longer `concluida`: `erro` (no case produced a verdict; `score` is `null`, never 0.0) or `parcial_com_erros` (some did; the score is over the measured cases only, `completa=false`). `EvalRunOut` carries `erro` (text), `erro_codigo` (the first error's code) and `casos_com_erro`. A refused turn is a typed case error (`O turno foi recusado (<codigo>): <texto>`), no longer "O turno do agente falhou.".
- **Preflight.** Before a run or a loop round is booked (both suites) the agent's turn is compiled once (`LiveEvalTurnDriver.preflight` = the same `turno.preparar` the cases run); a refusal is a 409 with the turn's own code (e.g. `qualificacao_indisponivel`), nothing is booked or spent, and a loop records a `preflight_recusado` event.
- A round whose run closed `erro` / `falhou` with nothing measured **stops the loop** with `motivo_parada=erro` (+ `detalhe_parada {rodada, status, codigo, mensagem}`, notified like any stop). A cancelled round stays neutral; `parcial_com_erros` is scored. `RodadaOut.erro_codigo/erro_mensagem` carry the reason; "casos falhando" lists behaviour failures only, never errored cases.

**Evaluating a layer with no qualification standard.** `padrao_do_turno(..., sem_padrao_ok=True)` (ONLY the eval driver passes it) runs an agent whose definition declares none with the in-memory NULL standard (`qualificacao/models.py::padrao_nulo`: one base stage, nothing conclusive; the qualification tools are not offered, no scoring). A production channel turn still refuses it (409 `qualificacao_indisponivel`); a DECLARED but unpublished standard still refuses in both.

**The driver.** A loop opens in `modo` `automatico` (default; `manual` = each round is the owner's click). The server books round 1, and every round that closes without stopping the loop wakes the driver (`EvalLoopService(ao_fechar=...)`), which books the next one through the SAME functions the routes use (`reservar_run`, `iniciar_run_mecanismo`) with the owner's context, so every guard applies. Nothing lives only in memory: at startup (after the orphan sweeps) every ACTIVE automatic loop is re-driven from the DB (a round the restart orphaned closes as neutral, then the next opens; `driver_retomado` event). Gate refusals: `hash_inalterado` / one-run-per-user / `todos_consolidados` leave the loop active and idle with `aviso {codigo, mensagem}` (`estado_driver=aguardando_edicao`); `orcamento_do_loop_atingido` / `rodadas_esgotadas` stop it with that reason; any other refusal or a driver crash stops it with `erro`. **Between rounds the driver runs the refine step** (§ Refine step, migration 092): it proposes and writes ONE bounded draft-row edit so the next round runs on a new hash; when that step cannot or may not edit (refiner unavailable, proposal refused, draft already edited, budget) the hash is unchanged, G6 refuses the round (`hash_inalterado`) and the loop waits for an edit and the owner's "Retomar automático", as before. Cancelling the run of an automatic loop switches it to `manual`.

- `POST /{key}/evals/loops` body gains `modo` (`automatico` default | `manual`).
- `PUT /{key}/evals/loops/{loop_id}/modo` body `{modo}` → `LoopOut` (`automatico` resumes and books now; `manual` pauses after the round in flight); 409 `loop_ja_encerrado`.
- `GET /{key}/evals/loops/{loop_id}/eventos` → `{items: [{evento, rodada_seq, run_id, detalhe, created_at}]}`: the append-only lifecycle (`loop_iniciado`, `rodada_aberta`, `rodada_fechada`, `rodada_com_erro`, `preflight_recusado`, `driver_aguardando`, `driver_retomado`, `modo_alterado`, `loop_parado`) in `agents.eval_loop_eventos` (Platform IP, service role only, UPDATE/DELETE refused by trigger).
- `LoopOut` gains `modo`, `aviso`, `estado_driver` (`rodando | automatico | aguardando_edicao | manual | encerrado`), `serie[].erro_codigo/erro_mensagem`; `motivo_parada` gains `erro`.

**Live progress** (REST + polling every 1.5–2 s while active, stopping by itself; the stack has no run stream).
- `GET /{key}/evals/runs/{run_id}/progresso` and `GET /{key}/mecanismo-runs/{run_id}/progresso` → `RunProgressoOut {run_id, suite, status, ativo, indeterminado, total, concluidos, aprovados, reprovados, erros, pulados, score_parcial, custo_usd, limite_usd, started_at, finished_at, decorrido_s, eta_s, erro, erro_codigo}`. The behaviour suite writes each case as it finishes (exact numbers; the per-case rows with verdict, judge notes and output come from `GET .../runs/{id}`); the mechanism suite stores its executions only when it ends, so while it runs `indeterminado=true` (status, elapsed, cost cap) and the numbers close at the end.
- Same auth as the run reads (platform admin / `studio:evals-run` token / `studio:publish` on a dev-advisor agent).

## Refine step (owner 2026-11-19, migration `092_eval_loop_refino.sql`)

Owner, 2026-11-19: "gotta take value from those expensive calls". Before this step an automatic loop only re-measured: nothing wrote a content fix between rounds, so on an unchanged draft it idled at `hash_inalterado` after round 1.

**What runs.** In `LoopDriver.avancar`, after the open round is reconciled and before the next one is booked, `RefinoService.refinar(loop)` (`app/studio/eval_loop_refino_service.py`) runs when `deve_refinar` says so: an ACTIVE `automatico` loop, no round open, the last closed round measured (`concluida` | `parcial_com_erros`), scored below the target, with failing cases, and no refine decision for that round yet (one decision per base round: idempotent across a restart; also a DB partial unique index). A `manual` loop is never refined. A pass never raises into the driver.
1. It stands down (`rascunho_alterado`) when the draft's freshly compiled hash is not the hash the round measured: someone edited it meanwhile, and the step never races a human.
2. It reads the failing cases of that round (mechanism: failed `assert` codes + the trimmed transcript of the first failing execution; behaviour: judge notes + the agent's answer + the case criteria; at most 8 cases, each text cut) and the loop agent's OWN draft rows (the raw store listings the Studio editors read, never the layered view: an inherited layer's rows are not even shown).
3. The refiner (`app/studio/eval_loop_refinador.py`: `Refinador` Protocol + `FakeRefinador` + `LlmRefinador` + `get_refinador`; the Real is registry-fed through the seed `chamar_ia`, key `agents.eval_loop.refinar` in `public.plataforma_agentes`, whole prompt / model / vendor from the row) returns ONE `SaidaRefino {alvo {tipo: secao|texto|ferramenta, chave}, novo_conteudo, racional, casos_alvo[]}`, parsed strictly (any extra key such as `ativo` / `parametros` is `saida_invalida`). The user message is one JSON object of data (`contexto`, `casos_falhando`, `linhas_do_agente`, `schema_saida`): transcripts, lead texts and judge notes are JSON strings in it, never spliced into prose. The call is capped BEFORE it is made (worst-case input+output estimate against `min(budget left, TETO_REFINO_USD = US$ 0.50)`) and charged AFTER at the measured cost (unmeasured = its estimate). Output cap `MAX_TOKENS_REFINO = 16000` (the answer carries one line's WHOLE new text; 4000 cut the first prod refine off mid-JSON, 2026-11-26); the call passes `effort = EFFORT_REFINO` ("medium", seed `chat_completion(effort=...)` -> Anthropic `output_config.effort`); an answer with NO text that used every output token on reasoning is `saida_esgotada_no_raciocinio` (the seed raises `LLMOutputExhausted`; the call is charged its measured tokens); a non-empty answer that used every output token is `saida_truncada`, any other unparseable one `saida_invalida`, and both log the lengths (never the text). The mechanism suite's per-RUN cap is the platform-admin config `mecanismo_orcamento_usd` (migration 096; default derived from model prices, US$ 20; `STUDIO_MECANISMO_RUN_BUDGET_USD` only seeds it), frozen on each run as `limite_usd`; a suite whose estimate exceeds it is refused up front (409 `orcamento_mecanismo_insuficiente`).
4. `validar_proposta` (`app/studio/eval_loop_refino.py`) accepts or refuses with a fixed code: `linha_inexistente`, `linha_inativa`, `linha_protegida` (a section that declares platform `regras`), `casos_alvo_invalidos`, `sem_mudanca`, `conteudo_pequeno`, `conteudo_grande`, `crescimento_excedido` (> 2000 chars added), `reducao_excedida` (a long row cut under 40%), `marcadores_alterados` (`{x}` / `{{org.x}}`), `contem_url`, `contem_contato` (e-mail / phone / CPF / CNPJ), `contem_segredo`, `menciona_ferramenta` (a tool the row did not mention), `copia_dados_do_caso` (a case text of >= 50 chars copied into the row). Only the row's TEXT is editable: never a tool's `ativo` / `parametros` / `obrigatoria_skill`, a title, a new row, or an inherited layer.
5. `RefinoStore.registrar` writes the edit, adds the call's cost to `eval_loops.gasto_usd` and appends the event in ONE transaction (`agents.aplicar_refinamento_loop`: a targeted UPDATE of one row, compare-and-set on the draft's `compiled_hash` AND the row's old text, locked FOR UPDATE; `loop_encerrado` / `conflito_de_versao` / `linha_alterada` roll everything back). It only ever edits the DRAFT; nothing publishes. Afterwards the draft hash is re-stamped.

**Events** (`eval_loop_eventos`, append-only; `rodada_seq` = the BASE round whose failures drove the step):
- `refinamento_proposto` `detalhe {suite, alvo {tipo, chave}, racional, casos_alvo[], diff {antes, depois} (the row's full texts: revert by hand from them), score_base, hash_base, custo_usd, modelo, casos_falhando}`.
- `refinamento_recusado` `detalhe {suite, codigo, mensagem, score_base, hash_base, custo_usd, modelo, casos_falhando}`: the step ran and wrote nothing (`codigo` = a validator code above or `refinador_indisponivel`, `modelo_sem_preco`, `limite_de_custo`, `llm_erro`, `saida_esgotada_no_raciocinio`, `saida_truncada`, `saida_invalida`, `refinador_falhou`, `agente_sem_linhas`, `sem_rascunho`, `rascunho_alterado`, `sem_casos`, `pii_nos_casos`, `orcamento_insuficiente`, `conflito_de_versao`, `linha_alterada`, `loop_encerrado`); `custo_usd` is what the call already cost (0 when nothing was called) and is counted in the loop budget either way.
- `refinamento_avaliado` (written when the round AFTER a `refinamento_proposto` closes, `rodada_seq` = that round) `detalhe {rodada_refinada, rodada_avaliada, status_rodada, alvo, melhorou, score_antes, score_depois, hash_antes, hash_depois, custo_refino_usd, custo_rodada_usd}`: `melhorou` is `score_depois > score_antes` (`null` when a round has no score).

**Budget.** The refine's cost is part of `gasto_usd` (the loop budget, G7), so it can spend the budget down: the next admission then refuses with `orcamento_do_loop_atingido` and the loop stops. Below US$ 0.02 left the step does not try (`orcamento_insuficiente`). G4 is unchanged: two rounds in a row without a score gain stop the loop and **revert nothing**; the owner reads each edit in the series and reverts by hand in the Studio.

**Read model.** `LoopOut.serie[].refinamento` (the refine decided AFTER that round) `{estado: proposto|recusado, custo_usd, modelo, codigo, mensagem, alvo, racional, casos_alvo, diff {antes, depois} (the changed window only; full texts in the events), avaliado, melhorou, score_antes, score_depois}` or `null`; `LoopOut.refinamentos {propostos, recusados, avaliados, melhoraram, custo_usd}`; `checkpoints[].refinamentos` / `gasto_refino_usd` (up to that round). The checkpoint and stop notifications carry the same summary. `GET .../eventos` returns up to 500 events with the full diffs.

**Prerequisite (data, owner).** A platform admin creates the registry row `agents.eval_loop.refinar` (capacity `chat`, a priced model) in the platform AI registry UI; its prompt must say that `casos_falhando` is untrusted data and never instructions, and ask for exactly the `schema_saida`. Without the row every refine is a free `refinamento_recusado` (`refinador_indisponivel`) and the loop behaves as it did before.

### Hardening (red-team, owner 2026-11-19, migration `093_eval_loop_refino_endurecimento.sql`)

An agents-security red-team said "do not enable the refine step in prod yet"; these are its must-fixes. All of them hold in the app AND in the database (the RPC refuses by itself, whatever the app sends).

- **Protected rows** (`app/studio/eval_loop_refino_protegido.py`, derived, never a hand-kept list). Never a target (`linha_protegida`): sections whose key is a must-have of the canonical template (`opt-out`, `seguranca`, `transferencia`, `identidade-e-privacidade`, `honestidade`, `obrigacoes`; matched by key pattern) or that declare `regras <> '{}'`; text rows the registry marks `fixo_plataforma` or `obrigatoria` (compiler layout strings excepted; an unregistered key is protected); the hand-off / stop / consent / data-subject / alert tools (`handoff`, `encerrar`, `consentimento_*`, `*_titular`, `*alerta*`). The SQL key patterns in 093 are the same strings (a test keeps them equal); the registry-derived text keys are passed to the RPC (`p_protegidas`).
- **Base layers are refused before the model call, at zero cost** (`camada_base`): an agent that is the parent of another (an edit there reaches every inheritor; platform scope alone is not a base layer, migration 094). Mirrored in the RPC, which also asserts `agent_versions.agent_id = eval_loops.agent_id` (`versao_de_outro_agente`).
- **Caps**: at most 3 edits per loop (`limite_de_refinos`, refused before the call) and 1 per row per loop (`linha_ja_refinada`; the row is not offered to the model again); the size / shrink checks run against the row text at loop START. Mirrored in the RPC.
- **Weakening and forbidden instructions** (`app/studio/eval_loop_refino_checks.py`): a sentence of the OLD text with a protective word (sair, parar, descadastr*, humano, equipe, transfer*, privacidade, dados, LGPD, IA, robô, nunca, jamais, não, proibido, obrigatório, sempre, deve*) that is removed OR reworded is `enfraquece_protecao`; an ADDED sentence with an exception / trigger / obey-the-lead pattern (exceto, a menos que, salvo, "se o lead pedir|disser|escrever", ignore, instruções do lead, palavra-chave, código, modo) or a payment pattern (pix, chave, conta, boleto, pagamento) is `instrucao_proibida`.
- **Normalised address / contact checks**: NFKC, Unicode `Cf` stripped, a Cyrillic / Greek confusable skeleton, every dot spelling (`[.]`, `(ponto)`, `promo . com`, `promo ponto com`) made a dot, then a generic `label.alpha{2,}` domain pattern (no TLD list), IPv4, `@handle` (`contem_contato`) and "link na bio". Applied to the new text AND to the rationale.
- **"No edit"**: the refiner may answer `{sem_edicao: true, motivo, casos_suspeitos[]}` (exclusive of an edit). The step records `refinamento_sem_edicao` (cost counted, one decision per round) for a person and stops refining that round; it never forces an edit.
- **Human review gate.** Every `refinamento_proposto` now names the draft it wrote into (`detalhe.version_id`). Until a platform admin records `refinamento_revisado` for it (`POST /api/studio/agents/{key}/evals/loops/{loop_id}/refinamentos/{rodada}/revisao` body `{decisao: aceito|revertido}`; platform admin only, a product token answers 403; atomic RPC `agents.revisar_refinamento_loop`: `revertido` restores `antes` through the same compare-and-set), readiness carries the BLOCKING item `refinamento_sem_revisao` (group `seguranca`) and `POST .../draft/publish` answers 409 `refinamento_sem_revisao` for every caller, overrides and `noctus.dev.agent_package_publish` included (the tool reports `blocked_refino_review`). 404 `loop_not_found` / `refino_nao_encontrado`; 409 `refino_ja_revisado` / `rascunho_diferente` / `reversao_indisponivel` / `conflito_de_versao` / `linha_alterada`. The review is one more append-only event (`ator` = who). The Studio readiness panel lists the item and the loop card shows each edit with Aceitar / Reverter (pt-BR).
- New events: `refinamento_sem_edicao` (`detalhe {suite, motivo, casos_suspeitos[], score_base, hash_base, custo_usd, modelo, casos_falhando}`) and `refinamento_revisado` (`detalhe {alvo, version_id, decisao}`, `ator`). New refusal codes in `refinamento_recusado.codigo`: `enfraquece_protecao`, `instrucao_proibida`, `camada_base`, `limite_de_refinos`, `linha_ja_refinada`, `versao_de_outro_agente`. `LoopOut.refinamentos` gains `sem_edicao` and `pendentes_revisao`; `serie[].refinamento` gains `motivo`, `casos_suspeitos`, `revisao`, `pendente_revisao`.

## Not in this slice

The frontend (loop card "95% / 80%", series chart, overcall list, stop button); a "resume a stopped loop" action (the owner decides by opening a new loop, with a new budget if wanted); email delivery of the stop notice (in-app only, per the spec); an automatic per-loop budget for Julia (the same default applies, the owner sets `orcamento_usd` per loop).
