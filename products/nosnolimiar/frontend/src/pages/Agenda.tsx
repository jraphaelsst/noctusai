/**
 * `/pacientes/agenda` -- Mônica's calendar: every hour that is hers, taken, forecast and free (contract §12). The seed
 * calendar views draw it; clicking an hour opens it, clicking an empty one creates. View and day live in the URL
 * (`?v=semana|dia|lista|mes&d=YYYY-MM-DD`). The month summary stays below.
 */
import * as React from "react";
import { clientsAddDays as addDays, ClientsMonthSummary, SessionDetailDialog, zonedParts } from "@noctusai/lib";
import { StagePill, ViewSwitch, WORK_SECONDARY_TRIGGER, WorkButton, WorkHeader, WorkReadError, WorkScreen, WorkSkeleton, WorkTag } from "@noctusai/lib/components";
import { formatRange, longDate, MiniMonth, monthGrid, MonthView, parseYmd, periodTitle, ScheduleView, shiftPeriod, TimeGrid, viewDays, ymd, type GridItem } from "@noctusai/lib/calendar";
import { useIsOrgAdmin } from "@noctusai/lib/design-system";
import { ChevronLeft, ChevronRight, Plus } from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { Janela } from "@/components/Janela";
import { useAgora, useCelular } from "@/hooks/useClinica";
import { useAgenda, usePedidos } from "@/hooks/usePortalAdmin";
import { COR_LIVRE, corDoToken, etiquetaDe, itemDaAgenda } from "@/lib/agenda";
import { clientsHooks, patientPath } from "@/lib/crm";
import { PEDIDOS_PATH, type EventoDaAgenda } from "@/lib/portalAdmin";
import { CriarHorario, HorarioLivre, SessaoPrevista, type Rascunho } from "@/pages/agenda/Gavetas";

type Vista = "semana" | "dia" | "lista" | "mes";
const VISTAS: [Vista, string][] = [["semana", "Semana"], ["dia", "Dia"], ["lista", "Lista"], ["mes", "Mês"]];
const DIAS_DA_LISTA = 14;
const nada = () => undefined;

function periodo(vista: Vista, d: Date): { from: string; to: string; titulo: string } {
  if (vista === "lista") {
    const from = ymd(d);
    const to = addDays(from, DIAS_DA_LISTA - 1);
    const curto = (x: string) => `${x.slice(8)}/${x.slice(5, 7)}`;
    return { from, to, titulo: `${curto(from)} a ${curto(to)}` };
  }
  if (vista === "mes") {
    const dias = monthGrid(d).flat();
    return { from: ymd(dias[0]), to: ymd(dias[dias.length - 1]), titulo: periodTitle("mes", d) };
  }
  const dias = viewDays(vista, d);
  return { from: ymd(dias[0]), to: ymd(dias[dias.length - 1]), titulo: vista === "dia" ? longDate(d) : periodTitle(vista, d) };
}

/** The existing session detail needs the whole session: read that day's and find it. */
function SessaoAberta({ evento, tz, isAdmin, onClose }: { evento: EventoDaAgenda; tz: string; isAdmin: boolean; onClose: () => void }) {
  const navigate = useNavigate();
  const dia = zonedParts(evento.starts_at, tz)?.date ?? "";
  const sessoes = clientsHooks.useAgendaSessions(dia, dia);
  const session = sessoes.data?.find((s) => s.id === evento.session_id) ?? null;
  if (session) return <SessionDetailDialog hooks={clientsHooks} open onClose={onClose} session={session} isAdmin={isAdmin} onOpenClient={(id) => navigate(patientPath(id))} />;
  return (
    <Janela onClose={onClose} title={evento.client_name ?? "Sessão"}>
      {sessoes.isError ? (
        <WorkReadError q={sessoes} message="Não consegui abrir esta sessão. Tente de novo." />
      ) : sessoes.showSkeleton || sessoes.isRefreshing ? (
        <WorkSkeleton rows={2} label="Abrindo a sessão" />
      ) : (
        <p>Esta sessão mudou de dia ou não existe mais. Feche e veja a agenda atualizada.</p>
      )}
    </Janela>
  );
}

const Marca = ({ estilo, cor, children }: { estilo: string; cor?: string; children: React.ReactNode }) => (
  <li className="flex items-center gap-2">
    <span aria-hidden="true" className={`h-4 w-6 rounded border-primary ${estilo}`} style={cor ? { borderColor: cor } : undefined} />
    {children}
  </li>
);

export function Agenda() {
  const isAdmin = useIsOrgAdmin();
  const celular = useCelular();
  const config = clientsHooks.useClientsConfig();
  const tz = config.data?.timezone || "America/Sao_Paulo";
  const agora = useAgora(tz);
  const [params, setParams] = useSearchParams();
  const v = params.get("v");
  // Seven columns do not fit a phone: there the week is the list, and one day at a time is the grid.
  const vistas = celular ? VISTAS.filter(([o]) => o !== "semana") : VISTAS;
  const vista: Vista = vistas.some(([o]) => o === v) ? (v as Vista) : celular ? "dia" : "semana";
  const d = params.get("d") ?? "";
  const hoje = ymd(agora);
  const dia = /^\d{4}-\d{2}-\d{2}$/.test(d) && ymd(parseYmd(d)) === d ? d : hoje;
  const ancora = React.useMemo(() => parseYmd(dia), [dia]);
  const { from, to, titulo } = periodo(vista, ancora);
  const agenda = useAgenda(from, to);
  const pedidos = usePedidos();
  const pendentes = (pedidos.data ?? []).filter((p) => p.status === "aguardando_clinica").length;
  const [aberto, setAberto] = React.useState<EventoDaAgenda | null>(null);
  const [rascunho, setRascunho] = React.useState<Rascunho | null>(null);

  const ir = (para: { v?: Vista; d?: string }) => setParams({ v: para.v ?? vista, d: para.d ?? dia }, { replace: true });
  const mover = (dir: 1 | -1) => ir({ d: vista === "lista" ? addDays(dia, dir * DIAS_DA_LISTA) : ymd(shiftPeriod(vista, ancora, dir)) });
  const duracaoPadrao = config.data?.default_duration_min ?? 50;
  const criar = (diaNovo: string, inicio = 9 * 60, fim?: number) => {
    // A click proposes the grid's one hour: use the clinic's own session length; a drag keeps what was drawn.
    const arrastado = fim !== undefined && fim - inicio !== 60;
    if (isAdmin) setRascunho({ dia: diaNovo, inicio, duracao: arrastado ? fim - inicio : duracaoPadrao });
  };

  const eventos = React.useMemo(() => new Map((agenda.data ?? []).map((e) => [e.key, e])), [agenda.data]);
  const itens = React.useMemo(() => {
    const cores = new Map((config.data?.session_statuses ?? []).map((s) => [s.slug, s.color]));
    return (agenda.data ?? []).map((e) => itemDaAgenda(e, tz, (s) => corDoToken(cores.get(s ?? "")))).filter((i): i is GridItem => !!i);
  }, [agenda.data, config.data, tz]);
  const abrir = (item: GridItem) => setAberto(eventos.get(item.key) ?? null);
  const rotuloDoTipo = (key: string) => {
    const e = eventos.get(key);
    return e && etiquetaDe({ ...e, open_request_id: null });
  };
  const comuns = { items: itens, now: agora, onOpen: abrir, onToggleTask: nada };
  const doMes = itens.filter((i) => i.day.slice(0, 7) === dia.slice(0, 7));

  const corpo = () => {
    if (agenda.showSkeleton || config.showSkeleton) return <WorkSkeleton rows={5} label="Carregando a agenda" />;
    if (!agenda.data) return <WorkReadError q={agenda} message="Não consegui carregar a agenda. Confira sua internet e tente de novo." />;
    if (vista === "lista") {
      return (
        <ScheduleView
          {...comuns}
          from={ancora}
          days={DIAS_DA_LISTA}
          emptyText={isAdmin ? "Nenhum horário nestes dias. Use “Criar horário” para começar." : "Nenhum horário nestes dias."}
          renderItem={(it, open) => (
            <button type="button" onClick={open} className="flex min-h-11 w-full flex-wrap items-center gap-x-4 gap-y-1 rounded-md px-3 py-2 text-left hover:bg-accent focus-visible:outline-3 focus-visible:outline-primary/55">
              <span className="text-muted-foreground">{formatRange(it)}</span>
              <span className="font-semibold">{it.titulo}</span>
              <StagePill color={it.cor} label={rotuloDoTipo(it.key) ?? it.etiqueta} />
              {eventos.get(it.key)?.open_request_id && <WorkTag tone="warn">Pediu para remarcar</WorkTag>}
            </button>
          )}
        />
      );
    }
    if (vista === "mes" && celular) {
      const livres = doMes.filter((i) => i.estilo === "livre").length;
      return (
        <div className="space-y-4">
          <MiniMonth anchor={ancora} now={agora} range={{ from: "", to: "" }} onPick={(x) => ir({ v: "dia", d: ymd(x) })} marks={new Set(itens.map((i) => i.day))} onMonthChange={(x) => ir({ d: ymd(x) })} />
          <p>Neste mês: {doMes.length - livres} com paciente, {livres} livres. Toque num dia para abrir.</p>
        </div>
      );
    }
    if (vista === "mes") {
      return (
        <div className="h-[70vh] min-h-[480px]">
          <MonthView {...comuns} anchor={ancora} onCreateDay={(x) => criar(x)} onShowDay={(x) => ir({ v: "dia", d: ymd(x) })} />
        </div>
      );
    }
    return (
      <div className="h-[70vh] min-h-[420px]">
        <TimeGrid
          {...comuns}
          days={viewDays(vista, ancora)}
          draft={null}
          selectedKey={aberto?.key ?? null}
          dimPast
          hideAllDay
          cellHint={isAdmin ? "Enter cria um horário." : "Horários do dia."}
          onCreate={(x, range) => criar(x, range.start, range.end)}
          onMove={nada}
          onResize={nada}
          onSelect={nada}
          onDayHeader={(x) => ir({ v: "dia", d: ymd(x) })}
        />
      </div>
    );
  };

  const fechar = () => setAberto(null);
  return (
    <WorkScreen data-testid="pacientes-agenda-page">
      <WorkHeader
        title="Agenda"
        action={isAdmin ? (
          <WorkButton type="button" variant="primary" onClick={() => criar(vista === "dia" || dia >= hoje ? dia : hoje)}>
            <Plus className="mr-2 h-5 w-5" aria-hidden="true" />
            Criar horário
          </WorkButton>
        ) : undefined}
      />
      {pendentes > 0 && (
        <p className="rounded-lg border border-amber-600/60 bg-amber-500/15 p-3">
          <Link to={PEDIDOS_PATH} className="ws-link font-semibold">{pendentes === 1 ? "1 pedido de remarcação" : `${pendentes} pedidos de remarcação`}</Link> esperando você.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <button type="button" className={`${WORK_SECONDARY_TRIGGER} px-3`} aria-label="Período anterior" onClick={() => mover(-1)}><ChevronLeft className="h-5 w-5" aria-hidden="true" /></button>
          <button type="button" className={WORK_SECONDARY_TRIGGER} onClick={() => ir({ d: hoje })}>Hoje</button>
          <button type="button" className={`${WORK_SECONDARY_TRIGGER} px-3`} aria-label="Próximo período" onClick={() => mover(1)}><ChevronRight className="h-5 w-5" aria-hidden="true" /></button>
        </div>
        <h2 className="min-w-0 flex-1 text-lg font-semibold" aria-live="polite">{titulo}</h2>
        <ViewSwitch options={vistas} value={vista} onChange={(x: Vista) => ir({ v: x })} label="Como ver a agenda" />
      </div>
      <ul className="flex flex-wrap gap-x-5 gap-y-2 text-sm" aria-label="Legenda">
        <Marca estilo="border border-l-4 bg-primary/20">Sessão marcada</Marca>
        <Marca estilo="border border-l-4">Sessão prevista</Marca>
        <Marca estilo="border-2 border-dashed" cor={COR_LIVRE}>Horário livre</Marca>
      </ul>
      <div aria-busy={agenda.isRefreshing || undefined}>{corpo()}</div>
      <ClientsMonthSummary key={dia.slice(0, 7)} hooks={clientsHooks} month={dia.slice(0, 7)} />

      {rascunho && <CriarHorario rascunho={rascunho} tz={tz} onClose={() => setRascunho(null)} />}
      {aberto?.kind === "livre" && <HorarioLivre key={aberto.key} evento={aberto} tz={tz} isAdmin={isAdmin} onClose={fechar} />}
      {aberto?.kind === "previsto" && <SessaoPrevista evento={aberto} tz={tz} onClose={fechar} />}
      {aberto?.kind === "sessao" && <SessaoAberta evento={aberto} tz={tz} isAdmin={isAdmin} onClose={fechar} />}
    </WorkScreen>
  );
}
