/**
 * `/processos` -- the list. Staff: filters (Aguardando minha decisão / Comigo / Atrasados / Não vistos / Todos) with counters,
 * search, etapa, unread dot + count, the 6-front progress, and (Dono only) the Financeiro line. Corretor: "Meus processos"
 * and "Não vistos" with a restricted row (no comprador, values or internal next action). Counters come from the server
 * (`meta.contadores`, independent of the active filter) so the badges do not move when a filter is applied.
 */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ChevronRight, Plus, Search } from "lucide-react";

import { brl, fData, plural } from "@/processos/format";
import { useEquipe, useLista, usePapel } from "@/processos/hooks";
import type { ListaParams } from "@/processos/types";
import type { FiltroLista, ProcessoItem, ProcessoItemCompleto } from "@/processos/types";
import { Regua, reguaDeEtapa } from "@/processos/components/Regua";
import { Btn, Chip, Estados, INPUT, Meta, Pill, Vazio, cx } from "@/processos/components/ui";

const ETAPAS: [string, string][] = [
  ["", "Todas as etapas"], ["proposta", "Proposta"], ["sinal", "Sinal"], ["docs", "Documentos"], ["ccv", "Contrato"],
  ["fin", "Financiamento"], ["esc", "Escritura"], ["registro", "Registro"], ["encerramento", "Encerramento"], ["encerrado", "Encerrados e cancelados"],
];

function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

function Linha({ item, corretor }: { item: ProcessoItem; corretor: boolean }) {
  const navigate = useNavigate();
  const n = item.nao_vistos;
  const completa = item.visao === "completa" ? (item as ProcessoItemCompleto) : null;
  const regua = completa ? completa.regua ?? reguaDeEtapa(completa.etapa_principal, completa.modalidade, completa.fase) : null;
  const etapa = completa ? completa.etapa_principal.rotulo : item.visao === "status" ? item.etapa_didatica.rotulo : "";
  return (
    <li>
      <button
        type="button"
        onClick={() => navigate(`/processos/${item.processo_id}`)}
        className={cx(
          "flex w-full min-h-11 items-start gap-3 rounded-lg border bg-card p-4 text-left hover:bg-accent focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring",
          n ? "border-primary/50" : "border-border",
        )}
      >
        <span className="min-w-0 flex-1 space-y-1.5">
          <span className="flex items-center gap-2 font-medium text-foreground">
            {n ? <span aria-hidden="true" className="h-2.5 w-2.5 shrink-0 rounded-full bg-primary" /> : null}
            <span className="truncate">{item.imovel.titulo}</span>
            {n ? <span className="sr-only"> ({plural(n, "novidade não vista", "novidades não vistas")})</span> : null}
          </span>
          <Meta>
            {item.imovel.codigo} · {etapa}
            {completa && !corretor ? ` · ${completa.corretor.nome}` : ""}
          </Meta>
          {completa ? <Meta>Comprador: {completa.comprador_nome}</Meta> : null}
          {regua && completa?.fase === "em_andamento" ? <Regua itens={regua} /> : null}
          {completa?.proxima_acao ? (
            <Meta>
              Próxima ação{completa.proxima_acao.trilha ? ` (${completa.proxima_acao.trilha})` : ""}: {completa.proxima_acao.texto} · com{" "}
              <b>{completa.proxima_acao.responsavel.nome}</b> · {completa.proxima_acao.prazo ? fData(completa.proxima_acao.prazo) : "sem prazo"}
              {completa.prazo_situacao === "atrasado" ? <span className="ml-1 font-medium text-destructive">atrasado</span> : null}
            </Meta>
          ) : null}
        </span>
        <span className="flex shrink-0 items-center gap-2 self-center">
          {n ? <span aria-hidden="true" className="rounded-full bg-primary px-2 py-0.5 text-xs font-semibold text-primary-foreground">{n}</span> : null}
          <ChevronRight className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
        </span>
      </button>
    </li>
  );
}

export default function ProcessosLista() {
  const papel = usePapel();
  const corretor = papel === "corretor";
  const [filtro, setFiltro] = useState<FiltroLista>("todos");
  const [etapa, setEtapa] = useState("");
  const [corretorId, setCorretorId] = useState("");
  const equipe = useEquipe(!corretor);
  const [busca, setBusca] = useState("");
  const q = useDebounced(busca);
  const lista = useLista({ filtro, etapa, q, corretor: corretorId });
  const c = lista.data?.meta.contadores;
  const fin = papel === "dono" ? lista.data?.meta.financeiro : undefined;

  const filtros: { chave: FiltroLista; rotulo: string; n?: number }[] = corretor
    ? [{ chave: "todos", rotulo: "Meus processos", n: c?.todos }, { chave: "nao_vistos", rotulo: "Não vistos", n: c?.nao_vistos }]
    : [
        ...(c?.decisao !== undefined ? [{ chave: "decisao" as const, rotulo: "Aguardando minha decisão", n: c.decisao }] : []),
        { chave: "comigo", rotulo: "Comigo", n: c?.comigo },
        { chave: "atrasados", rotulo: "Atrasados", n: c?.atrasados },
        { chave: "nao_vistos", rotulo: "Não vistos", n: c?.nao_vistos },
        { chave: "todos", rotulo: "Todos", n: c?.todos },
      ];

  return (
    <div className="mx-auto w-full max-w-3xl space-y-4" aria-busy={lista.isRefreshing || undefined}>
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-foreground">{corretor ? "Meus processos" : "Processos"}</h1>
        <Link to="/processos/novo" className="inline-flex min-h-11 items-center gap-2 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90">
          <Plus className="h-4 w-4" aria-hidden="true" />
          Registrar proposta
        </Link>
      </div>

      {fin ? (
        <p className="rounded-lg border border-border bg-muted/40 p-3 text-sm" data-testid="financeiro-totais">
          Financeiro — só você vê: líquido previsto <b>{brl(fin.previsto_centavos)}</b> em {plural(fin.previsto_n, "negócio", "negócios")} em andamento · realizado{" "}
          <b>{brl(fin.realizado_centavos)}</b> em {plural(fin.realizado_n, "encerrado", "encerrados")}.
        </p>
      ) : null}

      <div role="group" aria-label="Contadores e filtros" className="flex flex-wrap gap-2">
        {filtros.map((f) => (
          <Pill key={f.chave} pressed={filtro === f.chave} count={f.n} onClick={() => setFiltro(f.chave)}>{f.rotulo}</Pill>
        ))}
      </div>

      <div className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <label htmlFor="proc-busca" className="sr-only">Buscar</label>
          <Search className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-muted-foreground" aria-hidden="true" />
          <input id="proc-busca" type="search" value={busca} onChange={(e) => setBusca(e.target.value)} className={cx(INPUT, "pl-9")}
            placeholder={corretor ? "Buscar imóvel, código" : "Buscar imóvel, código, comprador"} />
        </div>
        <label htmlFor="proc-etapa" className="sr-only">Etapa principal</label>
        <select id="proc-etapa" value={etapa} onChange={(e) => setEtapa(e.target.value)} className={cx(INPUT, "sm:w-60")}>
          {ETAPAS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        {!corretor ? (
          <>
            <label htmlFor="proc-corretor" className="sr-only">Corretor</label>
            <select id="proc-corretor" value={corretorId} onChange={(e) => setCorretorId(e.target.value)} className={cx(INPUT, "sm:w-52")}>
              <option value="">Todos os corretores</option>
              {(equipe.data ?? []).filter((m) => m.corretor).map((m) => <option key={m.user_id} value={m.user_id}>{m.nome}</option>)}
            </select>
          </>
        ) : null}
      </div>
      <Meta>
        Ordem: Proposta → Sinal → Documentos → Contrato → Financiamento ou Escritura → Registro → Encerramento. Etapa principal = a primeira que ainda não terminou.
        O indicador mostra as 6 frentes depois do aceite: cheia é concluída, meia é em andamento, vazia é não iniciada.
      </Meta>

      <Estados
        q={lista}
        isEmpty={(d) => d.data.length === 0}
        titleLoad="Não foi possível carregar os processos."
        vazio={
          <Vazio>
            {filtro !== "todos" || etapa || q
              ? "Nenhum processo neste filtro. Limpe a busca ou escolha outro filtro."
              : corretor
                ? "Você ainda não tem processos. Registre uma proposta para começar a acompanhar."
                : "Nenhum processo ainda. Registre a primeira proposta."}
          </Vazio>
        }
      >
        {(d) => (
          <ul className="space-y-2" data-testid="lista-processos">
            {d.data.map((p) => <Linha key={p.processo_id} item={p} corretor={corretor} />)}
          </ul>
        )}
      </Estados>
      {lista.data?.meta.proximo_cursor ? <MaisPaginas params={{ filtro, etapa, q, corretor: corretorId }} cursor={lista.data.meta.proximo_cursor} corretor={corretor} /> : null}
    </div>
  );
}

/** "Carregar mais": one component per cursor page, chained (each page is its own cache entry, so command writes patch every loaded page). */
function MaisPaginas({ params, cursor, corretor }: { params: ListaParams; cursor: string; corretor: boolean }) {
  const [pedido, setPedido] = useState(false);
  if (!pedido) return <Btn type="button" variant="outline" onClick={() => setPedido(true)}>Carregar mais</Btn>;
  return <Pagina params={{ ...params, cursor }} corretor={corretor} />;
}
function Pagina({ params, corretor }: { params: ListaParams; corretor: boolean }) {
  const page = useLista(params);
  return (
    <Estados q={page} isEmpty={(d) => d.data.length === 0} vazio={null} titleLoad="Não foi possível carregar mais processos.">
      {(d) => (
        <>
          <ul className="space-y-2">{d.data.map((p) => <Linha key={p.processo_id} item={p} corretor={corretor} />)}</ul>
          {d.meta.proximo_cursor ? <MaisPaginas params={params} cursor={d.meta.proximo_cursor} corretor={corretor} /> : null}
        </>
      )}
    </Estados>
  );
}
