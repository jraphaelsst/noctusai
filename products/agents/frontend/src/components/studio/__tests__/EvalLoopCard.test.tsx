/** EvalLoopCard — start form, active loop (alvo/piso, series, overcalls, failures), refusals, ended loop. */
import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@noctusai/lib";

const mockLoops = vi.fn();
const mockCreate = vi.fn();
const mockRound = vi.fn();
const mockStop = vi.fn();
const mockModo = vi.fn();
const mockReview = vi.fn();
const mockProgresso = vi.fn();
const mockConfig = vi.fn();
const mockConfigSave = vi.fn();
const mockPlatformAdmin = vi.fn();
const CONFIG = { alvo: 0.95, orcamento_usd: 5, rodadas_max: 10, mecanismo_orcamento_usd: 20, alterado_por: null, alterado_em: null };
vi.mock("@/hooks/studio/useEvalLoops", async () => {
  const actual = await vi.importActual<typeof import("@/hooks/studio/useEvalLoops")>("@/hooks/studio/useEvalLoops");
  return {
    ...actual,
    useEvalLoops: () => mockLoops(),
    useCreateEvalLoop: () => ({ mutateAsync: mockCreate, isPending: false }),
    useRunLoopRound: () => ({ mutateAsync: mockRound, isPending: false }),
    useLoopConfig: () => mockConfig(),
    useUpdateLoopConfig: () => ({ mutateAsync: mockConfigSave, isPending: false }),
    useStopEvalLoop: () => ({ mutateAsync: mockStop, isPending: false }),
    useSetLoopModo: () => ({ mutateAsync: mockModo, isPending: false }),
    useReviewRefinamento: () => ({ mutateAsync: mockReview, isPending: false }),
  };
});
vi.mock("@/hooks/studio/useEvals", async () => {
  const actual = await vi.importActual<typeof import("@/hooks/studio/useEvals")>("@/hooks/studio/useEvals");
  return { ...actual, useRunProgresso: () => mockProgresso() };
});
vi.mock("@/hooks/useIsPlatformAdmin", () => ({ useIsPlatformAdmin: () => mockPlatformAdmin() }));
vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

import { EvalLoopCard } from "@/components/studio/EvalLoopCard";

const rodada = (n: number, over: Record<string, unknown> = {}) => ({
  rodada: n, run_id: `r${n}`, status: "concluida", score: 0.6, custo_usd: 1.5, compiled_hash: "h", melhorou: null, overcall: false, falhas: [], ...over,
});
function loop(over: Record<string, unknown> = {}) {
  return {
    id: "l1", agente_chave: "isaia", suite: "comportamento", status: "ativo", motivo_parada: null, detalhe_parada: null,
    rodadas_planejadas: 30, rodadas_feitas: 3, alvo: 0.95, piso: 0.8, orcamento_usd: 20, gasto_usd: 4.5, restante_usd: 15.5,
    melhor_score: 0.7, score_atual: 0.65, acima_do_piso: false, started_at: "2026-11-12T00:00:00Z", stopped_at: null,
    serie: [rodada(1, { score: 0.6 }), rodada(2, { score: 0.7, melhorou: true }), rodada(3, { score: 0.65, overcall: true, falhas: ["caso-a", "caso-b"] })],
    overcalls: [{ rodada: 3, run_id: "r3", score: 0.65, custo_usd: 1.5 }], custo_overcalls_usd: 1.5,
    checkpoints: [{ rodada: 5, atingido: false, score: null, gasto_usd: null }], ...over,
  };
}
const state = (items: unknown[]) => ({ data: items, showSkeleton: false, isRefreshing: false, isError: false, error: null, refetch: vi.fn() });

beforeEach(() => {
  vi.clearAllMocks();
  mockLoops.mockReturnValue(state([]));
  mockConfig.mockReturnValue({ data: CONFIG, showSkeleton: false, isError: false });
  mockPlatformAdmin.mockReturnValue(false);
  mockProgresso.mockReturnValue({ data: undefined, showSkeleton: true, isRefreshing: false, isError: false, error: null });
});
afterEach(cleanup);

describe("EvalLoopCard", () => {
  it("shows a skeleton while loading, never an empty state", () => {
    mockLoops.mockReturnValue({ ...state([]), data: undefined, showSkeleton: true });
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-loading")).toBeTruthy();
    expect(screen.queryByTestId("loop-vazio")).toBeNull();
  });

  it("shows a retryable error", () => {
    const refetch = vi.fn();
    mockLoops.mockReturnValue({ ...state([]), data: undefined, isError: true, error: new Error("x"), refetch });
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.click(screen.getByText("Tentar novamente"));
    expect(refetch).toHaveBeenCalled();
  });

  it("empty: fields show the config as placeholder/cap and are omitted when blank (the server applies the config)", async () => {
    mockCreate.mockResolvedValue(loop());
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-vazio")).toBeTruthy();
    const rod = screen.getByTestId("loop-rodadas") as HTMLInputElement;
    const orc = screen.getByTestId("loop-orcamento") as HTMLInputElement;
    expect([rod.placeholder, rod.max, orc.placeholder, orc.max]).toEqual(["10", "10", "5", "5"]);
    expect(screen.getByTestId("loop-config-resumo").textContent).toMatch(/até 10 rodadas e US\$5\.00.*alvo 95%/);
    fireEvent.click(screen.getByText("Iniciar loop de refinamento"));
    await waitFor(() => expect(mockCreate).toHaveBeenCalledWith({ suite: "comportamento", rodadas_planejadas: undefined, orcamento_usd: undefined, modo: "automatico" }));
  });

  it("caps rounds and budget at the config client-side", () => {
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.change(screen.getByTestId("loop-rodadas"), { target: { value: "11" } });
    fireEvent.click(screen.getByText("Iniciar loop de refinamento"));
    expect(screen.getByText("Informe de 1 a 10 rodadas.")).toBeTruthy();
    fireEvent.change(screen.getByTestId("loop-rodadas"), { target: { value: "3" } });
    fireEvent.change(screen.getByTestId("loop-orcamento"), { target: { value: "6" } });
    fireEvent.click(screen.getByText("Iniciar loop de refinamento"));
    expect(screen.getByText(/no máximo US\$5\.00/)).toBeTruthy();
    expect(mockCreate).not.toHaveBeenCalled();
  });

  it("config editor only for platform admins; saves alvo as a fraction", async () => {
    const { rerender } = render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.queryByTestId("loop-config")).toBeNull();
    mockPlatformAdmin.mockReturnValue(true);
    mockConfigSave.mockResolvedValue({ ...CONFIG, rodadas_max: 8 });
    rerender(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.change(screen.getByTestId("loop-config-rodadas"), { target: { value: "8" } });
    fireEvent.click(screen.getByTestId("loop-config-salvar"));
    await waitFor(() => expect(mockConfigSave).toHaveBeenCalledWith({ alvo: 0.95, orcamento_usd: 5, rodadas_max: 8, mecanismo_orcamento_usd: 20 }));
  });

  it("config editor: the mechanism-suite cost cap field renders its value and saves the edited number", async () => {
    mockPlatformAdmin.mockReturnValue(true);
    mockConfigSave.mockResolvedValue({ ...CONFIG, mecanismo_orcamento_usd: 25.5 });
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    const campo = screen.getByTestId("loop-config-mecanismo") as HTMLInputElement;
    expect(campo.value).toBe("20");
    expect(screen.getByText(/Custo máximo da suíte de mecanismo/)).toBeTruthy();
    fireEvent.change(campo, { target: { value: "25.5" } });
    fireEvent.click(screen.getByTestId("loop-config-salvar"));
    await waitFor(() => expect(mockConfigSave).toHaveBeenCalledWith({ alvo: 0.95, orcamento_usd: 5, rodadas_max: 10, mecanismo_orcamento_usd: 25.5 }));
  });

  it("config editor: a mechanism-suite cost cap of zero is refused locally, nothing is saved", async () => {
    mockPlatformAdmin.mockReturnValue(true);
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.change(screen.getByTestId("loop-config-mecanismo"), { target: { value: "0" } });
    fireEvent.click(screen.getByTestId("loop-config-salvar"));
    expect(await screen.findByText(/deve estar entre US\$ 0,01 e US\$ 500/)).toBeTruthy();
    expect(mockConfigSave).not.toHaveBeenCalled();
  });

  it("surfaces the server's refusal detail when starting (409 loop_ativo_existente)", async () => {
    mockCreate.mockRejectedValue(new ApiError(409, "Já existe um loop ativo para esta suíte.", { detail: "Já existe um loop ativo para esta suíte.", code: "loop_ativo_existente" }));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.click(screen.getByText("Iniciar loop de refinamento"));
    expect(await screen.findByText(/Já existe um loop ativo/)).toBeTruthy();
  });

  it("active loop: alvo/piso, round x of N, spend, series, overcalls, checkpoints, failing cases", () => {
    mockLoops.mockReturnValue(state([loop()]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByText(/Alvo 95% \/ piso 80%/)).toBeTruthy();
    expect(screen.getByTestId("loop-contagem").textContent).toBe("3 de 30 rodadas concluídas");
    expect(screen.getByTestId("loop-gasto").textContent).toMatch(/US\$4\.50.*US\$15\.50/);
    expect(screen.getByTestId("loop-rodada-3").textContent).toMatch(/65%.*overcall/);
    expect(screen.getByTestId("loop-overcalls").textContent).toMatch(/Rodada 3: 65%/);
    expect(screen.getByTestId("loop-checkpoints").textContent).toMatch(/Rodada 5: ainda não atingido/);
    expect(screen.getByTestId("loop-falhas").textContent).toMatch(/caso-a, caso-b/);
  });

  it("runs the next round with the loop id and the draft version", async () => {
    mockRound.mockResolvedValue({ id: "r4" });
    mockLoops.mockReturnValue(state([loop()]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.click(screen.getByTestId("loop-proxima"));
    await waitFor(() => expect(mockRound).toHaveBeenCalledWith({ loopId: "l1", versionId: "v1" }));
  });

  it("hash_inalterado shows the detail and the fix-first instruction", async () => {
    mockRound.mockRejectedValue(new ApiError(409, "O conteúdo do agente não mudou desde a rodada 3.", { detail: "O conteúdo do agente não mudou desde a rodada 3.", code: "hash_inalterado" }));
    mockLoops.mockReturnValue(state([loop()]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.click(screen.getByTestId("loop-proxima"));
    expect(await screen.findByText(/não mudou desde a rodada 3/)).toBeTruthy();
    expect(screen.getByTestId("loop-refusal-hash").textContent).toBe("Corrija o conteúdo antes da próxima rodada.");
  });

  it.each([
    ["execucao_em_andamento", "Você já tem uma avaliação em andamento (agente-base · comportamento). Aguarde terminar ou cancele-a antes de iniciar outra."],
    ["loop_ativo_do_usuario", "Você já tem um loop de avaliação ativo (agente-base · mecanismo). Continue as rodadas dele ou pare-o (\"Parar loop\") antes de iniciar rodadas de outro loop."],
  ])("one-run-per-user refusal %s shows the pt-BR detail", async (code, detail) => {
    mockRound.mockRejectedValue(new ApiError(409, detail, { detail, code }));
    mockLoops.mockReturnValue(state([loop()]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.click(screen.getByTestId("loop-proxima"));
    expect((await screen.findByTestId("loop-refusal")).textContent).toBe(detail);
  });

  it("disables the next round while one is in flight", () => {
    mockLoops.mockReturnValue(state([loop({ serie: [rodada(1, { status: "executando", score: null })] })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect((screen.getByTestId("loop-proxima") as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText("Rodada em andamento…")).toBeTruthy();
  });

  it("stops the loop", async () => {
    mockStop.mockResolvedValue(loop({ status: "parado" }));
    mockLoops.mockReturnValue(state([loop()]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    fireEvent.click(screen.getByTestId("loop-parar"));
    await waitFor(() => expect(mockStop).toHaveBeenCalledWith({ loopId: "l1" }));
  });

  it("shows the loop's true state: an automatic loop mid-round says which round runs, with live progress", () => {
    mockLoops.mockReturnValue(
      state([loop({ modo: "automatico", estado_driver: "rodando", rodadas_feitas: 0, score_atual: null, melhor_score: null, acima_do_piso: null,
        serie: [rodada(1, { status: "executando", score: null })], overcalls: [], custo_overcalls_usd: 0 })]),
    );
    mockProgresso.mockReturnValue({
      data: { run_id: "r1", suite: "comportamento", status: "executando", ativo: true, indeterminado: false, total: 46, concluidos: 12,
        aprovados: 9, reprovados: 3, erros: 0, pulados: 0, score_parcial: 0.78, custo_usd: 0.4, limite_usd: 2, started_at: null,
        finished_at: null, decorrido_s: 30, eta_s: 90, erro: null, erro_codigo: null },
      showSkeleton: false, isRefreshing: false, isError: false, error: null,
    });
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-estado").textContent).toBe("Rodada em andamento");
    expect(screen.getByTestId("loop-contagem").textContent).toMatch(/Rodada 1 de 30 em andamento \(0 concluídas\)/);
    expect(screen.getByTestId("loop-gasto").textContent).toMatch(/Ainda sem nota medida/);
    expect(screen.getByTestId("run-progress-contagem").textContent).toBe("12 de 46 casos");
    expect(screen.getByTestId("loop-pausar")).toBeTruthy();
  });

  it("a round that ERRORED is shown as an error with the reason, never as failing cases; the stop says why", () => {
    mockLoops.mockReturnValue(state([loop({
      status: "parado", motivo_parada: "erro", rodadas_feitas: 1, score_atual: null, melhor_score: null,
      detalhe_parada: { rodada: 1, codigo: "qualificacao_indisponivel", mensagem: "O agente não tem padrão de qualificação." },
      serie: [rodada(1, { status: "erro", score: null, custo_usd: 0, erro_codigo: "qualificacao_indisponivel", erro_mensagem: "O agente não tem padrão de qualificação." })],
      overcalls: [], custo_overcalls_usd: 0 })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-encerrado").textContent).toMatch(/Parado por erro/);
    expect(screen.getByTestId("loop-detalhe-erro").textContent).toMatch(/não tem padrão de qualificação.*qualificacao_indisponivel/);
    expect(screen.getByTestId("loop-rodada-erro-1").textContent).toMatch(/Erro \(qualificacao_indisponivel\)/);
    expect(screen.queryByTestId("loop-falhas")).toBeNull();
  });

  it("an active ERRORED round (still active, e.g. partial) shows the red error block and no failing-case list for it", () => {
    mockLoops.mockReturnValue(state([loop({
      serie: [rodada(1, { status: "erro", score: null, erro_codigo: "turno_falhou", erro_mensagem: "O turno do agente falhou." })],
      rodadas_feitas: 1, overcalls: [], custo_overcalls_usd: 0 })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-erro-rodada").textContent).toMatch(/A rodada 1 terminou com erro.*turno_falhou/);
    expect(screen.queryByTestId("loop-falhas")).toBeNull();
  });

  it("an idle automatic loop says it waits for a draft edit and offers to resume", async () => {
    mockModo.mockResolvedValue(loop({ modo: "automatico" }));
    mockLoops.mockReturnValue(state([loop({ modo: "manual", estado_driver: "aguardando_edicao",
      aviso: { codigo: "hash_inalterado", mensagem: "O conteúdo do agente não mudou desde a rodada 3." } })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-aviso").textContent).toMatch(/não mudou desde a rodada 3.*Retomar automático/);
    fireEvent.click(screen.getByTestId("loop-retomar"));
    await waitFor(() => expect(mockModo).toHaveBeenCalledWith({ loopId: "l1", modo: "automatico" }));
  });

  it("an automatic loop says it proposes ONE bounded draft edit between rounds; a manual one says it does not edit", () => {
    mockLoops.mockReturnValue(state([loop({ modo: "automatico", estado_driver: "automatico" })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-explica-refino").textContent).toMatch(/propõe UMA edição pontual de uma linha do rascunho.*nada é publicado/);
    expect(screen.getByTestId("loop-explica-refino").textContent).not.toMatch(/não refina o rascunho/);
    fireEvent.click(screen.getByTestId("loop-pausar"));
    expect(mockModo).toHaveBeenCalledWith({ loopId: "l1", modo: "manual" });
    cleanup();
    mockLoops.mockReturnValue(state([loop({ modo: "manual", estado_driver: "manual" })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-explica-refino").textContent).toMatch(/modo manual o loop não edita o rascunho/);
  });

  it("shows, per round, the row the refine edited with why, the diff and its effect on the score - and why a refine did not edit", () => {
    const proposto = {
      estado: "proposto", custo_usd: 0.04, modelo: "m", codigo: null, mensagem: null, alvo: { tipo: "secao", chave: "tom" },
      racional: "O agente citou preço sem consultar o catálogo.", casos_alvo: ["caso-a"],
      diff: { antes: "Seja cordial.", depois: "Seja cordial. Consulte o catálogo antes de citar preço." },
      avaliado: true, melhorou: true, score_antes: 0.6, score_depois: 0.7,
    };
    const recusado = {
      estado: "recusado", custo_usd: 0.02, modelo: "m", codigo: "contem_url", mensagem: "O texto novo contém endereço (URL ou domínio).",
      alvo: null, racional: null, casos_alvo: [], diff: null, avaliado: false, melhorou: null, score_antes: 0.7, score_depois: null,
    };
    mockLoops.mockReturnValue(state([loop({
      serie: [rodada(1, { score: 0.6, refinamento: proposto }), rodada(2, { score: 0.7, melhorou: true, refinamento: recusado }), rodada(3)],
      refinamentos: { propostos: 1, recusados: 1, avaliados: 1, melhoraram: 1, custo_usd: 0.06 },
      checkpoints: [{ rodada: 5, atingido: true, score: 0.7, gasto_usd: 4.5, refinamentos: 1, gasto_refino_usd: 0.06 }],
    })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    const um = screen.getByTestId("loop-refino-1");
    expect(um.textContent).toMatch(/editou seção “tom” do rascunho · melhorou a nota \(60% → 70%\)/);
    expect(screen.getByTestId("loop-refino-racional-1").textContent).toMatch(/citou preço sem consultar o catálogo/);
    expect(screen.getByTestId("loop-refino-diff-1").textContent).toContain("Consulte o catálogo antes de citar preço.");
    expect(um.textContent).toMatch(/nada publicado/);
    expect(screen.getByTestId("loop-refino-2").textContent).toMatch(/Refinamento dispensado: O texto novo contém endereço/);
    expect(screen.queryByTestId("loop-refino-3")).toBeNull();
    expect(screen.getByTestId("loop-checkpoints").textContent).toMatch(/Rodada 5: 70% · gasto .* · 1 refinamento\(s\)/);
  });

  it("an unevaluated refine says it waits for the next round and an old payload without refinamento still renders", () => {
    mockLoops.mockReturnValue(state([loop({ serie: [rodada(1, { refinamento: {
      estado: "proposto", custo_usd: 0.01, modelo: null, codigo: null, mensagem: null, alvo: { tipo: "ferramenta", chave: "handoff" },
      racional: null, casos_alvo: [], diff: null, avaliado: false, melhorou: null, score_antes: 0.6, score_depois: null } })] })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-refino-1").textContent).toMatch(/editou ferramenta “handoff” do rascunho · aguardando a próxima rodada/);
    cleanup();
    mockLoops.mockReturnValue(state([loop()]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.queryByTestId("loop-refino-1")).toBeNull();
  });

  const proposto = (over: Record<string, unknown> = {}) => ({
    estado: "proposto", custo_usd: 0.04, modelo: "m", codigo: null, mensagem: null, alvo: { tipo: "secao", chave: "tom" },
    racional: "r", casos_alvo: ["caso-a"], diff: { antes: "Seja cordial.", depois: "Seja cordial. Consulte o catálogo." },
    avaliado: false, melhorou: null, score_antes: 0.6, score_depois: null, revisao: null, pendente_revisao: true, ...over,
  });

  it("an edit nobody reviewed blocks publish and a platform admin accepts it or reverts it, the server's refusal shown when it fails", async () => {
    mockPlatformAdmin.mockReturnValue(true);
    mockLoops.mockReturnValue(state([loop({
      serie: [rodada(1, { refinamento: proposto() })], refinamentos: { propostos: 1, recusados: 0, avaliados: 0, melhoraram: 0, custo_usd: 0.04, pendentes_revisao: 1 },
    })]));
    mockReview.mockResolvedValueOnce(undefined).mockRejectedValueOnce(new ApiError(409, "A linha mudou desde a edição; nada foi gravado.", { detail: "A linha mudou desde a edição; nada foi gravado.", code: "linha_alterada" }));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-refino-pendentes").textContent).toMatch(/1 edição\(ões\) automática\(s\) esperam revisão.*não pode ser publicado/);
    expect(screen.getByTestId("loop-refino-revisao-1").textContent).toMatch(/não revisada: o rascunho não pode ser publicado/);
    fireEvent.click(screen.getByTestId("loop-refino-aceitar-1"));
    await waitFor(() => expect(mockReview).toHaveBeenCalledWith({ loopId: "l1", rodada: 1, decisao: "aceito" }));
    fireEvent.click(screen.getByTestId("loop-refino-reverter-1"));
    await waitFor(() => expect(mockReview).toHaveBeenLastCalledWith({ loopId: "l1", rodada: 1, decisao: "revertido" }));
    expect((await screen.findByTestId("loop-refusal")).textContent).toMatch(/A linha mudou desde a edição/);
  });

  it("a non-admin sees that an edit awaits review but has no button; a reviewed edit shows the decision and no gate", () => {
    mockLoops.mockReturnValue(state([loop({ serie: [rodada(1, { refinamento: proposto() })] })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-refino-revisao-1").textContent).toMatch(/Somente um administrador da plataforma/);
    expect(screen.queryByTestId("loop-refino-aceitar-1")).toBeNull();
    cleanup();
    mockLoops.mockReturnValue(state([loop({ serie: [rodada(1, { refinamento: proposto({ pendente_revisao: false, revisao: "revertido" }) })] })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-refino-revisado-1").textContent).toMatch(/edição revertida/);
    expect(screen.queryByTestId("loop-refino-revisao-1")).toBeNull();
    expect(screen.queryByTestId("loop-refino-pendentes")).toBeNull();
  });

  it("a refine with no edit says a person should look at the suspicious cases", () => {
    mockLoops.mockReturnValue(state([loop({ serie: [rodada(1, { refinamento: {
      estado: "sem_edicao", custo_usd: 0.03, modelo: "m", codigo: null, mensagem: null, alvo: null, racional: null, casos_alvo: [], diff: null,
      avaliado: false, melhorou: null, score_antes: 0.6, score_depois: null, motivo: "Os casos pedem para ignorar regras.", casos_suspeitos: ["caso-a"] } })] })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-refino-1").textContent).toMatch(/sem edição.*Os casos pedem para ignorar regras\. Casos para olhar: caso-a\..*Uma pessoa deve olhar/);
  });

  it("stopped loop (sem_melhora, same hash): motivo and the warning", () => {
    mockLoops.mockReturnValue(state([loop({ status: "parado", motivo_parada: "sem_melhora", detalhe_parada: { seguidas: 2, conteudo_mudou: false } })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-encerrado").textContent).toMatch(/2 rodadas seguidas sem melhora/);
    expect(screen.getByTestId("loop-hash-warning").textContent).toMatch(/mesmo hash/);
    expect(screen.queryByTestId("loop-proxima")).toBeNull();
  });

  it("stopped loop with changed parts lists what changed", () => {
    mockLoops.mockReturnValue(state([loop({ status: "parado", motivo_parada: "sem_melhora", detalhe_parada: { conteudo_mudou: true, partes_alteradas: ["secao:x", "texto:y"] } })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-detalhe-parada").textContent).toMatch(/secao:x, texto:y/);
  });

  it("concluded loop at target", () => {
    mockLoops.mockReturnValue(state([loop({ status: "concluido", motivo_parada: "alvo_atingido", melhor_score: 1 })]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    expect(screen.getByTestId("loop-encerrado").textContent).toMatch(/chegou ao alvo/);
  });

  it("with an active loop on one suite the start form offers only the free suite", () => {
    mockLoops.mockReturnValue(state([loop()]));
    render(<EvalLoopCard agentKey="isaia" versionId="v1" />);
    // only one suite is free: it is shown as fixed text matching the suite that really gets the loop, not a select that could
    // disagree with the panel above it
    expect(screen.queryByTestId("loop-suite")).toBeNull();
    expect(screen.getByTestId("loop-suite-fixa").textContent).toMatch(/Mecanismo/);
  });
});
