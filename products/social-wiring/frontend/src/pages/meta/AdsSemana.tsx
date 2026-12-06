/**
 * "Semana por imóvel" — Meta > Anúncios sub-tab for the weekly One x Senseys
 * meeting (roadmap `meta-ads-intelligence`, F1-D; contract
 * `products/social-wiring/projects/meta-ads-meeting-brief-CONTRACT.md`).
 *
 * Order = how the meeting runs: week header -> KPIs -> alerts + agenda ->
 * properties -> decisions -> data caveats. Numbers are the server's STORED
 * figures (never recomputed here); no person's name appears anywhere (a decision
 * owner is a party: Senseys / One / Ambos). Senseys has no access to this page:
 * it receives the two text exports behind the buttons in the header.
 */
import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, ClipboardCopy, Download, Loader2, LockKeyhole, TriangleAlert } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@noctusai/lib";
import { QueryErrorState } from "@noctusai/lib/components";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  addDays,
  agendaPath,
  fetchMeetingText,
  isFutureWeek,
  meetingErrorCode,
  recapPath,
  saveText,
  useCloseMeeting,
  useMeetingBrief,
  useMeetingConfig,
  useMeetingDetail,
  useOpenMeeting,
  useReopenMeeting,
  weekStartContaining,
} from "@/hooks/useMetaMeeting";
import { AlertasCard } from "./semana/AlertasCard";
import { DecisoesCard } from "./semana/DecisoesCard";
import { ImoveisTable } from "./semana/ImoveisTable";
import { PautaCard, usePautaDraft } from "./semana/PautaCard";
import { brl, flattenAlerts, fmtDay, fmtDayYear, fmtNum } from "./semana/semanaFormat";
import { Kpi, StatusChip } from "./semana/semanaUi";

function fmtMoment(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

export default function AdsSemana() {
  const today = useMemo(() => new Date(), []);
  const config = useMeetingConfig();
  const defaultWeek = weekStartContaining(today, config.data?.thresholds.week_start_weekday ?? 4);
  const [picked, setPicked] = useState<string | null>(null);
  const weekStart = picked ?? defaultWeek;

  const brief = useMeetingBrief(weekStart);
  const data = brief.data;
  const meetingId = data?.meeting?.id ?? null;
  const detail = useMeetingDetail(meetingId);
  const openMeeting = useOpenMeeting();
  const closeMeeting = useCloseMeeting();
  const reopenMeeting = useReopenMeeting();
  const [confirmClose, setConfirmClose] = useState(false);
  const closed = data?.meeting?.status === "encerrada";
  const pauta = usePautaDraft(weekStart);

  const [exporting, setExporting] = useState<"pauta" | "resumo" | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const loading = brief.showSkeleton;
  const alerts = useMemo(() => flattenAlerts(data?.properties ?? []), [data]);
  const nextBlocked = isFutureWeek(addDays(weekStart, 7), today);
  const partial =
    !!data && (data.coverage.status === "partial" || data.properties.some((p) => p.frequency.partial_window));

  const baixarPauta = async () => {
    setExporting("pauta");
    setExportError(null);
    try {
      saveText(await fetchMeetingText(agendaPath(weekStart)), `pauta-anuncios_${weekStart}.txt`);
    } catch (e) {
      const msg = `Não foi possível baixar a pauta: ${e instanceof Error ? e.message : "erro desconhecido"}.`;
      setExportError(msg);
      toast.error(msg);
    } finally {
      setExporting(null);
    }
  };

  const copiarResumo = async () => {
    if (!meetingId) return;
    setExporting("resumo");
    setExportError(null);
    try {
      await navigator.clipboard.writeText(await fetchMeetingText(recapPath(meetingId)));
      toast.success("Resumo copiado. É só colar na conversa com a Senseys.");
    } catch (e) {
      const msg = `Não foi possível copiar o resumo: ${e instanceof Error ? e.message : "erro desconhecido"}.`;
      setExportError(msg);
      toast.error(msg);
    } finally {
      setExporting(null);
    }
  };

  const abrirReuniao = () =>
    openMeeting.mutate(
      { weekStart },
      {
        onSuccess: () => toast.success("Reunião aberta. Os números da semana ficaram congelados."),
        onError: (e) =>
          toast.error(
            meetingErrorCode(e) === "reuniao_ja_aberta"
              ? "A reunião desta semana já estava aberta. Atualizei a tela."
              : `Não foi possível abrir a reunião: ${e.message}`,
          ),
      },
    );

  const encerrarReuniao = () => {
    if (!meetingId) return;
    closeMeeting.mutate(
      { meetingId },
      {
        onSuccess: () => {
          setConfirmClose(false);
          toast.success("Reunião encerrada. Novas decisões e avaliações ficam bloqueadas até reabrir.");
        },
        onError: (e) => {
          setConfirmClose(false);
          toast.error(
            meetingErrorCode(e) === "reuniao_ja_encerrada"
              ? "A reunião já estava encerrada. Atualizei a tela."
              : `Não foi possível encerrar a reunião: ${e.message}`,
          );
        },
      },
    );
  };

  const reabrirReuniao = () => {
    if (!meetingId) return;
    reopenMeeting.mutate(
      { meetingId },
      {
        onSuccess: () => toast.success("Reunião reaberta. Já dá para registrar decisões e avaliações."),
        onError: (e) =>
          toast.error(
            meetingErrorCode(e) === "reuniao_nao_encerrada"
              ? "A reunião já estava aberta. Atualizei a tela."
              : `Não foi possível reabrir a reunião: ${e.message}`,
          ),
      },
    );
  };

  if (brief.isError && !data) {
    if (brief.error instanceof ApiError && brief.error.status === 403) {
      return (
        <Card className="border-dashed">
          <CardContent className="flex flex-col items-center gap-2 py-12 text-center">
            <LockKeyhole className="h-7 w-7 text-muted-foreground" aria-hidden="true" />
            <div className="font-medium">Sem acesso à reunião semanal</div>
            <p className="max-w-md text-sm text-muted-foreground">
              Esta tela é só para administradores da organização. A Senseys recebe a pauta e o resumo em texto.
            </p>
          </CardContent>
        </Card>
      );
    }
    return <QueryErrorState query={brief} />;
  }

  const properties = data?.properties ?? [];
  const nCodes = new Set(properties.map((p) => p.property_code)).size;
  const totals = data?.totals;
  const otherSpend = (data?.other_objectives ?? []).reduce((s, o) => s + o.spend_cents, 0);
  const noCodeCount = data?.unattributed.ads.length ?? 0;

  return (
    <div className="space-y-4">
      {/* Week header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Semana anterior"
            onClick={() => setPicked(addDays(weekStart, -7))}
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </Button>
          <h2 className="text-base font-bold tabular-nums" aria-live="polite">
            Semana de {fmtDay(weekStart)} a {fmtDayYear(addDays(weekStart, 6))}
          </h2>
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label={nextBlocked ? "Próxima semana (indisponível: ainda não começou)" : "Próxima semana"}
            disabled={nextBlocked}
            onClick={() => setPicked(addDays(weekStart, 7))}
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </Button>
          {partial && !loading && <StatusChip tone="warn">semana parcial</StatusChip>}
          {data && !loading && (
            <StatusChip tone="line">
              Números guardados até {fmtMoment(data.source.generated_at)}
            </StatusChip>
          )}
          {brief.isRefreshing && (
            <span role="status" className="inline-flex items-center gap-1 text-xs text-muted-foreground">
              <Loader2 className="h-3 w-3 animate-spin" aria-hidden="true" /> Atualizando…
            </span>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" disabled={exporting !== null || loading} onClick={baixarPauta}>
            {exporting === "pauta" ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Download aria-hidden="true" />}
            Baixar pauta
          </Button>
          <Button
            type="button"
            variant="outline"
            disabled={!meetingId || exporting !== null}
            aria-describedby={!meetingId ? "semana-resumo-dica" : undefined}
            onClick={copiarResumo}
          >
            {exporting === "resumo" ? <Loader2 className="animate-spin" aria-hidden="true" /> : <ClipboardCopy aria-hidden="true" />}
            Copiar resumo (pingos nos is)
          </Button>
        </div>
      </div>
      {!meetingId && !loading && (
        <p id="semana-resumo-dica" className="text-xs text-muted-foreground">
          O resumo para a Senseys sai da reunião aberta: abra a reunião para copiar.
        </p>
      )}
      {exportError && (
        <p role="alert" className="text-sm text-destructive">
          {exportError}
        </p>
      )}
      {brief.isError && data && (
        <p role="alert" className="flex items-center gap-2 rounded-md border p-2 text-sm">
          <TriangleAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
          Não foi possível atualizar. Os números abaixo são os últimos carregados.
        </p>
      )}

      {/* Meeting state */}
      <Card>
        <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
          {loading ? (
            <span className="text-sm text-muted-foreground">Verificando a reunião da semana…</span>
          ) : data?.meeting ? (
            <>
              <div className="flex flex-wrap items-center gap-2">
                {closed ? (
                  <StatusChip tone="line">Reunião encerrada em {fmtMoment(data.meeting.closed_at)}</StatusChip>
                ) : (
                  <StatusChip tone="ok">Reunião aberta</StatusChip>
                )}
                <span className="text-sm text-muted-foreground">
                  Números congelados em {fmtMoment(data.meeting.captured_at)}. Mudanças no Meta depois disso não alteram
                  esta tela.
                  {closed && " Encerrada: novas decisões e avaliações estão bloqueadas."}
                </span>
              </div>
              {closed ? (
                <Button type="button" variant="outline" disabled={reopenMeeting.isPending} onClick={reabrirReuniao}>
                  {reopenMeeting.isPending ? "Reabrindo…" : "Reabrir reunião"}
                </Button>
              ) : (
                <Button type="button" variant="outline" onClick={() => setConfirmClose(true)}>
                  Encerrar reunião
                </Button>
              )}
            </>
          ) : (
            <>
              <div className="text-sm">
                <b>Reunião desta semana ainda não aberta.</b>{" "}
                <span className="text-muted-foreground">
                  Abrir congela os números, avalia as decisões vencidas e libera o registro de decisões.
                </span>
              </div>
              <Button type="button" disabled={openMeeting.isPending} onClick={abrirReuniao}>
                {openMeeting.isPending ? "Abrindo…" : "Abrir reunião"}
              </Button>
            </>
          )}
        </CardContent>
      </Card>

      {/* KPIs */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi
          label="Investimento total"
          loading={loading}
          value={brl(totals?.spend_cents)}
          sub={
            <>
              {nCodes === 1 ? "1 imóvel" : `${nCodes} imóveis`}
              {noCodeCount > 0 && ` + ${noCodeCount === 1 ? "1 anúncio" : `${noCodeCount} anúncios`} sem código (${brl(data?.unattributed.spend_cents)})`}
            </>
          }
        />
        <Kpi
          label="CPL · objetivo Leads"
          loading={loading}
          value={totals && totals.leads > 0 ? brl(totals.cpl_cents) : "—"}
          sub={
            totals && totals.leads > 0 ? (
              <>
                {brl(totals.leads_spend_cents)} ÷ {fmtNum(totals.leads)} leads
                {otherSpend > 0 && ` · outros objetivos (${brl(otherSpend)}) ficam fora`}
              </>
            ) : (
              "sem leads no objetivo Leads"
            )
          }
        />
        <Kpi label="Leads de formulário" loading={loading} value={fmtNum(totals?.leads)} sub="só do objetivo Leads" />
        <Kpi
          label="Imóveis com alerta"
          loading={loading}
          value={
            <>
              {fmtNum(data?.alerts_summary.properties_with_alert)}{" "}
              <span className="text-base font-semibold text-muted-foreground">de {fmtNum(nCodes)}</span>
            </>
          }
          sub="atenção ou crítico"
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <AlertasCard
          alerts={alerts}
          loading={loading}
          partial={partial}
          onAgenda={pauta.picked}
          onToggle={pauta.togglePicked}
        />
        <PautaCard
          alerts={alerts}
          picked={pauta.picked}
          custom={pauta.custom}
          loading={loading}
          onTogglePicked={pauta.togglePicked}
          onAddCustom={pauta.addCustom}
          onRemoveCustom={pauta.removeCustom}
        />
      </div>

      <ImoveisTable
        properties={properties}
        weekDays={data?.week.days ?? 7}
        totalSpendCents={totals?.attributed_spend_cents ?? 0}
        loading={loading}
        meetingId={meetingId}
        meetingClosed={closed}
        feedback={detail.data?.feedback}
      />

      <DecisoesCard
        items={data?.decisions.items ?? []}
        properties={properties}
        weekEnd={data?.week.end ?? addDays(weekStart, 6)}
        meetingId={meetingId}
        meetingClosed={closed}
        loading={loading}
      />

      <Dialog open={confirmClose} onOpenChange={setConfirmClose}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Encerrar a reunião da semana?</DialogTitle>
            <DialogDescription>
              Fica registrado quem encerrou e quando. Depois disso não dá para registrar novas decisões nem avaliações de
              qualidade, e o resumo para a Senseys sai marcado como encerrado. Um administrador pode reabrir a reunião.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setConfirmClose(false)}>
              Cancelar
            </Button>
            <Button type="button" disabled={closeMeeting.isPending} onClick={encerrarReuniao}>
              {closeMeeting.isPending ? "Encerrando…" : "Encerrar reunião"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {data && !loading && (
        <Card>
          <CardContent className="p-4">
            <details>
              <summary className="min-h-6 cursor-pointer font-semibold">Ressalvas dos dados</summary>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                <li>Os números vêm do histórico guardado no app; esta tela não consulta o Meta ao abrir.</li>
                {partial && (
                  <li>
                    Semana parcial: o período ainda não fechou ou há dias sem sincronização
                    {data.coverage.window_missing_days
                      ? ` (${data.coverage.window_missing_days} ${data.coverage.window_missing_days === 1 ? "dia" : "dias"} sem dados)`
                      : ""}
                    . Os alertas podem mudar.
                  </li>
                )}
                <li>
                  A frequência é a do período (impressões ÷ alcance único da semana). Quando não há alcance do período, a
                  tela mostra &ldquo;—&rdquo; e o motivo, nunca uma média diária.
                </li>
                <li>Com poucos leads (cerca de 5 ou menos), o CPL é uma hipótese; CTR e gancho se apoiam em mais impressões.</li>
                {noCodeCount > 0 && (
                  <li>
                    {noCodeCount === 1 ? "1 anúncio" : `${noCodeCount} anúncios`} sem código de imóvel no nome (
                    {brl(data.unattributed.spend_cents)}) {noCodeCount === 1 ? "fica fora" : "ficam fora"} dos totais por imóvel.
                  </li>
                )}
                <li>
                  Regras de alerta na versão {data.config.version}
                  {data.config.version === 0 ? " (padrão)" : ""}.
                </li>
              </ul>
            </details>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
