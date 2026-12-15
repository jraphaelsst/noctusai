/** `/leads/relatorios/:id` -- one report of the leads (the link of the WhatsApp / e-mail notice opens here). */
import { useParams } from "react-router-dom";
import { Link } from "react-router-dom";
import { BackLink, WorkReadError, WorkScreen } from "@noctusai/lib/components";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { ListSkeleton, Meta, PAGE, useAoAbrir } from "@/processos/components/ui";
import { toProcessoError } from "@/processos/errors";
import { ehEquipe, useEuLead } from "@/leads/hooks";
import { Estados } from "@/leads/components/Estados";
import { RelatorioAberto } from "@/leads/planilha/components/RelatorioAberto";
import { useRelatorio } from "@/leads/planilha/hooks";
import { tituloDoRelatorio } from "@/leads/planilha/palavras";

export default function RelatorioLeads() {
  const { id = "" } = useParams();
  const eu = useEuLead();
  const equipe = ehEquipe(eu.data);
  const q = useRelatorio(id, equipe);
  const titulo = q.data ? tituloDoRelatorio(q.data) : "Relatório";
  useAoAbrir(titulo);
  useBreadcrumbTrail([{ label: "Leads", href: "/leads" }, { label: "Relatórios", href: "/leads/relatorios" }, { label: titulo }]);

  if (eu.showSkeleton) return <div className={PAGE}><ListSkeleton rows={4} /></div>;
  if (eu.data && !equipe)
    return <WorkScreen><div className={PAGE} data-testid="sem-acesso"><h1 className="text-xl font-semibold">Você não tem acesso a esta página</h1><Meta>Os relatórios são da equipe de atendimento.</Meta><Link to="/" className="ws-link inline-flex min-h-11 items-center font-semibold">Voltar ao início</Link></div></WorkScreen>;
  if (!eu.data) return <WorkScreen><WorkReadError q={eu} testId="erro-leitura" /></WorkScreen>;
  // an old or mistyped link (a 404, or an id the door does not even accept) is not a failure of the internet
  if (q.isError && !q.data && toProcessoError(q.error).status === 404)
    return <WorkScreen><div data-testid="relatorio-inexistente"><BackLink to="/leads/relatorios">← Todos os relatórios</BackLink><h1 className="text-xl font-semibold">Não achei este relatório</h1><Meta>Confira o link, ou escolha na lista de relatórios.</Meta></div></WorkScreen>;
  return <WorkScreen><Estados q={q} skeletonRows={6} vazio={null}>{(r) => <RelatorioAberto r={r} />}</Estados></WorkScreen>;
}
