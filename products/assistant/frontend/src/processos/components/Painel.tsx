/**
 * "Painel": the owner's / admin's one-screen view of the operation, in the approved layout. The numbers come from the server's
 * `GET /metricas` (no row cap): four numbers (each opens the list it counts), where the processes stand (a bar per stage, each opens
 * the list filtered on that stage) and the way from proposal to sale (the server's funnel). The late count is the list's own server
 * counter. "Prazos de cada pessoa" has no server number yet, so it is drawn from the list read (the server's page cap) and says so.
 */
import { useNavigate } from "react-router-dom";
import { BarLegend, BarRow, BarsBox, FigureGrid, FigureTile, StackedBarRow } from "@noctusai/lib/components";

import { useLista, useMetricas } from "../hooks";
import { ENCERRADOS, infoDe } from "../status";
import type { Metricas } from "../types";
import { Av, nomesCurtos } from "./pv";
import { Estados, Meta } from "./ui";

/** "R$ 1,5 mi" / "R$ 480 mil": short money for a big number; the full value is in the `title`. */
const rk = (cents: number): string => {
  const v = cents / 100;
  return v >= 1e6 ? `R$ ${(v / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} mi` : `R$ ${Math.round(v / 1e3).toLocaleString("pt-BR")} mil`;
};
const cheio = (cents: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(cents / 100);

const PRAZOS = [["Atrasado", "#d62f3a"], ["Próximos 7 dias", "#e0982a"], ["Depois", "#8fb0f5"]] as const;

/** "Prazos de cada pessoa": the server's exclusive buckets (the next 7 days = today + next), one stacked bar per person. */
function PrazosDasPessoas({ pessoas }: { pessoas: NonNullable<Metricas["prazos_das_pessoas"]> }) {
  const ir = useNavigate();
  const linhas = pessoas.map((x) => ({ ...x, v: [x.atrasados, x.hoje + x.proximos, x.depois] as [number, number, number] }));
  const curto = nomesCurtos(linhas.map((x) => ({ id: x.user_id, nome: x.nome })));
  const maiorPessoa = Math.max(1, ...linhas.map((x) => x.v[0] + x.v[1] + x.v[2]));
  return (
    <BarsBox title="Prazos de cada pessoa">
      {linhas.map((x) => (
        <StackedBarRow key={x.user_id} onOpen={() => ir(`/processos/todos?pessoa=${x.user_id}`)} max={maiorPessoa}
          label={<><Av id={x.user_id} nome={x.nome} />{curto(x.user_id, x.nome)}</>}
          segments={x.v.map((value, i) => ({ value, color: PRAZOS[i]![1] }))} />
      ))}
      <BarLegend items={PRAZOS} />
    </BarsBox>
  );
}

function Conteudo({ m, atrasados }: { m: Metricas; atrasados: number | null }) {
  const ir = useNavigate();
  const abertos = m.por_status.filter((s) => !ENCERRADOS.has(s.codigo));
  const emAndamento = abertos.reduce((a, s) => a + s.quantidade, 0);
  const maior = Math.max(1, ...abertos.map((s) => s.quantidade));
  const funil = m.funil;
  const maiorFunil = Math.max(1, ...funil.map((f) => f.quantidade));
  const valor = (c: number | null) => (c == null ? "—" : rk(c));
  const cheiro = (c: number | null) => (c == null ? undefined : cheio(c));
  const nProp = m.resumo.valor_em_negociacao_centavos.valor;
  const nVend = m.resumo.valor_em_vendas_centavos.valor;
  return (
    <div className="ws-fade">
      <FigureGrid>
        <FigureTile to="/processos/todos" value={String(emAndamento)} label="em andamento" />
        <FigureTile to="/processos/todos" value={atrasados == null ? "—" : String(atrasados)} label="com prazo atrasado" alert />
        <FigureTile to="/processos/propostas" value={valor(nProp)} title={cheiro(nProp)} label="em propostas" />
        <FigureTile to="/processos/vendas" value={valor(nVend)} title={cheiro(nVend)} label="em vendas abertas" />
      </FigureGrid>
      <div className="grid items-start gap-6 [grid-template-columns:minmax(0,1.7fr)_minmax(0,1fr)] max-[860px]:grid-cols-1">
        <BarsBox title="Onde estão os processos">
          {abertos.map((s) => <BarRow key={s.codigo} label={s.rotulo || infoDe(s.codigo).rotulo} n={s.quantidade} max={maior} color={infoDe(s.codigo).cor} onOpen={() => ir(`/processos/todos?status=${s.codigo}`)} />)}
        </BarsBox>
        <div className="grid gap-6">
          <PrazosDasPessoas pessoas={m.prazos_das_pessoas ?? []} />
          <BarsBox title="Da proposta à venda">
            {funil.map((f, i) => <BarRow key={f.codigo} label={f.rotulo} n={f.quantidade} max={maiorFunil} color={i === funil.length - 1 ? "#16874b" : i === 0 ? "#64748b" : "hsl(var(--primary))"} />)}
            <Meta className="mt-2">Últimos 90 dias.</Meta>
          </BarsBox>
        </div>
      </div>
    </div>
  );
}

export function Painel() {
  const q = useMetricas("90d");
  // The late count is the list's own server counter (one row asked for): no cap, no second source.
  const atrasados = useLista({ filtro: "todos", q: "", limite: 1 });
  return (
    <Estados q={q} skeletonRows={4} vazio={<div className="px-4 py-12 text-center text-muted-foreground">Ainda sem dados.</div>} isEmpty={(d) => d.por_status.length === 0 && d.funil.length === 0}>
      {(d) => <Conteudo m={d} atrasados={d.prazos_das_pessoas ? d.prazos_das_pessoas.reduce((a, x) => a + x.atrasados, 0) : (atrasados.data?.meta.contadores.atrasados ?? null)} />}
    </Estados>
  );
}
