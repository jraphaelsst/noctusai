/**
 * The proposal as numbered versions (D28): v1..vn with NO maximum, each immutable, plus "Todas" (the whole ladder in one list).
 * Staff act on the last round while `fase=proposta` (accept / counter-proposals / refuse / withdraw); the corretor registers the
 * counterparty's return from his Status. Every action is a contract command; the server's refreshed view lands in the cache.
 */
import { useMemo, useState } from "react";

import { BANCOS, ComposicaoForm, composicaoVazia, deComposicao, temErros, toComposicao, validarComposicao, type ComposicaoState, type ErrosComposicao } from "./ComposicaoForm";
import { brl, fData, fDataHora, vn } from "../format";
import { useRodar } from "../hooks";
import type { Composicao, ProcessoFicha, Rodada, RespostaRodada } from "../types";
import { Btn, Card, Chip, Field, Meta, Pill, TEXTAREA } from "./ui";

const LADO: Record<string, string> = { comprador: "Comprador", vendedor: "Vendedor", gilson: "Gilson" };
const VENC: Record<string, string> = { na_assinatura: "na assinatura", ate_24h: "em até 24 h", ate_48h: "em até 48 h", data: "em data marcada" };
const MARCO: Record<string, string> = {
  na_assinatura: "na assinatura", entrega_certidoes_vendedores: "na entrega das certidões dos vendedores",
  assinatura_contrato_financiamento: "na assinatura do contrato de financiamento", data: "em data marcada",
};
const RESPOSTA_TOM: Record<string, "ok" | "err" | "warn" | "muted"> = { aceita: "ok", recusada: "err", desistiu: "err", expirada: "warn", contraproposta: "muted" };

export function compTxt(c: Composicao): string {
  const parts = [`Sinal ${brl(c.sinal.valor_centavos)} (${VENC[c.sinal.vencimento]}${c.sinal.data ? ` ${fData(c.sinal.data)}` : ""})`];
  c.entradas.forEach((e, i) => parts.push(`Entrada ${i + 1} ${brl(e.valor_centavos)} (${MARCO[e.marco]}${e.data ? ` ${fData(e.data)}` : ""})`));
  if (c.fgts_centavos) parts.push(`FGTS ${brl(c.fgts_centavos)}`);
  const banco = c.banco ? (c.banco === "outro" ? c.banco_texto : BANCOS.find(([k]) => k === c.banco)?.[1]) : null;
  parts.push(`Saldo ${brl(c.saldo.valor_centavos)} ${c.saldo.via === "financiamento_bancario" ? `financiado${banco ? ` (${banco}` : ""}${c.origem_financiamento ? `${banco ? ", " : " ("}${c.origem_financiamento === "ja_aprovado_fora" ? "já aprovado fora" : "com a ONE"}` : ""}${banco || c.origem_financiamento ? ")" : ""}` : "na escritura"}`);
  return parts.join(" · ");
}

function RodadaDetalhe({ r, anterior, tabela }: { r: Rodada; anterior?: Rodada; tabela: number | null }) {
  const v = r.composicao.valor_proposto_centavos;
  const delta = anterior ? v - anterior.composicao.valor_proposto_centavos : null;
  const pct = tabela ? ((v - tabela) / tabela) * 100 : null;
  return (
    <div className="space-y-1 rounded-md border border-border p-3" data-testid="rodada-detalhe">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-lg font-semibold">{brl(v)}</span>
        <Chip tone={r.resposta ? RESPOSTA_TOM[r.resposta] : "info"}>{r.resposta ?? "aguardando resposta"}</Chip>
      </div>
      <Meta>{vn(r.rodada_n)} · <b>{LADO[r.lado]}</b> · {fDataHora(r.criado_em)} · registrou {r.criado_por.nome}</Meta>
      <Meta>
        {delta == null ? "primeira oferta" : `${delta >= 0 ? "+" : "−"}${brl(Math.abs(delta))} em relação à ${vn(r.rodada_n - 1)}`}
        {pct != null ? ` · ${pct >= 0 ? "+" : "−"}${Math.abs(pct).toFixed(1).replace(".", ",")}% da tabela` : ""}
      </Meta>
      <p className="text-sm">{compTxt(r.composicao)}</p>
      {r.validade ? <Meta>Validade: {fData(r.validade)}</Meta> : null}
    </div>
  );
}

type Acao = null | "aceitar" | "vendedor" | "comprador" | "recusar" | "desistir";

export function PropostaPanel({ ficha, podeAgir, ehCorretor }: { ficha: ProcessoFicha; podeAgir: boolean; ehCorretor?: boolean }) {
  const rodadas = ficha.proposta.rodadas;
  const N = rodadas.length;
  const [sel, setSel] = useState<number | "all">(N);
  const [acao, setAcao] = useState<Acao>(null);
  const atual = sel === "all" ? null : rodadas.find((r) => r.rodada_n === sel) ?? rodadas[N - 1];
  const ultima = rodadas[N - 1];
  const tabela = ficha.imovel.valor_tabela_centavos;
  const emNegociacao = ficha.fase === "proposta";

  const resumo = useMemo(() => {
    const rev = [...rodadas].reverse();
    return { c: rev.find((r) => r.lado === "comprador"), v: rev.find((r) => r.lado !== "comprador") };
  }, [rodadas]);

  return (
    <Card aria-labelledby="proposta-h">
      <div className="flex items-center justify-between gap-2">
        <h2 id="proposta-h" className="text-base font-semibold">Proposta</h2>
        <Chip>{N} {N === 1 ? "versão" : "versões"}</Chip>
      </div>
      <Meta>Cada ida e volta vira uma versão. Nada é apagado.</Meta>
      {!ehCorretor ? (
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
          <dt className="text-muted-foreground">Tabela (Vista)</dt><dd>{brl(tabela)}</dd>
          {resumo.c ? <><dt className="text-muted-foreground">Comprador ofereceu</dt><dd>{brl(resumo.c.composicao.valor_proposto_centavos)} <span className="text-xs text-muted-foreground">({vn(resumo.c.rodada_n)})</span></dd></> : null}
          {resumo.v ? <><dt className="text-muted-foreground">Vendedor pediu</dt><dd>{brl(resumo.v.composicao.valor_proposto_centavos)} <span className="text-xs text-muted-foreground">({vn(resumo.v.rodada_n)})</span></dd></> : null}
          {ficha.fase === "em_andamento" && ficha.valor_proposto_centavos ? <><dt className="text-muted-foreground">Fechado por</dt><dd><b>{brl(ficha.valor_proposto_centavos)}</b></dd></> : null}
        </dl>
      ) : null}
      {ficha.concorrentes.length ? (
        <p className="rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
          <b>{ficha.concorrentes.length > 1 ? `${ficha.concorrentes.length} outras propostas` : "Outra proposta"} neste imóvel:</b>{" "}
          {ficha.concorrentes.map((c) => `${brl(c.valor_proposto_centavos)} (${c.lado_atual})`).join(" · ")}
        </p>
      ) : null}

      {N === 0 ? <Meta>Nenhuma versão ainda.</Meta> : (
        <>
          <div role="group" aria-label="Versões da proposta" className="flex flex-wrap gap-2">
            {rodadas.map((r) => <Pill key={r.rodada_n} pressed={sel === r.rodada_n} onClick={() => setSel(r.rodada_n)}>{vn(r.rodada_n)}<span className="sr-only"> ({LADO[r.lado]})</span></Pill>)}
            {N > 1 ? <Pill pressed={sel === "all"} onClick={() => setSel("all")}>Todas</Pill> : null}
          </div>
          {sel === "all" ? (
            <ol className="space-y-2" data-testid="todas-versoes">
              {rodadas.map((r) => (
                <li key={r.rodada_n} className="rounded-md border border-border p-3 text-sm">
                  <b>{vn(r.rodada_n)}</b> · {fData(r.criado_em)} · {LADO[r.lado]} · <b>{brl(r.composicao.valor_proposto_centavos)}</b> · <Chip tone={r.resposta ? RESPOSTA_TOM[r.resposta] : "info"}>{r.resposta ?? "aguardando"}</Chip>
                  <Meta>{compTxt(r.composicao)}</Meta>
                </li>
              ))}
            </ol>
          ) : atual ? <RodadaDetalhe r={atual} anterior={rodadas[atual.rodada_n - 2]} tabela={tabela} /> : null}
        </>
      )}

      {emNegociacao && podeAgir && ultima ? <AcoesProposta processoId={ficha.processo_id} ultima={ultima} n={N} tabela={tabela} ehCorretor={!!ehCorretor} /> : null}
    </Card>
  );
}

/** The negotiation actions (staff: all; corretor: the counterparty's return). Also used by the corretor's Status tab. */
export function AcoesProposta({ processoId, ultima, n, tabela, ehCorretor }: { processoId: string; ultima: Rodada | null; n: number; tabela: number | null; ehCorretor: boolean }) {
  const [acao, setAcao] = useState<Acao>(null);
  const { run, isPending } = useRodar(processoId);
  const resp: RespostaRodada = ultima?.resposta ?? null;
  const botoes: { k: Acao; l: string; v?: "primary" | "outline" | "destructive" | "ghost" }[] = ehCorretor
    ? [{ k: "comprador", l: resp === "recusada" ? "+ Nova proposta do comprador" : "+ Contraproposta do comprador", v: "primary" }, { k: "vendedor", l: "+ Contraproposta do vendedor", v: "outline" }]
    : [
        { k: "aceitar", l: `Aceitar ${vn(n)}`, v: "primary" }, { k: "vendedor", l: "+ Contraproposta do vendedor", v: "outline" },
        { k: "comprador", l: "+ Contraproposta do comprador", v: "outline" }, { k: "recusar", l: "Recusar", v: "destructive" }, { k: "desistir", l: "Encerrar negociação", v: "ghost" },
      ];
  return (
    <div className="space-y-3 border-t border-border pt-3">
      <div className="flex flex-wrap gap-2">
        {botoes.map((b) => <Btn key={b.k} type="button" variant={acao === b.k ? "primary" : b.v ?? "outline"} aria-expanded={acao === b.k} onClick={() => setAcao(acao === b.k ? null : b.k)}>{b.l}</Btn>)}
      </div>
      {acao === "aceitar" || acao === "vendedor" || acao === "comprador" ? (
        <FormRodada key={acao} n={n} ultima={ultima} tabela={tabela} acao={acao} pending={isPending} onSend={(evento, payload, sucesso) => run(evento, payload, { sucesso, onSuccess: () => setAcao(null) })} />
      ) : null}
      {acao === "recusar" || acao === "desistir" ? <FormMotivo key={acao} acao={acao} pending={isPending} onSend={(evento, payload, sucesso) => run(evento, payload, { sucesso, onSuccess: () => setAcao(null) })} /> : null}
    </div>
  );
}

function FormRodada({ n, ultima, tabela, acao, pending, onSend }: {
  n: number; ultima: Rodada | null; tabela: number | null; acao: "aceitar" | "vendedor" | "comprador"; pending: boolean;
  onSend: (evento: string, payload: Record<string, unknown>, sucesso: string) => void;
}) {
  const [c, setC] = useState<ComposicaoState>(() => (ultima ? deComposicao(ultima.composicao) : composicaoVazia()));
  const [erros, setErros] = useState<ErrosComposicao>({});
  const aceitar = acao === "aceitar";
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    const er = validarComposicao(c);
    setErros(er);
    if (temErros(er)) return;
    const composicao = toComposicao(c, tabela);
    if (aceitar) onSend("proposta_aceita", { modalidade: c.via === "financiamento_bancario" ? "financiado" : "a_vista", composicao }, "Proposta aceita. As frentes foram abertas.");
    else onSend(acao === "vendedor" ? "contraproposta_do_vendedor_registrada" : "contraproposta_do_comprador_registrada", { composicao }, `Nova versão registrada (${vn(n + 1)}).`);
  };
  return (
    <form onSubmit={enviar} noValidate className="space-y-3" aria-label={aceitar ? "Aceitar proposta" : "Registrar contraproposta"}>
      <Meta>{aceitar ? "Confira as condições finais: elas valem para o contrato." : `Vira a ${vn(n + 1)}.${ultima ? ` Parte das condições da ${vn(ultima.rodada_n)}.` : ""}`}</Meta>
      <ComposicaoForm id={`acao-${acao}`} value={c} onChange={setC} erros={erros} />
      <Btn type="submit" variant="primary" busy={pending}>{aceitar ? "Confirmar aceite" : "Registrar contraproposta"}</Btn>
    </form>
  );
}

function FormMotivo({ acao, pending, onSend }: { acao: "recusar" | "desistir"; pending: boolean; onSend: (evento: string, payload: Record<string, unknown>, sucesso: string) => void }) {
  const [m, setM] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  return (
    <form
      noValidate
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (!m.trim()) return setErro("Escreva o motivo.");
        onSend(acao === "recusar" ? "proposta_recusada" : "proposta_desistida", { motivo: m.trim() }, "Negociação encerrada.");
      }}
    >
      <Field id={`motivo-${acao}`} label="Motivo">
        <textarea id={`motivo-${acao}`} className={TEXTAREA} rows={2} value={m} aria-invalid={erro ? true : undefined} onChange={(e) => { setM(e.target.value); setErro(null); }} />
        {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
      </Field>
      <Btn type="submit" variant="destructive" busy={pending}>{acao === "recusar" ? "Recusar proposta" : "Encerrar negociação"}</Btn>
    </form>
  );
}
