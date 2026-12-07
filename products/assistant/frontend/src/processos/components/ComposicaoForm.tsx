/**
 * Forma de pagamento (rev6): the user types the total, the down payment, the FGTS and (optionally) installments; the balance is
 * CALCULATED (total - sinal - entradas - FGTS) and shown, never typed -- so "the sum does not match" cannot happen by hand.
 * Every list of options (banks, installment milestones, down-payment due dates) comes from `GET /catalogo`. Money is integer
 * centavos. `valor_tabela_centavos` is never part of the body (the SW model refuses it).
 */
import type { MutableRefObject } from "react";
import { Plus, Trash2 } from "lucide-react";
import { DateField, MoneyInput } from "@noctusai/lib/inputs";

import { brl } from "../format";
import type { Catalogo, Composicao, Opcao } from "../types";
import { Btn, Field, INPUT, Meta, campoProps, cx } from "./ui";

/** The seed inputs ship 14 px labels and 12 px grey hints; this wrapper lifts them to the module's reading size. */
export const SEED_GRANDE =
  "[&_label]:text-lg [&_label]:font-semibold [&_p]:text-base [&_p]:text-foreground/80 [&_p[role=alert]]:font-medium [&_p[role=alert]]:text-foreground " +
  "[&_input]:h-12 [&_input]:border-2 [&_input]:border-foreground/50 [&_input]:text-lg [&_input]:placeholder:text-foreground/60 [&_input]:focus-visible:ring-4";

export interface ComposicaoState {
  valor: number | null;
  sinal: number | null;
  sinalVenc: string;
  sinalData: string;
  entradas: { valor: number | null; marco: string; data: string }[];
  fgts: number | null;
  via: "financiamento_bancario" | "escritura";
  banco: string;
  bancoTexto: string;
  origem: string;
}

export const composicaoVazia = (): ComposicaoState => ({
  valor: null, sinal: null, sinalVenc: "", sinalData: "", entradas: [], fgts: null, via: "financiamento_bancario", banco: "", bancoTexto: "", origem: "",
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
  if (!s.sinalVenc) e.sinalVenc = "Escolha quando o sinal será pago.";
  if (s.sinalVenc === "data") {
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
    sinal: { valor_centavos: s.sinal ?? 0, vencimento: s.sinalVenc, ...(s.sinalVenc === "data" ? { data: s.sinalData } : {}) },
    entradas: s.entradas.map((e) => ({ valor_centavos: e.valor ?? 0, marco: e.marco, ...(e.marco === "data" ? { data: e.data } : {}) })),
    fgts_centavos: s.fgts ?? 0,
    saldo: { valor_centavos: Math.max(0, saldoDe(s)), via: s.via },
    ...(fin ? { banco: s.banco, ...(s.banco === "outro" ? { banco_texto: s.bancoTexto.trim() } : {}), origem_financiamento: s.origem } : {}),
  };
}

/** The state of an existing composition (to prefill a counter-proposal or an acceptance from the last round). */
export function deComposicao(c: Composicao): ComposicaoState {
  return {
    valor: c.valor_proposto_centavos, sinal: c.sinal.valor_centavos || null, sinalVenc: c.sinal.vencimento, sinalData: c.sinal.data ?? "",
    entradas: c.entradas.map((e) => ({ valor: e.valor_centavos, marco: e.marco, data: e.data ?? "" })), fgts: c.fgts_centavos || null,
    via: c.saldo.via, banco: c.banco ?? "", bancoTexto: c.banco_texto ?? "", origem: c.origem_financiamento ?? "",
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

export function ComposicaoForm({ id, value, onChange, erros, catalogo, travarVia, datasInvalidas }: {
  id: string;
  /** Filled by the date fields (see `DatasInvalidas`); pass the SAME ref to `validarComposicao` at submit. */
  datasInvalidas?: DatasInvalidasRef;
  value: ComposicaoState;
  onChange: (next: ComposicaoState) => void;
  erros: ErrosComposicao;
  catalogo: Catalogo;
  /** Accepting a proposal fixes how it is paid: the choice is hidden. */
  travarVia?: boolean;
}) {
  const set = (patch: Partial<ComposicaoState>) => onChange({ ...value, ...patch });
  const fin = value.via === "financiamento_bancario";
  const saldo = saldoDe(value);
  const marcos = catalogo.marcos_da_entrada.filter((m) => fin || !m.valor.includes("financiamento"));
  const setEntrada = (i: number, patch: Partial<ComposicaoState["entradas"][number]>) =>
    set({ entradas: value.entradas.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
  return (
    <div className="space-y-5">
      <div className={SEED_GRANDE}>
        <MoneyInput id={`${id}-valor`} label="Valor total da proposta" value={value.valor} onChange={(v) => set({ valor: v })} error={erros.valor} />
      </div>

      {!travarVia ? (
        <fieldset className="space-y-2">
          <legend className="text-lg font-semibold">Forma de pagamento</legend>
          <div className="flex flex-wrap gap-x-8">
            {([["financiamento_bancario", "Financiamento no banco"], ["escritura", "À vista"]] as const).map(([v, l]) => (
              <label key={v} className="flex min-h-12 items-center gap-3 text-lg">
                <input type="radio" name={`${id}-via`} checked={value.via === v} onChange={() => set({ via: v })} className="h-6 w-6" />
                {l}
              </label>
            ))}
          </div>
        </fieldset>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2">
        <div className={SEED_GRANDE}>
          <MoneyInput id={`${id}-sinal`} label="Sinal" value={value.sinal} onChange={(v) => set({ sinal: v })} error={erros.sinal} hint="Deixe vazio se não houver sinal." />
        </div>
        <Escolha id={`${id}-sinal-venc`} label="Quando o sinal é pago" value={value.sinalVenc} onChange={(v) => set({ sinalVenc: v })} opcoes={catalogo.sinal_vencimentos} erro={erros.sinalVenc} />
        {value.sinalVenc === "data" ? (
          <div className={SEED_GRANDE}><DateField id={`${id}-sinal-data`} label="Data do sinal" value={value.sinalData} onChange={(v) => set({ sinalData: v })} error={erros.sinalData}
            onValidityChange={(inv) => { if (datasInvalidas) datasInvalidas.current.sinalData = inv; }} /></div>
        ) : null}
      </div>

      <div className={SEED_GRANDE}>
        <MoneyInput id={`${id}-fgts`} label="FGTS" value={value.fgts} onChange={(v) => set({ fgts: v })} hint="Deixe vazio se não houver." />
      </div>

      {fin ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <Escolha id={`${id}-banco`} label="Banco" value={value.banco} onChange={(v) => set({ banco: v })} opcoes={catalogo.bancos} erro={erros.banco} />
          {value.banco === "outro" ? (
            <Field id={`${id}-banco-texto`} label="Qual banco" erro={erros.bancoTexto}>
              <input {...campoProps(`${id}-banco-texto`, erros.bancoTexto)} className={INPUT} value={value.bancoTexto} onChange={(e) => set({ bancoTexto: e.target.value })} />
            </Field>
          ) : null}
          <Escolha id={`${id}-origem`} label="Como o financiamento será feito" value={value.origem} onChange={(v) => set({ origem: v })} opcoes={catalogo.origens_financiamento} erro={erros.origem} />
        </div>
      ) : null}

      <details className="rounded-lg border-2 border-foreground/30 p-4" open={value.entradas.length > 0}>
        <summary className="min-h-12 cursor-pointer text-lg font-semibold py-2.5">Parcelas antes do saldo (se houver)</summary>
        <div className="mt-3 space-y-4">
          {value.entradas.map((en, i) => (
            <div key={i} className="grid gap-4 rounded-lg border border-border p-4 sm:grid-cols-2">
              <div className={SEED_GRANDE}>
                <MoneyInput id={`${id}-ent-${i}`} label={`Parcela ${i + 1}`} value={en.valor} error={erros.entradas?.[i]} onChange={(v) => setEntrada(i, { valor: v })} />
              </div>
              <Escolha id={`${id}-ent-${i}-marco`} label={`Quando a parcela ${i + 1} é paga`} value={en.marco} onChange={(v) => setEntrada(i, { marco: v })} opcoes={marcos} />
              {en.marco === "data" ? (
                <div className={SEED_GRANDE}><DateField id={`${id}-ent-${i}-data`} label={`Data da parcela ${i + 1}`} value={en.data} onChange={(v) => setEntrada(i, { data: v })} error={erros.entradasData?.[i]}
                  onValidityChange={(inv) => { if (datasInvalidas) datasInvalidas.current[`entrada:${i}`] = inv; }} /></div>
              ) : null}
              <Btn type="button" variant="outline" className="justify-self-start" onClick={() => {
                // the parcels after this one move up: their "invalid date" flags move with them
                if (datasInvalidas) {
                  const f = datasInvalidas.current;
                  for (let j = i; j < value.entradas.length; j++) f[`entrada:${j}`] = f[`entrada:${j + 1}`] ?? false;
                }
                set({ entradas: value.entradas.filter((_, j) => j !== i) });
              }}>
                <Trash2 className="mr-2 h-5 w-5" aria-hidden="true" />Tirar a parcela {i + 1}
              </Btn>
            </div>
          ))}
          <Btn type="button" variant="outline" onClick={() => set({ entradas: [...value.entradas, { valor: null, marco: marcos[0]?.valor ?? "", data: "" }] })}>
            <Plus className="mr-2 h-5 w-5" aria-hidden="true" />Adicionar parcela
          </Btn>
        </div>
      </details>

      <div role="status" data-testid="saldo" className={cx("rounded-lg border-2 p-4 text-lg", saldo < 0 ? "border-destructive bg-destructive/10" : "border-foreground/30 bg-muted/40")}>
        <span className="font-semibold">{fin ? "Saldo que o banco financia" : "Saldo a pagar na escritura"}: </span>
        {value.valor == null ? "—" : <strong>{brl(Math.max(0, saldo))}</strong>}
        <Meta className="mt-1">Calculado: total menos sinal, parcelas e FGTS.</Meta>
      </div>
      {erros.saldo ? <p role="alert" className="text-lg font-medium">{erros.saldo}</p> : null}
    </div>
  );
}
