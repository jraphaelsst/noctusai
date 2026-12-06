/**
 * Financeiro (Dono only, D30/D36): the owner's commission per deal. Commission of the sale as R$ OR % (the other is derived
 * from the closing value), the bank commission typed per deal, the monthly tax rate (set at the start of the month; it
 * recalculates the net), optional "outros custos". The NET shown is a live preview; the server derives the official one
 * (`liquido_centavos` is never sent). Mounted only for the Dono; any other caller gets 403 and sees nothing.
 */
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { MoneyInput } from "@noctusai/lib/inputs";

import { brl } from "@/processos/format";
import { toastErro, toProcessoError } from "@/processos/errors";
import { useFinanceiro, useKeyFor, usePutFinanceiro } from "@/processos/hooks";
import { Btn, Card, Field, INPUT, Meta } from "@/processos/components/ui";

const ALIQUOTA_KEY = "processos.aliquota_bps";
const bpsDeTexto = (t: string): number | null => {
  const n = Number(t.replace(/\./g, "").replace(",", "."));
  return t.trim() && Number.isFinite(n) && n >= 0 && n <= 100 ? Math.round(n * 100) : null;
};
const textoDeBps = (bps: number | null | undefined): string => (bps == null ? "" : (bps / 100).toFixed(2).replace(".", ","));

export default function FinanceiroCard({ processoId, baseCentavos }: { processoId: string; baseCentavos: number | null }) {
  const q = useFinanceiro(processoId, true);
  const put = usePutFinanceiro(processoId);
  const keyFor = useKeyFor();
  const nenhum = q.isError && !q.data && (toProcessoError(q.error).status === 404 || toProcessoError(q.error).code === "financeiro_nao_encontrado");
  const f = q.data;

  const [modo, setModo] = useState<"valor" | "pct">("valor");
  const [cv, setCv] = useState<number | null>(null);
  const [cvPct, setCvPct] = useState("");
  const [cf, setCf] = useState<number | null>(null);
  const [aliq, setAliq] = useState(() => (typeof localStorage !== "undefined" ? textoDeBps(Number(localStorage.getItem(ALIQUOTA_KEY)) || null) : ""));
  const [outros, setOutros] = useState<number | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    if (!f) return;
    setCv(f.comissao_venda.valor_centavos);
    setCvPct(textoDeBps(f.comissao_venda.pct_bps));
    setCf(f.comissao_financiamento.valor_centavos);
    if (f.imposto_comissao_venda.pct_bps != null) setAliq(textoDeBps(f.imposto_comissao_venda.pct_bps));
    setOutros(f.outros_custos?.valor_centavos ?? null);
  }, [f]);

  if (q.showSkeleton) return <Card as="div" aria-busy="true"><p className="text-sm text-muted-foreground">Carregando o financeiro…</p></Card>;
  if (q.isError && !nenhum) {
    const e = toProcessoError(q.error);
    return e.status === 403 ? null : <Card as="div"><p role="alert" className="text-sm text-destructive">Não foi possível carregar o financeiro. Tente de novo em instantes.</p></Card>;
  }

  const pctBps = bpsDeTexto(cvPct);
  const comissaoVenda = modo === "pct" ? (baseCentavos != null && pctBps != null ? Math.round((baseCentavos * pctBps) / 10000) : null) : cv;
  const aliqBps = bpsDeTexto(aliq);
  const imposto = comissaoVenda != null && aliqBps != null ? Math.round((comissaoVenda * aliqBps) / 10000) : null;
  const liquido = (comissaoVenda ?? 0) + (cf ?? 0) - (imposto ?? 0) - (outros ?? 0);

  const salvar = (e: React.FormEvent) => {
    e.preventDefault();
    if (comissaoVenda == null) return setErro(modo === "pct" ? "Informe o percentual da comissão (e confira o valor fechado)." : "Informe o valor da comissão da venda.");
    if (aliqBps == null) return setErro("Informe a alíquota do imposto deste mês (por exemplo 6,00).");
    setErro(null);
    const pctVenda = baseCentavos ? Math.round((comissaoVenda * 10000) / baseCentavos) : null;
    const body: Record<string, unknown> = {
      expected_version: f?.versao_financeiro ?? 0,
      comissao_venda: { valor_centavos: comissaoVenda, pct_bps: modo === "pct" ? pctBps : pctVenda },
      comissao_financiamento: { valor_centavos: cf ?? 0 },
      imposto_comissao_venda: { valor_centavos: imposto ?? 0, pct_bps: aliqBps },
      ...(outros ? { outros_custos: { valor_centavos: outros } } : {}),
    };
    put.mutate({ body, key: keyFor(body) }, {
      onSuccess: () => {
        try { localStorage.setItem(ALIQUOTA_KEY, String(aliqBps)); } catch { /* a convenience default only */ }
        toast.success("Financeiro salvo.");
      },
      onError: (err) => toastErro(err),
    });
  };

  return (
    <Card as="form" aria-labelledby="fin-h" onSubmit={salvar} noValidate>
      <h2 id="fin-h" className="text-base font-semibold">Financeiro <span className="text-xs font-normal text-muted-foreground">— só você vê</span></h2>
      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">Comissão da venda</legend>
        <div className="flex gap-4">
          {([["valor", "Em reais"], ["pct", "Em percentual"]] as const).map(([k, l]) => (
            <label key={k} className="flex min-h-11 items-center gap-2 text-sm"><input type="radio" name="fin-modo" className="h-4 w-4" checked={modo === k} onChange={() => setModo(k)} />{l}</label>
          ))}
        </div>
        {modo === "valor" ? (
          <MoneyInput id="fin-cv" label="Valor da comissão da venda" value={cv} onChange={setCv} />
        ) : (
          <Field id="fin-cv-pct" label="Percentual da comissão (%)" hint={baseCentavos ? `Sobre ${brl(baseCentavos)} = ${brl(comissaoVenda)}` : "Sem valor fechado para calcular."}>
            <input id="fin-cv-pct" inputMode="decimal" className={INPUT} value={cvPct} onChange={(e) => setCvPct(e.target.value)} placeholder="Ex.: 5,00" />
          </Field>
        )}
      </fieldset>
      <MoneyInput id="fin-cf" label="Comissão do banco (financiamento)" value={cf} onChange={setCf} hint="Digite o valor deste negócio." />
      <Field id="fin-aliq" label="Alíquota do imposto do mês (%)" hint={`Você define no início do mês; recalcula o líquido.${imposto != null ? ` Imposto: ${brl(imposto)}.` : ""}`}>
        <input id="fin-aliq" inputMode="decimal" className={INPUT} value={aliq} onChange={(e) => setAliq(e.target.value)} placeholder="Ex.: 6,00" />
      </Field>
      <MoneyInput id="fin-outros" label="Outros custos (opcional)" value={outros} onChange={setOutros} />
      <p className="text-sm" data-testid="liquido">Líquido {f ? "" : "previsto "}<b>{brl(liquido)}</b> <span className="text-xs text-muted-foreground">(conferido pelo servidor ao salvar)</span></p>
      {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
      {f?.atualizado_em ? <Meta>Atualizado por {f.atualizado_por}.</Meta> : <Meta>Ainda sem lançamento neste processo.</Meta>}
      <Btn type="submit" variant="primary" busy={put.isPending}>Salvar financeiro</Btn>
    </Card>
  );
}
