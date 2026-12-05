/** The "relatórios sem destino" banner: shown while reports are undelivered and the destination has no WhatsApp. */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const api = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock("@/lib/api", () => ({ api }));

import { RelatoriosSemDestinoBanner } from "./RelatoriosSemDestinoBanner";

function respostas(total: number, telefone: string | null) {
  api.get.mockImplementation(async (url: string) =>
    url.includes("relatorios-sem-destino")
      ? { data: { total, ultimo_em: "2026-12-05T12:00:00Z", destino_com_whatsapp: !!telefone, mostrar: total > 0 && !telefone } }
      : { data: { modo: "usuario", usuario_id: "u1", usuario_nome: "R", telefone_resolvido: telefone } },
  );
}
function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

beforeEach(() => vi.clearAllMocks());
afterEach(cleanup);

describe("RelatoriosSemDestinoBanner", () => {
  it("shows the count and scrolls to the reports card", async () => {
    respostas(3, null);
    const rolar = vi.fn();
    const alvo = document.createElement("div");
    alvo.setAttribute("data-testid", "relatorios-card");
    alvo.scrollIntoView = rolar;
    document.body.appendChild(alvo);
    wrap(<RelatoriosSemDestinoBanner isAdmin />);
    expect((await screen.findByTestId("relatorios-sem-destino-total")).textContent).toBe("3 relatórios da Julia não foram entregues");
    fireEvent.click(screen.getByTestId("relatorios-sem-destino-ir"));
    expect(rolar).toHaveBeenCalled();
    alvo.remove();
  });

  it("singular wording for one report", async () => {
    respostas(1, null);
    wrap(<RelatoriosSemDestinoBanner isAdmin />);
    expect((await screen.findByTestId("relatorios-sem-destino-total")).textContent).toBe("1 relatório da Julia não foi entregue");
  });

  it("is silent when nothing is undelivered, when a WhatsApp is set, and for non-admins", async () => {
    respostas(0, null);
    const a = wrap(<RelatoriosSemDestinoBanner isAdmin />);
    await new Promise((r) => setTimeout(r, 30));
    expect(screen.queryByTestId("relatorios-sem-destino-banner")).toBeNull();
    a.unmount();
    respostas(2, "+5511900001111");
    const b = wrap(<RelatoriosSemDestinoBanner isAdmin />);
    await new Promise((r) => setTimeout(r, 30));
    expect(screen.queryByTestId("relatorios-sem-destino-banner")).toBeNull();
    b.unmount();
    api.get.mockClear();
    respostas(2, null);
    wrap(<RelatoriosSemDestinoBanner isAdmin={false} />);
    await new Promise((r) => setTimeout(r, 30));
    expect(screen.queryByTestId("relatorios-sem-destino-banner")).toBeNull();
    expect(api.get).not.toHaveBeenCalled();
  });
});
