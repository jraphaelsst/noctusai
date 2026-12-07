/** Shared test harness: the real seed query client (its global error toast is what must stay silent) + the three routes. */
import { render, fireEvent, act, screen } from "@testing-library/react";
import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import type { ReactElement } from "react";

import { createQueryClient } from "@noctusai/lib";
import { ConfirmProvider } from "@noctusai/lib/components";
import { ABAS_PROCESSOS } from "@/pages/processos/abas";
import ProcessosLista from "@/pages/processos/ProcessosLista";
import ProcessoFicha from "@/pages/processos/ProcessoFicha";
import RegistrarProposta from "@/pages/processos/RegistrarProposta";

export function cliente(): QueryClient {
  const qc = createQueryClient();
  qc.setDefaultOptions({ queries: { retry: false, staleTime: 0 } });
  // In CI the seed resolves its own copy of query-core, so the same class has two nominal types; the instance is the real one.
  return qc as unknown as QueryClient;
}

export function montar(path: string) {
  const qc = cliente();
  render(
    <QueryClientProvider client={qc}>
      <ConfirmProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/processos" element={<ProcessosLista />} />
            {ABAS_PROCESSOS.map((aba) => <Route key={aba} path={`/processos/${aba}`} element={<ProcessosLista />} />)}
            <Route path="/processos/novo" element={<RegistrarProposta />} />
            <Route path="/processos/:id/*" element={<ProcessoFicha />} />
          </Routes>
        </MemoryRouter>
      </ConfirmProvider>
    </QueryClientProvider>,
  );
  return qc;
}

export function montarNo(el: ReactElement) {
  const qc = cliente();
  render(<QueryClientProvider client={qc}><ConfirmProvider><MemoryRouter>{el}</MemoryRouter></ConfirmProvider></QueryClientProvider>);
  return qc;
}

/** The few gestures the tests need, over fireEvent (the product does not depend on user-event). */
export const ator = {
  click: (el: Element) => { fireEvent.click(el); },
  type: (el: Element, texto: string) => { fireEvent.change(el, { target: { value: texto } }); },
  choose: (el: Element, valor: string) => { fireEvent.change(el, { target: { value: valor } }); },
};

/** Opens every closed `<details>` (their children mount on first open) and lets the reads settle. */
export async function abrirTudo() {
  for (let i = 0; i < 3; i++) {
    document.querySelectorAll("details:not([open])").forEach((d) => {
      (d as HTMLDetailsElement).open = true;
      d.dispatchEvent(new Event("toggle"));
    });
    await act(async () => { await new Promise((r) => setTimeout(r, 30)); });
  }
}

/** What the user can read, minus the goldens' own placeholder text ("Texto de <chave>" is a golden artefact, not UI). */
export const textoVisivel = (): string => (document.body.textContent ?? "").replace(/Texto de [\w]+/g, "");

export function semCodigoCru(texto: string): void {
  const crus = texto.match(/\b[a-z0-9]+(?:_[a-z0-9]+)+\b/g);
  if (crus) throw new Error(`código cru na tela: ${[...new Set(crus)].join(", ")}`);
  for (const ruim of ["undefined", "NaN", "[object"]) if (texto.includes(ruim)) throw new Error(`"${ruim}" na tela`);
}
export const pronta = () => screen;
