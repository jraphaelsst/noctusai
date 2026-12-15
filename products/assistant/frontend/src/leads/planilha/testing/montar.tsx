/** Test harness: the Leads module with the report page and the owner's settings, over the real seed query client. */
import { render } from "@testing-library/react";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import type { ReactElement } from "react";

import { ConfirmProvider } from "@noctusai/lib/components";
import { setPreVendaApi } from "@/leads/api";
import { adaptador as adaptadorDoQuadro } from "@/leads/testing/goldens";
import { ABAS_LEADS } from "@/pages/leads/abas";
import LeadFicha from "@/pages/leads/LeadFicha";
import LeadsLista from "@/pages/leads/LeadsLista";
import RelatorioLeads from "@/pages/leads/RelatorioLeads";
import { cliente } from "@/processos/testing/montar";
import { setPlanilhaApi } from "../api";
import { adaptador } from "./goldens";

const Endereco = () => { const { pathname, search } = useLocation(); return <i hidden data-testid="endereco">{pathname + search}</i>; };

export function montarPlanilha(path: string, o: Parameters<typeof adaptador>[0] & { papeis?: string[]; tela?: ReactElement } = {}) {
  const r = adaptador(o);
  setPlanilhaApi(r.api);
  setPreVendaApi(adaptadorDoQuadro({ papeis: o.papeis ?? ["coordenacao"] }).api);
  const qc = cliente();
  render(
    <QueryClientProvider client={qc}>
      <ConfirmProvider>
        <MemoryRouter initialEntries={[path]}>
          <Endereco />
          {o.tela ?? (
            <Routes>
              <Route path="/leads" element={<LeadsLista />} />
              {ABAS_LEADS.map((aba) => <Route key={aba} path={`/leads/${aba}`} element={<LeadsLista />} />)}
              <Route path="/leads/relatorios/:id" element={<RelatorioLeads />} />
              <Route path="/leads/:id/*" element={<LeadFicha />} />
            </Routes>
          )}
        </MemoryRouter>
      </ConfirmProvider>
    </QueryClientProvider>,
  );
  return { ...r, qc };
}
export const desmontar = () => { setPlanilhaApi(null); setPreVendaApi(null); };
