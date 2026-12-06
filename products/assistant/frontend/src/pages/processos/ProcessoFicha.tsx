/**
 * `/processos/:id` -- the case. Staff: header + tabs (Trilhas|Proposta, Documentos, Contrato, Comentários, Histórico, Status).
 * Corretor: ONLY the Status (his single read of a case; the server refuses the ficha with 403). Opening the case advances
 * the reading cursor (`visto`): the unread dot goes away at once (optimistic) and the server confirms.
 */
import { useEffect, useRef } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { Users } from "lucide-react";

import { brl, fPrazo, vn } from "@/processos/format";
import { toProcessoError } from "@/processos/errors";
import { useFicha, usePapel, useStatus, useVisto } from "@/processos/hooks";
import type { ProcessoFicha } from "@/processos/types";
import { Chip, ListSkeleton, Meta, Voltar, cx } from "@/processos/components/ui";
import { QueryErrorState } from "@noctusai/lib";
import FinanceiroCard from "./ficha/FinanceiroCard";
import TabComentarios from "./ficha/TabComentarios";
import TabContrato from "./ficha/TabContrato";
import TabDocumentos from "./ficha/TabDocumentos";
import TabHistorico from "./ficha/TabHistorico";
import TabStatus from "./ficha/TabStatus";
import TabTrilhas from "./ficha/TabTrilhas";

type Aba = "trilhas" | "docs" | "contrato" | "cmt" | "hist" | "status";

function Cabecalho({ f, onAba }: { f: ProcessoFicha; onAba: (a: Aba) => void }) {
  const proxima = Object.entries(f.trilhas).map(([k, t]) => ({ k, t })).find((x) => x.t.proxima_acao && x.t.estado !== "concluida");
  const atrasado = Object.values(f.trilhas).some((t) => t.prazo_situacao === "atrasado");
  const ultima = f.proposta.ultima;
  const tom = f.fase === "encerrado" ? "ok" : f.fase === "cancelado" ? "err" : "info";
  return (
    <header className="space-y-2 rounded-lg border border-border bg-card p-4">
      <h1 className="text-xl font-bold text-foreground" tabIndex={-1}>{f.imovel.titulo}</h1>
      <Meta>
        {f.imovel.codigo} · {f.modalidade === "financiado" ? "financiado" : f.modalidade === "a_vista" ? "à vista" : "forma definida no aceite"} · corretor: {f.corretor.nome} · tabela {brl(f.imovel.valor_tabela_centavos)}
        {f.fase === "em_andamento" || f.fase === "encerrado" ? ` · fechado por ${brl(f.valor_proposto_centavos)}` : ultima ? ` · ${vn(ultima.rodada_n)} ${brl(ultima.composicao.valor_proposto_centavos)}` : ""}
        {` · comprador: ${f.comprador.nome}`}{f.vendedor ? ` · vendedor: ${f.vendedor.nome}` : ""}
      </Meta>
      <div className="flex flex-wrap items-center gap-2">
        <Chip tone={tom}>Etapa principal: {f.etapa_principal.rotulo}{f.etapa_principal.subetapa ? ` · ${f.etapa_principal.subetapa.rotulo}` : ""}</Chip>
        {atrasado ? <Chip tone="err">Atrasado</Chip> : null}
      </div>
      {proxima?.t.proxima_acao ? (
        <p className="text-sm">Próximo: {proxima.t.proxima_acao.texto} · com <b>{proxima.t.proxima_acao.responsavel.nome}</b> · {fPrazo(proxima.t.proxima_acao.prazo, proxima.t.prazo_situacao)}</p>
      ) : null}
      <div className="flex flex-wrap gap-2">
        {f.proposta.rodadas.length > 1 ? <button type="button" onClick={() => onAba("trilhas")} className="min-h-11 rounded-md border border-border px-3 text-sm hover:bg-accent">Proposta: {f.proposta.rodadas.length} versões · ver todas</button> : null}
        {f.versao_minuta != null ? <button type="button" onClick={() => onAba("contrato")} className="min-h-11 rounded-md border border-border px-3 text-sm hover:bg-accent">Contrato · ver versões</button> : null}
        {f.pode.conceder_acesso ? (
          <Link to={`/processos/acessos?processo=${f.processo_id}`} className="inline-flex min-h-11 items-center gap-1 rounded-md border border-border px-3 text-sm hover:bg-accent"><Users className="h-4 w-4" aria-hidden="true" />Acessos ({f.participantes_total})</Link>
        ) : null}
      </div>
    </header>
  );
}

function SemAcesso() {
  return (
    <div className="mx-auto max-w-xl space-y-3 rounded-lg border border-border p-6 text-center">
      <p role="alert" className="font-medium">Você não tem acesso a este processo.</p>
      <p className="text-sm text-muted-foreground">Se ele deveria aparecer para você, peça acesso à equipe da ONE.</p>
      <Voltar to="/processos">Voltar para Processos</Voltar>
    </div>
  );
}

export default function ProcessoFicha() {
  const { id = "" } = useParams();
  const papel = usePapel();
  const staff = papel !== "corretor";
  const [sp, setSp] = useSearchParams();
  const aba = (staff ? (sp.get("aba") as Aba) : "status") || "trilhas";
  const setAba = (a: Aba) => setSp((p) => { const n = new URLSearchParams(p); n.set("aba", a); return n; }, { replace: true });

  const ficha = useFicha(id, staff);
  const status = useStatus(id, !staff);
  const visto = useVisto(id);
  const marcado = useRef<string | null>(null);
  const pronto = staff ? !!ficha.data : !!status.data;
  const naoVistos = staff ? ficha.data?.nao_vistos : status.data?.nao_vistos;
  useEffect(() => {
    if (pronto && naoVistos && marcado.current !== id) {
      marcado.current = id;
      visto.mutate();
    }
  }, [pronto, naoVistos, id]); // eslint-disable-line react-hooks/exhaustive-deps

  const query = staff ? ficha : status;
  const erro = query.isError && !query.data ? toProcessoError(query.error) : null;
  if (erro && (erro.code === "sem_acesso" || erro.code === "usuario_inativo")) return <SemAcesso />;
  if (erro && erro.code === "processo_nao_encontrado") return <div className="space-y-3"><Voltar to="/processos">Voltar</Voltar><p role="alert">Processo não encontrado.</p></div>;

  const tabs: [Aba, string][] = [["trilhas", ficha.data?.fase === "proposta" ? "Proposta" : "Trilhas"], ["docs", "Documentos"], ["contrato", "Contrato"], ["cmt", "Comentários"], ["hist", "Histórico"], ["status", "Status"]];

  return (
    <div className="mx-auto w-full max-w-3xl space-y-4" aria-busy={query.isRefreshing || undefined}>
      <Voltar to="/processos">{staff ? "Processos" : "Meus processos"}</Voltar>
      {query.showSkeleton ? <ListSkeleton rows={3} /> : null}
      {query.isError && !query.data ? <QueryErrorState query={query} title="Não foi possível carregar o processo." /> : null}

      {!staff && status.data ? (
        <>
          <header className="space-y-1 rounded-lg border border-border bg-card p-4">
            <h1 className="text-xl font-bold" tabIndex={-1}>{status.data.imovel.titulo}</h1>
            <Meta>{status.data.imovel.codigo}</Meta>
            <Chip tone="info">Etapa principal: {status.data.etapa_didatica.rotulo}</Chip>
          </header>
          <TabStatus processoId={id} corretor />
        </>
      ) : null}

      {staff && ficha.data ? (
        <>
          <Cabecalho f={ficha.data} onAba={setAba} />
          {papel === "dono" ? <FinanceiroCard processoId={id} baseCentavos={ficha.data.fase === "proposta" ? ficha.data.proposta.ultima?.composicao.valor_proposto_centavos ?? null : ficha.data.valor_proposto_centavos} /> : null}
          <nav aria-label="Seções do processo" className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
            {tabs.map(([k, l]) => (
              <button key={k} type="button" aria-current={aba === k ? "page" : undefined} onClick={() => setAba(k)}
                className={cx("min-h-11 shrink-0 rounded-full border px-4 text-sm font-medium focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring", aba === k ? "border-primary bg-primary text-primary-foreground" : "border-border bg-background hover:bg-accent")}>
                {l}
              </button>
            ))}
          </nav>
          {aba === "trilhas" ? <TabTrilhas ficha={ficha.data} dono={papel === "dono"} /> : null}
          {aba === "docs" ? <TabDocumentos processoId={id} podeExportar={ficha.data.pode.exportar_pasta} encerrado={ficha.data.fase === "encerrado"} /> : null}
          {aba === "contrato" ? <TabContrato processoId={id} emProposta={ficha.data.fase === "proposta"} /> : null}
          {aba === "cmt" ? <TabComentarios processoId={id} /> : null}
          {aba === "hist" ? <TabHistorico processoId={id} /> : null}
          {aba === "status" ? <TabStatus processoId={id} corretor={false} /> : null}
        </>
      ) : null}
    </div>
  );
}
