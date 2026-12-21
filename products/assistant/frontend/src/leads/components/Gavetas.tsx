/**
 * The questions of a lead, one drawer each (the kit's right drawer, a bottom sheet on a phone): who attends, when is the visit, what was
 * agreed, why it ended, where it stands, a note, the profile. FEW fields per drawer, quick dates, the reasons the organisation configured
 * (free text only when none is), the typed answers kept when the server refuses (a stale version included), and the refusal written
 * right there. What each drawer sends is exactly the contract's body for the command (`expected_version` is added by the hook).
 */
import { useId, useMemo, useState } from "react";
import { Search } from "lucide-react";

import { Escolhas, SIM_NAO, ordemDosBancos } from "@/processos/components/ComposicaoForm";
import { Gaveta, Pergunta } from "@/processos/components/Gaveta";
import { Alerta, Btn, Field, INPUT, Meta, TEXTAREA, campoProps, cx } from "@/processos/components/ui";
import { useConfiguracaoLead, useCorretores } from "../hooks";
import type { RodarOpts } from "../hooks";
import type { Acao, CasoLead, CriterioPerfil, FormaPagamento } from "../types";
import { datasRapidas, erroDoMinimo, erroDoMomento, instanteDe, minimoDe, momentoDe } from "../datas";
import type { Minimo, Momento } from "../datas";
import { CampoMomento } from "./CampoMomento";
import { captadorSugerido } from "../ficha";
import { GavetaPasso } from "./GavetaPasso";
import { quando } from "../status";

export interface Rodar {
  isPending: boolean;
  falha: { mensagem: string; campos: Record<string, string>; desatualizado: boolean } | null;
  limpar: () => void;
  run: (comando: string, payload?: Record<string, unknown>, opts?: RodarOpts) => void;
}

interface Base {
  caso: CasoLead; acao: Acao; rodar: Rodar; aoFechar: () => void; aoFeito: (mensagem: string) => void; inicial?: string;
  /** "Já é proposta" (opens Nova proposta) and "Sem interesse" (opens the reasons), offered next to the situations of `conferir`. */
  aoProposta?: (forma?: FormaPagamento) => void;
  aoAbrir?: (comando: string, inicial?: string) => void;
}

const BOTAO = "min-h-[46px] rounded-[11px] border px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55";
const campo = (a: Acao, chave: string) => a.campos.find((c) => c.chave === chave);

/** The refusal of the server, written inside the drawer; the field it names is marked (the typed answers stay). */
const Falha = ({ r }: { r: Rodar }) => (r.falha ? <Alerta id="falha-gaveta">{r.falha.mensagem}</Alerta> : null);

/** "Quando?": the quick days as buttons, then "Outro dia" (a date field). `valor` is YYYY-MM-DD or "". */
function Quando({ id, pergunta, valor, aoMudar, minimo, erro }: { id: string; pergunta: string; valor: string; aoMudar: (v: string) => void; minimo: Minimo; erro?: string | null }) {
  const rapidas = useMemo(() => datasRapidas(minimo), [minimo]);
  const [outro, setOutro] = useState(() => !!valor && !rapidas.some((d) => d.valor === valor));
  return (
    <div className="grid gap-[7px] font-semibold">
      <span id={`${id}-q`}>{pergunta}</span>
      <div role="group" aria-labelledby={`${id}-q`} className="flex flex-wrap gap-2">
        {rapidas.map((d) => (
          <button key={d.valor} type="button" aria-pressed={!outro && valor === d.valor} onClick={() => { setOutro(false); aoMudar(d.valor); }}
            className={cx(BOTAO, !outro && valor === d.valor ? "border-primary bg-primary/[0.13]" : "border-border bg-background")}>{d.rotulo}</button>
        ))}
        <button type="button" aria-pressed={outro} onClick={() => setOutro(true)} className={cx(BOTAO, outro ? "border-primary bg-primary/[0.13]" : "border-border bg-background")}>Outro dia</button>
      </div>
      {outro ? (
        <Field id={id} label="Dia" erro={erro}>
          <input {...campoProps(id, erro)} type="date" min={minimoDe(minimo)} value={valor} onChange={(e) => aoMudar(e.target.value)} className={cx(INPUT, "max-w-[220px]")} />
        </Field>
      ) : valor ? <span className="font-normal text-muted-foreground">Dia {quando(valor)}</span> : null}
      {erro && !outro ? <p role="alert" className="font-normal text-destructive">{erro}</p> : null}
    </div>
  );
}

/** One choice in a list: a full-width 46 px row with a check on the chosen one (never colour alone). */
const Opcao = ({ marcada, aoEscolher, children }: { marcada: boolean; aoEscolher: () => void; children: React.ReactNode }) => (
  <button type="button" role="radio" aria-checked={marcada} onClick={aoEscolher}
    className={cx(BOTAO, "flex w-full items-center justify-between text-left", marcada ? "border-primary bg-primary/[0.13]" : "border-border bg-background")}>
    <span>{children}</span>{marcada ? <span aria-hidden="true">✓</span> : null}
  </button>
);

function fechar(base: Pick<Base, "aoFechar" | "aoFeito">, texto: string) {
  return { onSuccess: () => { base.aoFechar(); base.aoFeito(texto); } };
}

// ---- Quem vai atender? -------------------------------------------------------------------------------------------
export function GavetaDesignar(b: Base) {
  const formId = `des-${useId().replace(/:/g, "")}`;
  const opcoes = campo(b.acao, "corretor_id")?.opcoes ?? [];
  const atual = b.caso.corretor?.id ?? "";
  // A lead with no broker yet starts on the property's captador (the main broker Vista named): still changeable, never sent unseen.
  const captador = !b.caso.corretor ? captadorSugerido(b.caso.captador) : null;
  const inicialId = captador && opcoes.some((o) => o.valor === captador.id) ? captador.id : "";
  const [escolhido, setEscolhido] = useState(inicialId);
  const [busca, setBusca] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const visiveis = opcoes.filter((o) => o.rotulo.toLowerCase().includes(busca.trim().toLowerCase()));
  const troca = !!b.caso.corretor;
  function enviar() {
    if (!escolhido) return setErro("Escolha quem vai atender.");
    setErro(null);
    b.rodar.run("designar", { corretor_id: escolhido }, fechar(b, "Corretor escolhido. Avise ele, como você já faz."));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo={troca ? "Trocar o corretor" : "Quem vai atender?"} sujo={escolhido !== inicialId} formId={formId} principal="Salvar" ocupado={b.rodar.isPending} bloquear={!escolhido}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        <p className="text-base">Nada é enviado para ninguém. Depois de salvar, avise o corretor como você já faz.</p>
        {opcoes.length > 8 ? (
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-3 h-5 w-5 text-muted-foreground" aria-hidden="true" />
            <input type="search" aria-label="Procurar corretor" placeholder="Procurar corretor" autoComplete="off" value={busca} onChange={(e) => setBusca(e.target.value)} className={cx(INPUT, "pl-10")} />
          </div>
        ) : null}
        <div role="radiogroup" aria-label="Corretor" className="grid max-h-[46vh] gap-2 overflow-y-auto p-[3px]">
          {visiveis.map((o) => (
            <Opcao key={o.valor} marcada={escolhido === o.valor} aoEscolher={() => { setEscolhido(o.valor); setErro(null); }}>
              {o.rotulo}{o.valor === atual ? <span className="ml-2 font-normal text-muted-foreground">(agora)</span> : null}{captador && o.valor === captador.id ? <span className="ml-2 font-normal text-muted-foreground">(captador do imóvel)</span> : null}
            </Opcao>
          ))}
          {!visiveis.length ? <Meta>Nenhum corretor com esse nome.</Meta> : null}
        </div>
        {erro ? <p role="alert" className="font-medium text-destructive">{erro}</p> : null}
      </form>
    </Gaveta>
  );
}

// ---- Dia (visita marcada, tentar depois) -------------------------------------------------------------------------
export function GavetaDia({ b, comando, chave, titulo, pergunta, minimo, aviso, comImovel, comHora }: { b: Base; comando: string; chave: "data" | "volta_em"; titulo: string; pergunta: string; minimo: Minimo; aviso: string; comImovel?: boolean; comHora?: boolean }) {
  const formId = `dia-${useId().replace(/:/g, "")}`;
  const [dia, setDia] = useState("");
  // The hour of a visit, when known: once that moment passes, "A visita aconteceu?" takes it as the real moment (never required).
  const [hora, setHora] = useState("");
  const horaDoServidor = b.rodar.falha?.campos.hora ?? null;
  // A visit is about ONE property: asked here (the lead's own property comes filled, the code can be changed or emptied), so "Fazer proposta" knows which.
  const [imovel, setImovel] = useState(b.caso.imovel?.codigo ?? "");
  const imovelDoServidor = b.rodar.falha?.campos.imovel_codigo ?? null;
  const [erro, setErro] = useState<string | null>(null);
  const doServidor = b.rodar.falha?.campos[chave] ?? null;
  function enviar() {
    if (!dia) return setErro("Escolha o dia.");
    if (dia < minimoDe(minimo)) return setErro(erroDoMinimo(minimo));
    setErro(null);
    b.rodar.run(comando, { [chave]: dia, ...(comHora && hora ? { hora } : {}), ...(comImovel && imovel.trim() ? { imovel_codigo: imovel.trim() } : {}) }, fechar(b, aviso));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo={titulo} sujo={!!dia} formId={formId} principal="Salvar" ocupado={b.rodar.isPending} bloquear={!dia}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        <Quando id={`${formId}-d`} pergunta={pergunta} valor={dia} aoMudar={(v) => { setDia(v); setErro(null); b.rodar.limpar(); }} minimo={minimo} erro={erro ?? doServidor} />
        {comHora ? (
          <Field id={`${formId}-h`} label="Que horas? (se souber)" erro={horaDoServidor}>
            <input {...campoProps(`${formId}-h`, horaDoServidor)} type="time" className={cx(INPUT, "max-w-[160px]")} value={hora} onChange={(e) => { setHora(e.target.value); b.rodar.limpar(); }} />
          </Field>
        ) : null}
        {comImovel ? (
          <Field id={`${formId}-i`} label="Qual imóvel vai visitar? (código)" erro={imovelDoServidor}>
            <input {...campoProps(`${formId}-i`, imovelDoServidor)} className={cx(INPUT, "max-w-[260px]")} value={imovel} maxLength={60} onChange={(e) => { setImovel(e.target.value); b.rodar.limpar(); }} />
          </Field>
        ) : null}
      </form>
    </Gaveta>
  );
}

// ---- A visita aconteceu: quando? ---------------------------------------------------------------------------------
/** The moment the booked visit happened: the booked day + hour once that moment has passed, else now. Always shown, always editable. */
export function momentoDaVisita(caso: Pick<CasoLead, "visita_em" | "visita_hora">, agora: Date = new Date()): Momento {
  const marcado = caso.visita_em && caso.visita_hora ? instanteDe({ dia: caso.visita_em, hora: caso.visita_hora }) : null;
  if (marcado && new Date(marcado).getTime() <= agora.getTime()) return { dia: caso.visita_em!, hora: caso.visita_hora! };
  const hoje = momentoDe(agora);
  // A past booked day with no hour: the day is known, the hour is asked (never guessed).
  if (caso.visita_em && !caso.visita_hora && caso.visita_em < hoje.dia) return { dia: caso.visita_em, hora: "" };
  return hoje;
}

export function GavetaVisitaAconteceu(b: Base) {
  const formId = `vis-${useId().replace(/:/g, "")}`;
  const inicial = useMemo(() => momentoDaVisita(b.caso), [b.caso]);
  const [m, setM] = useState<Momento>(inicial);
  const [erro, setErro] = useState<string | null>(null);
  const [diaInvalido, setDiaInvalido] = useState(false);
  const doServidor = b.rodar.falha?.campos.realizada_em ?? null;
  function enviar() {
    if (diaInvalido) return setErro(null);                       // the day field already says why
    const e = erroDoMomento(m);
    if (e) return setErro(e);
    setErro(null);
    b.rodar.run("visita_resultado", { aconteceu: true, realizada_em: instanteDe(m) }, fechar(b, "Anotado: a visita aconteceu."));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo="A visita aconteceu" sujo={m.dia !== inicial.dia || m.hora !== inicial.hora} formId={formId} principal="Salvar" ocupado={b.rodar.isPending}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        <CampoMomento id={`${formId}-m`} rotuloDia="Quando foi a visita?" rotuloHora="Hora" valor={m} erro={erro ?? doServidor}
          dica="Se está registrando depois, troque para o dia e a hora em que a visita aconteceu."
          aoValidade={setDiaInvalido} aoMudar={(v) => { setM(v); setErro(null); b.rodar.limpar(); }} />
      </form>
    </Gaveta>
  );
}

// ---- Continua conversando ----------------------------------------------------------------------------------------
const PASSOS_COMUNS = ["O corretor vai ligar", "Mandar outros imóveis", "O cliente vai pensar"] as const;
const OUTRO = "__outro__";

export function GavetaConversa(b: Base) {
  const formId = `con-${useId().replace(/:/g, "")}`;
  const [escolha, setEscolha] = useState("");
  const [texto, setTexto] = useState("");
  const [dia, setDia] = useState("");
  const [erros, setErros] = useState<{ passo?: string; dia?: string }>({});
  const passo = escolha === OUTRO ? texto.trim() : escolha;
  function enviar() {
    const e: typeof erros = {};
    if (!passo) e.passo = escolha === OUTRO ? "Escreva o que ficou combinado." : "Escolha o que ficou combinado.";
    if (!dia) e.dia = "Escolha quando volta.";
    else if (dia < minimoDe("amanha")) e.dia = "O dia precisa ser amanhã ou depois.";
    setErros(e);
    if (Object.keys(e).length) return;
    b.rodar.run("continuar_conversa", { proximo_passo: passo, volta_em: dia }, fechar(b, "Salvo. Ele volta para você no dia marcado."));
  }
  const erroPasso = erros.passo ?? b.rodar.falha?.campos.proximo_passo;
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo="Continua conversando" sujo={!!escolha || !!dia} formId={formId} principal="Salvar" ocupado={b.rodar.isPending} bloquear={!passo || !dia}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        <div className="grid gap-[7px] font-semibold">
          <span id={`${formId}-q`}>O que ficou combinado?</span>
          <div role="radiogroup" aria-labelledby={`${formId}-q`} className="grid gap-2">
            {PASSOS_COMUNS.map((p) => <Opcao key={p} marcada={escolha === p} aoEscolher={() => { setEscolha(p); setErros((x) => ({ ...x, passo: undefined })); }}>{p}</Opcao>)}
            <Opcao marcada={escolha === OUTRO} aoEscolher={() => setEscolha(OUTRO)}>Outro</Opcao>
          </div>
          {escolha === OUTRO ? (
            <Field id={`${formId}-p`} label="Qual foi o combinado?" erro={erroPasso}>
              <textarea {...campoProps(`${formId}-p`, erroPasso)} className={TEXTAREA} maxLength={600} value={texto} onChange={(e) => setTexto(e.target.value)} />
            </Field>
          ) : erroPasso ? <p role="alert" className="font-normal text-destructive">{erroPasso}</p> : null}
        </div>
        <Quando id={`${formId}-d`} pergunta="Quando volta para você?" valor={dia} aoMudar={setDia} minimo="amanha" erro={erros.dia ?? b.rodar.falha?.campos.volta_em} />
      </form>
    </Gaveta>
  );
}

// ---- Encerrar ----------------------------------------------------------------------------------------------------
/** The reason that explains nothing by itself: choosing it makes the observation mandatory (the server refuses it empty too: `observacao_obrigatoria`). */
const MOTIVO_OUTRO = "outro";
/** What the close drawer needs: from a lead page it is a whole `Base`; from a board card only the command's way out (the reasons come from the configuration). */
export type BaseEncerrar = Pick<Base, "rodar" | "aoFechar" | "aoFeito" | "inicial"> & { acao?: Acao };

export function GavetaEncerrar(b: BaseEncerrar) {
  const formId = `enc-${useId().replace(/:/g, "")}`;
  const configuracao = useConfiguracaoLead();
  const motivos = (b.acao ? campo(b.acao, "motivo_chave")?.opcoes : undefined) ?? configuracao.data?.motivos.map((m) => ({ valor: m.chave, rotulo: m.rotulo })) ?? [];
  const [motivo, setMotivo] = useState(b.inicial ?? "");
  const [texto, setTexto] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [erroTexto, setErroTexto] = useState<string | null>(null);
  const semLista = motivos.length === 0;
  const obrigatoria = !semLista && motivo === MOTIVO_OUTRO;
  const faltaTexto = (semLista || obrigatoria) && !texto.trim();
  function enviar() {
    if (semLista ? !texto.trim() : !motivo) return setErro(semLista ? "Escreva por que está encerrando." : "Escolha o motivo.");
    if (obrigatoria && !texto.trim()) return setErroTexto("Conte o motivo na observação.");
    setErro(null);
    setErroTexto(null);
    b.rodar.run("encerrar", { ...(motivo ? { motivo_chave: motivo } : {}), ...(texto.trim() ? { motivo: texto.trim() } : {}) }, fechar(b, "Atendimento encerrado."));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo="Encerrar o atendimento" sujo={!!motivo || !!texto.trim()} formId={formId} principal="Encerrar" ocupado={b.rodar.isPending} bloquear={semLista ? !texto.trim() : !motivo || faltaTexto}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        {semLista ? (
          <Field id={`${formId}-t`} label="Por que está encerrando?" erro={erro}>
            <textarea {...campoProps(`${formId}-t`, erro)} className={TEXTAREA} value={texto} onChange={(e) => setTexto(e.target.value)} />
          </Field>
        ) : (
          <>
            <div className="grid gap-[7px] font-semibold">
              <span id={`${formId}-q`}>Por que está encerrando?</span>
              <div role="radiogroup" aria-labelledby={`${formId}-q`} className="grid gap-2">
                {motivos.map((m) => <Opcao key={m.valor} marcada={motivo === m.valor} aoEscolher={() => { setMotivo(m.valor); setErro(null); setErroTexto(null); }}>{m.rotulo}</Opcao>)}
              </div>
              {erro ? <p role="alert" className="font-normal text-destructive">{erro}</p> : null}
            </div>
            <Field id={`${formId}-t`} label={obrigatoria ? "Observação (obrigatória)" : "Observação (opcional)"} erro={erroTexto}>
              <textarea {...campoProps(`${formId}-t`, erroTexto)} className={TEXTAREA} value={texto} onChange={(e) => { setTexto(e.target.value); setErroTexto(null); }} />
            </Field>
          </>
        )}
        <Meta>Depois de encerrar, o atendimento sai de “Minhas tarefas”. Dá para reabrir.</Meta>
      </form>
    </Gaveta>
  );
}

// ---- Em que ponto está? ------------------------------------------------------------------------------------------
const JA_PROPOSTA = "__proposta__";
const SEM_INTERESSE = "__sem_interesse__";
const EXTRAS = new Set([JA_PROPOSTA, SEM_INTERESSE]);
export function GavetaConferir(b: Base) {
  const formId = `cfr-${useId().replace(/:/g, "")}`;
  const opcoes = campo(b.acao, "situacao")?.opcoes ?? [];
  const [situacao, setSituacao] = useState("");
  const [dia, setDia] = useState("");
  const [corretor, setCorretor] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const comDia = situacao === "visita_marcada";
  const captador = !b.caso.corretor ? captadorSugerido(b.caso.captador) : null;
  // A lead with no broker known needs one for any answer but "Novo" (the server asks for `corretor_id` then).
  const roster = useCorretores(!b.caso.corretor);
  const corretores = campo(b.acao, "corretor_id")?.opcoes ?? roster.data?.map((c) => ({ valor: c.id, rotulo: c.nome })) ?? [];
  const pedeCorretor = !b.caso.corretor && !!situacao && situacao !== "novo" && !EXTRAS.has(situacao);
  // When the drawer asks for a broker, the property's captador is already chosen (still changeable); only an active roster broker can be.
  const sugeridoNaLista = captador && corretores.some((o) => o.valor === captador.id) ? captador.id : "";
  const corretorEscolhido = corretor || (pedeCorretor ? sugeridoNaLista : "");
  const podeExtra = (cmd: string) => b.caso.acoes.some((a) => a.comando === cmd);
  const todas = [
    ...opcoes.map((o) => (o.valor === "novo" ? { ...o, rotulo: "Ainda sem corretor" } : o)),
    ...(podeExtra("registrar_proposta") && b.aoProposta ? [{ valor: JA_PROPOSTA, rotulo: "Já é proposta" }] : []),
    ...(podeExtra("encerrar") && b.aoAbrir ? [{ valor: SEM_INTERESSE, rotulo: "Sem interesse" }] : []),
  ];
  function enviar() {
    if (!situacao) return setErro("Escolha em que ponto está.");
    // These two are not a state to confirm: they continue in the screen that already asks it (the proposal form, the reasons).
    if (situacao === JA_PROPOSTA) { b.aoFechar(); return b.aoProposta?.(); }
    if (situacao === SEM_INTERESSE) { b.aoFechar(); return b.aoAbrir?.("encerrar", "sem_interesse"); }
    if (comDia && !dia) return setErro("Escolha o dia da visita.");
    if (pedeCorretor && !corretorEscolhido) return setErro("Escolha quem é o corretor.");
    setErro(null);
    b.rodar.run("conferir", { situacao, ...(comDia ? { data: dia } : {}), ...(pedeCorretor ? { corretor_id: corretorEscolhido } : {}) }, fechar(b, "Salvo."));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo="Em que ponto está?" sujo={!!situacao} formId={formId} principal="Salvar" ocupado={b.rodar.isPending} bloquear={!situacao || (comDia && !dia) || (pedeCorretor && !corretorEscolhido)}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        <div role="radiogroup" aria-label="Em que ponto está?" className="grid gap-2">
          {todas.map((o) => <Opcao key={o.valor} marcada={situacao === o.valor} aoEscolher={() => { setSituacao(o.valor); setErro(null); }}>{o.rotulo}</Opcao>)}
        </div>
        {comDia ? <Quando id={`${formId}-d`} pergunta="Que dia é a visita?" valor={dia} aoMudar={setDia} minimo="hoje" erro={b.rodar.falha?.campos.data} /> : null}
        {pedeCorretor ? (
          <div className="grid gap-[7px] font-semibold">
            <span id={`${formId}-c`}>Quem é o corretor?</span>
            <div role="radiogroup" aria-labelledby={`${formId}-c`} className="grid max-h-[32vh] gap-2 overflow-y-auto p-[3px]">
              {corretores.map((o) => <Opcao key={o.valor} marcada={corretorEscolhido === o.valor} aoEscolher={() => { setCorretor(o.valor); setErro(null); }}>{o.rotulo}{captador && o.valor === captador.id ? <span className="ml-2 font-normal text-muted-foreground">(captador do imóvel)</span> : null}</Opcao>)}
            </div>
          </div>
        ) : null}
        {erro ? <p role="alert" className="font-medium text-destructive">{erro}</p> : null}
      </form>
    </Gaveta>
  );
}

// ---- Anotar ------------------------------------------------------------------------------------------------------
export function GavetaAnotar(b: Base) {
  const formId = `ano-${useId().replace(/:/g, "")}`;
  const [texto, setTexto] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  function enviar() {
    if (!texto.trim()) return setErro("Escreva a anotação.");
    setErro(null);
    b.rodar.run("anotar", { texto: texto.trim() }, fechar(b, "Anotado."));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo="Anotar" sujo={!!texto.trim()} formId={formId} principal="Salvar" ocupado={b.rodar.isPending} bloquear={!texto.trim()}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        <Field id={`${formId}-t`} label="O que você quer anotar?" erro={erro}>
          <textarea {...campoProps(`${formId}-t`, erro)} className={TEXTAREA} value={texto} onChange={(e) => setTexto(e.target.value)} />
        </Field>
      </form>
    </Gaveta>
  );
}

// ---- Perfil ------------------------------------------------------------------------------------------------------
function CampoPerfil({ c, valor, aoMudar, id }: { c: CriterioPerfil; valor: string; aoMudar: (v: string) => void; id: string }) {
  if (c.tipo === "enum" && c.opcoes?.length) {
    return (
      <Field id={id} label={c.rotulo}>
        <select {...campoProps(id)} value={valor} onChange={(e) => aoMudar(e.target.value)} className={INPUT}>
          <option value="">—</option>
          {c.opcoes.map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
        </select>
      </Field>
    );
  }
  return <Field id={id} label={c.rotulo}><input {...campoProps(id)} className={INPUT} value={valor} onChange={(e) => aoMudar(e.target.value)} /></Field>;
}

export function GavetaPerfil(b: Base) {
  const formId = `per-${useId().replace(/:/g, "")}`;
  const configuracao = useConfiguracaoLead();
  const criterios = configuracao.data?.criterios ?? [];
  const [valores, setValores] = useState<Record<string, string>>(() => ({ ...b.caso.perfil }));
  const sujo = criterios.some((c) => (valores[c.chave] ?? "") !== (b.caso.perfil[c.chave] ?? ""));
  function enviar() {
    // Only what changed is sent; an emptied field is sent as "" (the server clears it).
    const campos = Object.fromEntries(criterios.filter((c) => (valores[c.chave] ?? "") !== (b.caso.perfil[c.chave] ?? "")).map((c) => [c.chave, valores[c.chave] ?? ""]));
    b.rodar.run("salvar_perfil", { campos }, fechar(b, "Perfil salvo."));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo="Perfil do cliente" sujo={sujo} formId={formId} principal="Salvar" ocupado={b.rodar.isPending} bloquear={!sujo}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        {criterios.map((c) => <CampoPerfil key={c.chave} c={c} id={`${formId}-${c.chave}`} valor={valores[c.chave] ?? ""} aoMudar={(v) => setValores((x) => ({ ...x, [c.chave]: v }))} />)}
        {configuracao.isError && !configuracao.data ? <Alerta onAtualizar={() => void configuracao.refetch()}>Não consegui carregar as perguntas do perfil. Confira sua internet e tente de novo.</Alerta> : null}
        {!configuracao.isError && !criterios.length ? <Meta>{configuracao.isPending ? "Carregando…" : "Nenhuma pergunta de perfil configurada."}</Meta> : null}
      </form>
    </Gaveta>
  );
}

// ---- Quer fazer proposta ------------------------------------------------------------------------------------------
/**
 * "Quer fazer proposta": a short dialog, one question per step, plain buttons. How does the person pay? Cash goes on to the proposal.
 * Financed asks whether the credit is already approved: approved in the bank's own app goes on to the proposal, not yet sends the lead to the
 * "Aprovação de crédito" column -- after one last screen with what decides the documents to ask (bank, FGTS, CLT; Marina 2026-12-21). None of
 * the three is required: an unanswered one never holds the lead.
 */
export function GavetaQuerProposta(b: Base) {
  const [financiado, setFinanciado] = useState(false);
  const [pedindo, setPedindo] = useState(false);
  const [banco, setBanco] = useState(b.caso.credito?.banco ?? "");
  const [fgts, setFgts] = useState("");
  const [clt, setClt] = useState("");
  const id = `cred-${useId().replace(/:/g, "")}`;
  const busy = b.rodar.isPending;
  const bancos = ordemDosBancos((campo(b.acao, "banco")?.opcoes ?? []));
  const pedir = () => b.rodar.run("pedir_credito", { ...(banco ? { banco } : {}), ...(fgts ? { usa_fgts: fgts === "sim" } : {}), ...(clt ? { clt: clt === "sim" } : {}) },
    fechar(b, "Crédito pedido. O lead foi para Aprovação de crédito."));
  if (pedindo) return (
    <Pergunta aberta aoFechar={b.aoFechar} titulo="Sobre o financiamento">
      <div className="grid gap-5" data-testid="pedir-credito">
        <Falha r={b.rodar} />
        <Meta>As respostas dizem quais documentos pedir. Se ainda não souber, deixe em branco.</Meta>
        {bancos.length ? <Escolhas id={`${id}-banco`} legenda="Qual banco?" value={banco} onChange={setBanco} opcoes={bancos} erro={b.rodar.falha?.campos.banco} /> : null}
        <Escolhas id={`${id}-fgts`} legenda="Vai usar o FGTS?" value={fgts} onChange={setFgts} opcoes={SIM_NAO} />
        <Escolhas id={`${id}-clt`} legenda="O comprador é CLT?" value={clt} onChange={setClt} opcoes={SIM_NAO} />
        <div className="flex flex-wrap gap-3">
          <Btn type="button" variant="primary" busy={busy} onClick={pedir}>Pedir o crédito</Btn>
          <Btn type="button" variant="outline" disabled={busy} onClick={() => setPedindo(false)}>Voltar</Btn>
        </div>
      </div>
    </Pergunta>
  );
  return (
    <Pergunta aberta aoFechar={b.aoFechar} titulo={financiado ? "O crédito já está aprovado?" : "Como o cliente vai pagar?"}>
      <div className="grid gap-3" data-testid="quer-proposta">
        <Falha r={b.rodar} />
        {financiado ? (
          <>
            <Btn type="button" variant="primary" disabled={busy} onClick={() => b.rodar.run("credito_ja_aprovado", {}, { onSuccess: () => { b.aoFechar(); b.aoProposta?.("financiado"); } })}>Já está aprovado no app do banco</Btn>
            <Btn type="button" variant="outline" disabled={busy} onClick={() => setPedindo(true)}>Ainda não</Btn>
          </>
        ) : (
          <>
            <Btn type="button" variant="primary" disabled={busy} onClick={() => setFinanciado(true)}>Financiado</Btn>
            <Btn type="button" variant="outline" disabled={busy} onClick={() => { b.aoFechar(); b.aoProposta?.("a_vista"); }}>À vista</Btn>
          </>
        )}
        <Btn type="button" variant="outline" disabled={busy} onClick={b.aoFechar}>Cancelar</Btn>
      </div>
    </Pergunta>
  );
}

// ---- Crédito recusado ---------------------------------------------------------------------------------------------
const PROXIMOS_CREDITO = [["tentar_de_novo", "Tentar de novo"], ["pagar_a_vista", "O cliente vai pagar à vista"], ["encerrar", "Encerrar o atendimento"]] as const;
export function GavetaCreditoRecusado(b: Base) {
  const formId = `crr-${useId().replace(/:/g, "")}`;
  const configuracao = useConfiguracaoLead();
  const motivos = campo(b.acao, "motivo_chave")?.opcoes ?? configuracao.data?.motivos.map((m) => ({ valor: m.chave, rotulo: m.rotulo })) ?? [];
  const [proximo, setProximo] = useState<string>("");
  const [dia, setDia] = useState("");
  const [motivo, setMotivo] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const falta = !proximo || (proximo === "tentar_de_novo" && !dia) || (proximo === "encerrar" && motivos.length > 0 && !motivo);
  function enviar() {
    if (falta) return setErro(!proximo ? "Escolha o que acontece agora." : proximo === "tentar_de_novo" ? "Escolha quando tentar de novo." : "Escolha o motivo.");
    setErro(null);
    const corpo = proximo === "tentar_de_novo" ? { proximo, volta_em: dia } : proximo === "encerrar" ? { proximo, ...(motivo ? { motivo_chave: motivo } : {}) } : { proximo };
    const aviso = proximo === "tentar_de_novo" ? "Anotado: crédito recusado. Volta para você na data escolhida." : proximo === "pagar_a_vista" ? "Anotado: crédito recusado. O cliente vai pagar à vista." : "Atendimento encerrado.";
    b.rodar.run("recusar_credito", corpo, fechar(b, aviso));
  }
  return (
    <Gaveta aberta aoFechar={b.aoFechar} titulo="Crédito recusado" sujo={!!proximo} formId={formId} principal="Salvar" ocupado={b.rodar.isPending} bloquear={falta}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <Falha r={b.rodar} />
        <div className="grid gap-[7px] font-semibold">
          <span id={`${formId}-q`}>O que acontece agora?</span>
          <div role="radiogroup" aria-labelledby={`${formId}-q`} className="grid gap-2">
            {PROXIMOS_CREDITO.map(([v, r]) => <Opcao key={v} marcada={proximo === v} aoEscolher={() => { setProximo(v); setErro(null); }}>{r}</Opcao>)}
          </div>
        </div>
        {proximo === "tentar_de_novo" ? <Quando id={`${formId}-d`} pergunta="Quando tentar de novo?" valor={dia} aoMudar={setDia} minimo="amanha" /> : null}
        {proximo === "encerrar" && motivos.length ? (
          <div className="grid gap-[7px] font-semibold">
            <span id={`${formId}-m`}>Por que está encerrando?</span>
            <div role="radiogroup" aria-labelledby={`${formId}-m`} className="grid gap-2">
              {motivos.map((m) => <Opcao key={m.valor} marcada={motivo === m.valor} aoEscolher={() => { setMotivo(m.valor); setErro(null); }}>{m.rotulo}</Opcao>)}
            </div>
          </div>
        ) : null}
        {erro ? <p role="alert" className="font-normal text-destructive">{erro}</p> : null}
      </form>
    </Gaveta>
  );
}

/** The drawer of a command (or nothing: the commands without a question are sent straight from the button). */
export function GavetaDaAcao(b: Base) {
  switch (b.acao.comando) {
    case "designar": return <GavetaDesignar {...b} />;
    case "pedir_credito": return <GavetaQuerProposta {...b} />;
    case "recusar_credito": return <GavetaCreditoRecusado {...b} />;
    case "marcar_visita": return <GavetaDia b={b} comando="marcar_visita" chave="data" titulo="Visita marcada" pergunta="Que dia é a visita?" minimo="passado" aviso="Visita marcada." comImovel comHora />;
    case "visita_resultado": return <GavetaVisitaAconteceu {...b} />;
    case "tentar_depois": return <GavetaDia b={b} comando="tentar_depois" chave="volta_em" titulo="Tentar depois" pergunta="Quando volta para você?" minimo="amanha" aviso="Salvo. Ele volta para você no dia marcado." />;
    case "continuar_conversa": return <GavetaConversa {...b} />;
    case "encerrar": return <GavetaEncerrar {...b} />;
    case "conferir": return <GavetaConferir {...b} />;
    case "anotar": return <GavetaAnotar {...b} />;
    case "salvar_perfil": return <GavetaPerfil {...b} />;
    case "remarcar": return <GavetaDia b={b} comando="remarcar" chave="volta_em" titulo="Mudar a próxima data" pergunta="Para que dia?" minimo="hoje" aviso="Próxima data mudada." />;
    case "definir_passo": return <GavetaPasso caso={b.caso} rodar={b.rodar} aoFechar={b.aoFechar} aoFeito={b.aoFeito} />;
    default: return null;
  }
}
