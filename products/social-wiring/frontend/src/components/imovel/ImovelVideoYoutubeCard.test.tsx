/** ImovelVideoYoutubeCard — the imóvel's horizontal YouTube video: link, origem, Vista state, edit, resend. */
import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({
  useImovelVideoYoutube: vi.fn(),
  definir: vi.fn(),
  reenviar: vi.fn(),
  reenviarErro: null as Error | null,
}));

vi.mock("@/hooks/useImovelVideoYoutube", () => ({
  useImovelVideoYoutube: m.useImovelVideoYoutube,
  useImovelVideoYoutubeMutations: () => ({
    definir: { mutate: m.definir, isPending: false, error: null, reset: vi.fn() },
    reenviar: { mutate: m.reenviar, isPending: false, error: m.reenviarErro },
  }),
}));

import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { ImovelVideoYoutubeCard } from "./ImovelVideoYoutubeCard";

afterEach(() => {
  cleanup();
  m.useImovelVideoYoutube.mockReset();
  m.definir.mockReset();
  m.reenviar.mockReset();
  m.reenviarErro = null;
});

const URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ";
const video = (vista: object | null, over = {}) => ({
  codigo: "ONE8048",
  youtube_video_id: "dQw4w9WgXcQ",
  youtube_url: URL,
  origem: "julia",
  upload_job_id: null,
  definido_por: null,
  criado_em: "2026-12-15T10:00:00Z",
  atualizado_em: "2026-12-15T10:00:00Z",
  vista,
  ...over,
});
const q = (data: unknown, over = {}) => ({ data, isPending: false, isError: false, error: null, refetch: vi.fn(), ...over });

describe("ImovelVideoYoutubeCard", () => {
  it("shows a skeleton while the first load is pending, never an empty state", () => {
    m.useImovelVideoYoutube.mockReturnValue(q(undefined, { isPending: true }));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    expect(screen.getByTestId("imovel-video-skeleton")).toBeTruthy();
    expect(screen.queryByTestId("imovel-video-vazio")).toBeNull();
  });

  it("shows the load error, never an empty state", () => {
    m.useImovelVideoYoutube.mockReturnValue(q(undefined, { isError: true, error: new Error("boom") }));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    expect(screen.getByTestId("imovel-video-erro-carga")).toBeTruthy();
    expect(screen.queryByTestId("imovel-video-vazio")).toBeNull();
  });

  it("empty: says so and offers to set the video", () => {
    m.useImovelVideoYoutube.mockReturnValue(q(null));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    expect(screen.getByTestId("imovel-video-vazio").textContent).toContain("Nenhum vídeo horizontal");
    fireEvent.click(screen.getByTestId("imovel-video-definir"));
    expect(screen.getByTestId("imovel-video-form")).toBeTruthy();
  });

  it("shows the clickable link, the origem and a sent Vista state without a resend button", () => {
    m.useImovelVideoYoutube.mockReturnValue(q(video({ status: "enviado", detalhe: null })));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    const a = screen.getByTestId("imovel-video-link-atual") as HTMLAnchorElement;
    expect(a.href).toBe(URL);
    expect(a.target).toBe("_blank");
    expect(screen.getByTestId("imovel-video-origem").textContent).toContain("Publicado pela Julia");
    expect(screen.getByTestId("imovel-video-vista-status").getAttribute("data-status")).toBe("enviado");
    expect(screen.queryByTestId("imovel-video-reenviar")).toBeNull();
  });

  it("a permanent failure shows Vista's reason and resends on click", () => {
    const detalhe = "O Vista recusou a alteração (HTTP 400): gera duplicidade. Prováveis cadastros duplicados no Vista: ONE8400.";
    m.useImovelVideoYoutube.mockReturnValue(q(video({ status: "falhou_permanente", detalhe })));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    expect(screen.getByTestId("imovel-video-vista-status").textContent).toContain("Não chegou ao Vista");
    expect(screen.getByTestId("imovel-video-vista-detalhe").textContent).toContain("ONE8400");
    fireEvent.click(screen.getByTestId("imovel-video-reenviar"));
    expect(m.reenviar).toHaveBeenCalledTimes(1);
  });

  it("a legacy row with no outcome reads pendente and can be resent", () => {
    m.useImovelVideoYoutube.mockReturnValue(q(video({ status: "pendente", detalhe: null })));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    expect(screen.getByTestId("imovel-video-vista-status").textContent).toContain("pendente");
    expect(screen.getByTestId("imovel-video-reenviar")).toBeTruthy();
  });

  it("a refused resend is drawn under the button", () => {
    m.reenviarErro = new Error("Vista não configurada");
    m.useImovelVideoYoutube.mockReturnValue(q(video({ status: "falhou_permanente", detalhe: "x" })));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    expect(screen.getByTestId("imovel-video-reenviar-erro").textContent).toContain("Vista não configurada");
  });

  it("edit submits the link and the motivo (PUT) and flags the unsaved draft", () => {
    m.useImovelVideoYoutube.mockReturnValue(q(video({ status: "enviado", detalhe: null })));
    render(<ImovelVideoYoutubeCard codigo="ONE8048" />);
    fireEvent.click(screen.getByTestId("imovel-video-editar"));
    fireEvent.change(screen.getByTestId("imovel-video-link"), { target: { value: "https://youtu.be/9bZkp7q19f0" } });
    fireEvent.change(screen.getByTestId("imovel-video-motivo"), { target: { value: "vídeo novo" } });
    expect(screen.getByTestId("imovel-video-nao-salvo")).toBeTruthy();
    fireEvent.click(screen.getByTestId("imovel-video-salvar"));
    expect(m.definir.mock.calls[0][0]).toEqual({ youtube: "https://youtu.be/9bZkp7q19f0", motivo: "vídeo novo" });
  });
});
