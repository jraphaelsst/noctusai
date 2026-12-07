/**
 * "Negociação": the rounds as a conversation (oldest first: the buyer's offers on the left, the seller's asks on the right, in tinted
 * bubbles), the answers under it, and on the right how far apart the two sides are, as two bars. The answers are the server's steps:
 * accept is the primary, the two counters are ONE button ("Fazer contraproposta") that asks who is making it only when both are
 * possible, and "Recusar" sits beside them.
 */
import { useState } from "react";

import { brl, fData } from "../../format";
import type { Passo } from "../../types";
import { PassoBotao } from "../Passos";
import { Btn, Meta, cx } from "../ui";
import { propsDoPasso, type PassoCtx } from "./Cabecalho";
import type { Caso } from "./modelo";

const reais = (c: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(c / 100);
const dia = (iso: string) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? "—" : new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", day: "2-digit", month: "2-digit" }).format(d); };

/** The two counters (seller's and buyer's) are one button; when both exist it asks "em nome de quem?" first. */
function Contrapropostas({ passos, caso, ctx }: { passos: Passo[]; caso: Caso; ctx: PassoCtx }) {
  const [escolhendo, setEscolhendo] = useState(false);
  if (passos.length === 0) return null;
  if (passos.length === 1) return <PassoBotao passo={passos[0]!} prefixo={`n-${passos[0]!.comando}`} {...propsDoPasso(caso, ctx)} />;
  return (
    <div className="space-y-2">
      <Btn type="button" variant="outline" aria-expanded={escolhendo} onClick={() => setEscolhendo((x) => !x)}>Fazer contraproposta</Btn>
      <div hidden={!escolhendo} className="proc-fade space-y-2 rounded-xl border border-border bg-muted p-3 [&_button]:w-full">
        <p className="text-sm text-muted-foreground">Em nome de quem?</p>
        {passos.map((p) => <PassoBotao key={p.comando} passo={p} prefixo={`n-${p.comando}`} {...propsDoPasso(caso, ctx)} />)}
      </div>
    </div>
  );
}

/** The server's answers to the case in one row: the main one filled, the two counters as one button, anything else beside them. */
export function Respostas({ passos, caso, ctx, className }: { passos: Passo[]; caso: Caso; ctx: PassoCtx; className?: string }) {
  const comPrincipal = passos.find((p) => p.tipo === "principal") ?? null;
  const contras = passos.filter((p) => p !== comPrincipal && p.comando.startsWith("contraproposta_"));
  const resto = passos.filter((p) => p !== comPrincipal && !contras.includes(p));
  return (
    <div className={cx("flex flex-wrap items-start gap-x-3 gap-y-3 max-[600px]:flex-col max-[600px]:items-stretch [&_button]:max-[600px]:w-full", className)} data-testid="respostas">
      {comPrincipal ? <PassoBotao key={comPrincipal.comando} passo={comPrincipal} prefixo={`n-${comPrincipal.comando}`} destaque {...propsDoPasso(caso, ctx)} /> : null}
      <Contrapropostas passos={contras} caso={caso} ctx={ctx} />
      {resto.map((p) => <PassoBotao key={p.comando} passo={p} prefixo={`n-${p.comando}`} {...propsDoPasso(caso, ctx)} />)}
    </div>
  );
}

export function Negociacao({ caso, passos, ctx }: { caso: Caso; passos: Passo[]; ctx: PassoCtx }) {
  const [todas, setTodas] = useState(false);
  const cronologica = [...caso.rodadas].sort((a, b) => a.n - b.n);
  const VISIVEIS = 8;
  const vistas = todas || cronologica.length <= VISIVEIS ? cronologica : cronologica.slice(-VISIVEIS);
  const novas = [...cronologica].reverse();
  const anteriorDe = (r: { n: number }) => { const i = cronologica.findIndex((x) => x.n === r.n); return i > 0 ? cronologica[i - 1] : undefined; };
  /** A round that changes the bank of the one before it says so, so the change is seen between rounds. */
  const mudouBanco = (r: { n: number; banco: string | null }) => { const a = anteriorDe(r); return !!a && (a.banco ?? null) !== (r.banco ?? null); };
  const ultimaComprador = novas.find((r) => r.lado === "comprador" && r.valor != null)?.valor ?? null;
  const ultimaVendedor = novas.find((r) => r.lado === "vendedor" && r.valor != null)?.valor ?? caso.valorTabela;
  const aberta = !caso.fechado && caso.fase === "proposta";
  const lado = ultimaComprador != null && ultimaVendedor != null ? Math.abs(ultimaVendedor - ultimaComprador) : null;
  const maior = Math.max(ultimaComprador ?? 0, ultimaVendedor ?? 0, 1);
  const titulo = aberta ? (lado ? `Faltam ${reais(lado)} para fechar` : "Os valores são iguais") : caso.fechado && caso.statusCodigo !== "concluida" ? "Não virou venda" : `Fechado em ${caso.valor != null ? reais(caso.valor) : "—"}`;
  return (
    <div className="grid items-start gap-6 [grid-template-columns:minmax(0,1.7fr)_minmax(0,1fr)] max-[860px]:grid-cols-1">
      <div>
        {caso.rodadas.length === 0 ? <Meta>Ainda não houve rodadas.</Meta> : (
          <div className="grid max-w-[640px] gap-2.5" data-testid="rodadas">
            {cronologica.length > vistas.length ? (
              <button type="button" onClick={() => setTodas(true)} className="justify-self-start text-[15px] font-semibold text-[hsl(var(--pv-link))] underline">Ver as {cronologica.length - vistas.length} rodadas anteriores</button>
            ) : null}
            {vistas.map((r) => (
              <div key={r.n} className={cx("max-w-[78%] rounded-2xl px-[15px] py-[11px]", r.lado === "vendedor" ? "justify-self-end bg-primary/[0.13]" : "justify-self-start bg-muted")}>
                <span className="block text-sm text-muted-foreground">{r.lado === "comprador" ? "Comprador ofereceu" : "Vendedor pediu"}, {dia(r.quando)}</span>
                <b className="block text-[19px] font-semibold tabular-nums">{r.valor != null ? reais(r.valor) : "—"}</b>
                {r.banco || mudouBanco(r) ? <span className="block text-sm text-muted-foreground" data-testid="rodada-banco">Agente financeiro: {r.banco ?? "nenhum (à vista)"}{mudouBanco(r) ? ` (antes: ${anteriorDe(r)?.banco ?? "à vista"})` : ""}</span> : null}
              </div>
            ))}
            {todas && cronologica.length > VISIVEIS ? <button type="button" onClick={() => setTodas(false)} className="justify-self-start text-[15px] font-semibold text-[hsl(var(--pv-link))] underline">Mostrar só as mais recentes</button> : null}
          </div>
        )}
        {passos.length ? <Respostas passos={passos} caso={caso} ctx={ctx} className="mt-5" /> : null}
      </div>

      <div className="pv-sombra rounded-2xl border border-border p-5 max-[600px]:p-4">
        <h2 className="mb-3 text-lg font-semibold" data-testid="valor-atual">{titulo}</h2>
        {caso.validade && aberta ? <Meta className="mb-2">A proposta vale até {fData(caso.validade)}.</Meta> : null}
        {([["Vendedor", ultimaVendedor, "hsl(var(--primary))"], ["Comprador", ultimaComprador, "#8fa3c7"]] as const).map(([nome, v, cor]) => (
          <div key={nome} className="mt-3">
            <div className="flex justify-between gap-4 pb-1"><span className="text-muted-foreground">{nome}</span><span className="font-semibold">{v != null ? reais(v) : "—"}</span></div>
            <i className="proc-barra block h-3.5 rounded-[7px]" style={{ background: cor, width: `${v != null ? (v / maior) * 100 : 0}%` }} />
          </div>
        ))}
      </div>
    </div>
  );
}
