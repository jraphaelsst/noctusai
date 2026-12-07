/** "Conversas de teste" — state per allow-listed number, plain-language meaning, Retomar / Reiniciar teste, pt-BR / São Paulo time. */
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { installFetch } from "@/api/studio/__fixtures__/fetchMock";
import type { ConversaTeste, ConversasTeste } from "@/api/studio/types-julia";
import { CONTROLE, KEY } from "./juliaFixtures";
import { renderWith } from "./harness";

vi.mock("@/lib/api", async () => {
  const { createApiClient } = await import("@noctusai/lib/api");
  const { TEST_BASE_URL: base } = await import("@/api/studio/__fixtures__/fetchMock");
  return { api: createApiClient({ getBaseUrl: () => base, getAuthToken: async () => "t" }) };
});
const mockPlatform = vi.fn(() => true);
vi.mock("@/hooks/useIsAdmin", () => ({ useIsAdmin: () => true }));
vi.mock("@/hooks/useIsPlatformAdmin", () => ({ useIsPlatformAdmin: () => mockPlatform() }));

import { ControlesCard } from "@/components/studio/ControlesCard";
import { dataHora } from "@/components/studio/ConversasDeTesteSection";

const C = `/api/studio/agents/${KEY}/controle`;
const T = `/api/studio/plataforma/agentes/${KEY}/conversas-de-teste`;
const TID = "11111111-1111-4111-8111-111111111111";

const PAUSADA: ConversaTeste = {
  numero: "+5511999990000", org_id: "o1", org_nome: "One Consultoria", thread_id: TID, nome: "Avaliador", estado: "pausado",
  motivo: "pedido_humano", motivo_rotulo: "o lead pediu para falar com uma pessoa", desde: "2026-12-02T15:30:00Z", pausado_ate: null,
  ultima_mensagem_em: "2026-12-05T17:05:00Z",
  significado: "Pausada: um humano assumiu (ou o agente passou a vez); o agente não responde até alguém retomar.",
  pode_retomar: true, pode_reiniciar: true,
};
const painel = (c: ConversaTeste[], resumo = { abertas: 0, pausadas: 1, concluidas: 0, encerradas: 0 }): ConversasTeste => ({
  agent_key: KEY, numeros: [{ numero: PAUSADA.numero, nome: "Avaliador", origem: "avaliador" }], conversas: c, resumo,
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  mockPlatform.mockReturnValue(true);
});

describe("Conversas de teste", () => {
  it("formats the time in pt-BR, São Paulo", () => {
    expect(dataHora("2026-12-05T17:05:00Z")).toBe("05/12/2026 14:05");
    expect(dataHora(null)).toBe("—");
    expect(dataHora("lixo")).toBe("—");
  });

  it("shows the state, the reason, since when and what it means; the counter also counts the paused ones", async () => {
    installFetch([
      { method: "GET", path: C, body: { ...CONTROLE, threads_abertas: 0, threads_pausadas: 1, threads_concluidas: 2 } },
      { method: "GET", path: T, body: painel([PAUSADA]) },
    ]);
    renderWith(<ControlesCard agentKey={KEY} />);
    const chave = `${PAUSADA.numero}-${TID}`;
    expect((await screen.findByTestId(`conversa-teste-estado-${chave}`)).textContent).toBe("Pausada");
    expect(screen.getByTestId(`conversa-teste-significado-${chave}`).textContent).toContain("um humano assumiu");
    expect(screen.getByTestId(`conversa-teste-${chave}`).textContent).toContain("02/12/2026 12:30");
    expect(screen.getByTestId(`conversa-teste-${chave}`).textContent).toContain("o lead pediu para falar com uma pessoa");
    expect(screen.getByTestId("conversas-teste-resumo").textContent).toContain("1 pausada(s)");
    expect(screen.getByTestId("controle-abertas").textContent).toBe("0");
    expect(screen.getByTestId("controle-pausadas").textContent).toBe("1");
    expect(screen.getByTestId("controle-concluidas").textContent).toBe("2");
  });

  it("Retomar posts to the thread and draws the server's answer", async () => {
    const depois = { ...PAUSADA, estado: "ativo" as const, significado: "Ativa: o agente responde nesta conversa.", pode_retomar: false };
    const novo = painel([depois], { abertas: 1, pausadas: 0, concluidas: 0, encerradas: 0 });
    const net = installFetch([
      { method: "GET", path: C, body: CONTROLE },
      { method: "GET", path: T, bodies: [painel([PAUSADA]), novo] }, // the refetch after the write sees the server's new state
      { method: "POST", path: `${T}/${TID}/retomar`, body: novo },
    ]);
    renderWith(<ControlesCard agentKey={KEY} />);
    fireEvent.click(await screen.findByTestId(`conversa-teste-retomar-${PAUSADA.numero}-${TID}`));
    await waitFor(() => expect(net.calls.some((c) => c.method === "POST" && c.path.endsWith("/retomar"))).toBe(true));
    await waitFor(() => expect(screen.getByTestId(`conversa-teste-estado-${PAUSADA.numero}-${TID}`).textContent).toBe("Ativa"));
  });

  it("Reiniciar teste leaves the number with no conversation", async () => {
    const vazia: ConversaTeste = { ...PAUSADA, thread_id: null, estado: null, motivo: null, motivo_rotulo: null, desde: null, ultima_mensagem_em: null, significado: "Sem conversa: a próxima mensagem deste número abre uma conversa nova.", pode_retomar: false, pode_reiniciar: false };
    const novo = painel([vazia], { abertas: 0, pausadas: 0, concluidas: 0, encerradas: 0 });
    installFetch([
      { method: "GET", path: C, body: CONTROLE },
      { method: "GET", path: T, bodies: [painel([PAUSADA]), novo] },
      { method: "POST", path: `${T}/${TID}/reiniciar`, body: novo },
    ]);
    renderWith(<ControlesCard agentKey={KEY} />);
    fireEvent.click(await screen.findByTestId(`conversa-teste-reiniciar-${PAUSADA.numero}-${TID}`));
    expect((await screen.findByTestId(`conversa-teste-estado-${PAUSADA.numero}-sem`)).textContent).toBe("Sem conversa");
  });

  it("a refusal is shown, never swallowed", async () => {
    installFetch([
      { method: "GET", path: C, body: CONTROLE },
      { method: "GET", path: T, body: painel([PAUSADA]) },
      { method: "POST", path: `${T}/${TID}/reiniciar`, status: 409, body: { detail: "A Julia está respondendo agora; tente de novo em instantes.", code: "turn_in_progress" } },
    ]);
    renderWith(<ControlesCard agentKey={KEY} />);
    fireEvent.click(await screen.findByTestId(`conversa-teste-reiniciar-${PAUSADA.numero}-${TID}`));
    expect((await screen.findByTestId("conversas-teste-erro")).textContent).toContain("respondendo");
  });

  it("is not rendered (and never fetched) for anyone but a platform admin", async () => {
    mockPlatform.mockReturnValue(false);
    const net = installFetch([{ method: "GET", path: C, body: CONTROLE }]);
    renderWith(<ControlesCard agentKey={KEY} />);
    await screen.findByTestId("controles-card");
    expect(screen.queryByTestId("conversas-teste")).toBeNull();
    expect(net.calls.some((c) => c.path === T)).toBe(false);
  });
});
