/**
 * Decisions of the meeting: register (kind + reason from the contract's
 * vocabularies, party, due date) and mark the outcome of open / due ones,
 * showing the automatic grade. The trigger snapshot is captured server-side; the
 * client never sends a metric value.
 */
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ApiError } from "@noctusai/lib";
import { CheckSquare } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  addDays,
  DECISION_KINDS,
  DECISION_REASONS,
  meetingErrorCode,
  useDecisionOutcome,
  useRecordDecision,
  type BriefProperty,
  type DecisionGrade,
  type DecisionItem,
  type Outcome,
  type Party,
} from "@/hooks/useMetaMeeting";
import {
  fmtDay,
  fmtDayYear,
  fmtMetric,
  fmtPct,
  GRADE_LABEL,
  KIND_LABEL,
  METRIC_LABEL,
  PARTY_LABEL,
  REASON_LABEL,
  STATUS_LABEL,
} from "./semanaFormat";
import { fieldClass, StatusChip } from "./semanaUi";

const TEXT_MAX = 500;
const PARTIES: Party[] = ["senseys", "one", "ambos"];

const schema = z.object({
  kind: z.enum(DECISION_KINDS, { error: "Escolha o tipo da decisão." }),
  reason_code: z.enum(DECISION_REASONS, { error: "Escolha o motivo." }),
  owner_party: z.enum(["senseys", "one", "ambos"], { error: "Escolha quem fica responsável." }),
  property_code: z.string(),
  group_id: z.string(),
  due_on: z.string().min(1, "Informe o prazo."),
  text: z.string().max(TEXT_MAX, `Use no máximo ${TEXT_MAX} caracteres.`),
});
type FormValues = z.input<typeof schema>;

const GRADE_TONE: Record<DecisionGrade["grade"], "ok" | "err" | "line" | "info"> = {
  improved: "ok",
  worsened: "err",
  unchanged: "line",
  insufficient_data: "info",
};

export function DecisoesCard({
  items,
  properties,
  weekEnd,
  meetingId,
  meetingClosed = false,
  loading,
}: {
  items: DecisionItem[];
  properties: BriefProperty[];
  weekEnd: string;
  meetingId: string | null;
  /** A closed meeting refuses new decisions; grading earlier decisions stays possible. */
  meetingClosed?: boolean;
  loading: boolean;
}) {
  return (
    <Card role="region" aria-labelledby="semana-decisoes">
      <CardHeader>
        <CardTitle id="semana-decisoes" className="flex items-center gap-2 text-base">
          <CheckSquare className="h-4 w-4" aria-hidden="true" />
          Decisões da reunião
        </CardTitle>
        <CardDescription>
          O que foi combinado, quem faz e até quando. A próxima reunião avalia cada item pelos números.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {loading ? (
          <div className="space-y-2" aria-busy="true" aria-label="Carregando decisões">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : items.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhuma decisão registrada. Depois de abrir a reunião, registre o que for combinado abaixo.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-sm">
              <caption className="sr-only">Decisões registradas</caption>
              <thead>
                <tr className="border-b text-left text-xs text-muted-foreground">
                  <th scope="col" className="py-2 pr-2 font-semibold">Decisão</th>
                  <th scope="col" className="px-2 py-2 font-semibold">Responsável</th>
                  <th scope="col" className="px-2 py-2 font-semibold">Prazo</th>
                  <th scope="col" className="px-2 py-2 font-semibold">Situação</th>
                  <th scope="col" className="px-2 py-2 font-semibold">Resultado</th>
                </tr>
              </thead>
              <tbody>
                {items.map((d) => (
                  <DecisionRow key={d.id} d={d} />
                ))}
              </tbody>
            </table>
          </div>
        )}
        {meetingId && meetingClosed ? (
          <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
            Reunião encerrada: não dá para registrar novas decisões. Reabra a reunião (botão no topo) se precisar. Marcar o
            resultado de decisões anteriores continua liberado.
          </p>
        ) : meetingId ? (
          <DecisionForm meetingId={meetingId} properties={properties} weekEnd={weekEnd} />
        ) : (
          !loading && (
            <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
              Para registrar decisões, abra a reunião da semana (botão &ldquo;Abrir reunião&rdquo; no topo). Isso congela os
              números que vocês estão vendo.
            </p>
          )
        )}
      </CardContent>
    </Card>
  );
}

function DecisionRow({ d }: { d: DecisionItem }) {
  const outcome = useDecisionOutcome();
  const subject = d.subjects.map((s) => s.ref).join(", ") || "conta";
  const grade = d.grade ?? d.grade_preview;
  const markable = d.status === "open" || (d.status === "done" && d.due_for_review);

  const mark = (o: Outcome) =>
    outcome.mutate(
      { decisionId: d.id, outcome: o },
      {
        onSuccess: () => toast.success(`Decisão marcada como ${STATUS_LABEL[o].toLowerCase()}.`),
        onError: (e) =>
          toast.error(
            e instanceof ApiError && e.status === 409
              ? "Esta decisão já tem um resultado registrado."
              : `Não foi possível registrar o resultado: ${e.message}`,
          ),
      },
    );

  return (
    <tr className="border-b align-top">
      <th scope="row" className="py-2 pr-2 text-left font-normal">
        <div className="font-semibold">
          {KIND_LABEL[d.kind] ?? d.kind} · {subject}
        </div>
        <div className="text-xs text-muted-foreground">Motivo: {REASON_LABEL[d.reason_code] ?? d.reason_code}</div>
        {d.text && <div className="mt-1">{d.text}</div>}
        {d.trigger && (
          <div className="mt-1 text-xs tabular-nums text-muted-foreground">
            Gatilho: {METRIC_LABEL[d.trigger.metric] ?? d.trigger.metric} {fmtMetric(d.trigger.metric, d.trigger.value)}
            {d.trigger.window ? ` (${d.trigger.window})` : ""}
          </div>
        )}
      </th>
      <td className="px-2 py-2">
        {PARTY_LABEL[d.owner_party]}
        {d.owner_role ? <span className="block text-xs text-muted-foreground">{d.owner_role}</span> : null}
      </td>
      <td className="px-2 py-2 tabular-nums">
        {fmtDayYear(d.due_on)}
        {d.overdue && (
          <span className="mt-1 block">
            <StatusChip tone="err">atrasada</StatusChip>
          </span>
        )}
        {d.due_for_review && (
          <span className="mt-1 block">
            <StatusChip tone="info">para avaliar</StatusChip>
          </span>
        )}
      </td>
      <td className="px-2 py-2">
        <StatusChip tone={d.status === "open" ? "warn" : d.status === "done" || d.status === "graded" ? "ok" : "line"}>
          {STATUS_LABEL[d.status]}
        </StatusChip>
        {markable && (
          <div className="mt-2 flex flex-wrap gap-1" role="group" aria-label={`Resultado de: ${KIND_LABEL[d.kind] ?? d.kind} ${subject}`}>
            {d.status === "open" && (
              <>
                <Button type="button" size="sm" variant="outline" disabled={outcome.isPending} onClick={() => mark("done")}>
                  Feita
                </Button>
                <Button type="button" size="sm" variant="outline" disabled={outcome.isPending} onClick={() => mark("not_done")}>
                  Não feita
                </Button>
                <Button type="button" size="sm" variant="ghost" disabled={outcome.isPending} onClick={() => mark("cancelled")}>
                  Cancelar
                </Button>
              </>
            )}
          </div>
        )}
      </td>
      <td className="px-2 py-2">
        {grade ? (
          <div>
            <StatusChip tone={GRADE_TONE[grade.grade]}>
              {GRADE_LABEL[grade.grade]}
              {!d.grade ? " (prévia)" : ""}
            </StatusChip>
            {grade.delta_pct !== null && grade.delta_pct !== undefined && (
              <span className="mt-1 block text-xs tabular-nums text-muted-foreground">
                {d.trigger ? `${fmtMetric(d.trigger.metric, d.trigger.value)} → ${fmtMetric(d.trigger.metric, grade.after_value)}` : ""}{" "}
                ({grade.delta_pct > 0 ? "+" : ""}
                {fmtPct(grade.delta_pct)})
              </span>
            )}
            {grade.reason && <span className="mt-1 block text-xs text-muted-foreground">{grade.reason}</span>}
          </div>
        ) : (
          <span className="text-muted-foreground">{d.review_on ? `avalia em ${fmtDay(d.review_on)}` : "—"}</span>
        )}
      </td>
    </tr>
  );
}

function DecisionForm({ meetingId, properties, weekEnd }: { meetingId: string; properties: BriefProperty[]; weekEnd: string }) {
  const record = useRecordDecision();
  const [serverError, setServerError] = useState<string | null>(null);

  const codes = useMemo(() => [...new Set(properties.map((p) => p.property_code))].sort(), [properties]);
  const defaults = useMemo<FormValues>(
    () => ({
      kind: "" as never,
      reason_code: "" as never,
      owner_party: "senseys",
      property_code: "",
      group_id: "",
      due_on: addDays(weekEnd, 7),
      text: "",
    }),
    [weekEnd],
  );

  const {
    register,
    handleSubmit,
    watch,
    reset,
    setError,
    formState: { errors, isDirty },
  } = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: defaults });

  const propertyCode = watch("property_code");
  const groups = useMemo(
    () => properties.filter((p) => p.property_code === propertyCode),
    [properties, propertyCode],
  );
  const text = watch("text") ?? "";

  const onSubmit = handleSubmit((v) => {
    setServerError(null);
    if (v.property_code && groups.length > 1 && !v.group_id) {
      setError("group_id", { message: "Este imóvel está em mais de um grupo: escolha qual." });
      return;
    }
    record.mutate(
      {
        meetingId,
        body: {
          kind: v.kind,
          reason_code: v.reason_code,
          owner_party: v.owner_party as Party,
          due_on: v.due_on,
          ...(v.property_code ? { property_code: v.property_code } : {}),
          ...(v.property_code && v.group_id ? { group_id: v.group_id } : {}),
          ...(v.text.trim() ? { text: v.text.trim() } : {}),
        },
      },
      {
        onSuccess: () => {
          toast.success("Decisão registrada.");
          reset(defaults);
        },
        onError: (e) => {
          const code = meetingErrorCode(e);
          if (code === "grupo_obrigatorio") setError("group_id", { message: "Este imóvel está em mais de um grupo: escolha qual." });
          else if (code === "gatilho_indisponivel")
            setError("reason_code", { message: "Não há número guardado para este motivo nesta semana. Escolha outro motivo." });
          else setServerError(`Não foi possível registrar a decisão: ${e.message}. O que você preencheu foi mantido.`);
        },
      },
    );
  });

  const err = (id: string, msg?: string) =>
    msg ? (
      <p id={id} className="text-xs text-destructive">
        {msg}
      </p>
    ) : null;

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-3 border-t pt-4" aria-labelledby="dec-form-title">
      <div className="flex flex-wrap items-center gap-2">
        <h4 id="dec-form-title" className="text-sm font-semibold">
          Registrar decisão
        </h4>
        {isDirty && <StatusChip tone="warn">não registrada</StatusChip>}
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <div className="space-y-1">
          <Label htmlFor="dec-kind">Decisão</Label>
          <select id="dec-kind" className={fieldClass} aria-invalid={!!errors.kind} aria-describedby={errors.kind ? "dec-kind-err" : undefined} {...register("kind")}>
            <option value="">Escolha…</option>
            {DECISION_KINDS.map((k) => (
              <option key={k} value={k}>
                {KIND_LABEL[k]}
              </option>
            ))}
          </select>
          {err("dec-kind-err", errors.kind?.message)}
        </div>
        <div className="space-y-1">
          <Label htmlFor="dec-reason">Motivo</Label>
          <select id="dec-reason" className={fieldClass} aria-invalid={!!errors.reason_code} aria-describedby={errors.reason_code ? "dec-reason-err" : undefined} {...register("reason_code")}>
            <option value="">Escolha…</option>
            {DECISION_REASONS.map((r) => (
              <option key={r} value={r}>
                {REASON_LABEL[r]}
              </option>
            ))}
          </select>
          {err("dec-reason-err", errors.reason_code?.message)}
        </div>
        <div className="space-y-1">
          <Label htmlFor="dec-party">Responsável</Label>
          <select id="dec-party" className={fieldClass} aria-invalid={!!errors.owner_party} {...register("owner_party")}>
            {PARTIES.map((p) => (
              <option key={p} value={p}>
                {PARTY_LABEL[p]}
              </option>
            ))}
          </select>
        </div>
        <div className="space-y-1">
          <Label htmlFor="dec-prop">Imóvel</Label>
          <select id="dec-prop" className={fieldClass} {...register("property_code")}>
            <option value="">Conta toda (sem imóvel)</option>
            {codes.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
        {propertyCode && groups.length > 1 && (
          <div className="space-y-1">
            <Label htmlFor="dec-group">Grupo de anúncios</Label>
            <select id="dec-group" className={fieldClass} aria-invalid={!!errors.group_id} aria-describedby={errors.group_id ? "dec-group-err" : undefined} {...register("group_id")}>
              <option value="">Escolha…</option>
              {groups.map((g) => (
                <option key={g.group.adset_id ?? "-"} value={g.group.adset_id ?? ""}>
                  {g.group.adset_name ?? g.group.campaign_name ?? "Grupo sem nome"}
                </option>
              ))}
            </select>
            {err("dec-group-err", errors.group_id?.message)}
          </div>
        )}
        <div className="space-y-1">
          <Label htmlFor="dec-due">Prazo</Label>
          <Input id="dec-due" type="date" aria-invalid={!!errors.due_on} aria-describedby={errors.due_on ? "dec-due-err" : undefined} {...register("due_on")} />
          {err("dec-due-err", errors.due_on?.message)}
        </div>
      </div>
      <div className="space-y-1">
        <Label htmlFor="dec-text">Detalhe (opcional)</Label>
        <Textarea
          id="dec-text"
          rows={2}
          maxLength={TEXT_MAX}
          placeholder="Ex.: separar em conjunto próprio com verba fixa"
          aria-invalid={!!errors.text}
          {...register("text")}
        />
        <p className="text-xs text-muted-foreground">
          {text.length}/{TEXT_MAX} · não escreva nome de pessoa nem dado de lead.
        </p>
        {err("dec-text-err", errors.text?.message)}
      </div>
      {serverError && (
        <p role="alert" className="text-sm text-destructive">
          {serverError}
        </p>
      )}
      <Button type="submit" disabled={record.isPending}>
        {record.isPending ? "Registrando…" : "Registrar decisão"}
      </Button>
    </form>
  );
}
