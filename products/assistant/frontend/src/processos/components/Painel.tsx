/**
 * "Painel": the owner's / admin's one-screen view of the operation, in the approved layout. The numbers come from the server's
 * `GET /metricas` (no row cap): four numbers (each opens the list it counts), where the processes stand (a bar per stage, each opens
 * the list filtered on that stage) and the way from proposal to sale (the server's funnel). The late count is the list's own server
 * counter. "Prazos de cada pessoa" has no server number yet, so it is drawn from the list read (the server's page cap) and says so.
 */
import { useNavigate, Link } from "react-router-dom";

import { useLista, useMetricas } from "../hooks";
import { ENCERRADOS, infoDe } from "../status";
import type { Metricas } from "../types";
import { Av, nomesCurtos } from "./pv";
import { Estados, Meta, cx } from "./ui";

/** "R$ 1,5 mi" / "R$ 480 mil": short money for a big number; the full value is in the `title`. */
const rk = (cents: number): string => {
  const v = cents / 100;
  return v >= 1e6 ? `R$ ${(v / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} mi` : `R$ ${Math.round(v / 1e3).toLocaleString("pt-BR")} mil`;
};
const cheio = (cents: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(cents / 100);

const PRAZOS = [["Atrasado", "#d62f3a"], ["Próximos 7 dias", "#e0982a"], ["Depois", "#8fb0f5"]] as const;

const Caixa = ({ children, className }: { children: React.ReactNode; className?: string }) => <div className={cx("pv-sombra rounded-2xl border border-border p-5 max-[600px]:p-4", className)}>{children}</div>;
const Numero = ({ para, valor, rotulo, titulo, atrasado }: { para: string; valor: string; rotulo: string; titulo?: string; atrasado?: boolean }) => (
  <Link to={para} className="pv-sombra block rounded-2xl border border-border p-5 text-inherit no-underline focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55 max-[600px]:p-4">
    <b title={titulo} className={cx("block whitespace-nowrap text-[clamp(22px,2.6vw,30px)] font-bold leading-[1.15]", atrasado && "pv-atrasado")}>{valor}</b>{rotulo}
  </Link>
);
const Linha = ({ rotulo, n, max, cor, aoAbrir }: { rotulo: React.ReactNode; n: number; max: number; cor: string; aoAbrir?: () => void }) => {
  const Tag = aoAbrir ? "button" : "div";
  return (
    <Tag type={aoAbrir ? "button" : undefined} onClick={aoAbrir} className="grid min-h-[38px] w-full grid-cols-[128px_minmax(0,1fr)_28px] items-center gap-3 border-0 bg-transparent p-0 text-left text-inherit max-[600px]:grid-cols-[112px_minmax(0,1fr)_24px]">
      <span>{rotulo}</span>
      <i className="proc-barra block h-5 min-w-[6px] rounded-md" style={{ width: `${max ? (n / max) * 100 : 0}%`, background: cor }} />
      <b>{n}</b>
    </Tag>
  );
};

/** "Atrasado / Próximos 7 dias / Depois" per person: the server's exclusive buckets (the next 7 days = today + next). */
function PrazosDasPessoas({ pessoas }: { pessoas: NonNullable<Metricas["prazos_das_pessoas"]> }) {
  const ir = useNavigate();
  const linhas = pessoas.map((x) => ({ ...x, v: [x.atrasados, x.hoje + x.proximos, x.depois] as [number, number, number] }));
  const curto = nomesCurtos(linhas.map((x) => ({ id: x.user_id, nome: x.nome })));
  const maiorPessoa = Math.max(1, ...linhas.map((x) => x.v[0] + x.v[1] + x.v[2]));
  return (
    <Caixa>
      <h2 className="mb-3 text-lg font-semibold">Prazos de cada pessoa</h2>
      {linhas.map((x) => {
        const n = x.v[0] + x.v[1] + x.v[2];
        return (
          <button key={x.user_id} type="button" onClick={() => ir(`/processos/todos?pessoa=${x.user_id}`)} className="grid min-h-[38px] w-full grid-cols-[128px_minmax(0,1fr)_28px] items-center gap-3 border-0 bg-transparent p-0 text-left text-inherit max-[600px]:grid-cols-[112px_minmax(0,1fr)_24px]">
            <span className="pv-pw"><Av id={x.user_id} nome={x.nome} />{curto(x.user_id, x.nome)}</span>
            <span className="flex gap-0.5">{x.v.map((k, i) => k ? <i key={i} className="block h-5 min-w-[6px] rounded-md" style={{ width: `${(k / maiorPessoa) * 100}%`, background: PRAZOS[i]![1] }} /> : null)}</span>
            <b>{n}</b>
          </button>
        );
      })}
      <div className="mt-2 flex flex-wrap gap-4 text-sm text-muted-foreground">
        {PRAZOS.map(([rotulo, cor]) => <span key={rotulo}><i className="mr-1.5 inline-block h-[11px] w-[11px] rounded-[3px]" style={{ background: cor }} />{rotulo}</span>)}
      </div>
    </Caixa>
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
    <div className="proc-fade">
      <div className="mb-[22px] grid grid-cols-4 gap-3.5 max-[860px]:grid-cols-2">
        <Numero para="/processos/todos" valor={String(emAndamento)} rotulo="em andamento" />
        <Numero para="/processos/todos" valor={atrasados == null ? "—" : String(atrasados)} rotulo="com prazo atrasado" atrasado />
        <Numero para="/processos/propostas" valor={valor(nProp)} titulo={cheiro(nProp)} rotulo="em propostas" />
        <Numero para="/processos/vendas" valor={valor(nVend)} titulo={cheiro(nVend)} rotulo="em vendas abertas" />
      </div>
      <div className="grid items-start gap-6 [grid-template-columns:minmax(0,1.7fr)_minmax(0,1fr)] max-[860px]:grid-cols-1">
        <Caixa>
          <h2 className="mb-3 text-lg font-semibold">Onde estão os processos</h2>
          {abertos.map((s) => <Linha key={s.codigo} rotulo={s.rotulo || infoDe(s.codigo).rotulo} n={s.quantidade} max={maior} cor={infoDe(s.codigo).cor} aoAbrir={() => ir(`/processos/todos?status=${s.codigo}`)} />)}
        </Caixa>
        <div className="grid gap-6">
          <PrazosDasPessoas pessoas={m.prazos_das_pessoas ?? []} />
          <Caixa>
            <h2 className="mb-3 text-lg font-semibold">Da proposta à venda</h2>
            {funil.map((f, i) => <Linha key={f.codigo} rotulo={f.rotulo} n={f.quantidade} max={maiorFunil} cor={i === funil.length - 1 ? "#16874b" : i === 0 ? "#64748b" : "hsl(var(--primary))"} />)}
            <Meta className="mt-2">Últimos 90 dias.</Meta>
          </Caixa>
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
