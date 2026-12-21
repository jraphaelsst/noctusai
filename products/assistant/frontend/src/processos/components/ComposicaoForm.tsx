/**
 * Forma de pagamento (rev6): the user types the total, the down payment, the FGTS and (optionally) installments; the balance is
 * CALCULATED (total - sinal - entradas - FGTS) and shown, never typed -- so "the sum does not match" cannot happen by hand.
 * Every list of options (banks, installment milestones, down-payment due dates) comes from `GET /catalogo`. Money is integer
 * centavos. `valor_tabela_centavos` is never part of the body (the SW model refuses it).
 */
import { useState, type MutableRefObject } from "react";
import { Plus, X } from "lucide-react";
import { DateField, MoneyInput } from "@noctusai/lib/inputs";

import { brl } from "../format";
import { temPermuta } from "../valores";
import type { Catalogo, Composicao, Opcao } from "../types";
import { FOCO, Field, INPUT, Meta, campoProps, cx } from "./ui";

/** The seed inputs ship 14 px labels and 12 px hints; this wrapper lifts them to the module's reading size (16 / 14 px, 44 px controls). */
export const SEED_GRANDE =
  "[&_label]:text-base [&_label]:font-medium [&_p]:text-sm [&_p]:text-muted-foreground [&_p[role=alert]]:font-medium [&_p[role=alert]]:text-foreground " +
  "[&_input]:h-11 [&_input]:border [&_input]:border-input [&_input]:text-base [&_input]:placeholder:text-muted-foreground [&_input]:focus-visible:ring-2";

export interface ComposicaoState {
  valor: number | null;
  sinal: number | null;
  sinalVenc: string;
  sinalData: string;
  entradas: { valor: number | null; marco: string; data: string; dias: number | null; apos: string }[];
  fgts: number | null;
  /** "FGTS?" answered "Sim". The amount may stay blank (then the wire carries `usa_fgts: true`); with an amount it is implied. */
  fgtsUsa: boolean;
  /** "" = not chosen yet (the wizard shows the two cards first; the bank questions appear only after "financiamento"). */
  via: "financiamento_bancario" | "escritura" | "";
  banco: string;
  bancoTexto: string;
  origem: string;
  /** "Crédito já aprovado?": "app_do_banco" | "com_a_one" | "nao" (answered No) | "" (not answered). A financed proposal is never registered without it. */
  credito: string;
  /** "O comprador é CLT?": "sim" | "nao" | "" (nobody said). Financed only; a CLT buyer sends payslips. */
  clt: string;
  /** "Tem permuta?" answered "Sim": a property goes as part of the payment. The amount may stay blank, like the FGTS. */
  permutaTem: boolean;
  permuta: number | null;
}

/** The server requires `sinal.vencimento` even for a zero down payment: this valid value goes out silently when there is no down payment. */
export const VENC_PADRAO = "na_assinatura";

export const composicaoVazia = (): ComposicaoState => ({
  valor: null, sinal: null, sinalVenc: "", sinalData: "", entradas: [], fgts: null, fgtsUsa: false, via: "", banco: "", bancoTexto: "", origem: "", credito: "", clt: "", permutaTem: false, permuta: null,
});

/** Total minus what is already allocated: the balance that goes to the bank (or to the deed). */
export const saldoDe = (s: ComposicaoState): number =>
  (s.valor ?? 0) - (s.sinal ?? 0) - s.entradas.reduce((a, e) => a + (e.valor ?? 0), 0) - (s.fgts ?? 0) - (s.permuta ?? 0);

export type ErrosComposicao = Partial<Record<"valor" | "sinal" | "sinalVenc" | "sinalData" | "saldo" | "banco" | "bancoTexto" | "origem" | "credito" | "via", string>> & {
  entradas?: Record<number, string>;
  /** "When is it paid?" not answered for an amount that was typed, by installment. */
  entradasMarco?: Record<number, string>;
  /** Date problems of each installment, shown on ITS date field. */
  entradasData?: Record<number, string>;
  /** "Em dias corridos": the number of days / the event they count from, by installment. */
  entradasDias?: Record<number, string>;
  entradasApos?: Record<number, string>;
};

/**
 * Which of the composition's date fields currently hold text the field itself rejects (`DateField.onValidityChange`), by
 * `sinalData` / `entrada:<i>`. A ref, read at submit time: the typed text is not part of the state (only a valid date is).
 */
export type DatasInvalidas = Record<string, boolean>;
export type DatasInvalidasRef = MutableRefObject<DatasInvalidas>;
export const MSG_DATA_INVALIDA = "A data não está certa. Use dia/mês/ano, por exemplo 25/12/2026.";

export function validarComposicao(s: ComposicaoState, invalidas: DatasInvalidas = {}): ErrosComposicao {
  const e: ErrosComposicao = {};
  if (!s.valor || s.valor <= 0) e.valor = "Digite o valor total da proposta.";
  // No down payment => nothing to ask about its due date (the wire still carries a valid `vencimento`, see `VENC_PADRAO`).
  if ((s.sinal ?? 0) > 0 && !s.sinalVenc) e.sinalVenc = "Escolha quando o sinal será pago.";
  if ((s.sinal ?? 0) > 0 && s.sinalVenc === "data") {
    if (invalidas.sinalData) e.sinalData = MSG_DATA_INVALIDA;
    else if (!s.sinalData) e.sinalData = "Digite a data do sinal.";
  }
  s.entradas.forEach((en, i) => {
    if (!en.valor) (e.entradas ??= {})[i] = i === 0 ? (s.entradas.length > 1 ? "Digite o valor da entrada." : "Digite o valor da entrada ou deixe em branco.") : "Digite o valor desta parcela.";
    else if (!en.marco) (e.entradasMarco ??= {})[i] = i === 0 ? "Escolha quando a entrada é paga." : "Escolha quando esta parcela é paga.";
    if (en.marco === "data") {
      if (invalidas[`entrada:${i}`]) (e.entradasData ??= {})[i] = MSG_DATA_INVALIDA;
      else if (!en.data) (e.entradasData ??= {})[i] = "Digite a data desta parcela.";
    }
    if (en.marco === "dias_corridos") {
      if (!en.dias || en.dias < 1) (e.entradasDias ??= {})[i] = "Digite em quantos dias corridos esta parcela é paga.";
      if (!en.apos) (e.entradasApos ??= {})[i] = "Escolha a partir de quando os dias contam.";
    }
  });
  if (!s.via) e.via = "Escolha como será o pagamento.";
  if (s.valor && saldoDe(s) < 0) e.saldo = "Os valores somam mais que o total da proposta. Diminua o sinal, as parcelas, o FGTS ou a permuta.";
  if (s.via === "financiamento_bancario") {
    if (!s.banco) e.banco = "Escolha o banco.";
    if (s.banco === "outro" && !s.bancoTexto.trim()) e.bancoTexto = "Diga qual é o banco.";
    if (s.credito === "nao") e.credito = "Financiamento só entra como proposta com o crédito já aprovado. Peça a aprovação ao banco ou à One antes de registrar.";
    else if (!s.credito) e.credito = "Informe se o crédito já está aprovado e onde.";
  }
  return e;
}
export const temErros = (e: ErrosComposicao): boolean => Object.keys(e).length > 0;

/** The wire body of the composition. Carries NO `valor_tabela_centavos`. */
export function toComposicao(s: ComposicaoState): Composicao {
  const fin = s.via === "financiamento_bancario";
  return {
    valor_proposto_centavos: s.valor ?? 0,
    sinal: { valor_centavos: s.sinal ?? 0, vencimento: s.sinal ? s.sinalVenc || VENC_PADRAO : VENC_PADRAO, ...(s.sinal && s.sinalVenc === "data" ? { data: s.sinalData } : {}) },
    entradas: s.entradas.map((e) => ({ valor_centavos: e.valor ?? 0, marco: e.marco, ...(e.marco === "data" ? { data: e.data } : {}), ...(e.marco === "dias_corridos" ? { dias: e.dias ?? 0, apos: e.apos } : {}) })),
    fgts_centavos: s.fgts ?? 0,
    // "FGTS: Sim" with no amount yet; with an amount the amount says it, and "Não" is simply the absence of both.
    ...(s.fgtsUsa && !s.fgts ? { usa_fgts: true } : {}),
    ...(s.permuta ? { permuta_centavos: s.permuta } : s.permutaTem ? { tem_permuta: true } : {}),
    ...(fin && s.clt ? { comprador_clt: s.clt === "sim" } : {}),
    saldo: { valor_centavos: Math.max(0, saldoDe(s)), via: s.via || "escritura" },
    ...(fin ? { banco: s.banco, ...(s.banco === "outro" ? { banco_texto: s.bancoTexto.trim() } : {}), ...(s.origem ? { origem_financiamento: s.origem } : {}),
      ...(s.credito === "app_do_banco" || s.credito === "com_a_one" ? { credito_aprovado_origem: s.credito } : {}) } : {}),
  };
}

/** The state of an existing composition (to prefill a counter-proposal or an acceptance from the last round). */
export function deComposicao(c: Composicao): ComposicaoState {
  return {
    valor: c.valor_proposto_centavos, sinal: c.sinal.valor_centavos || null, sinalVenc: c.sinal.vencimento, sinalData: c.sinal.data ?? "",
    entradas: c.entradas.map((e) => ({ valor: e.valor_centavos, marco: e.marco, data: e.data ?? "", dias: e.dias ?? null, apos: e.apos ?? "" })), fgts: c.fgts_centavos || null, fgtsUsa: !!c.usa_fgts || c.fgts_centavos > 0,
    via: c.saldo.via as ComposicaoState["via"], banco: c.banco ?? "", bancoTexto: c.banco_texto ?? "", origem: c.origem_financiamento ?? "",
    credito: c.credito_aprovado_origem ?? "", clt: c.comprador_clt == null ? "" : c.comprador_clt ? "sim" : "nao",
    permutaTem: temPermuta(c), permuta: c.permuta_centavos || null,
  };
}

function Escolha({ id, label, value, onChange, opcoes, erro, dica }: { id: string; label: string; value: string; onChange: (v: string) => void; opcoes: Opcao[]; erro?: string; dica?: string }) {
  return (
    <Field id={id} label={label} erro={erro} hint={dica}>
      <select {...campoProps(id, erro, dica)} className={INPUT} value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Escolha…</option>
        {opcoes.map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
      </select>
    </Field>
  );
}

/**
 * ONE question with its answers laid out as chips (native radios underneath, so the keyboard and screen readers work as always).
 * Beyond 8 options a plain list is easier than a wall of chips: it falls back to a select. The first option's id is `id`.
 */
export function Escolhas({ id, legenda, value, onChange, opcoes, erro, dica, botoes }: { botoes?: boolean; id: string; legenda: string; value: string; onChange: (v: string) => void; opcoes: Opcao[]; erro?: string; dica?: string }) {
  if (opcoes.length > 8) return <Escolha id={id} label={legenda} value={value} onChange={onChange} opcoes={opcoes} erro={erro} dica={dica} />;
  return (
    <fieldset className="space-y-2" aria-describedby={erro ? `${id}-erro` : undefined}>
      <legend className="text-base font-medium text-foreground">{legenda}</legend>
      {dica ? <p className="text-sm text-muted-foreground">{dica}</p> : null}
      <div className="flex flex-wrap gap-2">
        {opcoes.map((o, i) => (
          <label key={o.valor} className={botoes
            ? "inline-flex min-h-[46px] cursor-pointer items-center justify-center rounded-[11px] border border-border bg-card px-[18px] font-semibold transition-colors duration-150 motion-reduce:transition-none hover:border-primary/50 has-[:checked]:border-primary has-[:checked]:bg-primary/13 has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary/55"
            : cx("inline-flex min-h-11 cursor-pointer items-center rounded-full border border-border bg-background px-4 text-base transition-colors duration-150 motion-reduce:transition-none hover:bg-accent",
            "has-[:checked]:border-primary has-[:checked]:bg-primary has-[:checked]:text-primary-foreground has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring has-[:focus-visible]:ring-offset-2")}>
            <input id={i === 0 ? id : undefined} type="radio" name={id} className="sr-only" checked={value === o.valor} onChange={() => onChange(o.valor)} />
            {value === o.valor && !botoes ? <span aria-hidden="true" className="mr-1.5">✓</span> : null}
            {o.rotulo}
          </label>
        ))}
      </div>
      {erro ? <p id={`${id}-erro`} role="alert" className="text-base font-medium text-foreground">{erro}</p> : null}
    </fieldset>
  );
}

/** "+ Adicionar ..." : an optional part stays out of sight until the person asks for it. */
const Mais = ({ onClick, children }: { onClick: () => void; children: React.ReactNode }) => (
  <button type="button" onClick={onClick} className={cx("inline-flex min-h-11 items-center gap-2 rounded-md px-1 text-base font-medium text-primary hover:underline", FOCO)}>
    <Plus className="h-4 w-4" aria-hidden="true" />{children}
  </button>
);
const Tirar = ({ onClick, children }: { onClick: () => void; children: React.ReactNode }) => (
  <button type="button" onClick={onClick} className={cx("inline-flex min-h-11 items-center gap-1.5 rounded-md px-1 text-sm font-medium text-muted-foreground hover:text-foreground hover:underline", FOCO)}>
    <X className="h-4 w-4" aria-hidden="true" />{children}
  </button>
);

/** The way of paying as two buttons ("Financiado" / "À vista"; native radios underneath). Nothing else is asked until one is chosen. */
function ViaCards({ id, value, onChange, erro }: { id: string; value: ComposicaoState["via"]; onChange: (v: ComposicaoState["via"]) => void; erro?: string }) {
  const opcoes = [
    { v: "financiamento_bancario" as const, titulo: "Financiado" },
    { v: "escritura" as const, titulo: "À vista" },
  ];
  return (
    <fieldset className="space-y-2" aria-describedby={erro ? `${id}-erro` : undefined}>
      <legend className="text-base font-medium text-foreground">Como vai pagar?</legend>
      <div className="flex flex-wrap gap-3">
        {opcoes.map(({ v, titulo }, i) => (
          <label key={v} className={cx("inline-flex min-h-[46px] cursor-pointer items-center justify-center rounded-[11px] border border-border bg-card px-[18px] font-semibold transition-colors duration-150 motion-reduce:transition-none hover:border-primary/50",
            "has-[:checked]:border-primary has-[:checked]:bg-primary/13 has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary/55")}>
            <input id={i === 0 ? id : undefined} type="radio" name={id} className="sr-only" checked={value === v} onChange={() => onChange(v)} />
            {titulo}
          </label>
        ))}
      </div>
      {erro ? <p id={`${id}-erro`} role="alert" className="text-base font-medium text-foreground">{erro}</p> : null}
    </fieldset>
  );
}

export const SIM_NAO: Opcao[] = [{ valor: "sim", rotulo: "Sim" }, { valor: "nao", rotulo: "Não" }];

const ORDEM_BANCOS = ["caixa", "itau", "bradesco", "santander", "banco_do_brasil"];
/** The wizard lists the banks the way the approved screen does: Caixa, Itaú, Bradesco, Santander, Banco do Brasil, then the others, "Outro" last. */
export function ordemDosBancos(bancos: Opcao[]): Opcao[] {
  const peso = (b: Opcao) => (b.valor === "outro" ? 1000 : ORDEM_BANCOS.indexOf(b.valor) >= 0 ? ORDEM_BANCOS.indexOf(b.valor) : 100);
  return [...bancos].sort((a, b) => peso(a) - peso(b));
}

/** The terms of a composition in one plain line (what "mesmas condições" means). */
export function resumoCondicoes(s: ComposicaoState, catalogo: Catalogo): string {
  const banco = s.banco ? catalogo.bancos.find((b) => b.valor === s.banco)?.rotulo : null;
  const fin = s.via === "financiamento_bancario";
  const partes: string[] = [fin ? `Financiamento${banco ? ` ${banco}` : ""}` : "À vista"];
  if (s.sinal) partes.push(`sinal ${brl(s.sinal)}`);
  const [entrada, ...outras] = s.entradas;
  if (entrada?.valor) partes.push(`entrada ${brl(entrada.valor)}`);
  if (outras.length) partes.push(outras.length === 1 ? "mais 1 parcela" : `mais ${outras.length} parcelas`);
  if (s.fgts) partes.push(`FGTS ${brl(s.fgts)}`);
  else if (s.fgtsUsa) partes.push("FGTS (valor a definir)");
  if (s.permuta) partes.push(`permuta ${brl(s.permuta)}`);
  else if (s.permutaTem) partes.push("permuta (valor a definir)");
  if (s.valor != null) partes.push(`${fin ? "financiamento" : "saldo na escritura"} ${brl(Math.max(0, saldoDe(s)))}`);
  return partes.join(" · ");
}

export function ComposicaoForm({ id, value, onChange, erros, catalogo, travarVia, datasInvalidas, semValor, colunas, guiado, valorTabela: _valorTabela, extraDetalhes, extraDetalhesAberto }: {
  id: string;
  /** Filled by the date fields (see `DatasInvalidas`); pass the SAME ref to `validarComposicao` at submit. */
  datasInvalidas?: DatasInvalidasRef;
  value: ComposicaoState;
  onChange: (next: ComposicaoState) => void;
  erros: ErrosComposicao;
  catalogo: Catalogo;
  /** Accepting a proposal fixes how it is paid: the choice is hidden. */
  travarVia?: boolean;
  /** The total is asked elsewhere (the counter drawer asks it first, big). */
  semValor?: boolean;
  /** Wide screens: the bank questions sit in a second column (the wizard; never in a narrow drawer). */
  colunas?: boolean;
  /** The wizard: ONE centred column, the total big with the list price beside it, two cards for the way of paying. */
  guiado?: boolean;
  valorTabela?: number | null;
  /** The wizard: more optional parts (validity, notes) that live in the SAME "Mais detalhes" fold as the down payment, FGTS and parcels. */
  extraDetalhes?: React.ReactNode;
  extraDetalhesAberto?: boolean;
}) {
  const set = (patch: Partial<ComposicaoState>) => onChange({ ...value, ...patch });
  const fin = value.via === "financiamento_bancario";
  const saldo = saldoDe(value);
  // Only the options that exist in this kind of sale (the catalog says which are financing-only / cash-only).
  const existe = (so?: string) => !so || (fin ? so === "financiamento" : so === "a_vista");
  const marcos = catalogo.marcos_da_entrada.filter((m) => existe(m.so));
  // "Em dias corridos" counts from an event of the sale that exists here; the bank contract is not offered (nothing is paid after it).
  const aposOpcoes = catalogo.marcos_da_entrada.filter((m) => m.apos && existe(m.so) && m.so !== "financiamento");
  // The optional parts of the plain (drawer) form start closed unless the proposal already has them.
  const [comSinal, setComSinal] = useState((value.sinal ?? 0) > 0);
  const [comFgts, setComFgts] = useState(value.fgtsUsa);
  const [comPermuta, setComPermuta] = useState(value.permutaTem);
  const [comParcelas, setComParcelas] = useState(value.entradas.length > 0);
  /** Paying cash drops everything that only belongs to a financed sale (the bank, who it is made with), so nothing stale is sent. */
  const trocarVia = (v: ComposicaoState["via"]) => set(v === "escritura"
    ? { via: v, banco: "", bancoTexto: "", origem: "", credito: "", clt: "", entradas: value.entradas.map((e) => (e.marco.includes("financiamento") ? { ...e, marco: "", dias: null, apos: "" } : e.apos.includes("financiamento") ? { ...e, apos: "" } : e)) }
    : { via: v, entradas: value.entradas.map((e) => (catalogo.marcos_da_entrada.some((m) => m.valor === e.marco && m.so === "a_vista") ? { ...e, marco: "", dias: null, apos: "" }
        : catalogo.marcos_da_entrada.some((m) => m.valor === e.apos && m.so === "a_vista") ? { ...e, apos: "" } : e)) });
  const setEntrada = (i: number, patch: Partial<ComposicaoState["entradas"][number]>) =>
    set({ entradas: value.entradas.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
  /** The wizard's "Entrada" is the first of the installments: typing creates it, clearing it (alone) removes it. */
  const setEntradaPrincipal = (v: number | null) => {
    if (!value.entradas.length) return v == null ? undefined : set({ entradas: [{ valor: v, marco: "", data: "", dias: null, apos: "" }] });
    if (v == null && value.entradas.length === 1) {
      if (datasInvalidas) datasInvalidas.current["entrada:0"] = false;
      return set({ entradas: [] });
    }
    setEntrada(0, { valor: v });
  };
  const setSinal = (v: number | null) => {
    if (v == null && datasInvalidas) datasInvalidas.current.sinalData = false;
    set(v == null ? { sinal: null, sinalVenc: "", sinalData: "" } : { sinal: v });
  };
  const [maisDetalhes, setMaisDetalhes] = useState(false);
  // A refusal that lives inside the fold opens it: an error is never hidden behind a link.
  const erroNoFundo = guiado
    ? [erros.entradas, erros.entradasData, erros.entradasMarco].some((m) => Object.entries(m ?? {}).some(([i, msg]) => Number(i) > 0 && !!msg))
    : !!(erros.sinal || erros.sinalVenc || erros.sinalData || Object.values(erros.entradas ?? {}).some(Boolean) || Object.values(erros.entradasData ?? {}).some(Boolean) || erros.saldo);
  const detalhesAbertos = guiado
    ? maisDetalhes || erroNoFundo || !!extraDetalhesAberto || value.entradas.length > 1
    : true;
  const rotuloSaldo = fin ? "Valor do financiamento" : value.via ? "Saldo a pagar na escritura" : "Saldo";

  /** One installment's money + "when is it paid" (shown only once an amount is typed: no date is ever invented) + its date. */
  const parcela = (i: number, nome: string, onValor: (v: number | null) => void, tirar?: React.ReactNode) => {
    const en = value.entradas[i];
    const artigo = nome.toLowerCase().startsWith("entrada") ? "a entrada" : `a ${nome.toLowerCase()}`;
    return (
      <div key={i} className={cx("space-y-4", tirar && "border-l-2 border-border pl-4")}>
        <div className={SEED_GRANDE}>
          <MoneyInput id={`${id}-ent-${i}`} label={nome} value={en?.valor ?? null} error={erros.entradas?.[i]} onChange={onValor}
            hint={i === 0 && guiado ? "Opcional." : undefined} />
        </div>
        {en?.valor ? (
          <>
            <Escolha id={`${id}-ent-${i}-marco`} label={`Quando ${artigo} é paga`} value={en.marco} onChange={(v) => setEntrada(i, { marco: v })} opcoes={marcos} erro={erros.entradasMarco?.[i]} />
            {en.marco === "dias_corridos" ? (
              <>
                <Field id={`${id}-ent-${i}-dias`} label={`Em quantos dias corridos ${artigo} é paga`} erro={erros.entradasDias?.[i]}>
                  <input {...campoProps(`${id}-ent-${i}-dias`, erros.entradasDias?.[i])} type="number" inputMode="numeric" min={1} step={1} className={INPUT}
                    value={en.dias ?? ""} onChange={(ev) => setEntrada(i, { dias: ev.target.value === "" ? null : Math.max(0, Math.trunc(Number(ev.target.value))) })} />
                </Field>
                <Escolha id={`${id}-ent-${i}-apos`} label="Contando a partir de" value={en.apos} onChange={(v) => setEntrada(i, { apos: v })} opcoes={aposOpcoes} erro={erros.entradasApos?.[i]} />
              </>
            ) : null}
            {en.marco === "data" ? (
              <div className={SEED_GRANDE}><DateField id={`${id}-ent-${i}-data`} label={`Data d${artigo}`} value={en.data} onChange={(v) => setEntrada(i, { data: v })} error={erros.entradasData?.[i]}
                onValidityChange={(inv) => { if (datasInvalidas) datasInvalidas.current[`entrada:${i}`] = inv; }} /></div>
            ) : null}
          </>
        ) : null}
        {tirar}
      </div>
    );
  };
  const tirarParcela = (i: number, onlyOne: boolean) => (
    <Tirar onClick={() => {
      // the parcels after this one move up: their "invalid date" flags move with them
      if (datasInvalidas) {
        const f = datasInvalidas.current;
        for (let j = i; j < value.entradas.length; j++) f[`entrada:${j}`] = f[`entrada:${j + 1}`] ?? false;
      }
      const resto = value.entradas.filter((_, j) => j !== i);
      if (onlyOne && !resto.length) setComParcelas(false);
      set({ entradas: resto });
    }}>Tirar a parcela {i + 1}</Tirar>
  );

  return (
    <div className={cx("space-y-6", colunas && "md:grid md:grid-cols-2 md:items-start md:gap-x-12 md:space-y-0")}>
      <div className="space-y-6">
      {!semValor ? (
        <div className={SEED_GRANDE}>
          <div className={cx(guiado && "[&_input]:h-14 [&_input]:text-2xl [&_input]:font-semibold [&_label]:sr-only")}>
            <MoneyInput id={`${id}-valor`} label="Valor total da proposta" value={value.valor} onChange={(v) => set({ valor: v })} error={erros.valor} />
          </div>
        </div>
      ) : null}

      {!travarVia ? (
        guiado ? <ViaCards id={`${id}-via`} value={value.via} onChange={trocarVia} erro={erros.via} /> : (
          <Escolhas id={`${id}-via`} legenda="Forma de pagamento" value={value.via} onChange={(v) => trocarVia(v as ComposicaoState["via"])}
            opcoes={[{ valor: "financiamento_bancario", rotulo: "Financiamento no banco" }, { valor: "escritura", rotulo: "À vista" }]} erro={erros.via} />
        )
      ) : null}

      </div>
      <div className="space-y-6">
      {fin ? (
        <div className="space-y-5">
          <Escolhas id={`${id}-banco`} legenda="Qual banco? (agente financeiro)" botoes value={value.banco} onChange={(v) => set({ banco: v })} opcoes={guiado ? ordemDosBancos(catalogo.bancos) : catalogo.bancos} erro={erros.banco} />
          {value.banco === "outro" ? (
            <Field id={`${id}-banco-texto`} label="Nome do banco" erro={erros.bancoTexto}>
              <input {...campoProps(`${id}-banco-texto`, erros.bancoTexto)} className={INPUT} value={value.bancoTexto} onChange={(e) => set({ bancoTexto: e.target.value })} />
            </Field>
          ) : null}
          <Escolhas id={`${id}-credito`} legenda="Crédito já aprovado?" botoes value={value.credito} onChange={(v) => set({ credito: v })} erro={erros.credito}
            opcoes={[...(catalogo.origens_credito ?? []).map((o) => ({ valor: o.valor, rotulo: `Sim, ${o.rotulo.charAt(0).toLowerCase()}${o.rotulo.slice(1)}` })), { valor: "nao", rotulo: "Ainda não" }]} />
          <Escolhas id={`${id}-clt`} legenda="O comprador é CLT?" botoes value={value.clt} onChange={(v) => set({ clt: v })}
            dica="Quem é CLT comprova a renda com os três últimos holerites." opcoes={SIM_NAO} />
        </div>
      ) : null}

      {guiado ? (
        <div className="space-y-5" data-testid="valores-pagamento">
          <div className="space-y-3">
            <div className={SEED_GRANDE}><MoneyInput id={`${id}-sinal`} label="Sinal" hint="Opcional." value={value.sinal} onChange={setSinal} error={erros.sinal} /></div>
            {(value.sinal ?? 0) > 0 ? (
              <>
                <Escolhas id={`${id}-sinal-venc`} legenda="Quando o sinal é pago" value={value.sinalVenc} onChange={(v) => set({ sinalVenc: v })} opcoes={catalogo.sinal_vencimentos} erro={erros.sinalVenc} />
                {value.sinalVenc === "data" ? (
                  <div className={SEED_GRANDE}><DateField id={`${id}-sinal-data`} label="Data do sinal" value={value.sinalData} onChange={(v) => set({ sinalData: v })} error={erros.sinalData}
                    onValidityChange={(inv) => { if (datasInvalidas) datasInvalidas.current.sinalData = inv; }} /></div>
                ) : null}
              </>
            ) : null}
          </div>

          {parcela(0, "Entrada", setEntradaPrincipal)}
          {/* Parcels hang right under the Entrada, for a financed and for a cash sale: no fold, no "Mais detalhes" in the way. */}
          {value.entradas.slice(1).map((_, k) => parcela(k + 1, `Parcela ${k + 2}`, (v) => setEntrada(k + 1, { valor: v }), tirarParcela(k + 1, false)))}
          <div><Mais onClick={() => set({ entradas: value.entradas.length ? [...value.entradas, { valor: null, marco: "", data: "", dias: null, apos: "" }] : [{ valor: null, marco: "", data: "", dias: null, apos: "" }, { valor: null, marco: "", data: "", dias: null, apos: "" }] })}>Adicionar parcela</Mais></div>

          <div className="space-y-3">
            <Escolhas id={`${id}-fgts-usa`} legenda="FGTS?" value={value.fgtsUsa ? "sim" : "nao"}
              onChange={(v) => set(v === "sim" ? { fgtsUsa: true } : { fgtsUsa: false, fgts: null })}
              opcoes={[{ valor: "sim", rotulo: "Sim" }, { valor: "nao", rotulo: "Não" }]} />
            {value.fgtsUsa ? (
              <div className={SEED_GRANDE}><MoneyInput id={`${id}-fgts`} label="Valor do FGTS" hint="Opcional. Pode deixar em branco se ainda não souber." value={value.fgts} onChange={(v) => set({ fgts: v })} /></div>
            ) : null}
          </div>

          <div className="space-y-3">
            <Escolhas id={`${id}-permuta-tem`} legenda="Tem permuta?" dica="Quando um imóvel entra como parte do pagamento." value={value.permutaTem ? "sim" : "nao"}
              onChange={(v) => set(v === "sim" ? { permutaTem: true } : { permutaTem: false, permuta: null })} opcoes={SIM_NAO} />
            {value.permutaTem ? (
              <div className={SEED_GRANDE}><MoneyInput id={`${id}-permuta`} label="Valor do imóvel dado em permuta" hint="Opcional. Pode deixar em branco se ainda não souber." value={value.permuta} onChange={(v) => set({ permuta: v })} /></div>
            ) : null}
          </div>

          <div role="status" data-testid="saldo" className={cx("rounded-lg border px-4 py-3", saldo < 0 ? "border-destructive bg-destructive/10" : "border-border bg-muted/40")}>
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 text-base">
              <span className="font-medium">{rotuloSaldo}</span>
              <strong className="tabular-nums">{value.valor == null ? "—" : brl(Math.max(0, saldo))}</strong>
            </div>
            <p className="mt-1 text-sm text-muted-foreground">Calculado: o total menos o sinal, a entrada, o FGTS e a permuta.</p>
          </div>
          {erros.saldo ? <p role="alert" className="text-base font-medium">{erros.saldo}</p> : null}

          {!detalhesAbertos ? <div><Mais onClick={() => setMaisDetalhes(true)}>Mais detalhes</Mais></div> : null}
          {detalhesAbertos ? (
            <>
              {extraDetalhes}
            </>
          ) : null}
        </div>
      ) : (
      <>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-0 empty:hidden">
        {comSinal ? (
          <div className="w-full space-y-4">
            <div className={SEED_GRANDE}>
              <MoneyInput id={`${id}-sinal`} label="Sinal" value={value.sinal} onChange={(v) => set({ sinal: v })} error={erros.sinal} />
            </div>
            <Escolhas id={`${id}-sinal-venc`} legenda="Quando o sinal é pago" value={value.sinalVenc} onChange={(v) => set({ sinalVenc: v })} opcoes={catalogo.sinal_vencimentos} erro={erros.sinalVenc} />
            {value.sinalVenc === "data" ? (
              <div className={SEED_GRANDE}><DateField id={`${id}-sinal-data`} label="Data do sinal" value={value.sinalData} onChange={(v) => set({ sinalData: v })} error={erros.sinalData}
                onValidityChange={(inv) => { if (datasInvalidas) datasInvalidas.current.sinalData = inv; }} /></div>
            ) : null}
            <Tirar onClick={() => { setComSinal(false); set({ sinal: null, sinalVenc: "", sinalData: "" }); }}>Tirar o sinal</Tirar>
          </div>
        ) : <Mais onClick={() => setComSinal(true)}>Adicionar sinal</Mais>}

        {comFgts ? (
          <div className="w-full space-y-2">
            <div className={SEED_GRANDE}><MoneyInput id={`${id}-fgts`} label="FGTS" hint="Pode deixar em branco se ainda não souber." value={value.fgts} onChange={(v) => set({ fgts: v })} /></div>
            <Tirar onClick={() => { setComFgts(false); set({ fgts: null, fgtsUsa: false }); }}>Tirar o FGTS</Tirar>
          </div>
        ) : <div><Mais onClick={() => { setComFgts(true); set({ fgtsUsa: true }); }}>Adicionar FGTS</Mais></div>}

        {comPermuta ? (
          <div className="w-full space-y-2">
            <div className={SEED_GRANDE}><MoneyInput id={`${id}-permuta`} label="Valor do imóvel dado em permuta" hint="Pode deixar em branco se ainda não souber." value={value.permuta} onChange={(v) => set({ permuta: v })} /></div>
            <Tirar onClick={() => { setComPermuta(false); set({ permuta: null, permutaTem: false }); }}>Tirar a permuta</Tirar>
          </div>
        ) : <div><Mais onClick={() => { setComPermuta(true); set({ permutaTem: true }); }}>Adicionar permuta</Mais></div>}

        {comParcelas ? (
          <div className="w-full space-y-4">
            {value.entradas.map((_, i) => parcela(i, `Parcela ${i + 1}`, (v) => setEntrada(i, { valor: v }), tirarParcela(i, true)))}
            <Mais onClick={() => set({ entradas: [...value.entradas, { valor: null, marco: marcos[0]?.valor ?? "", data: "", dias: null, apos: "" }] })}>Adicionar outra parcela</Mais>
          </div>
        ) : <div><Mais onClick={() => { setComParcelas(true); set({ entradas: [{ valor: null, marco: marcos[0]?.valor ?? "", data: "", dias: null, apos: "" }] }); }}>Adicionar parcela</Mais></div>}
      </div>

      <div role="status" data-testid="saldo" className={cx("flex flex-wrap items-baseline gap-x-6 gap-y-1 rounded-lg border px-4 py-3 text-base", saldo < 0 ? "border-destructive bg-destructive/10" : "border-border bg-muted/40")}>
        <span><span className="text-muted-foreground">Total </span><strong className="tabular-nums">{value.valor == null ? "—" : brl(value.valor)}</strong></span>
        {(value.sinal ?? 0) > 0 ? <span><span className="text-muted-foreground">Sinal </span><strong className="tabular-nums">{brl(value.sinal)}</strong></span> : null}
        {(value.fgts ?? 0) > 0 ? <span><span className="text-muted-foreground">FGTS </span><strong className="tabular-nums">{brl(value.fgts)}</strong></span> : null}
        {(value.permuta ?? 0) > 0 ? <span><span className="text-muted-foreground">Permuta </span><strong className="tabular-nums">{brl(value.permuta)}</strong></span> : null}
        <span className="font-medium">{fin ? "Saldo que o banco financia" : value.via ? "Saldo a pagar na escritura" : "Saldo"}: {value.valor == null ? "—" : <strong className="tabular-nums">{brl(Math.max(0, saldo))}</strong>}</span>
      </div>
      {erros.saldo ? <p role="alert" className="text-base font-medium">{erros.saldo}</p> : null}
      {extraDetalhes}
      </>
      )}
      </div>
    </div>
  );
}
