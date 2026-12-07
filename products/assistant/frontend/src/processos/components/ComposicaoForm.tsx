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
  entradas: { valor: number | null; marco: string; data: string }[];
  fgts: number | null;
  /** "" = not chosen yet (the wizard shows the two cards first; the bank questions appear only after "financiamento"). */
  via: "financiamento_bancario" | "escritura" | "";
  banco: string;
  bancoTexto: string;
  origem: string;
}

/** The server requires `sinal.vencimento` even for a zero down payment: this valid value goes out silently when there is no down payment. */
export const VENC_PADRAO = "na_assinatura";

export const composicaoVazia = (): ComposicaoState => ({
  valor: null, sinal: null, sinalVenc: "", sinalData: "", entradas: [], fgts: null, via: "", banco: "", bancoTexto: "", origem: "",
});

/** Total minus what is already allocated: the balance that goes to the bank (or to the deed). */
export const saldoDe = (s: ComposicaoState): number =>
  (s.valor ?? 0) - (s.sinal ?? 0) - s.entradas.reduce((a, e) => a + (e.valor ?? 0), 0) - (s.fgts ?? 0);

export type ErrosComposicao = Partial<Record<"valor" | "sinal" | "sinalVenc" | "sinalData" | "saldo" | "banco" | "bancoTexto" | "origem" | "via", string>> & {
  entradas?: Record<number, string>;
  /** Date problems of each installment, shown on ITS date field. */
  entradasData?: Record<number, string>;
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
    if (en.valor == null) (e.entradas ??= {})[i] = "Digite o valor desta parcela.";
    if (en.marco === "data") {
      if (invalidas[`entrada:${i}`]) (e.entradasData ??= {})[i] = MSG_DATA_INVALIDA;
      else if (!en.data) (e.entradasData ??= {})[i] = "Digite a data desta parcela.";
    }
  });
  if (!s.via) e.via = "Escolha como será o pagamento.";
  if (s.valor && saldoDe(s) < 0) e.saldo = "Os valores somam mais que o total da proposta. Diminua o sinal, as parcelas ou o FGTS.";
  if (s.via === "financiamento_bancario") {
    if (!s.banco) e.banco = "Escolha o banco.";
    if (s.banco === "outro" && !s.bancoTexto.trim()) e.bancoTexto = "Diga qual é o banco.";
    if (!s.origem) e.origem = "Diga como o financiamento será feito.";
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
    entradas: s.entradas.map((e) => ({ valor_centavos: e.valor ?? 0, marco: e.marco, ...(e.marco === "data" ? { data: e.data } : {}) })),
    fgts_centavos: s.fgts ?? 0,
    saldo: { valor_centavos: Math.max(0, saldoDe(s)), via: s.via || "escritura" },
    ...(fin ? { banco: s.banco, ...(s.banco === "outro" ? { banco_texto: s.bancoTexto.trim() } : {}), origem_financiamento: s.origem } : {}),
  };
}

/** The state of an existing composition (to prefill a counter-proposal or an acceptance from the last round). */
export function deComposicao(c: Composicao): ComposicaoState {
  return {
    valor: c.valor_proposto_centavos, sinal: c.sinal.valor_centavos || null, sinalVenc: c.sinal.vencimento, sinalData: c.sinal.data ?? "",
    entradas: c.entradas.map((e) => ({ valor: e.valor_centavos, marco: e.marco, data: e.data ?? "" })), fgts: c.fgts_centavos || null,
    via: c.saldo.via as ComposicaoState["via"], banco: c.banco ?? "", bancoTexto: c.banco_texto ?? "", origem: c.origem_financiamento ?? "",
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
          <label key={v} className={cx("inline-flex min-h-[46px] cursor-pointer items-center justify-center rounded-[11px] border border-border bg-card px-[18px] font-semibold transition-colors duration-150 motion-reduce:transition-none hover:border-primary/50 max-sm:w-full",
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

const ORDEM_BANCOS = ["caixa", "itau", "bradesco", "santander", "banco_do_brasil"];
/** The wizard lists the banks the way the approved screen does: Caixa, Itaú, Bradesco, Santander, Banco do Brasil, then the others, "Outro" last. */
function ordemDosBancos(bancos: Opcao[]): Opcao[] {
  const peso = (b: Opcao) => (b.valor === "outro" ? 1000 : ORDEM_BANCOS.indexOf(b.valor) >= 0 ? ORDEM_BANCOS.indexOf(b.valor) : 100);
  return [...bancos].sort((a, b) => peso(a) - peso(b));
}

/** The terms of a composition in one plain line (what "mesmas condições" means). */
export function resumoCondicoes(s: ComposicaoState, catalogo: Catalogo): string {
  const banco = s.banco ? catalogo.bancos.find((b) => b.valor === s.banco)?.rotulo : null;
  const partes: string[] = [s.via === "financiamento_bancario" ? `Financiamento${banco ? ` ${banco}` : ""}` : "À vista"];
  if (s.sinal) partes.push(`sinal ${brl(s.sinal)}`);
  if (s.fgts) partes.push(`FGTS ${brl(s.fgts)}`);
  if (s.entradas.length) partes.push(s.entradas.length === 1 ? "1 parcela" : `${s.entradas.length} parcelas`);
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
  const marcos = catalogo.marcos_da_entrada.filter((m) => fin || !m.valor.includes("financiamento"));
  // The optional parts start closed unless the proposal already has them.
  const [comSinal, setComSinal] = useState((value.sinal ?? 0) > 0);
  const [comFgts, setComFgts] = useState((value.fgts ?? 0) > 0);
  const [comParcelas, setComParcelas] = useState(value.entradas.length > 0);
  /** Paying cash drops everything that only belongs to a financed sale (the bank, who it is made with), so nothing stale is sent. */
  const trocarVia = (v: ComposicaoState["via"]) => set(v === "escritura" ? { via: v, banco: "", bancoTexto: "", origem: "" } : { via: v });
  const setEntrada = (i: number, patch: Partial<ComposicaoState["entradas"][number]>) =>
    set({ entradas: value.entradas.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
  const [maisDetalhes, setMaisDetalhes] = useState(false);
  // A refusal that lives inside the fold opens it: an error is never hidden behind a link.
  const erroNoFundo = !!(erros.sinal || erros.sinalVenc || erros.sinalData || Object.values(erros.entradas ?? {}).some(Boolean) || Object.values(erros.entradasData ?? {}).some(Boolean) || erros.saldo);
  const detalhesAbertos = !guiado || maisDetalhes || erroNoFundo || !!extraDetalhesAberto || comSinal || comFgts || comParcelas;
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
          <Escolhas id={`${id}-origem`} legenda="Como o financiamento será feito" value={value.origem} onChange={(v) => set({ origem: v })} opcoes={catalogo.origens_financiamento} erro={erros.origem} />
        </div>
      ) : null}

      {guiado && !detalhesAbertos ? (
        <div><Mais onClick={() => setMaisDetalhes(true)}>Mais detalhes</Mais></div>
      ) : null}
      {detalhesAbertos ? <>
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
            <div className={SEED_GRANDE}><MoneyInput id={`${id}-fgts`} label="FGTS" value={value.fgts} onChange={(v) => set({ fgts: v })} /></div>
            <Tirar onClick={() => { setComFgts(false); set({ fgts: null }); }}>Tirar o FGTS</Tirar>
          </div>
        ) : <div><Mais onClick={() => setComFgts(true)}>Adicionar FGTS</Mais></div>}

        {comParcelas ? (
          <div className="w-full space-y-4">
            {value.entradas.map((en, i) => (
              <div key={i} className="space-y-4 border-l-2 border-border pl-4">
                <div className={SEED_GRANDE}>
                  <MoneyInput id={`${id}-ent-${i}`} label={`Parcela ${i + 1}`} value={en.valor} error={erros.entradas?.[i]} onChange={(v) => setEntrada(i, { valor: v })} />
                </div>
                <Escolha id={`${id}-ent-${i}-marco`} label={`Quando a parcela ${i + 1} é paga`} value={en.marco} onChange={(v) => setEntrada(i, { marco: v })} opcoes={marcos} />
                {en.marco === "data" ? (
                  <div className={SEED_GRANDE}><DateField id={`${id}-ent-${i}-data`} label={`Data da parcela ${i + 1}`} value={en.data} onChange={(v) => setEntrada(i, { data: v })} error={erros.entradasData?.[i]}
                    onValidityChange={(inv) => { if (datasInvalidas) datasInvalidas.current[`entrada:${i}`] = inv; }} /></div>
                ) : null}
                <Tirar onClick={() => {
                  // the parcels after this one move up: their "invalid date" flags move with them
                  if (datasInvalidas) {
                    const f = datasInvalidas.current;
                    for (let j = i; j < value.entradas.length; j++) f[`entrada:${j}`] = f[`entrada:${j + 1}`] ?? false;
                  }
                  const resto = value.entradas.filter((_, j) => j !== i);
                  if (!resto.length) setComParcelas(false);
                  set({ entradas: resto });
                }}>Tirar a parcela {i + 1}</Tirar>
              </div>
            ))}
            <Mais onClick={() => set({ entradas: [...value.entradas, { valor: null, marco: marcos[0]?.valor ?? "", data: "" }] })}>Adicionar outra parcela</Mais>
          </div>
        ) : <div><Mais onClick={() => { setComParcelas(true); set({ entradas: [{ valor: null, marco: marcos[0]?.valor ?? "", data: "" }] }); }}>Adicionar parcela</Mais></div>}
      </div>

      <div role="status" data-testid="saldo" className={cx("flex flex-wrap items-baseline gap-x-6 gap-y-1 rounded-lg border px-4 py-3 text-base", saldo < 0 ? "border-destructive bg-destructive/10" : "border-border bg-muted/40")}>
        <span><span className="text-muted-foreground">Total </span><strong className="tabular-nums">{value.valor == null ? "—" : brl(value.valor)}</strong></span>
        {(value.sinal ?? 0) > 0 ? <span><span className="text-muted-foreground">Sinal </span><strong className="tabular-nums">{brl(value.sinal)}</strong></span> : null}
        {(value.fgts ?? 0) > 0 ? <span><span className="text-muted-foreground">FGTS </span><strong className="tabular-nums">{brl(value.fgts)}</strong></span> : null}
        <span className="font-medium">{fin ? "Saldo que o banco financia" : value.via ? "Saldo a pagar na escritura" : "Saldo"}: {value.valor == null ? "—" : <strong className="tabular-nums">{brl(Math.max(0, saldo))}</strong>}</span>
      </div>
      {erros.saldo ? <p role="alert" className="text-base font-medium">{erros.saldo}</p> : null}
      {extraDetalhes}
      </> : null}
      </div>
    </div>
  );
}
