/**
 * Structured payment conditions (D22/D23/D29): valor proposto = sinal + entradas + FGTS + saldo, all integer centavos, with a
 * LIVE sum check (the same rule the server enforces: 422 `composicao_nao_confere`). No entrada may fall after the financing
 * contract signing (the marcos offered stop at it; a `data` entrada is checked by the server against the scheduled date).
 */
import { Plus, Trash2 } from "lucide-react";
import { DateField, MoneyInput } from "@noctusai/lib/inputs";

import { brl } from "../format";
import type { Composicao, EntradaMarco, SinalVencimento } from "../types";
import { Btn, Card, Field, INPUT, Meta, cx } from "./ui";

export interface ComposicaoState {
  valor: number | null;
  sinal: number | null;
  sinalVenc: SinalVencimento;
  sinalData: string;
  entradas: { valor: number | null; marco: EntradaMarco; data: string }[];
  fgts: number | null;
  saldo: number | null;
  via: "financiamento_bancario" | "escritura";
  banco: string;
  bancoTexto: string;
  origem: string;
}

export const composicaoVazia = (): ComposicaoState => ({
  valor: null, sinal: null, sinalVenc: "ate_24h", sinalData: "", entradas: [], fgts: null, saldo: null,
  via: "financiamento_bancario", banco: "", bancoTexto: "", origem: "",
});

export const BANCOS: [string, string][] = [
  ["itau", "Itaú"], ["bradesco", "Bradesco"], ["santander", "Santander"], ["caixa", "Caixa"], ["banco_do_brasil", "Banco do Brasil"],
  ["c6", "C6"], ["inter", "Inter"], ["outro", "Outro"],
];
const SINAL_VENC: [SinalVencimento, string][] = [["na_assinatura", "Na assinatura"], ["ate_24h", "Em até 24 h"], ["ate_48h", "Em até 48 h"], ["data", "Em uma data"]];
const MARCOS: [EntradaMarco, string][] = [
  ["na_assinatura", "Na assinatura"], ["entrega_certidoes_vendedores", "Na entrega das certidões dos vendedores"],
  ["assinatura_contrato_financiamento", "Na assinatura do contrato de financiamento"], ["data", "Em uma data"],
];

export const somaDe = (s: ComposicaoState): number =>
  (s.sinal ?? 0) + s.entradas.reduce((a, e) => a + (e.valor ?? 0), 0) + (s.fgts ?? 0) + (s.saldo ?? 0);

export type ErrosComposicao = Partial<Record<"valor" | "sinal" | "saldo" | "banco" | "bancoTexto" | "origem" | "sinalData" | "soma", string>> & { entradas?: Record<number, string> };

export function validarComposicao(s: ComposicaoState): ErrosComposicao {
  const e: ErrosComposicao = {};
  if (!s.valor || s.valor <= 0) e.valor = "Informe o valor proposto.";
  if (s.sinal == null) e.sinal = "Informe o valor do sinal (pode ser R$ 0,00 se não houver).";
  if (s.sinalVenc === "data" && !s.sinalData) e.sinalData = "Informe a data do sinal.";
  s.entradas.forEach((en, i) => {
    if (en.valor == null) (e.entradas ??= {})[i] = "Informe o valor da entrada.";
    else if (en.marco === "data" && !en.data) (e.entradas ??= {})[i] = "Informe a data da entrada.";
  });
  if (s.saldo == null) e.saldo = "Informe o saldo (R$ 0,00 se não houver).";
  if (s.via === "financiamento_bancario") {
    if (!s.banco) e.banco = "Escolha o banco.";
    if (s.banco === "outro" && !s.bancoTexto.trim()) e.bancoTexto = "Diga qual banco.";
    if (!s.origem) e.origem = "Diga se o financiamento já está aprovado ou se será feito com a ONE.";
  }
  if (s.valor && !e.sinal && !e.saldo && somaDe(s) !== s.valor) e.soma = "A soma não confere com o valor proposto.";
  return e;
}

export const temErros = (e: ErrosComposicao): boolean => Object.keys(e).length > 0;

export function toComposicao(s: ComposicaoState, valorTabela: number | null): Composicao {
  const fin = s.via === "financiamento_bancario";
  return {
    ...(valorTabela != null ? { valor_tabela_centavos: valorTabela } : {}),
    valor_proposto_centavos: s.valor ?? 0,
    sinal: { valor_centavos: s.sinal ?? 0, vencimento: s.sinalVenc, ...(s.sinalVenc === "data" ? { data: s.sinalData } : {}) },
    entradas: s.entradas.map((e) => ({ valor_centavos: e.valor ?? 0, marco: e.marco, ...(e.marco === "data" ? { data: e.data } : {}) })),
    fgts_centavos: s.fgts ?? 0,
    saldo: { valor_centavos: s.saldo ?? 0, via: s.via },
    ...(fin ? { banco: s.banco, ...(s.banco === "outro" ? { banco_texto: s.bancoTexto.trim() } : {}), origem_financiamento: s.origem as Composicao["origem_financiamento"] } : {}),
  };
}

/** The state of an existing composition (to prefill a counter-proposal from the last round). */
export function deComposicao(c: Composicao): ComposicaoState {
  return {
    valor: c.valor_proposto_centavos, sinal: c.sinal.valor_centavos, sinalVenc: c.sinal.vencimento, sinalData: c.sinal.data ?? "",
    entradas: c.entradas.map((e) => ({ valor: e.valor_centavos, marco: e.marco, data: e.data ?? "" })), fgts: c.fgts_centavos || null,
    saldo: c.saldo.valor_centavos, via: c.saldo.via, banco: c.banco ?? "", bancoTexto: c.banco_texto ?? "", origem: c.origem_financiamento ?? "",
  };
}

export function ComposicaoForm({ id, value, onChange, erros, valorTabela, travarVia }: {
  id: string;
  value: ComposicaoState;
  onChange: (next: ComposicaoState) => void;
  erros: ErrosComposicao;
  valorTabela?: number | null;
  /** Accepting a proposal fixes the modalidade (financiado/à vista) on the process: the toggle is hidden. */
  travarVia?: boolean;
}) {
  const set = (patch: Partial<ComposicaoState>) => onChange({ ...value, ...patch });
  const soma = somaDe(value);
  const dif = (value.valor ?? 0) - soma;
  const ok = value.valor != null && dif === 0;
  const fin = value.via === "financiamento_bancario";
  return (
    <div className="space-y-4">
      {valorTabela != null ? <MoneyInput id={`${id}-tabela`} label="Valor de tabela (do Vista)" value={valorTabela} onChange={() => {}} readOnly hint="Vem do Vista e não muda aqui." /> : null}
      <MoneyInput id={`${id}-valor`} label="Valor proposto" value={value.valor} onChange={(v) => set({ valor: v })} error={erros.valor} required />

      {!travarVia ? (
        <fieldset className="space-y-2">
          <legend className="text-sm font-medium">Como o saldo será pago</legend>
          <div className="flex flex-wrap gap-4">
            {([["financiamento_bancario", "Financiamento bancário"], ["escritura", "À vista (na escritura)"]] as const).map(([v, l]) => (
              <label key={v} className="flex min-h-11 items-center gap-2 text-sm">
                <input type="radio" name={`${id}-via`} checked={value.via === v} onChange={() => set({ via: v })} className="h-4 w-4" />
                {l}
              </label>
            ))}
          </div>
        </fieldset>
      ) : null}

      <Card as="div" className="bg-muted/30">
        <h3 className="text-sm font-semibold">Sinal</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <MoneyInput id={`${id}-sinal`} label="Valor do sinal" value={value.sinal} onChange={(v) => set({ sinal: v })} error={erros.sinal} />
          <Field id={`${id}-sinal-venc`} label="Vencimento do sinal">
            <select id={`${id}-sinal-venc`} className={INPUT} value={value.sinalVenc} onChange={(e) => set({ sinalVenc: e.target.value as SinalVencimento })}>
              {SINAL_VENC.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </Field>
          {value.sinalVenc === "data" ? <DateField id={`${id}-sinal-data`} label="Data do sinal" value={value.sinalData} onChange={(v) => set({ sinalData: v })} error={erros.sinalData} /> : null}
        </div>
      </Card>

      <Card as="div" className="bg-muted/30">
        <h3 className="text-sm font-semibold">Entradas</h3>
        {fin ? <Meta>Nenhuma entrada pode ficar para depois da assinatura do contrato de financiamento.</Meta> : null}
        {value.entradas.length === 0 ? <Meta>Sem entradas. Use “+ Entrada” se houver parcelas antes do saldo.</Meta> : null}
        {value.entradas.map((en, i) => (
          <div key={i} className="grid gap-3 rounded-md border border-border p-3 sm:grid-cols-2">
            <MoneyInput id={`${id}-ent-${i}`} label={`Entrada ${i + 1}`} value={en.valor} error={erros.entradas?.[i]}
              onChange={(v) => set({ entradas: value.entradas.map((x, j) => (j === i ? { ...x, valor: v } : x)) })} />
            <Field id={`${id}-ent-${i}-marco`} label={`Quando paga a entrada ${i + 1}`}>
              <select id={`${id}-ent-${i}-marco`} className={INPUT} value={en.marco}
                onChange={(e) => set({ entradas: value.entradas.map((x, j) => (j === i ? { ...x, marco: e.target.value as EntradaMarco } : x)) })}>
                {MARCOS.filter(([m]) => fin || m !== "assinatura_contrato_financiamento").map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </Field>
            {en.marco === "data" ? (
              <DateField id={`${id}-ent-${i}-data`} label={`Data da entrada ${i + 1}`} value={en.data}
                onChange={(v) => set({ entradas: value.entradas.map((x, j) => (j === i ? { ...x, data: v } : x)) })} />
            ) : null}
            <Btn type="button" variant="ghost" className="justify-self-start" onClick={() => set({ entradas: value.entradas.filter((_, j) => j !== i) })}>
              <Trash2 className="mr-2 h-4 w-4" aria-hidden="true" />Remover entrada {i + 1}
            </Btn>
          </div>
        ))}
        <Btn type="button" variant="outline" onClick={() => set({ entradas: [...value.entradas, { valor: null, marco: "na_assinatura", data: "" }] })}>
          <Plus className="mr-2 h-4 w-4" aria-hidden="true" />Entrada
        </Btn>
      </Card>

      <MoneyInput id={`${id}-fgts`} label="FGTS (se houver)" value={value.fgts} onChange={(v) => set({ fgts: v })} />
      <MoneyInput id={`${id}-saldo`} label={fin ? "Saldo financiado" : "Saldo na escritura"} value={value.saldo} onChange={(v) => set({ saldo: v })} error={erros.saldo} />

      {fin ? (
        <div className="grid gap-3 sm:grid-cols-2">
          <Field id={`${id}-banco`} label="Banco do financiamento">
            <select id={`${id}-banco`} className={INPUT} value={value.banco} aria-invalid={erros.banco ? true : undefined} onChange={(e) => set({ banco: e.target.value })}>
              <option value="">Escolha o banco</option>
              {BANCOS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
            {erros.banco ? <p role="alert" className="text-xs text-destructive">{erros.banco}</p> : null}
          </Field>
          {value.banco === "outro" ? (
            <Field id={`${id}-banco-texto`} label="Qual banco">
              <input id={`${id}-banco-texto`} className={INPUT} value={value.bancoTexto} onChange={(e) => set({ bancoTexto: e.target.value })} />
              {erros.bancoTexto ? <p role="alert" className="text-xs text-destructive">{erros.bancoTexto}</p> : null}
            </Field>
          ) : null}
          <Field id={`${id}-origem`} label="Origem do financiamento">
            <select id={`${id}-origem`} className={INPUT} value={value.origem} aria-invalid={erros.origem ? true : undefined} onChange={(e) => set({ origem: e.target.value })}>
              <option value="">Escolha</option>
              <option value="ja_aprovado_fora">Já aprovado fora da ONE</option>
              <option value="vai_fazer_com_a_one">Vai fazer com a ONE</option>
            </select>
            {erros.origem ? <p role="alert" className="text-xs text-destructive">{erros.origem}</p> : null}
          </Field>
        </div>
      ) : null}

      <p role="status" className={cx("rounded-md border p-3 text-sm", ok ? "border-green-600/40 bg-green-600/10 text-green-800 dark:text-green-300" : "border-amber-500/40 bg-amber-500/10")}>
        {value.valor == null
          ? "Informe o valor proposto para conferir a soma."
          : ok
            ? `A soma confere: ${brl(soma)}.`
            : dif > 0
              ? `Faltam ${brl(dif)} para fechar o valor proposto (soma atual ${brl(soma)}).`
              : `Passou ${brl(-dif)} do valor proposto (soma atual ${brl(soma)}).`}
        {!ok && value.valor != null && value.saldo != null && dif !== 0 ? (
          <Btn type="button" variant="ghost" size="sm" className="ml-2 min-h-11" onClick={() => set({ saldo: Math.max(0, (value.saldo ?? 0) + dif) })}>Ajustar o saldo</Btn>
        ) : null}
      </p>
      {erros.soma ? <p role="alert" className="text-sm text-destructive">{erros.soma}</p> : null}
    </div>
  );
}
