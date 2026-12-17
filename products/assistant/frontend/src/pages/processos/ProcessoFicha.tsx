/**
 * `/processos/:id/<aba>` -- ONE case as a record page: a compact header that stays on every tab (property, one muted line, status,
 * the one main action, "Mais ações", the bar of stages) and tabs that are real URLs: Resumo, Negociação, Etapas, Documentos,
 * Atividade, Financeiro. A tab with nothing in it is not drawn (no Etapas before the proposal is accepted). The corretor reads the
 * same shell from `/status` (the didactic view the server allows him), with fewer tabs. Buttons, labels and what each asks for come
 * from the server's `passos_possiveis`; the role from GET /eu.
 */
import { useEffect, useRef, useState } from "react";
import { useLocation, useParams, useSearchParams } from "react-router-dom";
import { SectionTabsPage, WorkBox, WorkScreen, type SectionTab } from "@noctusai/lib/components";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { fDataHora } from "@/processos/format";
import { useCatalogo, useFicha, usePapel, useStatus, useVisto, type WithSignals } from "@/processos/hooks";
import { Arquivos } from "@/processos/components/CasoSecoes";
import { ChecklistDocumentos } from "@/processos/components/caso/ChecklistDocumentos";
import { ChecklistPorEtapa } from "@/processos/components/caso/ChecklistPorEtapa";
import { DadosLidos } from "@/processos/components/caso/DadosLidos";
import { PartesDaVenda } from "@/processos/components/caso/PartesDaVenda";
import { EnvolvidosDaVenda } from "@/processos/components/caso/EnvolvidosDaVenda";
import FinanceiroCard from "@/processos/components/FinanceiroCard";
import { Atividade } from "@/processos/components/caso/Atividade";
import { Cabecalho, type PassoCtx } from "@/processos/components/caso/Cabecalho";
import { EtapasAba, etapaEscolhida } from "@/processos/components/caso/EtapasAba";
import { Negociacao } from "@/processos/components/caso/Negociacao";
import { Resumo } from "@/processos/components/caso/Resumo";
import { distribuir, montarCaso, type AbaCaso } from "@/processos/components/caso/modelo";
import { Estados, ListSkeleton, PAGE, useAoAbrir } from "@/processos/components/ui";

export { comoTerminou } from "@/processos/components/caso/modelo";

function useMarcarVisto(id: string, naoVistos: number | undefined) {
  const visto = useVisto(id);
  const feito = useRef<string | null>(null);
  useEffect(() => {
    if (naoVistos && feito.current !== id) {
      feito.current = id;
      visto.mutate();
    }
    // `visto` is a stable mutation handle; the reading cursor moves once per opened case.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, naoVistos]);
}

/** The surface of a tab that has no box of its own: white, a hairline and a soft shadow. */
const Folha = ({ children }: { children: React.ReactNode }) => <WorkBox as="div">{children}</WorkBox>;

export default function ProcessoFicha() {
  const { id = "" } = useParams();
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const papel = usePapel();
  const corretor = papel === "corretor";
  const dono = papel === "dono";
  const ficha = useFicha(id, !!papel && !corretor);
  const status = useStatus(id, corretor);
  const catalogo = useCatalogo();
  // What just happened, from ANY button of the case (also those in a drawer, which can leave once they go through).
  const [aviso, setAviso] = useState<string | null>((useLocation().state as { mensagem?: string } | null)?.mensagem ?? null);
  const titulo = (corretor ? status.data?.imovel.titulo : ficha.data?.imovel.titulo) ?? "";
  useAoAbrir(titulo || "Processo");
  useBreadcrumbTrail([{ label: "Processos", href: "/processos" }, { label: titulo || "Processo" }]);
  const naoVistosAgora = corretor ? status.data?.nao_vistos : ficha.data?.nao_vistos;
  useMarcarVisto(id, naoVistosAgora);
  // The unread count of the moment the case was opened (the cursor moves at once, so the live number is 0 right away).
  const novos = useRef<number | null>(null);
  if (novos.current === null && naoVistosAgora !== undefined) novos.current = naoVistosAgora;

  if (!papel) return <div className={PAGE}><ListSkeleton rows={3} /></div>;

  const q = (corretor ? status : ficha) as WithSignals<unknown>;
  return (
    <WorkScreen aria-busy={q.isRefreshing || undefined}>
      <Estados q={q} skeletonRows={3} vazio={null}>
        {() => {
          const caso = montarCaso(corretor ? undefined : ficha.data, corretor ? status.data : undefined, catalogo.data, fDataHora);
          if (!caso) return null;
          const aba = (pathname.split("/")[3] || "resumo") as AbaCaso;
          const etapa = etapaEscolhida(caso, params.get("etapa"));
          const d = distribuir(caso, aba, etapa?.trilha ?? null);
          const ctx: PassoCtx = { id, catalogo: catalogo.data, onFeito: setAviso };
          const linhaPublica = status.data?.linha_do_tempo ?? [];
          const comContrato = caso.etapas.some((e) => e.trilha === "contrato");

          const abas: SectionTab[] = [
            { key: "resumo", label: "Resumo", render: () => <Resumo caso={caso} faltando={d.faltando} linhaPublica={linhaPublica} passos={d.doTab} ctx={ctx} /> },
            { key: "negociacao", label: "Negociação", visible: caso.rodadas.length > 0, render: () => <Negociacao caso={caso} passos={d.doTab} ctx={ctx} /> },
            { key: "etapas", label: "Etapas", visible: caso.staff || caso.etapas.length > 0, render: () => <EtapasAba caso={caso} etapa={etapa} passos={d.doTab} ctx={ctx} /> },
            { key: "documentos", label: "Documentos", visible: caso.staff,
              render: () => (
                <div className="space-y-5">
                  <Folha><PartesDaVenda processoId={id} /></Folha>
                  <Folha><EnvolvidosDaVenda processoId={id} /></Folha>
                  {ficha.data?.documentos_por_etapa?.length ? <Folha><ChecklistPorEtapa processoId={id} etapas={ficha.data.documentos_por_etapa} /></Folha> : null}
                  <Folha><ChecklistDocumentos etapas={caso.etapas} comProposta={caso.rodadas.length > 0} /></Folha>
                  <Folha><DadosLidos processoId={id} /></Folha>
                  <Folha><Arquivos processoId={id} etapaAtual={caso.etapaAtual} comContrato={comContrato} onFeito={setAviso} /></Folha>
                </div>
              ) },
            { key: "atividade", label: "Atividade", render: () => <Atividade processoId={id} staff={caso.staff} linhaPublica={linhaPublica} /> },
            { key: "financeiro", label: "Financeiro", visible: dono && caso.staff, render: () => <Folha><FinanceiroCard processoId={id} baseCentavos={caso.valor} /></Folha> },
          ];

          return (
            <SectionTabsPage
              basePath={`/processos/${id}`}
              title="Seções do processo"
              variant="underline"
              className="space-y-5"
              header={<Cabecalho caso={caso} principal={d.principal} menu={d.menu} ctx={ctx} aviso={aviso} aoSumirAviso={() => setAviso(null)} />}
              sections={abas}
            />
          );
        }}
      </Estados>
    </WorkScreen>
  );
}
