/**
 * Floating WhatsApp chat window (sw-whatsapp-chat-janela): the button (disabled without a phone, opens the dock
 * window), the window's states (resolving / line label / opt-out refusal / Julia pausada + resume), the send writing
 * into the history cache, and the per-line inbox page (configured vs the SDR-fallback empty state). The API module is
 * the external seam (mocked); the realtime stream is replaced by a no-op (no EventSource in jsdom).
 */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";

const api = vi.hoisted(() => ({ get: vi.fn(), put: vi.fn(), patch: vi.fn(), post: vi.fn(), delete: vi.fn() }));
vi.mock("@/lib/api", () => ({ api }));
vi.mock("@noctusai/seed/infra", () => ({ api, getAuthToken: () => "t" }));
vi.mock("@/hooks/useWhatsAppChats", async (importOriginal) => {
  const mod = await importOriginal<typeof import("@/hooks/useWhatsAppChats")>();
  return { ...mod, useWhatsAppRealtime: () => undefined };
});

import { WhatsAppButton } from "./WhatsAppButton";
import { WhatsAppChatDockProvider } from "./WhatsAppChatDock";
import { CaixaConversasPage } from "./CaixaConversasPage";
import { frenteOfRoute } from "@/nav/frentes";

const CONTATO = { tipo: "lead" as const, id: "lead-1", nome: "Ana", telefone: "(11) 98888-7777" };
const CHAT = "5511988887777@c.us";

function conversa(over: Record<string, unknown> = {}) {
  return {
    contato: { tipo: "lead", ref: "lead-1", nome: "Ana", telefone: "+5511988887777", telefone_exibicao: "(11) 98888-7777" },
    frente: "leads_followup", chat_id: CHAT, connection_id: "c1",
    linha: { tipo: "sdr", motivo: "sem_configuracao", connection_id: "c1", rotulo: "Linha da Julia", julia: true },
    opt_out: { lead_ref: null, verificado: true, opt_out_ativo: false, opt_out_em: null, motivo: null, origem: null },
    julia: { thread_id: "t", estado: "ativo", pausado: false, reengajamento_suprimido: null, motivo: null, fonte: "agents" },
    ...over,
  };
}

function setupApi({ conv = conversa(), estado = conv.julia, mensagens = [] as unknown[] } = {}) {
  api.post.mockImplementation((url: string) => {
    if (url === "/api/whatsapp-chat/conversa") return Promise.resolve({ data: conv });
    if (url.endsWith("/read")) return Promise.resolve({ chat_id: CHAT, unread_count: 0 });
    return Promise.reject(new Error(`unexpected POST ${url}`));
  });
  api.get.mockImplementation((url: string) => {
    if (url.includes("/messages")) return Promise.resolve({ items: [...mensagens], next_before: null }); // a fresh body per read, like the network
    if (url.endsWith("/agente")) return Promise.resolve({ data: estado });
    return Promise.reject(new Error(`unexpected GET ${url}`));
  });
}

function wrap(ui: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <WhatsAppChatDockProvider>{ui}</WhatsAppChatDockProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => Object.values(api).forEach((f) => f.mockReset()));
afterEach(cleanup);

describe("WhatsAppButton", () => {
  it("is disabled and says why without a phone", () => {
    wrap(<WhatsAppButton contact={{ ...CONTATO, telefone: null }} />);
    const b = screen.getByTestId("whatsapp-button") as HTMLButtonElement;
    expect(b.disabled).toBe(true);
    expect(b.getAttribute("title")).toContain("Sem telefone");
  });

  it("opens the floating window with the line and the stored history", async () => {
    setupApi({ mensagens: [{ id: "m1", chat_id: CHAT, direction: "inbound", body: "Olá!", created_at: new Date().toISOString(),
      provider_message_id: null, ack: null, acked_at: null, structured_payload: null }] });
    wrap(<WhatsAppButton contact={CONTATO} />);
    fireEvent.click(screen.getByTestId("whatsapp-button"));
    expect(await screen.findByTestId("wa-janela")).toBeTruthy();
    expect((await screen.findByTestId("wa-linha")).textContent).toContain("Linha da Julia");
    expect(await screen.findByText("Olá!")).toBeTruthy();
    expect(await screen.findByTestId("wa-julia-ativa")).toBeTruthy();
    expect(api.post).toHaveBeenCalledWith("/api/whatsapp-chat/conversa", expect.objectContaining({
      contato: { tipo: "lead", ref: "lead-1", nome: "Ana", telefone: "(11) 98888-7777" },
    }));
  });

  it("shows the opt-out reason and blocks the send", async () => {
    setupApi({ conv: conversa({ opt_out: { lead_ref: "x", verificado: true, opt_out_ativo: true, opt_out_em: "2026-11-01", motivo: "pediu", origem: "lead" } }) });
    wrap(<WhatsAppButton contact={CONTATO} />);
    fireEvent.click(screen.getByTestId("whatsapp-button"));
    const aviso = await screen.findByTestId("wa-opt-out");
    expect(aviso.textContent).toContain("opt-out");
    expect(aviso.textContent).toContain("pediu");
    fireEvent.change(screen.getByLabelText("Mensagem"), { target: { value: "oi" } });
    fireEvent.click(screen.getByLabelText("Enviar mensagem"));
    expect(await screen.findByText(/Envio bloqueado/)).toBeTruthy();
    expect(api.post).not.toHaveBeenCalledWith("/api/whatsapp-chat/enviar", expect.anything());
  });

  it("a send lands in the history and flips Julia to paused, with a resume action", async () => {
    // the server's state: the settle refetches after the send must read the stored message + the pause back
    const historico: unknown[] = [];
    const servidor = { pausado: false };
    const julia = () => ({ ...conversa().julia, pausado: servidor.pausado, estado: servidor.pausado ? "pausado" : "ativo" });
    setupApi({ mensagens: historico });
    api.get.mockImplementation((url: string) => {
      if (url.includes("/messages")) return Promise.resolve({ items: [...historico], next_before: null });
      if (url.endsWith("/agente")) return Promise.resolve({ data: julia() });
      return Promise.reject(new Error(`unexpected GET ${url}`));
    });
    api.post.mockImplementation((url: string) => {
      if (url === "/api/whatsapp-chat/conversa") return Promise.resolve({ data: conversa({ julia: julia() }) });
      if (url.endsWith("/read")) return Promise.resolve({ chat_id: CHAT, unread_count: 0 });
      if (url === "/api/whatsapp-chat/enviar") {
        const mensagem = { id: "m9", chat_id: CHAT, direction: "outbound", body: "Tudo bem?", created_at: new Date().toISOString(),
          provider_message_id: "p", ack: null, acked_at: null, structured_payload: null };
        historico.unshift(mensagem);
        servidor.pausado = true;
        return Promise.resolve({ data: {
          mensagem,
          chat_id: CHAT, connection_id: "c1", julia_pausada: true,
          linha: { tipo: "sdr", motivo: "sem_configuracao", connection_id: "c1", rotulo: "Linha da Julia", julia: true },
        } });
      }
      return Promise.resolve({});
    });
    api.patch.mockResolvedValue({ chat_id: CHAT, agente_pausado: false });
    wrap(<WhatsAppButton contact={CONTATO} />);
    fireEvent.click(screen.getByTestId("whatsapp-button"));
    await screen.findByTestId("wa-julia-ativa");
    await screen.findByText("Nenhuma mensagem ainda.");
    fireEvent.change(screen.getByLabelText("Mensagem"), { target: { value: "Tudo bem?" } });
    fireEvent.click(screen.getByLabelText("Enviar mensagem"));
    expect(await screen.findByText("Tudo bem?")).toBeTruthy();
    expect(await screen.findByTestId("wa-julia-pausada")).toBeTruthy();
    fireEvent.click(screen.getByText("Retomar Julia"));
    await waitFor(() => expect(api.patch).toHaveBeenCalledWith(
      `/api/whatsapp/connections/c1/chats/${encodeURIComponent(CHAT)}/agente`, { pausado: false }));
  });
});

describe("CaixaConversasPage", () => {
  it("unconfigured line: explains the SDR fallback and lists my conversations from the area", async () => {
    api.get.mockImplementation((url: string) => url === "/api/whatsapp-chat/caixas/redes_sociais"
      ? Promise.resolve({ data: { frente: "redes_sociais", configurada: false, linhas: [], fallback: {
          connection_id: "c1", rotulo: "Linha da Julia", motivo: null,
          chats: [{ chat_id: CHAT, title: "Ana", last_message_at: null, last_message_preview: "Oi", last_direction: "outbound",
            unread_count: 0, last_read_at: null, archived: false, pinned: false, agente_pausado: false,
            contato_tipo: "lead", contato_ref: "lead-1" }] } } })
      : Promise.reject(new Error(url)));
    wrap(<CaixaConversasPage frente="redes_sociais" area="Marketing" />);
    expect(await screen.findByText(/ainda não está configurada/)).toBeTruthy();
    expect(screen.getByText(/linha principal \(SDR\)/)).toBeTruthy();
    expect(screen.getByText("Ana")).toBeTruthy();
  });

  it("unconfigured line with nothing sent yet: empty state", async () => {
    api.get.mockResolvedValue({ data: { frente: "juridico", configurada: false, linhas: [],
      fallback: { connection_id: "c1", rotulo: null, motivo: null, chats: [] } } });
    wrap(<CaixaConversasPage frente="juridico" area="Jurídico" />);
    expect(await screen.findByTestId("caixa-vazia")).toBeTruthy();
  });

  it("error state offers a retry", async () => {
    api.get.mockRejectedValue(new Error("boom"));
    wrap(<CaixaConversasPage frente="juridico" area="Jurídico" />);
    expect(await screen.findByText("Não foi possível carregar as conversas.")).toBeTruthy();
  });
});

describe("nav", () => {
  it("each inbox page carries its frente", () => {
    expect(frenteOfRoute("conversas_juridico")).toBe("juridico");
    expect(frenteOfRoute("conversas_administrativo")).toBe("central_demandas");
    expect(frenteOfRoute("conversas_marketing")).toBe("redes_sociais");
  });
});
