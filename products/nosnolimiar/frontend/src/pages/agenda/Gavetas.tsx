/** What opens over the calendar: create an hour, a free hour (fill / change / remove) and a forecast. */
import * as React from "react";
import { ChoicePill, fieldProps, WORK_INPUT, WORK_PRIMARY_LINK, WorkAlert, WorkDrawer, WorkField } from "@noctusai/lib/components";
import { longDate, parseYmd } from "@noctusai/lib/calendar";
import { zonedParts } from "@noctusai/lib";
import { Link } from "react-router-dom";
import { toast } from "sonner";

import { Janela } from "@/components/Janela";
import { useColocarPaciente, useCriarLivre, useCriarSessao, useMudarHorario, useRetirarHorario } from "@/hooks/usePortalAdmin";
import { horaDe, parseHora } from "@/lib/agenda";
import { patientPath } from "@/lib/crm";
import { PEDIDOS_PATH, textoDaFalha, type Alcance, type EventoDaAgenda, type Repeticao } from "@/lib/portalAdmin";

import { EscolherPaciente, type Escolhida } from "./EscolherPaciente";

const FORM = "horario-form";
const FALTA_PACIENTE = "Escolha a paciente.";

function Escolha<T extends string>({ rotulo, valor, opcoes, onMudar }: { rotulo: string; valor: T; opcoes: readonly (readonly [NoInfer<T>, string])[]; onMudar: (v: NoInfer<T>) => void }) {
  const id = React.useId();
  return (
    <div role="group" aria-labelledby={id} className="space-y-2">
      <p id={id} className="font-medium">{rotulo}</p>
      <div className="flex flex-wrap gap-2">
        {opcoes.map(([v, texto]) => <ChoicePill key={v} pressed={valor === v} onClick={() => onMudar(v)}>{texto}</ChoicePill>)}
      </div>
    </div>
  );
}
const REPETE = [["semanal", "Toda semana"], ["unica", "Só uma vez"]] as const;
const ALCANCE = [["esta", "Só este dia"], ["esta_e_seguintes", "Este e os seguintes"], ["todas", "Todos"]] as const;

interface Quando {
  dia: string;
  hora: string;
  duracao: string;
}
const errosDe = (q: Quando) => {
  const min = Number(q.duracao);
  return {
    dia: q.dia ? null : "Escolha o dia.",
    hora: !q.hora ? "Escolha a hora." : parseHora(q.hora) + min > 24 * 60 ? "O horário passa da meia-noite." : null,
    duracao: Number.isInteger(min) && min >= 15 && min <= 480 ? null : "Entre 15 e 480 minutos.",
  };
};
const semErro = (q: Quando) => Object.values(errosDe(q)).every((e) => !e);

function CamposDeQuando({ q, onMudar, mostrar, diaFixo, rotuloDia }: { q: Quando; onMudar: (p: Partial<Quando>) => void; mostrar: boolean; diaFixo?: boolean; rotuloDia: string }) {
  const erros = mostrar ? errosDe(q) : { dia: null, hora: null, duracao: null };
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {!diaFixo && (
        <div className="sm:col-span-2">
          <WorkField id="h-dia" label={rotuloDia} error={erros.dia}>
            <input type="date" {...fieldProps("h-dia", erros.dia)} value={q.dia} onChange={(e) => onMudar({ dia: e.target.value })} className={WORK_INPUT} />
          </WorkField>
        </div>
      )}
      <WorkField id="h-hora" label="Hora" error={erros.hora}>
        <input type="time" step={300} {...fieldProps("h-hora", erros.hora)} value={q.hora} onChange={(e) => onMudar({ hora: e.target.value })} className={WORK_INPUT} />
      </WorkField>
      <WorkField id="h-duracao" label="Duração (minutos)" error={erros.duracao}>
        <input type="number" inputMode="numeric" min={15} max={480} step={5} {...fieldProps("h-duracao", erros.duracao)} value={q.duracao} onChange={(e) => onMudar({ duracao: e.target.value })} className={WORK_INPUT} />
      </WorkField>
    </div>
  );
}

export interface Rascunho {
  dia: string;
  inicio: number;
  duracao: number;
}

/** An empty hour becomes a free hour or a patient's hour, once or every week. */
export function CriarHorario({ rascunho, tz, onClose }: { rascunho: Rascunho; tz: string; onClose: () => void }) {
  const criarLivre = useCriarLivre(tz);
  const criarSessao = useCriarSessao(tz);
  const [tipo, setTipo] = React.useState<"livre" | "paciente">("livre");
  const [recurrence, setRecurrence] = React.useState<Repeticao>("semanal");
  const [q, setQ] = React.useState<Quando>({ dia: rascunho.dia, hora: horaDe(rascunho.inicio), duracao: String(rascunho.duracao) });
  const [paciente, setPaciente] = React.useState<Escolhida | null>(null);
  const [mexeu, setMexeu] = React.useState(false);
  const [tentou, setTentou] = React.useState(false);
  const erro = tipo === "livre" ? criarLivre.error : criarSessao.error;
  const enviando = criarLivre.isPending || criarSessao.isPending;

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    setTentou(true);
    if (!semErro(q) || (tipo === "paciente" && !paciente)) return;
    const h = { recurrence, date: q.dia, start_time: q.hora, duration_min: Number(q.duracao) };
    const onSuccess = () => {
      toast.success(tipo === "livre" ? "Horário livre criado." : "Horário da paciente criado.");
      onClose();
    };
    if (tipo === "livre") criarLivre.mutate(h, { onSuccess });
    else if (paciente) criarSessao.mutate({ ...h, client_id: paciente.id, client_name: paciente.name }, { onSuccess });
  };

  return (
    <WorkDrawer open onClose={onClose} title="Criar horário" dirty={mexeu} formId={FORM} primary="Criar" busy={enviando}>
      <form id={FORM} onSubmit={enviar} noValidate onChange={() => setMexeu(true)} className="grid gap-[18px]">
        <Escolha rotulo="Este horário é" valor={tipo} onMudar={setTipo} opcoes={[["livre", "Livre"], ["paciente", "De uma paciente"]]} />
        <p className="text-sm text-muted-foreground">
          {tipo === "livre" ? "As pacientes veem os horários livres só quando pedem para remarcar." : "O valor da sessão é o do cadastro da paciente."}
        </p>
        <Escolha rotulo="Repete" valor={recurrence} onMudar={setRecurrence} opcoes={REPETE} />
        <CamposDeQuando q={q} mostrar={tentou} onMudar={(p) => setQ((old) => ({ ...old, ...p }))} rotuloDia={recurrence === "semanal" ? "A partir do dia" : "Dia"} />
        {tipo === "paciente" && (
          <EscolherPaciente valor={paciente} erro={tentou && !paciente ? FALTA_PACIENTE : null} onEscolher={(p) => { setPaciente(p); setMexeu(true); }} />
        )}
        {erro && <WorkAlert>{textoDaFalha(erro)}</WorkAlert>}
      </form>
    </WorkDrawer>
  );
}

const quandoDo = (e: EventoDaAgenda, tz: string) => {
  const p = zonedParts(e.starts_at, tz) ?? { date: "", time: "00:00" };
  const fim = horaDe(Math.min(24 * 60, parseHora(p.time) + e.duration_min));
  return { ...p, texto: `${p.date ? longDate(parseYmd(p.date)) : ""}, ${p.time} às ${fim}${e.recurring ? ", toda semana" : ""}` };
};

/** A free hour: put a patient in it, change it or take it back. */
export function HorarioLivre({ evento, tz, isAdmin, onClose }: { evento: EventoDaAgenda; tz: string; isAdmin: boolean; onClose: () => void }) {
  const quando = quandoDo(evento, tz);
  const colocar = useColocarPaciente(tz);
  const mudar = useMudarHorario(tz);
  const retirar = useRetirarHorario(tz);
  const [modo, setModo] = React.useState<"colocar" | "mudar" | "retirar">("colocar");
  const [mode, setMode] = React.useState<Repeticao>(evento.recurring ? "semanal" : "unica");
  const [scope, setScope] = React.useState<Alcance>("esta");
  const [q, setQ] = React.useState<Quando>({ dia: quando.date, hora: quando.time, duracao: String(evento.duration_min) });
  const [paciente, setPaciente] = React.useState<Escolhida | null>(null);
  const [mexeu, setMexeu] = React.useState(false);
  const [tentou, setTentou] = React.useState(false);
  const slotId = evento.slot_id;

  if (!isAdmin || !slotId) {
    return (
      <Janela onClose={onClose} title="Horário livre">
        <p>{quando.texto}</p>
        <p className="text-muted-foreground">Só quem administra a conta pode colocar uma paciente ou mudar o horário.</p>
      </Janela>
    );
  }
  const erro = { colocar: colocar.error, mudar: mudar.error, retirar: retirar.error }[modo];
  const enviando = colocar.isPending || mudar.isPending || retirar.isPending;
  const alcance = evento.recurring ? scope : "todas";
  const pronto = (texto: string) => ({
    onSuccess: () => {
      toast.success(texto);
      onClose();
    },
  });
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    setTentou(true);
    if (modo === "colocar" && paciente) colocar.mutate({ slotId, client_id: paciente.id, client_name: paciente.name, mode, date: quando.date }, pronto("Paciente colocada no horário."));
    if (modo === "mudar" && semErro(q)) mudar.mutate({ slotId, recorrente: evento.recurring, start_time: q.hora, duration_min: Number(q.duracao), date: q.dia, scope: alcance }, pronto("Horário mudado."));
    if (modo === "retirar") retirar.mutate({ slotId, scope: alcance, date: quando.date }, pronto("Horário retirado."));
  };

  return (
    <WorkDrawer
      open
      onClose={onClose}
      title="Horário livre"
      description={quando.texto}
      dirty={mexeu}
      formId={FORM}
      primary={{ colocar: "Colocar paciente neste horário", mudar: "Salvar horário", retirar: "Retirar horário" }[modo]}
      busy={enviando}
    >
      <form id={FORM} onSubmit={enviar} noValidate onChange={() => setMexeu(true)} className="grid gap-[18px]">
        <Escolha rotulo="O que você quer fazer?" valor={modo} onMudar={setModo} opcoes={[["colocar", "Colocar paciente"], ["mudar", "Mudar"], ["retirar", "Retirar"]]} />
        {modo === "colocar" && (
          <>
            <EscolherPaciente valor={paciente} erro={tentou && !paciente ? FALTA_PACIENTE : null} onEscolher={(p) => { setPaciente(p); setMexeu(true); }} />
            {evento.recurring && <Escolha rotulo="Ela vem" valor={mode} onMudar={setMode} opcoes={REPETE} />}
          </>
        )}
        {modo === "mudar" && <CamposDeQuando q={q} mostrar={tentou} diaFixo={evento.recurring} rotuloDia="Dia" onMudar={(p) => setQ((old) => ({ ...old, ...p }))} />}
        {modo !== "colocar" && evento.recurring && <Escolha rotulo="Vale para" valor={scope} onMudar={setScope} opcoes={ALCANCE} />}
        {modo === "retirar" && <p>O horário sai da agenda e deixa de ser oferecido. Sessões já marcadas não mudam.</p>}
        {erro && <WorkAlert>{textoDaFalha(erro)}</WorkAlert>}
      </form>
    </WorkDrawer>
  );
}

/** A weekly patient's future hour, before its session exists. */
export function SessaoPrevista({ evento, tz, onClose }: { evento: EventoDaAgenda; tz: string; onClose: () => void }) {
  return (
    <Janela onClose={onClose} title={evento.client_name ?? "Sessão prevista"}>
      <>
        <p>{quandoDo(evento, tz).texto}</p>
        <p>Este é o horário semanal dela. A sessão é criada uma semana antes; aí você marca presença, anotações e pagamento.</p>
        {evento.open_request_id && <p><Link to={PEDIDOS_PATH} className="ws-link">Ela pediu para remarcar</Link></p>}
        {evento.client_id && <Link to={`${patientPath(evento.client_id)}?aba=agenda`} className={WORK_PRIMARY_LINK}>Mudar o horário semanal</Link>}
      </>
    </Janela>
  );
}
