import React from "react";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/errors";

// A plain function (not `vi.fn`) on purpose: vitest's result tracking of a rejecting `vi.fn` leaks an
// unhandled rejection into the test even though the component awaits it.
let respond: () => Promise<unknown> = () => Promise.resolve();
vi.mock("@/lib/api", () => ({ api: { get: vi.fn(), put: vi.fn(), delete: vi.fn(), post: () => respond() } }));
vi.mock("@/hooks/studio/useProntidao", () => ({
  useProntidao: () => ({ data: { pronto_para_publicar: true, itens: [] }, showSkeleton: false, isRefreshing: false, isError: false, error: null, refetch: () => {} }),
}));
vi.mock("@/hooks/useIsAdmin", () => ({ useIsAdmin: () => true }));
vi.mock("@/hooks/studio/useCompiled", () => ({
  useCompiled: () => ({ data: { hash: "abc", avisos: [] }, showSkeleton: false, isError: false, refetch: vi.fn() }),
}));
vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

import { PublishDraftDialog } from "../PublishDraftDialog";

const draft = { id: "d1", versao: 3, status: "rascunho", notas: null, eval_score: 0.9, compiled_hash: "abc" } as never;
const MSG = "A suíte de mecanismo não está aprovada para o prompt atual";

async function publishRefused(body: Record<string, unknown>) {
  const err = new ApiError(409, MSG, { detail: MSG, ...body });
  respond = () => new Promise((_, reject) => setTimeout(() => reject(err), 5));
  render(
    <QueryClientProvider client={new QueryClient()}>
      <PublishDraftDialog agentKey="julia" draft={draft} limiar={0.8} onClose={() => {}} />
    </QueryClientProvider>,
  );
  fireEvent.click(screen.getByTestId("publish-confirm"));
  await act(async () => {
    await new Promise((r) => setTimeout(r, 50));
  });
}

afterEach(cleanup);

describe("PublishDraftDialog 409 refusal", () => {
  it("renders a list-shaped prontidao (what the server sends) instead of crashing", async () => {
    await publishRefused({
      code: "mecanismo_nao_aprovado",
      prontidao: [{ codigo: "mecanismo_nao_aprovado", grupo: "avaliacao", severidade: "bloqueante", mensagem: MSG, acao_sugerida: null }],
    });
    expect(screen.getByTestId("publish-erro").textContent).toContain(MSG);
    expect(screen.getByTestId("prontidao-item-mecanismo_nao_aprovado")).toBeTruthy();
    expect(screen.getByTestId("prontidao-titulo").textContent).toContain("Faltam 1 item bloqueante");
  });

  it("keeps the server read when prontidao is null", async () => {
    await publishRefused({ code: "x", prontidao: null });
    expect(screen.getByTestId("publish-erro").textContent).toContain(MSG);
    expect(screen.getByTestId("prontidao-panel")).toBeTruthy();
  });

  it("never crashes on a malformed override", async () => {
    await publishRefused({ code: "x", prontidao: { pronto_para_publicar: false } });
    expect(screen.getByTestId("publish-erro").textContent).toContain(MSG);
  });
});
