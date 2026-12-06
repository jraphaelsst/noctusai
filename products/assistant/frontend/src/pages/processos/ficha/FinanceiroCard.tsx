/**
 * Financeiro (Dono only, D30/D36): the owner's commission per deal. Commission of the sale as R$ OR % (the other is derived
 * from the closing value), the bank commission typed per deal, optional "outros custos". The tax on the NF uses the ONE
 * monthly rate the Dono sets for the whole org (set once at the start of the month; it re-prices every open deal), so the
 * rate has its own small form here. The NET shown while typing is a preview; the server derives the official one
 * (`liquido_centavos` is never sent). Mounted only for the Dono; any other caller gets 403 and sees nothing.
 */
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { MoneyInput } from "@noctusai/lib/inputs";

import { brl } from "@/processos/format";
import { toastErro, toProcessoError } from "@/processos/errors";
import { useAliquota, useFinanceiro, useKeyFor, usePutAliquota, usePutFinanceiro } from "@/processos/hooks";
import { Btn, Card, Field, INPUT, Meta } from "@/processos/components/ui";

const bpsDeTexto = (t: string): number | null => {
  const n = Number(t.replace(/\./g, "").replace(",", "."));
  return t.trim() && Number.isFinite(n) && n >= 0 && n <= 100 ? Math.round(n * 100) : null;
};
const textoDeBps = (bps: number | null | undefined): string => (bps == null ? "" : (bps / 100).toFixed(2).replace(".", ","));

export default function FinanceiroCard({ processoId, baseCentavos }: { processoId: string; baseCentavos: number | null }) {
  const q = useFinanceiro(processoId, true);
  const put = usePutFinanceiro(processoId);
  const keyFor = useKeyFor();
  const f = q.data;

  const [modo, setModo] = useState<"valor" | "pct">("valor");
  const [cv, setCv] = useState<number | null>(null);
  const [cvPct, setCvPct] = useState("");
  const [cf, setCf] = useState<number | null>(null);
  const [outros, setOutros] = useState<number | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    if (!f) return;
    setCv(f.comissao_venda.valor_centavos);
    setCvPct(textoDeBps(f.comissao_venda.pct_bps));
    if (f.comissao_venda.pct_bps != null) setModo("pct");
    setCf(f.comissao_financiamento.valor_centavos);
    setOutros(f.outros_custos_centavos);
  }, [f]);

  if (q.showSkeleton) return <Card as="div" aria-busy="true"><p className="text-sm text-muted-foreground">Carregando o financeiro…</p></Card>;
  if (q.isError && !f) {
    return toProcessoError(q.error).status === 403 ? null : <Card as="div"><p role="alert" className="text-sm text-destructive">Não foi possível carregar o financeiro. Tente de novo em instantes.</p></Card>;
  }

  const pctBps = bpsDeTexto(cvPct);
  const comissaoVenda = modo === "pct" ? (baseCentavos != null && pctBps != null ? Math.round((baseCentavos * pctBps) / 10000) : null) : cv;
  const aliqBps = f?.aliquota_nf.bps ?? null;
  const total = (comissaoVenda ?? 0) + (cf ?? 0);
  const imposto = aliqBps != null ? Math.round((total * aliqBps) / 10000) : 0;
  const liquido = total - imposto - (outros ?? 0);

  const salvar = (e: React.FormEvent) => {
    e.preventDefault();
    if (comissaoVenda == null) return setErro(modo === "pct" ? "Informe o percentual da comissão (e confira o valor fechado)." : "Informe o valor da comissão da venda.");
    setErro(null);
    const body: Record<string, unknown> = {
      expected_version: f?.versao_financeiro ?? 0,
      ...(modo === "pct" ? { comissao_venda_pct_bps: pctBps } : { comissao_venda_centavos: comissaoVenda }),
      comissao_financiamento_centavos: cf ?? 0,
      ...(outros ? { outros_custos_centavos: outros } : {}),
    };
    put.mutate({ body, key: keyFor(body) }, { onSuccess: () => toast.success("Financeiro salvo."), onError: (err) => toastErro(err) });
  };

  return (
    <>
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
        <MoneyInput id="fin-outros" label="Outros custos (opcional)" value={outros} onChange={setOutros} />
        <p className="text-sm" data-testid="liquido">
          Líquido {f?.atualizado_em ? "" : "previsto "}<b>{brl(liquido)}</b>{" "}
          <span className="text-xs text-muted-foreground">
            ({aliqBps != null ? `imposto da NF ${textoDeBps(aliqBps)}%${f?.aliquota_nf.fonte === "congelada" ? ", fixado na emissão da nota" : ""}` : "defina a alíquota do mês abaixo"}; o servidor confere ao salvar)
          </span>
        </p>
        {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
        <Meta>{f?.atualizado_em ? "Atualizado pelo Gilson." : "Ainda sem lançamento neste processo."}</Meta>
        <Btn type="submit" variant="primary" busy={put.isPending}>Salvar financeiro</Btn>
      </Card>
      <AliquotaDoMes />
    </>
  );
}

/** The ONE monthly rate (org-level): applies to every open deal's net at read time; a deal's own rate freezes when its NF is emitted. */
function AliquotaDoMes() {
  const q = useAliquota(true);
  const put = usePutAliquota();
  const keyFor = useKeyFor();
  const [txt, setTxt] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const atual = textoDeBps(q.data?.aliquota_bps);
  const valor = txt ?? atual;
  return (
    <Card as="form" aria-labelledby="aliq-h" noValidate onSubmit={(e: React.FormEvent) => {
      e.preventDefault();
      const bps = bpsDeTexto(valor);
      if (bps == null) return setErro("Informe a alíquota do mês (por exemplo 6,00).");
      setErro(null);
      put.mutate({ bps, key: keyFor({ aliquota: bps }) }, { onSuccess: () => { setTxt(null); toast.success("Alíquota do mês salva. Os líquidos foram recalculados."); }, onError: (err) => toastErro(err) });
    }}>
      <h2 id="aliq-h" className="text-base font-semibold">Alíquota do imposto do mês</h2>
      <Field id="aliq-mes" label="Alíquota (%)" hint="Vale para todos os negócios em aberto. A de cada negócio fica fixa quando a nota fiscal é emitida.">
        <input id="aliq-mes" inputMode="decimal" className={INPUT + " sm:w-40"} value={valor} onChange={(e) => setTxt(e.target.value)} placeholder="Ex.: 6,00" />
      </Field>
      {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
      <Btn type="submit" variant="outline" busy={put.isPending} disabled={valor === atual}>Salvar alíquota</Btn>
    </Card>
  );
}
