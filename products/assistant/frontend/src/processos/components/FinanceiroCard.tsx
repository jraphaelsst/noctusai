/**
 * Financeiro (Dono only, D30/D36): the owner's commission per deal. Commission of the sale as R$ OR % (the other is derived
 * from the closing value), the bank commission typed per deal, optional "outros custos". The tax on the NF uses the ONE
 * monthly rate the Dono sets for the whole org (set once at the start of the month; it re-prices every open deal), so the
 * rate has its own small form here. The NET shown while typing is a preview; the server derives the official one
 * (`liquido_centavos` is never sent). Mounted only for the Dono; any other caller gets 403 and sees nothing.
 */
import { useEffect, useState } from "react";
import { MoneyInput } from "@noctusai/lib/inputs";

import { brl, fData } from "../format";
import { falhaDoUsuario, toProcessoError } from "../errors";
import { useAliquota, useEquipe, useFinanceiro, useKeyFor, usePutAliquota, usePutFinanceiro } from "../hooks";
import { Alerta, Btn, Card, Field, INPUT, Meta } from "./ui";
import { SEED_GRANDE } from "./ComposicaoForm";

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
  // Who saved it: `atualizado_por` is a user id; the name comes from the team list (this card only exists for the dono, who may read it).
  const equipe = useEquipe(true);
  const quem = equipe.data?.find((m) => m.user_id === f?.atualizado_por)?.nome;

  const [modo, setModo] = useState<"valor" | "pct">("valor");
  const [cv, setCv] = useState<number | null>(null);
  const [cvPct, setCvPct] = useState("");
  const [cf, setCf] = useState<number | null>(null);
  const [outros, setOutros] = useState<number | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);

  useEffect(() => {
    if (!f) return;
    setCv(f.comissao_venda.valor_centavos);
    setCvPct(textoDeBps(f.comissao_venda.pct_bps));
    if (f.comissao_venda.pct_bps != null) setModo("pct");
    setCf(f.comissao_financiamento.valor_centavos);
    setOutros(f.outros_custos_centavos);
  }, [f]);

  if (q.showSkeleton) return <Card as="div" aria-busy="true"><p>Carregando o financeiro…</p></Card>;
  if (q.isError && !f) {
    return toProcessoError(q.error).status === 403 ? null : <Card as="div"><Alerta>Não consegui carregar o financeiro. Atualize a página e tente de novo.</Alerta></Card>;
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
    setOk(null);
    put.mutate({ body, key: keyFor(body) }, { onSuccess: () => setOk("Financeiro salvo."), onError: (err) => setErro(falhaDoUsuario(err)?.mensagem ?? "Não foi possível salvar.") });
  };

  return (
    <>
      <Card as="form" aria-labelledby="fin-h" onSubmit={salvar} noValidate>
        <h2 id="fin-h" className="text-xl font-semibold">Comissão deste negócio</h2>
        <fieldset className="space-y-2">
          <legend className="text-lg font-semibold">Comissão da venda</legend>
          <div className="flex gap-4">
            {([["valor", "Em reais"], ["pct", "Em percentual"]] as const).map(([k, l]) => (
              <label key={k} className="flex min-h-12 items-center gap-3 text-lg"><input type="radio" name="fin-modo" className="h-6 w-6" checked={modo === k} onChange={() => setModo(k)} />{l}</label>
            ))}
          </div>
          {modo === "valor" ? (
            <div className={SEED_GRANDE}><MoneyInput id="fin-cv" label="Valor da comissão da venda" value={cv} onChange={setCv} /></div>
          ) : (
            <Field id="fin-cv-pct" label="Percentual da comissão (%)" hint={baseCentavos ? `Sobre ${brl(baseCentavos)} = ${brl(comissaoVenda)}` : "Sem valor fechado para calcular."}>
              <input id="fin-cv-pct" inputMode="decimal" className={INPUT} value={cvPct} onChange={(e) => setCvPct(e.target.value)} placeholder="Ex.: 5,00" />
            </Field>
          )}
        </fieldset>
        <div className={SEED_GRANDE}><MoneyInput id="fin-cf" label="Comissão do banco (financiamento)" value={cf} onChange={setCf} hint="Digite o valor deste negócio." /></div>
        <div className={SEED_GRANDE}><MoneyInput id="fin-outros" label="Outros custos (se houver)" value={outros} onChange={setOutros} /></div>
        <p data-testid="liquido">
          Líquido {f?.atualizado_em ? "" : "previsto "}<b>{brl(liquido)}</b>{" "}
          <span className="block text-base text-foreground/80">
            ({aliqBps != null ? `imposto da NF ${textoDeBps(aliqBps)}%${f?.aliquota_nf.fonte === "congelada" ? ", fixado na emissão da nota" : ""}` : "defina a alíquota do mês abaixo"}; o servidor confere ao salvar)
          </span>
        </p>
        {erro ? <Alerta>{erro}</Alerta> : null}
        {ok ? <p role="status" className="text-lg font-medium">{ok}</p> : null}
        <Meta>{f?.atualizado_em ? `Atualizado${quem ? ` por ${quem}` : ""} em ${fData(f.atualizado_em)}.` : "Ainda sem lançamento neste processo."}</Meta>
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
  const [okA, setOkA] = useState<string | null>(null);
  const atual = textoDeBps(q.data?.aliquota_bps);
  const valor = txt ?? atual;
  return (
    <Card as="form" aria-labelledby="aliq-h" noValidate onSubmit={(e: React.FormEvent) => {
      e.preventDefault();
      const bps = bpsDeTexto(valor);
      if (bps == null) return setErro("Informe a alíquota do mês (por exemplo 6,00).");
      setErro(null);
      put.mutate({ bps, key: keyFor({ aliquota: bps }) }, { onSuccess: () => { setTxt(null); setOkA("Alíquota do mês salva. Os valores líquidos foram recalculados."); }, onError: (err) => setErro(falhaDoUsuario(err)?.mensagem ?? "Não foi possível salvar.") });
    }}>
      <h2 id="aliq-h" className="text-xl font-semibold">Alíquota do imposto do mês</h2>
      <Field id="aliq-mes" label="Alíquota (%)" hint="Vale para todos os negócios em aberto. A de cada negócio fica fixa quando a nota fiscal é emitida.">
        <input id="aliq-mes" inputMode="decimal" className={INPUT + " sm:w-40"} value={valor} onChange={(e) => setTxt(e.target.value)} placeholder="Ex.: 6,00" />
      </Field>
      {erro ? <Alerta>{erro}</Alerta> : null}
      {okA ? <p role="status" className="text-lg font-medium">{okA}</p> : null}
      <Btn type="submit" variant="outline" busy={put.isPending} disabled={valor === atual}>Salvar alíquota</Btn>
    </Card>
  );
}
