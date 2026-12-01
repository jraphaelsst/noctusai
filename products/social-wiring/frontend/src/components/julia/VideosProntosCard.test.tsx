/** Vídeos Prontos card: honest loading/error, the suggested group preselected (unsaved, said so), the switch saves the
 * group + privacy and WRITES the cache, a refusal is shown (never silent) and rolls the cache back, member = read-only. */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const api = vi.hoisted(() => ({ get: vi.fn(), put: vi.fn() }));
vi.mock("@/lib/api", () => ({ api }));
const toast = vi.hoisted(() => ({ success: vi.fn(), error: vi.fn() }));
vi.mock("sonner", () => ({ toast }));
const h = vi.hoisted(() => ({ admin: true }));
vi.mock("@noctusai/lib/design-system", async (orig) => ({
  ...(await orig<typeof import("@noctusai/lib/design-system")>()),
  useIsOrgAdmin: () => h.admin,
}));

import { VideosProntosCard } from "./VideosProntosCard";
import { juliaVideosProntosKeys, type VideosProntosConfig } from "@/hooks/useJuliaVideosProntos";

const GRUPO = "120363369180055435@g.us";
const OUTRO = "120363000000000001@g.us";

const base = (over: Partial<VideosProntosConfig> = {}): VideosProntosConfig => ({
  configurado: false,
  config: null,
  conexoes: [{ id: "c1", label: "Linha 1" }],
  grupos: [
    { connection_id: "c1", chat_id: OUTRO, title: "Corretores" },
    { connection_id: "c1", chat_id: GRUPO, title: "Vídeos Prontos ONE" },
  ],
  grupo_sugerido: { connection_id: "c1", chat_id: GRUPO },
  privacidades: ["public", "unlisted", "private"],
  ...over,
});

const salvo = (ativo: boolean): VideosProntosConfig =>
  base({
    configurado: true,
    config: { ativo, connection_id: "c1", chat_id: GRUPO, privacy_status: "public", updated_at: "2026-11-28T10:00:00Z" },
  });

function renderCard(seed?: VideosProntosConfig) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } });
  if (seed) qc.setQueryData(juliaVideosProntosKeys.config(), seed);
  render(
    <QueryClientProvider client={qc}>
      <VideosProntosCard />
    </QueryClientProvider>,
  );
  return qc;
}

const sw = () => screen.getByRole("switch") as HTMLButtonElement;
const cached = (qc: QueryClient) => qc.getQueryData(juliaVideosProntosKeys.config()) as VideosProntosConfig;

beforeEach(() => {
  vi.clearAllMocks();
  h.admin = true;
});
afterEach(cleanup);

describe("VideosProntosCard", () => {
  it("shows a loading state, then the error state when the read fails", async () => {
    api.get.mockRejectedValue(new Error("boom"));
    renderCard();
    expect(screen.getByTestId("vp-carregando")).toBeTruthy();
    expect(await screen.findByRole("alert")).toBeTruthy();
  });

  it("not configured: preselects the 'Vídeos Prontos' group, says it is unsaved, switch off", () => {
    renderCard(base());
    expect((screen.getByTestId("vp-grupo") as HTMLSelectElement).value).toBe(`c1|${GRUPO}`);
    expect(screen.getByTestId("vp-nao-salvo")).toBeTruthy();
    expect(sw().getAttribute("aria-checked")).toBe("false");
    expect(screen.getByTestId("vp-estado").textContent).toBe("Desativado");
    expect((screen.getByTestId("vp-privacidade") as HTMLSelectElement).value).toBe("public");
  });

  it("turning it on saves the group + privacy and writes the server answer into the cache", async () => {
    api.put.mockResolvedValue({ data: salvo(true) });
    const qc = renderCard(base());
    fireEvent.change(screen.getByTestId("vp-privacidade"), { target: { value: "unlisted" } });
    expect(api.put).not.toHaveBeenCalled(); // not configured yet: the choice waits for the switch
    fireEvent.click(sw());
    await waitFor(() =>
      expect(api.put).toHaveBeenCalledWith("/api/julia/videos-prontos/config", {
        connection_id: "c1", chat_id: GRUPO, privacy_status: "unlisted", ativo: true,
      }),
    );
    await waitFor(() => expect(cached(qc).config?.ativo).toBe(true));
    expect(toast.success).toHaveBeenCalledWith("Vídeos Prontos ativado");
  });

  it("configured: changing the group saves at once", async () => {
    api.put.mockResolvedValue({ data: { ...salvo(true), config: { ...salvo(true).config!, chat_id: OUTRO } } });
    const qc = renderCard(salvo(true));
    fireEvent.change(screen.getByTestId("vp-grupo"), { target: { value: `c1|${OUTRO}` } });
    await waitFor(() =>
      expect(api.put).toHaveBeenCalledWith("/api/julia/videos-prontos/config", {
        connection_id: "c1", chat_id: OUTRO, privacy_status: "public", ativo: true,
      }),
    );
    await waitFor(() => expect(cached(qc).config?.chat_id).toBe(OUTRO));
  });

  it("a refusal is shown under the card, toasted, and the cache rolls back", async () => {
    api.put.mockRejectedValue(new Error("A configuração dos Vídeos Prontos restrito a administradores."));
    const qc = renderCard(salvo(true));
    fireEvent.click(sw());
    expect(await screen.findByTestId("vp-erro")).toBeTruthy();
    expect(toast.error).toHaveBeenCalled();
    await waitFor(() => expect(cached(qc).config?.ativo).toBe(true));
  });

  it("a member sees the state but cannot change it", () => {
    h.admin = false;
    renderCard(salvo(true));
    expect(sw().disabled).toBe(true);
    expect((screen.getByTestId("vp-grupo") as HTMLSelectElement).disabled).toBe(true);
  });

  it("no group on the lines: explains how to make one appear; the switch cannot go on", () => {
    renderCard(base({ grupos: [], grupo_sugerido: null }));
    expect(screen.getByTestId("vp-sem-grupos")).toBeTruthy();
    expect(sw().disabled).toBe(true);
  });
});
