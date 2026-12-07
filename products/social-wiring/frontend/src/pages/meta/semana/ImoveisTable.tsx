/**
 * The week's properties: one row per (property code, group), sortable and
 * filterable. Frequency shows "—" with the server's reason when the period
 * value is null (a daily average is never shown). When the meeting is open, One
 * records a quality verdict per property (enum only).
 */
import { useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown, Home } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import {
  meetingErrorCode,
  QUALITY_REASONS,
  QUALITY_VALUES,
  useRecordFeedback,
  type BriefProperty,
  type FeedbackEntry,
  type Quality,
} from "@/hooks/useMetaMeeting";
import {
  brl,
  fmtNum,
  fmtPct,
  FREQUENCY_REASON,
  KEY_FLAG_LABEL,
  QUALITY_LABEL,
  QUALITY_REASON_LABEL,
  rowKey,
} from "./semanaFormat";
import { fieldClass, StatusChip } from "./semanaUi";

type SortKey = "code" | "spend" | "leads" | "cpl" | "ctr" | "hook" | "freq" | "days";
type Filter = "todos" | "alerta" | "semlead" | "parcial";

const COLUMNS: { key: SortKey; label: string }[] = [
  { key: "code", label: "Imóvel" },
  { key: "spend", label: "Investimento" },
  { key: "leads", label: "Leads" },
  { key: "cpl", label: "CPL (Leads)" },
  { key: "ctr", label: "CTR do link" },
  { key: "hook", label: "Gancho 3 s" },
  { key: "freq", label: "Frequência" },
  { key: "days", label: "Dias no grupo" },
];

const FILTERS: { key: Filter; label: string }[] = [
  { key: "todos", label: "Todos" },
  { key: "alerta", label: "Com alerta" },
  { key: "semlead", label: "Sem lead" },
  { key: "parcial", label: "Dados parciais" },
];

const hasAlert = (p: BriefProperty) => p.alerts.some((a) => a.severity !== "info");
const isPartial = (p: BriefProperty, weekDays: number) => p.week.days_with_data < weekDays;

function sortValue(p: BriefProperty, key: SortKey): string | number | null {
  switch (key) {
    case "code":
      return p.property_code;
    case "spend":
      return p.week.spend_cents;
    case "leads":
      return p.week.leads;
    case "cpl":
      return p.week.cpl_cents;
    case "ctr":
      return p.week.link_ctr_pct;
    case "hook":
      return p.week.hook_rate_pct;
    case "freq":
      return p.frequency.value;
    case "days":
      return p.days_in_group;
  }
}

export function ImoveisTable({
  properties,
  weekDays,
  totalSpendCents,
  loading,
  meetingId,
  meetingClosed = false,
  feedback,
}: {
  properties: BriefProperty[];
  weekDays: number;
  totalSpendCents: number;
  loading: boolean;
  meetingId: string | null;
  /** A closed meeting refuses new quality verdicts (reopen it to change them). */
  meetingClosed?: boolean;
  feedback: Record<string, FeedbackEntry> | undefined;
}) {
  const [sortKey, setSortKey] = useState<SortKey>("spend");
  const [dir, setDir] = useState<1 | -1>(-1);
  const [filter, setFilter] = useState<Filter>("todos");
  const [rating, setRating] = useState<string | null>(null);

  const counts = useMemo<Record<Filter, number>>(
    () => ({
      todos: properties.length,
      alerta: properties.filter(hasAlert).length,
      semlead: properties.filter((p) => p.week.leads === 0).length,
      parcial: properties.filter((p) => isPartial(p, weekDays)).length,
    }),
    [properties, weekDays],
  );

  const rows = useMemo(() => {
    const pass = (p: BriefProperty) =>
      filter === "todos" ||
      (filter === "alerta" && hasAlert(p)) ||
      (filter === "semlead" && p.week.leads === 0) ||
      (filter === "parcial" && isPartial(p, weekDays));
    return properties.filter(pass).sort((a, b) => {
      const x = sortValue(a, sortKey);
      const y = sortValue(b, sortKey);
      if (x === null && y === null) return 0;
      if (x === null) return 1; // a missing value sorts last in either direction
      if (y === null) return -1;
      return (x > y ? 1 : x < y ? -1 : 0) * dir;
    });
  }, [properties, filter, sortKey, dir, weekDays]);

  const onSort = (key: SortKey) => {
    if (key === sortKey) setDir((d) => (d === 1 ? -1 : 1));
    else {
      setSortKey(key);
      setDir(key === "code" ? 1 : -1);
    }
  };

  const ratingRow = properties.find((p) => p.property_code === rating) ?? null;

  return (
    <Card role="region" aria-labelledby="semana-imoveis">
      <CardHeader>
        <CardTitle id="semana-imoveis" className="flex items-center gap-2 text-base">
          <Home className="h-4 w-4" aria-hidden="true" />
          Imóveis anunciados na semana
        </CardTitle>
        <CardDescription>
          Um imóvel por linha, pelo código no nome do anúncio. CPL só dentro do objetivo Leads; os outros objetivos ficam
          fora do CPL.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="space-y-2" aria-busy="true" aria-label="Carregando imóveis">
            {[0, 1, 2, 3, 4].map((i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        ) : properties.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhum anúncio com código de imóvel rodou nesta semana. Use as setas da semana para ver outra semana.
          </p>
        ) : (
          <>
            <div role="group" aria-label="Filtrar imóveis" className="mb-3 flex flex-wrap gap-2">
              {FILTERS.map((f) => (
                <Button
                  key={f.key}
                  type="button"
                  size="sm"
                  variant={filter === f.key ? "default" : "outline"}
                  aria-pressed={filter === f.key}
                  onClick={() => setFilter(f.key)}
                >
                  {f.label} <span className="tabular-nums">({counts[f.key]})</span>
                </Button>
              ))}
            </div>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-sm">
                <caption className="sr-only">
                  Imóveis da semana, ordenados por {COLUMNS.find((c) => c.key === sortKey)?.label}
                </caption>
                <thead>
                  <tr className="border-b text-xs text-muted-foreground">
                    {COLUMNS.map((c, i) => (
                      <th
                        key={c.key}
                        scope="col"
                        aria-sort={sortKey === c.key ? (dir === 1 ? "ascending" : "descending") : undefined}
                        className={i === 0 ? "py-2 pr-2 text-left" : "px-2 py-2 text-right"}
                      >
                        <button
                          type="button"
                          onClick={() => onSort(c.key)}
                          className="inline-flex min-h-6 items-center gap-1 rounded-sm font-semibold hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
                        >
                          {c.label}
                          {sortKey === c.key ? (
                            dir === 1 ? (
                              <ArrowUp className="h-3 w-3" aria-hidden="true" />
                            ) : (
                              <ArrowDown className="h-3 w-3" aria-hidden="true" />
                            )
                          ) : (
                            <ArrowUpDown className="h-3 w-3 opacity-50" aria-hidden="true" />
                          )}
                        </button>
                      </th>
                    ))}
                    {meetingId && (
                      <th scope="col" className="px-2 py-2 text-left font-semibold">
                        Qualidade dos leads
                      </th>
                    )}
                  </tr>
                </thead>
                <tbody>
                  {rows.length === 0 ? (
                    <tr>
                      <td colSpan={COLUMNS.length + (meetingId ? 1 : 0)} className="py-6 text-center">
                        <b>Nenhum imóvel com este filtro.</b>{" "}
                        <Button type="button" variant="link" size="sm" onClick={() => setFilter("todos")}>
                          Limpar filtros
                        </Button>
                      </td>
                    </tr>
                  ) : (
                    rows.map((p) => (
                      <PropertyRow
                        key={rowKey(p)}
                        p={p}
                        weekDays={weekDays}
                        totalSpendCents={totalSpendCents}
                        meetingOpen={!!meetingId}
                        meetingClosed={meetingClosed}
                        verdict={feedback?.[p.property_code]}
                        onRate={() => setRating(p.property_code)}
                      />
                    ))
                  )}
                </tbody>
              </table>
            </div>
            <p role="status" className="mt-2 text-xs text-muted-foreground">
              {rows.length} de {properties.length} imóveis
            </p>
          </>
        )}
      </CardContent>
      {meetingId && !meetingClosed && ratingRow && (
        <FeedbackDialog
          key={ratingRow.property_code}
          meetingId={meetingId}
          code={ratingRow.property_code}
          current={feedback?.[ratingRow.property_code]}
          onClose={() => setRating(null)}
        />
      )}
    </Card>
  );
}

function PropertyRow({
  p,
  weekDays,
  totalSpendCents,
  meetingOpen,
  meetingClosed,
  verdict,
  onRate,
}: {
  p: BriefProperty;
  weekDays: number;
  totalSpendCents: number;
  meetingOpen: boolean;
  meetingClosed: boolean;
  verdict: FeedbackEntry | undefined;
  onRate: () => void;
}) {
  const alerts = p.alerts.filter((a) => a.severity !== "info").length;
  const share = totalSpendCents > 0 ? (p.week.spend_cents / totalSpendCents) * 100 : null;
  const f = p.frequency;
  const num = "px-2 py-3 text-right tabular-nums align-top";
  return (
    <tr className="border-b hover:bg-accent/50">
      <th scope="row" className="py-3 pr-2 text-left align-top font-normal">
        <div className="font-bold">{p.property_code}</div>
        <div className="mt-1 flex flex-wrap gap-1">
          {p.group.adset_name || p.group.campaign_name ? (
            <StatusChip tone="line">{p.group.adset_name ?? p.group.campaign_name}</StatusChip>
          ) : null}
          {alerts > 0 && <StatusChip tone="warn">{alerts === 1 ? "1 alerta" : `${alerts} alertas`}</StatusChip>}
          {p.guard.no_chance_yet && <StatusChip tone="info">sem chance ainda</StatusChip>}
          {isPartial(p, weekDays) && (
            <StatusChip tone="line">
              parcial · {p.week.days_with_data} de {weekDays} dias
            </StatusChip>
          )}
          {p.key_flags.map((k) => (
            <StatusChip key={k} tone="line">
              {KEY_FLAG_LABEL[k] ?? k}
            </StatusChip>
          ))}
        </div>
      </th>
      <td className={num}>
        {brl(p.week.spend_cents)}
        <span className="block text-xs text-muted-foreground">
          {share === null ? "—" : `${fmtPct(share)} do total`}
        </span>
      </td>
      <td className={num}>{fmtNum(p.week.leads)}</td>
      <td className={num}>{p.week.leads === 0 ? <span className="text-muted-foreground">sem lead</span> : brl(p.week.cpl_cents)}</td>
      <td className={num}>{fmtPct(p.week.link_ctr_pct, 2)}</td>
      <td className={num}>{fmtPct(p.week.hook_rate_pct)}</td>
      <td className={num}>
        {f.value === null ? (
          <>
            —
            <span className="block text-xs text-muted-foreground">
              {(f.reason && FREQUENCY_REASON[f.reason]) ?? "sem dado do período"}
            </span>
          </>
        ) : (
          <>
            {fmtNum(f.value, 2)}
            <span className="block text-xs text-muted-foreground">
              {f.basis === "worst_ad" ? "pior anúncio" : "do período"}
              {f.partial_window ? " · parcial" : ""}
            </span>
          </>
        )}
      </td>
      <td className={num}>{fmtNum(p.days_in_group)}</td>
      {meetingOpen && (
        <td className="px-2 py-3 text-left align-top">
          {verdict ? (
            <div className="flex flex-wrap items-center gap-1">
              <StatusChip tone={verdict.quality === "bom" ? "ok" : verdict.quality === "misto" ? "warn" : "err"}>
                {QUALITY_LABEL[verdict.quality]}
              </StatusChip>
              <span className="text-xs text-muted-foreground">{QUALITY_REASON_LABEL[verdict.reason] ?? verdict.reason}</span>
              {!meetingClosed && (
                <Button type="button" size="sm" variant="link" onClick={onRate} aria-label={`Alterar a avaliação de ${p.property_code}`}>
                  Alterar
                </Button>
              )}
            </div>
          ) : meetingClosed ? (
            <span className="text-xs text-muted-foreground">reunião encerrada</span>
          ) : p.week.leads > 0 ? (
            <Button type="button" size="sm" variant="outline" onClick={onRate} aria-label={`Avaliar a qualidade dos leads de ${p.property_code}`}>
              Avaliar
            </Button>
          ) : (
            <span className="text-xs text-muted-foreground">sem leads na semana</span>
          )}
        </td>
      )}
    </tr>
  );
}

function FeedbackDialog({
  meetingId,
  code,
  current,
  onClose,
}: {
  meetingId: string;
  code: string;
  current: FeedbackEntry | undefined;
  onClose: () => void;
}) {
  const save = useRecordFeedback();
  const [quality, setQuality] = useState<Quality | "">(current?.quality ?? "");
  const [reason, setReason] = useState<string>(current?.reason ?? "");
  const [error, setError] = useState<string | null>(null);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quality || !reason) {
      setError("Escolha a qualidade e o motivo.");
      return;
    }
    setError(null);
    save.mutate(
      { meetingId, property_code: code, quality, reason },
      {
        onSuccess: () => {
          toast.success(`Avaliação de ${code} registrada.`);
          onClose();
        },
        onError: (err) =>
          setError(
            meetingErrorCode(err) === "sem_leads"
              ? "Este imóvel não teve leads nesta reunião, então não há o que avaliar."
              : `Não foi possível registrar a avaliação: ${err.message}. Tente de novo.`,
          ),
      },
    );
  };

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <form onSubmit={submit} noValidate className="space-y-4">
          <DialogHeader>
            <DialogTitle>Qualidade dos leads de {code}</DialogTitle>
            <DialogDescription>
              Veredito da One sobre os leads da semana. Só opções da lista, sem nome nem dado de lead.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-1">
            <Label htmlFor="fb-quality">Qualidade</Label>
            <select
              id="fb-quality"
              className={fieldClass}
              value={quality}
              aria-invalid={error && !quality ? true : undefined}
              onChange={(e) => setQuality(e.target.value as Quality)}
            >
              <option value="">Escolha…</option>
              {QUALITY_VALUES.map((q) => (
                <option key={q} value={q}>
                  {QUALITY_LABEL[q]}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <Label htmlFor="fb-reason">Motivo</Label>
            <select
              id="fb-reason"
              className={fieldClass}
              value={reason}
              aria-invalid={error && !reason ? true : undefined}
              onChange={(e) => setReason(e.target.value)}
            >
              <option value="">Escolha…</option>
              {QUALITY_REASONS.map((r) => (
                <option key={r} value={r}>
                  {QUALITY_REASON_LABEL[r]}
                </option>
              ))}
            </select>
          </div>
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              Cancelar
            </Button>
            <Button type="submit" disabled={save.isPending}>
              {save.isPending ? "Registrando…" : "Registrar avaliação"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
