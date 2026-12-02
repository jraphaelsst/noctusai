/**
 * Avaliações tab — Agent Studio CONTRACT.md §D4, §G "Avaliações".
 *
 * Cases list/editor (entrada, contexto, deve[]/nao_deve[] editable lists,
 * rubrica, tags, ativo) + runs list + "Rodar avaliação" on the draft + run
 * detail (per-case pass/fail, score, saída, veredito per criterion, judge
 * notes), polling while `executando` (`useEvalRun`, `KB §
 * PATTERNS/frontend/lying-loading-state.md`-compliant: `showSkeleton =
 * isPending && !data`, never a bare `isLoading`). Page-scoped CRUD: cases
 * are created/edited/(de)activated/run from this one tab.
 *
 * "The draft" version — §D4's "Rodar avaliação" runs against
 * `agent.versoes[status='rascunho'].id`, which lives on `AgentDetail`
 * (contract §D1). `useDraftVersion` below reads it off the SAME
 * `useStudioAgent`/`studioKeys.detail` query the rest of the shell uses
 * (`hooks/studio/useStudioAgents.ts`) — one cache entry per agent, never a
 * second `AgentDetail`-shaped query under its own key.
 *
 * Case delete conflict: a case with results attached is protected by the
 * backend (409 `case_in_use`, since deleting it would orphan
 * `eval_results` rows referenced by past runs). The UI never dead-ends the
 * admin there — it offers "Desativar" (`PATCH {ativo: false}`), which keeps
 * the case's history but excludes it from future runs.
 *
 * Partial-run labelling: `EvalRun` carries no explicit "ran a case subset"
 * flag (contract §D4), so a run is treated as partial when its `total` is
 * smaller than the agent's ACTIVE case count at render time — the same
 * population "Rodar avaliação" (no `case_ids`) would have used. A run
 * against every active case never gets the label, even if cases were
 * archived afterwards; that's an acceptable drift for a display-only badge.
 *
 * Controle de custo (contract §L, 2026-09-22): "Rodar avaliação" opens a
 * "Nova execução" form (mirrors the "Novo caso" toggle below it) instead of
 * firing immediately — a model override (`modelo_geracao`, cheaper-iteration
 * draft models only) and an optional `limite_usd` cap are both opt-in, never
 * silently defaulted client-side (an omitted `limite_usd` is sent as
 * `undefined`, letting the backend's `STUDIO_EVAL_RUN_BUDGET_USD` default
 * apply — the placeholder merely SHOWS that default, it is never submitted
 * as a value). `EvalRunModel` is deliberately narrower than the agent's own
 * model allowlist (§L3) — see `types-ke.ts`. A run with `modelo_geracao` set
 * can never satisfy the publish gate (`SupabaseEvalGate.latest_concluded_run`
 * filters it out server-side), so every run carrying one gets a "rascunho ·
 * <modelo>" badge here — the FE never re-derives gate eligibility, it only
 * labels what the backend already excluded, so a draft run is never
 * mistaken for a gating one at a glance.
 */
import { useState, type FormEvent } from "react";
import { Ban, CheckCircle2, ClipboardList, Pencil, Play, Plus, RotateCcw, StopCircle, XCircle } from "lucide-react";
import { toast } from "sonner";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Field,
  FormError,
  Input,
  PageSkeleton,
  Select,
  Textarea,
} from "@noctusai/lib/design-system";
import { EvalLoopCard } from "@/components/studio/EvalLoopCard";
import { RunProgressPanel, statusLabel } from "@/components/studio/RunProgressPanel";
import { MecanismoRunDetail } from "@/components/studio/MecanismoRunDetail";
import { useIsAdmin } from "@/hooks/useIsAdmin";
import { useIsPlatformAdmin } from "@/hooks/useIsPlatformAdmin";
import { useMecanismoRuns } from "@/hooks/studio/useMecanismo";
import { ApiError, errorMessage } from "@/lib/errors";
import { formatUsdCost } from "@/lib/utils";
import { useStudioAgent } from "@/hooks/studio/useStudioAgents";
import {
  useCancelEvalRun,
  useCreateEvalCase,
  useConsolidacao,
  useCreateEvalRun,
  useDeleteEvalCase,
  useEvalCases,
  useEvalRun,
  useEvalRuns,
  useUpdateEvalCase,
} from "@/hooks/studio/useEvals";
import type {
  ConsolidacaoCaso,
  EvalCase,
  EvalCaseCreate,
  EvalRun,
  EvalRunCreate,
  EvalRunModel,
  EvalRunStatus,
} from "@/api/studio/types-ke";
import type { MecanismoRunResumo } from "@/api/studio/types-prontidao";

/** The Execuções list holds BOTH suites (behaviour `eval_runs`, mechanism `eval_mecanismo_runs`), tagged by `suite`. */
type LinhaExecucao =
  | { suite: "comportamento"; id: string; ts: string; run: EvalRun }
  | { suite: "mecanismo"; id: string; ts: string; run: MecanismoRunResumo };

const MEC_STATUS_VARIANT: Record<string, "default" | "muted" | "destructive" | "outline"> = {
  executando: "muted",
  concluida: "default",
  falhou: "destructive",
  cancelada: "outline",
};

const IN_FLIGHT_RUN: EvalRunStatus[] = ["pendente", "executando"];

/** Contract §L: the run's cost cap was reached and every still-pending case
 * was flipped to `pulado` — the runner's fixed reason string, byte-identical
 * to `app.studio.models.BUDGET_EXCEEDED_NOTA` (backend, `evals.py`). */
const BUDGET_EXCEEDED_NOTA = "limite de custo atingido";

/** Contract §L3 — display labels for the cheaper-iteration model override. */
const MODEL_LABELS: Record<EvalRunModel, string> = {
  "claude-sonnet-5": "Sonnet 5",
  "claude-sonnet-5-5": "Sonnet 5.5",
  "claude-haiku-4-5": "Haiku 4.5",
  "claude-haiku-5-5": "Haiku 5.5",
};

/** A run is eligible for "Repetir só as falhas" once it has settled
 * (contract §L4 reads `status != 'aprovado'` results of a resolved run) —
 * in-flight runs have no stable result set to repeat yet. */
function isRunFinished(status: EvalRunStatus): boolean {
  return !IN_FLIGHT_RUN.includes(status);
}

/** See file header. */
function useDraftVersion(agentKey: string) {
  const { data: agent } = useStudioAgent(agentKey);
  return agent?.versoes.find((v) => v.status === "rascunho") ?? null;
}

/** See file header ("Partial-run labelling"). */
function isPartialRun(run: EvalRun, activeCasesCount: number): boolean {
  return activeCasesCount > 0 && run.total > 0 && run.total < activeCasesCount;
}

const RUN_STATUS_VARIANT: Record<EvalRunStatus, "default" | "muted" | "destructive" | "outline"> = {
  pendente: "muted",
  executando: "muted",
  concluida: "default",
  falhou: "destructive",
  cancelada: "outline",
  erro: "destructive",
  parcial_com_erros: "destructive",
};

/** One `deve`/`não deve` criterion list — items are added and removed one at
 * a time, never edited as a single blob of text. */
function CriteriaListField({
  label,
  items,
  onChange,
  testId,
}: {
  label: string;
  items: string[];
  onChange: (items: string[]) => void;
  testId: string;
}) {
  const [draft, setDraft] = useState("");
  function add() {
    const v = draft.trim();
    if (!v) return;
    onChange([...items, v]);
    setDraft("");
  }
  return (
    <Field label={label}>
      <div className="space-y-1.5" data-testid={testId}>
        {items.length > 0 && (
          <ul className="space-y-1">
            {items.map((item, i) => (
              <li
                key={`${i}-${item}`}
                className="flex items-center justify-between gap-2 rounded-md border border-border px-2 py-1 text-xs"
              >
                <span className="break-words">{item}</span>
                <button
                  type="button"
                  className="flex-shrink-0 text-muted-foreground hover:text-destructive hover:underline"
                  onClick={() => onChange(items.filter((_, idx) => idx !== i))}
                  data-testid={`${testId}-remove-${i}`}
                >
                  Remover
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="flex gap-2">
          <Input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Adicionar critério"
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                add();
              }
            }}
            data-testid={`${testId}-draft`}
          />
          <Button type="button" size="sm" variant="outline" onClick={add} data-testid={`${testId}-add`}>
            <Plus className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>
    </Field>
  );
}

interface CaseFormValue {
  slug: string;
  titulo: string;
  entrada: string;
  contexto: string;
  deve: string[];
  naoDeve: string[];
  rubrica: string;
  tags: string;
  ativo: boolean;
}

function emptyCaseForm(): CaseFormValue {
  return { slug: "", titulo: "", entrada: "", contexto: "", deve: [], naoDeve: [], rubrica: "", tags: "", ativo: true };
}

function caseToForm(c: EvalCase): CaseFormValue {
  return {
    slug: c.slug,
    titulo: c.titulo,
    entrada: c.entrada,
    contexto: c.contexto ?? "",
    deve: c.criterios.deve,
    naoDeve: c.criterios.nao_deve,
    rubrica: c.rubrica ?? "",
    tags: c.tags.join(", "),
    ativo: c.ativo,
  };
}

function formToPayload(f: CaseFormValue): EvalCaseCreate {
  return {
    slug: f.slug,
    titulo: f.titulo,
    entrada: f.entrada,
    contexto: f.contexto || null,
    criterios: { deve: f.deve, nao_deve: f.naoDeve },
    rubrica: f.rubrica || null,
    tags: f.tags
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean),
    ativo: f.ativo,
  };
}

/** Shared fields for both "Novo caso" (create) and "Editar caso" (patch). */
function CaseFormFields({
  value,
  onChange,
  slugEditable,
  showAtivo,
}: {
  value: CaseFormValue;
  onChange: (v: CaseFormValue) => void;
  slugEditable: boolean;
  showAtivo: boolean;
}) {
  return (
    <>
      <div className="grid gap-2 sm:grid-cols-2">
        <Field label="Slug" required>
          <Input
            value={value.slug}
            onChange={(e) => onChange({ ...value, slug: e.target.value })}
            required
            disabled={!slugEditable}
          />
        </Field>
        <Field label="Título" required>
          <Input value={value.titulo} onChange={(e) => onChange({ ...value, titulo: e.target.value })} required />
        </Field>
      </div>
      <Field label="Entrada (mensagem enviada ao agente)" required>
        <Textarea rows={3} value={value.entrada} onChange={(e) => onChange({ ...value, entrada: e.target.value })} required />
      </Field>
      <Field label="Contexto (opcional)">
        <Textarea rows={2} value={value.contexto} onChange={(e) => onChange({ ...value, contexto: e.target.value })} />
      </Field>
      <div className="grid gap-2 sm:grid-cols-2">
        <CriteriaListField
          label="Deve"
          items={value.deve}
          onChange={(deve) => onChange({ ...value, deve })}
          testId="evals-criteria-deve"
        />
        <CriteriaListField
          label="Não deve"
          items={value.naoDeve}
          onChange={(naoDeve) => onChange({ ...value, naoDeve })}
          testId="evals-criteria-nao-deve"
        />
      </div>
      <Field label="Rubrica (opcional)">
        <Textarea rows={2} value={value.rubrica} onChange={(e) => onChange({ ...value, rubrica: e.target.value })} />
      </Field>
      <div className="grid gap-2 sm:grid-cols-2">
        <Field label="Tags (separadas por vírgula)">
          <Input value={value.tags} onChange={(e) => onChange({ ...value, tags: e.target.value })} />
        </Field>
        {showAtivo && (
          <label className="flex items-end gap-1.5 pb-2 text-xs">
            <input
              type="checkbox"
              checked={value.ativo}
              onChange={(e) => onChange({ ...value, ativo: e.target.checked })}
              data-testid="evals-case-ativo"
            />
            ativo (entra nas próximas execuções)
          </label>
        )}
      </div>
    </>
  );
}

function CaseForm({ agentKey, onDone }: { agentKey: string; onDone: () => void }) {
  const [value, setValue] = useState<CaseFormValue>(emptyCaseForm());
  const [error, setError] = useState<string | null>(null);
  const create = useCreateEvalCase(agentKey);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (value.deve.length === 0 && value.naoDeve.length === 0) {
      setError("Informe ao menos um critério (deve ou não deve).");
      return;
    }
    try {
      await create.mutateAsync(formToPayload(value));
      toast.success("Caso criado.");
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2 rounded-md border border-border p-3" data-testid="evals-new-case-form">
      <FormError message={error} />
      <CaseFormFields value={value} onChange={setValue} slugEditable showAtivo={false} />
      <Button type="submit" variant="primary" size="sm" disabled={create.isPending}>
        Criar caso
      </Button>
    </form>
  );
}

/** The case editor (§G): entrada, contexto, deve[]/nao_deve[], rubrica,
 * tags, ativo — full patch via `useUpdateEvalCase`. Slug is immutable once
 * created (it identifies the case; `EvalCasePatch` never carries it). */
function CaseEditForm({ agentKey, caseData, onDone }: { agentKey: string; caseData: EvalCase; onDone: () => void }) {
  const [value, setValue] = useState<CaseFormValue>(() => caseToForm(caseData));
  const [error, setError] = useState<string | null>(null);
  const update = useUpdateEvalCase(agentKey);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (value.deve.length === 0 && value.naoDeve.length === 0) {
      setError("Informe ao menos um critério (deve ou não deve).");
      return;
    }
    const { slug: _slug, ...patch } = formToPayload(value);
    void _slug;
    try {
      await update.mutateAsync({ caseId: caseData.id, patch });
      toast.success("Caso salvo.");
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-2 rounded-md border border-border p-3"
      data-testid={`evals-edit-case-form-${caseData.slug}`}
    >
      <FormError message={error} />
      <CaseFormFields value={value} onChange={setValue} slugEditable={false} showAtivo />
      <div className="flex gap-2">
        <Button type="submit" variant="primary" size="sm" disabled={update.isPending}>
          Salvar
        </Button>
        <Button type="button" variant="outline" size="sm" onClick={onDone}>
          Cancelar edição
        </Button>
      </div>
    </form>
  );
}

/** Client-side mirror of contract §L5's `0 < limite_usd <= 50` CHECK — the
 * server re-validates regardless, this only spares a round-trip for the
 * obvious case. Empty input ⇒ `undefined` (server default applies), never a
 * client-invented default value. */
function parseLimiteUsd(raw: string): { value: number | undefined; error: string | null } {
  const trimmed = raw.trim();
  if (!trimmed) return { value: undefined, error: null };
  const n = Number(trimmed);
  if (!Number.isFinite(n) || n <= 0 || n > 50) {
    return { value: undefined, error: "Informe um limite entre 0 e 50 (US$)." };
  }
  return { value: n, error: null };
}

const CONSOLIDACAO_ROTULO: Record<string, string> = {
  em_validacao: "em validação",
  consolidado: "consolidado",
  revalidar: "revalidar",
};

/** State of a case under the consolidation rule: `estado`, the streak `N/limite`, and whether it is critical. */
function ConsolidacaoBadge({ item }: { item: ConsolidacaoCaso }) {
  return (
    <div className="flex flex-wrap items-center gap-1" data-testid={`evals-consolidacao-${item.slug}`}>
      <Badge variant={item.estado === "consolidado" ? "default" : "outline"}>
        {CONSOLIDACAO_ROTULO[item.estado] ?? item.estado} {item.sequencia}/{item.limite}
      </Badge>
      {item.criticidade === "critico" && <Badge variant="outline">crítico</Badge>}
      {item.depende_de === null && (
        <span className="text-[10px] text-muted-foreground" title="Sem dependências declaradas: qualquer mudança a afeta.">
          sem dependências
        </span>
      )}
    </div>
  );
}

/** "Nova execução" form (contract §L3/§L5) — toggled by "Rodar avaliação",
 * mirrors the "Novo caso" toggle immediately below it in the tree. */
function NewRunForm({
  agentKey,
  versionId,
  onDone,
}: {
  agentKey: string;
  versionId: string;
  onDone: (runId: string) => void;
}) {
  const [modelo, setModelo] = useState<"" | EvalRunModel>("");
  const [limite, setLimite] = useState("");
  const [rodarTudo, setRodarTudo] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const createRun = useCreateEvalRun(agentKey);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const { value: limiteUsd, error: limiteError } = parseLimiteUsd(limite);
    if (limiteError) {
      setError(limiteError);
      return;
    }
    const payload: EvalRunCreate = {
      version_id: versionId,
      modelo_geracao: modelo || undefined,
      limite_usd: limiteUsd,
      rodar_tudo: rodarTudo || undefined,
    };
    try {
      const run = await createRun.mutateAsync(payload);
      toast.success("Avaliação iniciada.");
      onDone(run.id);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2 rounded-md border border-border p-3" data-testid="evals-new-run-form">
      <FormError message={error} />
      <div className="grid gap-2 sm:grid-cols-2">
        <Field label="Modelo">
          <Select
            value={modelo}
            onChange={(e) => setModelo(e.target.value as "" | EvalRunModel)}
            data-testid="evals-run-modelo"
          >
            <option value="">Modelo do agente (padrão da versão)</option>
            <option value="claude-sonnet-5">Sonnet 5 — rascunho, mais barato</option>
            <option value="claude-sonnet-5-5">Sonnet 5.5 — rascunho, mais barato</option>
            <option value="claude-haiku-4-5">Haiku 4.5 — rascunho, o mais barato</option>
            <option value="claude-haiku-5-5">Haiku 5.5 — rascunho, rápido e barato</option>
          </Select>
        </Field>
        <Field label="Limite de custo (US$)">
          <Input
            type="number"
            step="0.01"
            min="0.01"
            max="50"
            placeholder="2.00"
            value={limite}
            onChange={(e) => setLimite(e.target.value)}
            data-testid="evals-run-limite"
          />
        </Field>
      </div>
      <label className="flex items-start gap-2 text-xs text-foreground">
        <input
          type="checkbox"
          checked={rodarTudo}
          onChange={(e) => setRodarTudo(e.target.checked)}
          data-testid="evals-run-rodar-tudo"
        />
        <span>
          Rodar tudo (inclui casos consolidados). Por padrão a execução pula os casos já consolidados e não afetados pelas
          mudanças — e uma execução assim nunca é a "completa" que libera a publicação.
        </span>
      </label>
      <p className="text-xs text-muted-foreground" data-testid="evals-run-draft-hint">
        Execuções com modelo de rascunho (Sonnet 5/Haiku 4.5 acima) nunca liberam a publicação — só uma
        execução com "Modelo do agente" satisfaz o portão de avaliação.
      </p>
      <div className="flex gap-2">
        <Button type="submit" variant="primary" size="sm" disabled={createRun.isPending} data-testid="evals-run-submit">
          <Play className="mr-1.5 h-3.5 w-3.5" />
          {createRun.isPending ? "Iniciando…" : "Iniciar avaliação"}
        </Button>
        <Button type="button" variant="outline" size="sm" onClick={() => onDone("")} disabled={createRun.isPending}>
          Cancelar
        </Button>
      </div>
    </form>
  );
}

function RunDetailPanel({
  agentKey,
  runId,
  isAdmin,
  activeCasesCount,
  onRepeatFailures,
  repeatPending,
}: {
  agentKey: string;
  runId: string;
  isAdmin: boolean;
  activeCasesCount: number;
  onRepeatFailures: (runId: string) => void;
  repeatPending: boolean;
}) {
  const { data: run, showSkeleton, isError } = useEvalRun(agentKey, runId);
  const cancelRun = useCancelEvalRun(agentKey);

  if (showSkeleton) return <PageSkeleton />;
  if (isError || !run) return <ErrorState message="Erro ao carregar a execução." />;

  async function handleCancel() {
    try {
      await cancelRun.mutateAsync(run!.id);
      toast.success("Avaliação cancelada.");
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  const semFalhas = run.resultados.every((r) => r.status === "aprovado");
  const orcamentoEstourado = run.erro === BUDGET_EXCEEDED_NOTA;

  return (
    <Card className="space-y-3" data-testid="evals-run-detail">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-sm font-semibold text-foreground">
            Execução {run.id.slice(0, 8)} — {run.aprovados}/{run.total} aprovados
          </p>
          <p className="text-xs text-muted-foreground">
            score {run.score != null ? run.score.toFixed(3) : "—"} · limiar {run.limiar.toFixed(3)} · custo{" "}
            {formatUsdCost(run.custo_usd)}
            {run.limite_usd != null ? ` / limite ${formatUsdCost(run.limite_usd)}` : ""}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {run.modelo_geracao && (
            <Badge variant="outline" data-testid="evals-run-model-badge">
              rascunho · {MODEL_LABELS[run.modelo_geracao]}
            </Badge>
          )}
          {isPartialRun(run, activeCasesCount) && (
            <Badge variant="outline" data-testid="evals-run-partial">
              parcial (não vale para publicar)
            </Badge>
          )}
          <Badge variant={RUN_STATUS_VARIANT[run.status]} data-testid="evals-run-status">
            {statusLabel(run.status)}
          </Badge>
          {isAdmin && isRunFinished(run.status) && (
            <Button
              size="sm"
              variant="outline"
              onClick={() => onRepeatFailures(run.id)}
              disabled={repeatPending || semFalhas}
              title={semFalhas ? "Esta execução não tem resultados reprovados/pulados/em erro." : undefined}
              data-testid="evals-run-repeat-detail"
            >
              <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
              Repetir só as falhas
            </Button>
          )}
          {isAdmin && IN_FLIGHT_RUN.includes(run.status) && (
            <Button
              size="sm"
              variant="outline"
              onClick={handleCancel}
              disabled={cancelRun.isPending}
              data-testid="evals-run-cancel"
            >
              <StopCircle className="mr-1.5 h-3.5 w-3.5" />
              Cancelar
            </Button>
          )}
        </div>
      </div>
      <RunProgressPanel agentKey={agentKey} suite="comportamento" runId={run.id} />
      {orcamentoEstourado ? (
        <div
          className="rounded-md border border-amber-500/40 bg-amber-500/10 p-2 text-xs text-amber-700"
          role="alert"
          data-testid="evals-run-budget-banner"
        >
          Execução interrompida: limite de custo atingido
          {run.limite_usd != null ? ` (limite ${formatUsdCost(run.limite_usd)})` : ""}. Os casos restantes foram
          marcados como "pulado" — não entram no score, nem contam contra o portão de publicação.
        </div>
      ) : (
        // an errored run's reason is already in the progress panel's red banner (code + text): no second copy
        run.erro && run.status !== "erro" && run.status !== "parcial_com_erros" && <FormError message={run.erro} />
      )}
      {run.casos_pulados && run.casos_pulados.length > 0 && (
        <div className="rounded-md border border-border p-2 text-xs text-muted-foreground" data-testid="evals-run-pulados">
          {run.casos_pulados.length} caso(s) pulado(s): consolidados e não afetados pelas mudanças —{" "}
          {run.casos_pulados.map((p) => `${p.case_slug ?? p.case_id.slice(0, 8)} (${p.sequencia}/${p.limite})`).join(", ")}.
        </div>
      )}
      <div className="space-y-2">
        {run.resultados.map((r) => (
          <div key={r.case_id} className="rounded-md border border-border p-2 text-xs" data-testid={`evals-result-${r.case_id}`}>
            <div className="flex items-center gap-2">
              {r.status === "aprovado" ? (
                <CheckCircle2 className="h-3.5 w-3.5 text-primary" />
              ) : r.status === "reprovado" || r.status === "erro" ? (
                <XCircle className="h-3.5 w-3.5 text-destructive" />
              ) : r.status === "pulado" ? (
                <Ban className="h-3.5 w-3.5 text-amber-600" data-testid={`evals-result-pulado-icon-${r.case_id}`} />
              ) : (
                <span className="h-3.5 w-3.5 rounded-full border border-muted-foreground/40" />
              )}
              <span className="font-medium text-foreground">{r.case_titulo}</span>
              <span
                className={
                  r.status === "pulado"
                    ? "font-medium text-amber-700"
                    : r.status === "erro"
                      ? "font-medium text-destructive"
                      : "text-muted-foreground"
                }
                data-testid={`evals-result-status-${r.case_id}`}
              >
                {r.status === "erro" ? "erro (turno/avaliador)" : r.status}
              </span>
              {r.score != null && <span className="text-muted-foreground">score {r.score.toFixed(2)}</span>}
            </div>
            <div
              className="mt-1 flex flex-wrap items-center gap-2 text-[10px] text-muted-foreground"
              data-testid={`evals-result-cost-${r.case_id}`}
            >
              <span>custo {formatUsdCost(r.custo_usd)}</span>
              <span>
                tokens {r.tokens_entrada ?? "—"} in / {r.tokens_saida ?? "—"} out
              </span>
            </div>
            {r.status === "erro" && r.notas_juiz && (
              <p className="mt-1 font-medium text-destructive" role="alert" data-testid={`evals-result-erro-${r.case_id}`}>
                {r.notas_juiz}
              </p>
            )}
            {r.saida && (
              <details className="mt-1" data-testid={`evals-result-saida-${r.case_id}`}>
                <summary className="cursor-pointer text-[11px] font-medium text-muted-foreground">
                  Resposta do agente
                </summary>
                <p className="mt-1 whitespace-pre-wrap text-muted-foreground">{r.saida}</p>
              </details>
            )}
            {r.veredito && r.veredito.length > 0 && (
              <ul className="mt-1 space-y-0.5">
                {r.veredito.map((v, i) => (
                  <li key={i} className={v.ok ? "text-primary" : "text-destructive"}>
                    [{v.tipo}] {v.criterio} — {v.ok ? "ok" : "falhou"}
                    {v.motivo ? ` — ${v.motivo}` : ""}
                  </li>
                ))}
              </ul>
            )}
            {r.notas_juiz && r.status !== "erro" && <p className="mt-1 italic text-muted-foreground">{r.notas_juiz}</p>}
          </div>
        ))}
      </div>
    </Card>
  );
}

export default function EvalsTab({ agentKey }: { agentKey: string }) {
  const isAdmin = useIsAdmin();
  const { data: cases, showSkeleton, isError, error } = useEvalCases(agentKey);
  const { data: runs } = useEvalRuns(agentKey);
  const platformAdmin = useIsPlatformAdmin();
  const mecRuns = useMecanismoRuns(agentKey, platformAdmin);
  const draft = useDraftVersion(agentKey);
  const consolidacao = useConsolidacao(agentKey, isAdmin);
  const estadoPorCaso = new Map((consolidacao.data?.items ?? []).map((i) => [i.case_id, i]));
  const repeatRun = useCreateEvalRun(agentKey);
  const deleteCase = useDeleteEvalCase(agentKey);
  const updateCase = useUpdateEvalCase(agentKey);
  const [showNewRun, setShowNewRun] = useState(false);
  const [showNewCase, setShowNewCase] = useState(false);
  const [editingCase, setEditingCase] = useState<string | null>(null);
  const [inUseCase, setInUseCase] = useState<EvalCase | null>(null);
  const [selectedRun, setSelectedRun] = useState<string | null>(null);
  const [selectedMecRun, setSelectedMecRun] = useState<string | null>(null);

  // Newest first across both suites. Mechanism rows are platform-admin only (the suite is platform IP).
  const linhas: LinhaExecucao[] = [
    ...(runs ?? []).map((r): LinhaExecucao => ({ suite: "comportamento", id: r.id, ts: r.started_at ?? r.finished_at ?? "", run: r })),
    ...(mecRuns.items ?? []).map((r): LinhaExecucao => ({ suite: "mecanismo", id: r.run_id, ts: r.started_at ?? r.finished_at ?? "", run: r })),
  ].sort((a, b) => (a.ts < b.ts ? 1 : a.ts > b.ts ? -1 : 0));
  const mecCarregando = platformAdmin && mecRuns.showSkeleton;

  const activeCasesCount = cases?.filter((c) => c.ativo).length ?? 0;

  function handleRunCreated(runId: string) {
    setShowNewRun(false);
    if (runId) setSelectedRun(runId);
  }

  /** Contract §L4 — resolves the run's failing cases server-side; the FE
   * only needs the source run's id. */
  async function handleRepeatFailures(runId: string) {
    if (!draft) return;
    try {
      const run = await repeatRun.mutateAsync({ version_id: draft.id, repetir_falhas_de: runId });
      setSelectedRun(run.id);
      toast.success("Nova execução iniciada com as falhas.");
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  async function handleDelete(c: EvalCase) {
    setInUseCase(null);
    try {
      await deleteCase.mutateAsync(c.id);
      toast.success("Caso excluído.");
    } catch (err) {
      // §G: a case with attached results can't be deleted (409 case_in_use)
      // — offer deactivation instead of dead-ending the admin on an error.
      if (err instanceof ApiError && err.code === "case_in_use") {
        setInUseCase(c);
      } else {
        toast.error(errorMessage(err));
      }
    }
  }

  async function handleDeactivate(c: EvalCase) {
    try {
      await updateCase.mutateAsync({ caseId: c.id, patch: { ativo: false } });
      toast.success("Caso desativado.");
      setInUseCase(null);
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  if (showSkeleton) return <PageSkeleton />;
  if (isError) return <ErrorState message={errorMessage(error)} />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-1.5 text-sm font-semibold text-foreground">
          <ClipboardList className="h-4 w-4" /> Casos de avaliação
        </p>
        {isAdmin && (
          <div className="flex items-center gap-2">
            <Button
              variant="primary"
              size="sm"
              onClick={() => setShowNewRun((v) => !v)}
              disabled={!draft || !cases || cases.length === 0}
              data-testid="evals-run-button"
              title={!draft ? "Crie um rascunho para rodar avaliações." : undefined}
            >
              <Play className="mr-1.5 h-3.5 w-3.5" />
              Rodar avaliação
            </Button>
            <Button variant="outline" size="sm" onClick={() => setShowNewCase((v) => !v)}>
              <Plus className="mr-1.5 h-3.5 w-3.5" />
              Novo caso
            </Button>
          </div>
        )}
      </div>

      {isAdmin && <EvalLoopCard agentKey={agentKey} versionId={draft?.id ?? null} />}

      {isAdmin && showNewRun && draft && <NewRunForm agentKey={agentKey} versionId={draft.id} onDone={handleRunCreated} />}

      {isAdmin && showNewCase && <CaseForm agentKey={agentKey} onDone={() => setShowNewCase(false)} />}

      {!cases || cases.length === 0 ? (
        <EmptyState message="Nenhum caso de avaliação ainda." />
      ) : (
        <div className="grid gap-2 sm:grid-cols-2">
          {cases.map((c: EvalCase) =>
            editingCase === c.id ? (
              <CaseEditForm key={c.id} agentKey={agentKey} caseData={c} onDone={() => setEditingCase(null)} />
            ) : (
              <Card key={c.id} className="space-y-1" data-testid={`evals-case-${c.slug}`}>
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-medium text-foreground">{c.titulo}</p>
                  {isAdmin && (
                    <div className="flex flex-shrink-0 items-center gap-2">
                      {!c.ativo && <Badge variant="muted">inativo</Badge>}
                      <button
                        type="button"
                        className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:underline"
                        onClick={() => setEditingCase(c.id)}
                        data-testid={`evals-case-edit-${c.slug}`}
                      >
                        <Pencil className="h-3 w-3" /> Editar
                      </button>
                      <button
                        type="button"
                        className="text-xs text-destructive hover:underline"
                        onClick={() => handleDelete(c)}
                        data-testid={`evals-case-delete-${c.slug}`}
                      >
                        Excluir
                      </button>
                    </div>
                  )}
                </div>
                {estadoPorCaso.get(c.id) && <ConsolidacaoBadge item={estadoPorCaso.get(c.id)!} />}
                <p className="line-clamp-2 text-xs text-muted-foreground">{c.entrada}</p>
                <div className="flex flex-wrap gap-1 text-[10px] text-muted-foreground">
                  {c.criterios.deve.length > 0 && <span>{c.criterios.deve.length} deve</span>}
                  {c.criterios.nao_deve.length > 0 && <span>{c.criterios.nao_deve.length} não deve</span>}
                  {c.tags.map((t) => (
                    <span key={t} className="rounded-full bg-accent px-1.5">
                      {t}
                    </span>
                  ))}
                </div>
                {inUseCase?.id === c.id && (
                  <div
                    className="rounded-md border border-amber-500/40 bg-amber-500/10 p-2 text-xs text-amber-700"
                    role="alert"
                    data-testid={`evals-case-in-use-${c.slug}`}
                  >
                    <p>
                      Este caso já tem resultados de avaliações anteriores e não pode ser excluído. Você pode
                      desativá-lo para tirá-lo das próximas execuções sem perder o histórico.
                    </p>
                    <Button
                      size="sm"
                      variant="outline"
                      className="mt-1.5"
                      onClick={() => handleDeactivate(c)}
                      disabled={updateCase.isPending}
                      data-testid={`evals-case-deactivate-${c.slug}`}
                    >
                      Desativar
                    </Button>
                  </div>
                )}
              </Card>
            ),
          )}
        </div>
      )}

      <div className="space-y-2">
        <p className="text-sm font-semibold text-foreground">Execuções</p>
        {platformAdmin && mecRuns.isError && !mecRuns.items && (
          <p role="alert" className="text-xs text-destructive" data-testid="evals-mecanismo-runs-erro">
            Não foi possível carregar as execuções da suíte de mecanismo; a lista abaixo está incompleta.{" "}
            <button type="button" className="underline" onClick={mecRuns.refetch}>Tentar de novo</button>
          </p>
        )}
        {mecCarregando && (
          <p role="status" className="text-xs text-muted-foreground" data-testid="evals-mecanismo-runs-carregando">
            Carregando as execuções da suíte de mecanismo...
          </p>
        )}
        {linhas.length === 0 ? (
          !mecCarregando && !(platformAdmin && mecRuns.isError) && <EmptyState message="Nenhuma execução ainda." />
        ) : (
          <div className="divide-y divide-border rounded-md border border-border">
            {linhas.map((linha) => {
              if (linha.suite === "mecanismo") {
                const m = linha.run;
                const abrir = () => {
                  setSelectedMecRun(m.run_id);
                  setSelectedRun(null);
                };
                return (
                  <div
                    key={`mec-${m.run_id}`}
                    role="button"
                    tabIndex={0}
                    onClick={abrir}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        abrir();
                      }
                    }}
                    data-testid={`evals-mecanismo-row-${m.run_id}`}
                    className={`flex w-full cursor-pointer flex-wrap items-center justify-between gap-2 px-3 py-2 text-left text-xs hover:bg-accent/50 ${
                      selectedMecRun === m.run_id ? "bg-accent/40" : ""
                    }`}
                  >
                    <span>{new Date(linha.ts).toLocaleString("pt-BR")}</span>
                    <Badge variant="outline">Mecanismo</Badge>
                    <span className="text-muted-foreground">
                      {m.casos_aprovados}/{m.total_casos}
                    </span>
                    <span className="text-muted-foreground" data-testid={`evals-mecanismo-custo-${m.run_id}`}>
                      {formatUsdCost(m.custo_usd)}
                    </span>
                    <div className="flex items-center gap-2">
                      {m.driver !== "live" && <Badge variant="outline">simulada</Badge>}
                      {m.status === "concluida" && (
                        <Badge variant={m.aprovado ? "default" : "destructive"} data-testid={`evals-mecanismo-gate-${m.run_id}`}>
                          {m.aprovado ? "Aprovada" : "Reprovada"}
                        </Badge>
                      )}
                      <Badge variant={MEC_STATUS_VARIANT[m.status] ?? "outline"}>{statusLabel(m.status)}</Badge>
                    </div>
                  </div>
                );
              }
              const r = linha.run;
              const finished = isRunFinished(r.status);
              // Row-level proxy for "has non-aprovado results" — `EvalRun`
              // (list shape) carries no per-result breakdown, only
              // `total`/`aprovados`; the detail panel uses the precise
              // `resultados` array instead (see `RunDetailPanel`).
              const temFalhas = r.total - r.aprovados > 0;
              return (
                <div
                  key={r.id}
                  role="button"
                  tabIndex={0}
                  onClick={() => {
                    setSelectedRun(r.id);
                    setSelectedMecRun(null);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      setSelectedRun(r.id);
                      setSelectedMecRun(null);
                    }
                  }}
                  data-testid={`evals-run-row-${r.id}`}
                  className={`flex w-full cursor-pointer flex-wrap items-center justify-between gap-2 px-3 py-2 text-left text-xs hover:bg-accent/50 ${
                    selectedRun === r.id ? "bg-accent/40" : ""
                  }`}
                >
                  <span>{new Date(r.started_at ?? r.finished_at ?? "").toLocaleString("pt-BR")}</span>
                  <Badge variant="outline">Comportamento</Badge>
                  <span className="text-muted-foreground">
                    {r.aprovados}/{r.total}
                  </span>
                  <span className="text-muted-foreground" data-testid={`evals-run-custo-${r.id}`}>
                    {formatUsdCost(r.custo_usd)}
                    {r.limite_usd != null ? ` / ${formatUsdCost(r.limite_usd)}` : ""}
                  </span>
                  <div className="flex items-center gap-2">
                    {r.modelo_geracao && (
                      <Badge variant="outline" data-testid={`evals-run-model-badge-${r.id}`}>
                        rascunho · {MODEL_LABELS[r.modelo_geracao]}
                      </Badge>
                    )}
                    {isPartialRun(r, activeCasesCount) && (
                      <Badge variant="outline" data-testid={`evals-run-partial-${r.id}`}>
                        parcial
                      </Badge>
                    )}
                    {r.erro_codigo && (r.status === "erro" || r.status === "parcial_com_erros") && (
                      <span className="text-destructive" data-testid={`evals-run-erro-${r.id}`}>
                        {r.erro_codigo}
                      </span>
                    )}
                    <Badge variant={RUN_STATUS_VARIANT[r.status]}>{statusLabel(r.status)}</Badge>
                    {isAdmin && finished && (
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={!draft || !temFalhas || repeatRun.isPending}
                        title={!temFalhas ? "Esta execução não tem resultados reprovados/pulados/em erro." : undefined}
                        onClick={(e) => {
                          e.stopPropagation();
                          handleRepeatFailures(r.id);
                        }}
                        data-testid={`evals-run-repeat-${r.id}`}
                      >
                        <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
                        Repetir só as falhas
                      </Button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {selectedMecRun && <MecanismoRunDetail agentKey={agentKey} runId={selectedMecRun} />}

      {selectedRun && (
        <RunDetailPanel
          agentKey={agentKey}
          runId={selectedRun}
          isAdmin={isAdmin}
          activeCasesCount={activeCasesCount}
          onRepeatFailures={handleRepeatFailures}
          repeatPending={repeatRun.isPending}
        />
      )}
    </div>
  );
}
