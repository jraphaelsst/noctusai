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

// what GET /config answers (the "server" state); a successful PUT moves it, like the real API
let configNoServidor: VideosProntosConfig | undefined;

const sw = () => screen.getByRole("switch") as HTMLButtonElement;
const cached = (qc: QueryClient) => qc.getQueryData(juliaVideosProntosKeys.config()) as VideosProntosConfig;

beforeEach(() => {
  vi.clearAllMocks();
  configNoServidor = undefined;
  h.admin = true;
  // the latest-submission read (`/ultima`): nothing yet unless a test says otherwise. Routed BY URL: the save's
  // settle re-reads `/config`, and a blanket `null` there would wipe the config the test just saved.
  api.get.mockImplementation(async (url: string) => {
    if (url.endsWith("/ultima")) return { data: null };
    if (url.endsWith("/config")) return { data: configNoServidor ?? base() };
    throw new Error(`unexpected GET ${url}`);
  });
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
    api.put.mockImplementation(async () => ((configNoServidor = salvo(true)), { data: salvo(true) }));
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
    const novo = { ...salvo(true), config: { ...salvo(true).config!, chat_id: OUTRO } };
    api.put.mockImplementation(async () => ((configNoServidor = novo), { data: novo }));
    configNoServidor = salvo(true);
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
    configNoServidor = salvo(true);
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

describe("VideosProntosCard — último envio (progress)", () => {
  const ultima = {
    submissao: { id: "s1", codigo: "ONE11175", status: "processando", erro: null, tentativas_retry: 0,
                 created_at: "2026-12-02T10:00:00Z", updated_at: "2026-12-02T10:00:00Z" },
    videos: [
      { id: "v1", file_name: "sala.mp4", status: "uploading", stage: "enviando", progress_percent: 60,
        eta_seconds: 300, progress_at: new Date().toISOString() },
      { id: "v2", file_name: "story.mp4", status: "queued", stage: "na_fila", progress_percent: 0,
        queue_position: 2, progress_at: new Date().toISOString(), target_format: "shorts" },
    ],
  };

  it("shows the latest submission with one bar per video, the ETA and the queue position", async () => {
    api.get.mockImplementation(async (url: string) => (url.endsWith("/ultima") ? { data: ultima } : { data: null }));
    renderCard(salvo(true));
    expect(await screen.findByTestId("vp-ultimo-envio")).toBeTruthy();
    expect(screen.getByTestId("vp-ultimo-status").textContent).toBe("Enviando");
    expect(screen.getAllByTestId("vp-video")).toHaveLength(2);
    expect(screen.getByText("~5 min restantes")).toBeTruthy();
    expect(screen.getByText(/Posição 2 na fila/)).toBeTruthy();
  });

  it("nothing posted yet: no section", async () => {
    renderCard(salvo(true));
    await waitFor(() => expect(api.get).toHaveBeenCalled());
    expect(screen.queryByTestId("vp-ultimo-envio")).toBeNull();
  });
});
