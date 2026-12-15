/**
 * "Planilha": EVERY lead that arrived, one line each, by month, week or chosen dates -- what the office kept in the spreadsheet. It is not the
 * board: the other tabs show the attendances in progress; here a line is a record, and tapping it corrects it. Period and filters live in
 * the URL (a report's number opens the same lines). The order and the totals are the server's.
 */
import { useCallback, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { DateField } from "@noctusai/lib/inputs";
import { StagePill, ViewSwitch, WORK_TOOLBAR_FIELD, WorkAvatar, WorkCell, WorkList, WorkListHead, WorkRow, firstName } from "@noctusai/lib/components";

import { SEED_GRANDE } from "@/processos/components/ComposicaoForm";
import { Btn, cx, useDebounced } from "@/processos/components/ui";
import { fData, hojeIso, plural } from "@/processos/format";
import { Aviso } from "../../components/Aviso";
import { Estados } from "../../components/Estados";
import { useOpcoes, useTabela } from "../hooks";
import { PARAMS_PADRAO, TEMPERATURAS, TRANSACOES, andar, ehData, limites, nomeDoMes, pares, periodoEmPalavras } from "../palavras";
import type { LinhaLead, Opcao, ParamsTabela, Visao } from "../types";
import { GavetaLinha } from "./GavetaLinha";

const VISOES = [["mes", "Mês"], ["semana", "Semana"], ["livre", "Outras datas"]] as const;
const FILTROS = ["canal", "atendente", "corretor", "transacao", "temperatura", "imovel"] as const;
type Filtro = (typeof FILTROS)[number];

/** The address -> what is asked. Anything unreadable falls back to this month. */
export function paramsDoEndereco(u: URLSearchParams): Omit<ParamsTabela, "q"> {
  const p = PARAMS_PADRAO();
  const v = u.get("visao");
  const visao: Visao = v === "semana" || v === "livre" ? v : "mes";
  const ref = ehData(u.get("ref")) ? u.get("ref")! : p.ref;
  const mes = limites("mes", ref);
  const de = ehData(u.get("de")) ? u.get("de")! : mes.de;
  const ate = ehData(u.get("ate")) ? u.get("ate")! : mes.ate;
  const pagina = Number(u.get("pagina"));
  const f = Object.fromEntries(FILTROS.map((k) => [k, u.get(k) ?? ""])) as Record<Filtro, string>;
  return { visao, ref: visao === "livre" ? p.ref : ref, de: visao === "livre" ? de : "", ate: visao === "livre" ? ate : "", ...f, page: Number.isInteger(pagina) && pagina > 0 ? pagina : 1 };
}

const desconhecido = (cru: string | null) => (cru ? <span className="text-muted-foreground" title="Escrito assim na planilha antiga">{cru}</span> : "—");

function Linha({ l, para }: { l: LinhaLead; para: string }) {
  return (
    <WorkRow to={para}>
      <WorkCell col={1}>
        <b className="ws-ellipsis">{l.cliente_nome || "Sem nome"}</b>
        <small className="ws-ellipsis block">{l.contato || "Sem contato"}</small>
      </WorkCell>
      <WorkCell col={2}>
        <span className="ws-ellipsis block tabular-nums">{l.codigo_imovel || "Sem código"}</span>
        <small className="ws-ellipsis block">{l.transacao ? TRANSACOES[l.transacao] : "Negócio não informado"}</small>
      </WorkCell>
      <WorkCell col={3} className="ws-ellipsis">{l.atendente ? firstName(l.atendente.nome) : desconhecido(l.atendente_raw)}</WorkCell>
      <WorkCell col={4}>{l.temperatura ? <StagePill color={TEMPERATURAS[l.temperatura].cor} label={TEMPERATURAS[l.temperatura].rotulo} /> : <span className="text-muted-foreground">—</span>}</WorkCell>
      <WorkCell col={5} className="ws-ellipsis">{l.origem ? l.origem.label : desconhecido(l.origem_raw)}</WorkCell>
      <WorkCell col={6} className="ws-person" title={l.corretor?.nome}>{l.corretor ? <><WorkAvatar id={l.corretor.id} name={l.corretor.nome} />{firstName(l.corretor.nome)}</> : desconhecido(l.corretor_raw)}</WorkCell>
      <WorkCell col={7} className="ws-num text-[15px]">{fData(l.data_entrada)}</WorkCell>
    </WorkRow>
  );
}

export function TabelaLeads({ nova, aoFecharNova }: { nova: boolean; aoFecharNova: () => void }) {
  const [url, setUrl] = useSearchParams();
  const base = paramsDoEndereco(url);
  const [busca, setBusca] = useState("");
  const q = useDebounced(busca);
  const [mais, setMais] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const sumir = useCallback(() => setAviso(null), []);
  const params: ParamsTabela = { ...base, q };
  const invertido = base.visao === "livre" && base.de > base.ate;
  const tabela = useTabela(params, !invertido);
  const opcoes = useOpcoes();

  /** Every change of period or filter goes back to the first page. */
  const mudar = (m: Record<string, string>) => setUrl((u) => {
    const n = new URLSearchParams(u);
    n.delete("pagina"); n.delete("linha");
    for (const [k, v] of Object.entries(m)) if (v) n.set(k, v); else n.delete(k);
    return n;
  }, { replace: true });
  const mudarVisao = (v: Visao) => {
    const l = base.visao === "livre" ? { de: base.de, ate: base.ate } : limites(base.visao, base.ref);
    mudar(v === "livre" ? { visao: v, ref: "", de: l.de, ate: l.ate } : { visao: v, de: "", ate: "", ref: base.visao === "livre" ? l.ate : base.ref });
  };
  const enderecoCom = (chave: string, valor: string): string => { const n = new URLSearchParams(url); n.set(chave, valor); return `/leads/planilha?${n}`; };
  const fecharLinha = () => setUrl((u) => { const n = new URLSearchParams(u); n.delete("linha"); return n; }, { replace: true });

  const filtrando = !!q || FILTROS.some((k) => base[k]);
  const limpar = () => { setBusca(""); mudar(Object.fromEntries(FILTROS.map((k) => [k, ""]))); };
  const d = tabela.data;
  const paginas = d ? Math.max(1, Math.ceil(d.total / d.page_size)) : 1;
  const aberta = d?.data.find((x) => x.id === url.get("linha")) ?? null;
  const periodo = base.visao === "livre" ? null : limites(base.visao, base.ref);
  const unidade = base.visao === "semana" ? "Semana" : "Mês";

  const filtro = (k: Filtro, rotulo: string, todos: string, lista: readonly (readonly [string, string])[]) => (
    <select aria-label={`Filtrar por ${rotulo}`} value={base[k]} onChange={(e) => mudar({ [k]: e.target.value })} className={cx(WORK_TOOLBAR_FIELD, "max-w-[220px]")}>
      <option value="">{todos}</option>
      {lista.map(([v, r]) => <option key={v} value={v}>{r}</option>)}
    </select>
  );
  const nomes = (l: Opcao[] | undefined) => (l ?? []).map((o) => [o.id, o.label] as const);
  const maisAberto = mais || !!base.transacao || !!base.temperatura || !!base.imovel;

  return (
    <div aria-busy={tabela.isRefreshing || undefined}>
      <p className="mb-3.5 text-lg" data-testid="planilha-frase">
        Todos os leads que chegaram, um por linha. Toque em um para corrigir. Para ver em que pé está cada atendimento, abra <Link to="/leads/todos" className="ws-link font-semibold">Todos</Link>.
      </p>

      <div className="mb-3.5 flex flex-wrap items-center gap-2.5">
        <ViewSwitch value={base.visao} onChange={mudarVisao} options={VISOES} label="Período" />
        {periodo ? (
          <div className="flex items-center gap-2">
            <Btn type="button" variant="outline" aria-label={`${unidade} anterior`} onClick={() => mudar({ ref: andar(base.visao, base.ref, -1) })}><ChevronLeft className="h-5 w-5" aria-hidden="true" /></Btn>
            <strong className="min-w-[12ch] text-center text-lg first-letter:uppercase" data-testid="planilha-periodo">{base.visao === "mes" ? nomeDoMes(periodo.de) : periodoEmPalavras(periodo.de, periodo.ate)}</strong>
            <Btn type="button" variant="outline" aria-label={`${unidade === "Mês" ? "Próximo mês" : "Próxima semana"}`} disabled={periodo.ate >= hojeIso()} onClick={() => mudar({ ref: andar(base.visao, base.ref, 1) })}><ChevronRight className="h-5 w-5" aria-hidden="true" /></Btn>
          </div>
        ) : (
          <div className={cx(SEED_GRANDE, "flex flex-wrap items-start gap-3")}>
            <DateField id="pl-de" label="De" value={base.de} onChange={(v) => { if (ehData(v)) mudar({ de: v }); }} />
            <DateField id="pl-ate" label="Até" value={base.ate} error={invertido ? "O fim vem antes do começo." : null} onChange={(v) => { if (ehData(v)) mudar({ ate: v }); }} />
          </div>
        )}
      </div>

      <div className="mb-3.5 flex flex-wrap items-center gap-2.5">
        <input type="search" aria-label="Procurar nome, contato ou código" placeholder="Procurar nome, contato ou código" autoComplete="off" value={busca} onChange={(e) => { setBusca(e.target.value); if (url.has("pagina")) mudar({}); }} className={cx(WORK_TOOLBAR_FIELD, "min-w-0 flex-[1_1_220px]")} />
        {filtro("canal", "canal", "Todos os canais", nomes(opcoes.data?.canais))}
        {filtro("atendente", "atendente", "Todos os atendentes", nomes(opcoes.data?.atendentes))}
        {filtro("corretor", "corretor", "Todos os corretores", nomes(opcoes.data?.corretores))}
        {maisAberto ? (
          <>
            {filtro("transacao", "negócio", "Venda e locação", pares(TRANSACOES))}
            {filtro("temperatura", "temperatura", "Todas as temperaturas", Object.entries(TEMPERATURAS).map(([k, t]) => [k, t.rotulo] as const))}
            <input key={base.imovel} aria-label="Filtrar por código do imóvel" placeholder="Código do imóvel" autoComplete="off" defaultValue={base.imovel} className={cx(WORK_TOOLBAR_FIELD, "w-44")}
              onKeyDown={(e) => { if (e.key === "Enter") mudar({ imovel: e.currentTarget.value.trim() }); }} onBlur={(e) => { if (e.target.value.trim() !== base.imovel) mudar({ imovel: e.target.value.trim() }); }} />
          </>
        ) : <button type="button" onClick={() => setMais(true)} className="min-h-11 font-semibold text-[hsl(var(--ws-link))] underline">Mais filtros</button>}
      </div>

      <div className="mb-2.5 min-h-6 text-[15px] text-muted-foreground" data-testid="planilha-total">
        {d && !invertido ? plural(d.total, "lead", "leads") : ""}{" "}
        {filtrando ? <button type="button" onClick={limpar} className="min-h-8 font-semibold text-[hsl(var(--ws-link))] underline">Limpar filtros</button> : null}
      </div>

      {invertido ? null : (
        <Estados q={tabela} skeletonRows={8} isEmpty={(x) => x.data.length === 0}
          vazio={<div className="px-4 py-12 text-center text-muted-foreground" data-testid="planilha-vazia">{filtrando ? "Nenhum lead com esses filtros neste período." : "Nenhum lead neste período."}</div>}>
          {(x) => (
            <>
              <WorkListHead><span>Cliente</span><span>Imóvel</span><span>Atendente</span><span>Temperatura</span><span>Canal</span><span>Corretor</span><span className="ws-num">Chegou em</span></WorkListHead>
              <WorkList data-testid="planilha-linhas">{x.data.map((l) => <Linha key={l.id} l={l} para={enderecoCom("linha", l.id)} />)}</WorkList>
              {paginas > 1 ? (
                <nav aria-label="Páginas" className="mt-4 flex flex-wrap items-center justify-center gap-3">
                  <Btn type="button" variant="outline" disabled={base.page <= 1} onClick={() => mudar({ pagina: base.page > 2 ? String(base.page - 1) : "" })}>Anteriores</Btn>
                  <span>Página {x.page} de {paginas}</span>
                  <Btn type="button" variant="outline" disabled={base.page >= paginas} onClick={() => mudar({ pagina: String(base.page + 1) })}>Próximos</Btn>
                </nav>
              ) : null}
            </>
          )}
        </Estados>
      )}

      {nova ? <GavetaLinha linha={null} aoFechar={aoFecharNova} aoSalvo={setAviso} /> : null}
      {aberta && !nova ? <GavetaLinha key={aberta.id} linha={aberta} aoFechar={fecharLinha} aoSalvo={setAviso} /> : null}
      {aviso ? <Aviso texto={aviso} aoSumir={sumir} /> : null}
    </div>
  );
}
