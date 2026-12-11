/**
 * `/processos/novo` -- the door of the proposal form. EVERY proposal comes from a lead (and from a visit that happened): the form opens only with a
 * lead carried in the navigation state ("Fazer proposta" on the lead). Without one -- an old link, a bookmark -- nothing is created: the screen says to
 * start from the lead and takes the person to Leads, so the property never shows sold with nobody knowing who bought it.
 */
import { Link, useLocation } from "react-router-dom";
import { WorkScreen } from "@noctusai/lib/components";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { PAGE, useAoAbrir } from "@/processos/components/ui";
import type { EstadoProposta } from "@/pages/leads/LeadFicha";
import RegistrarProposta from "./RegistrarProposta";

function ComeceNoLead() {
  useAoAbrir("Comece pelo lead");
  useBreadcrumbTrail([{ label: "Processos", href: "/processos" }, { label: "Comece pelo lead" }]);
  return (
    <WorkScreen>
      <div className={PAGE} data-testid="comece-pelo-lead">
        <h1 className="text-xl font-semibold">Comece pelo lead</h1>
        <p className="mt-2 max-w-[60ch]">Toda proposta nasce de um lead, depois de uma visita. Assim fica registrado quem está comprando e qual imóvel. Abra o lead do cliente e use "Fazer proposta".</p>
        <Link to="/leads" className="ws-link mt-4 inline-flex min-h-11 items-center font-semibold">Ir para os leads</Link>
      </div>
    </WorkScreen>
  );
}

export default function NovaPropostaRota() {
  const lead = (useLocation().state as Partial<EstadoProposta> | null)?.lead ?? null;
  return lead ? <RegistrarProposta /> : <ComeceNoLead />;
}
