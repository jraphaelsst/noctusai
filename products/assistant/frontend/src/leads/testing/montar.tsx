/** Test harness of the Leads screens: the real seed query client and the routes of the module (plus a stand-in for Nova proposta). */
import { render } from "@testing-library/react";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";

import { ConfirmProvider } from "@noctusai/lib/components";
import { ABAS_LEADS } from "@/pages/leads/abas";
import LeadsLista from "@/pages/leads/LeadsLista";
import LeadFicha from "@/pages/leads/LeadFicha";
import { cliente } from "@/processos/testing/montar";

/** Where "Virou proposta" lands: shows the state it carries, so a test can read what the form would be filled with. */
function ProcessoNovo() {
  const { state } = useLocation();
  return <pre data-testid="processos-novo">{JSON.stringify(state)}</pre>;
}

export function montarLeads(path: string) {
  const qc = cliente();
  render(
    <QueryClientProvider client={qc}>
      <ConfirmProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/leads" element={<LeadsLista />} />
            {ABAS_LEADS.map((aba) => <Route key={aba} path={`/leads/${aba}`} element={<LeadsLista />} />)}
            <Route path="/leads/:id/*" element={<LeadFicha />} />
            <Route path="/processos/novo" element={<ProcessoNovo />} />
          </Routes>
        </MemoryRouter>
      </ConfirmProvider>
    </QueryClientProvider>,
  );
  return qc;
}
