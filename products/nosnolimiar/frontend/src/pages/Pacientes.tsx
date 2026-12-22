/**
 * `/pacientes/*` -- the seed clients organ (noun "Paciente" comes from the backend's `ClientsConfig`):
 *   - `/pacientes`          the list (search, situação, etiquetas); `?lead=<id>` resolves the patient converted from
 *                           that lead (`GET /api/clients?lead_id=`) and redirects to it;
 *   - `/pacientes/agenda`   the calendar: every hour, taken, forecast and free (`./Agenda`) + the month summary;
 *   - `/pacientes/remarcacoes` the patients' requests to reschedule (`./Remarcacoes`);
 *   - `/pacientes/:id`      one patient: the organ's tabs + Acesso da paciente · Anotações da paciente (`?aba=`).
 * `isAdmin` is the UX gate only -- the server enforces admin on deletes and payments.
 */
import * as React from "react";
import { Link, Navigate, Route, Routes, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { ClientDetailPage, ClientsList, type ClientDetailExtraTab } from "@noctusai/lib";
import { Tabs, TabsList, TabsTrigger, useIsOrgAdmin } from "@noctusai/lib/design-system";

import { clientsHooks, PACIENTES_PATH, patientPath } from "@/lib/crm";
import { TEM_DADOS_NO_PORTAL } from "@/lib/portalAdmin";
import { Agenda } from "@/pages/Agenda";
import { Acesso } from "@/pages/paciente/Acesso";
import { Anotacoes } from "@/pages/paciente/Anotacoes";
import { Remarcacoes } from "@/pages/Remarcacoes";

const AGENDA_PATH = `${PACIENTES_PATH}/agenda`;
const EXTRA_TABS: ClientDetailExtraTab[] = [
  { value: "acesso", label: "Acesso da paciente", render: (c) => <Acesso client={c} /> },
  { value: "anotacoes", label: "Anotações da paciente", render: (c) => <Anotacoes clientId={c.id} /> },
];
/** Deleting the record is refused while she still has something in the patients' app (contract §14). */
const recusaDeExcluir = (code: string, { id }: { id: string }) =>
  code === "TEM_DADOS_NO_PORTAL" ? (
    <>
      <p>{TEM_DADOS_NO_PORTAL} Depois, volte aqui para excluir o cadastro.</p>
      <Link to={`${patientPath(id)}?aba=acesso`} className="inline-flex min-h-11 items-center font-semibold underline">
        Abrir “Acesso da paciente”
      </Link>
    </>
  ) : null;
const TABS = ["sessoes", "agenda", "financeiro", "dados", ...EXTRA_TABS.map((t) => t.value)];

function PacientesHeader() {
  const navigate = useNavigate();
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Pacientes</h1>
        <p className="text-sm text-muted-foreground">Quem você atende: sessões, atendimento semanal e financeiro.</p>
      </div>
      <Tabs value="lista" onValueChange={(v) => navigate(v === "agenda" ? AGENDA_PATH : PACIENTES_PATH)}>
        <TabsList aria-label="Visualização dos pacientes">
          <TabsTrigger value="lista" data-testid="pacientes-view-lista">Lista</TabsTrigger>
          <TabsTrigger value="agenda" data-testid="pacientes-view-agenda">Agenda</TabsTrigger>
        </TabsList>
      </Tabs>
    </div>
  );
}

/** `?lead=<id>`: the patient converted from that lead, or an honest "not yet" (never a silent empty list). */
function LeadRedirect({ leadId }: { leadId: string }) {
  const found = clientsHooks.useClientByLead(leadId);
  if (found.data) return <Navigate to={patientPath(found.data.id)} replace />;
  if (found.isError) {
    return (
      <p className="text-sm text-destructive" data-testid="pacientes-lead-erro">
        Não foi possível localizar o paciente deste lead.
      </p>
    );
  }
  if (found.data === null) {
    return (
      <p className="rounded-md border p-3 text-sm text-muted-foreground" data-testid="pacientes-lead-sem-paciente">
        Este lead ainda não virou paciente. Ele vira paciente automaticamente ao entrar na etapa Fechado.
      </p>
    );
  }
  return (
    <p className="text-sm text-muted-foreground" role="status" data-testid="pacientes-lead-carregando">
      Abrindo o paciente…
    </p>
  );
}

function Lista() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const leadId = params.get("lead");
  return (
    <div className="space-y-4" data-testid="pacientes-page">
      <PacientesHeader />
      {leadId && <LeadRedirect leadId={leadId} />}
      <ClientsList hooks={clientsHooks} onOpenClient={(c) => navigate(patientPath(c.id))} />
    </div>
  );
}

function Detalhe() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const aba = params.get("aba") ?? "";
  const tab = TABS.includes(aba) ? aba : "sessoes";
  return (
    <ClientDetailPage
      hooks={clientsHooks}
      clientId={id}
      isAdmin={useIsOrgAdmin()}
      tab={tab}
      extraTabs={EXTRA_TABS}
      renderDeleteRefusal={recusaDeExcluir}
      onTabChange={(next) => setParams(next === "sessoes" ? {} : { aba: next }, { replace: true })}
      onBack={() => navigate(PACIENTES_PATH)}
      onDeleted={() => navigate(PACIENTES_PATH, { replace: true })}
    />
  );
}

export default function Pacientes() {
  return (
    <Routes>
      <Route index element={<Lista />} />
      <Route path="agenda" element={<Agenda />} />
      <Route path="remarcacoes" element={<Remarcacoes />} />
      <Route path=":id" element={<Detalhe />} />
    </Routes>
  );
}
