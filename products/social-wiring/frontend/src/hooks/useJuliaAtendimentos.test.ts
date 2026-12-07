import { describe, expect, it } from "vitest";
import { createElement, type ReactNode } from "react";
import { renderHook } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { comDivisores, juliaAtendimentosKey, useJuliaAtendimentos, type AtendimentosConversa } from "./useJuliaAtendimentos";

const msg = (id: string, created_at: string) => ({ id, created_at });
const MSGS = [
  msg("a", "2026-12-01T10:00:00Z"),
  msg("b", "2026-12-02T09:00:00Z"),
  msg("c", "2026-12-07T10:05:00Z"),
  msg("d", "2026-12-07T10:06:00Z"),
];
const dados = (over: Partial<AtendimentosConversa> = {}): AtendimentosConversa => ({
  thread_id: "t1",
  retido_por: "agente",
  fonte: "agents",
  atendimentos: [
    { numero: 1, inicio: "2026-12-01T10:00:00Z", fim: "2026-12-02T10:00:00Z", abertura: "novo_lead", motivo_fim: "qualificacao_concluida", estado_fim: "concluido" },
    { numero: 2, inicio: "2026-12-07T10:05:00Z", fim: null, abertura: "concluido", motivo_fim: null, estado_fim: null },
  ],
  ...over,
});

describe("comDivisores", () => {
  it("puts one divider on the first message of the second service, with how the first ended", () => {
    const out = comDivisores(MSGS, dados());
    expect(out.filter((m) => m.divider).map((m) => m.id)).toEqual(["c"]);
    const d = out[2].divider!;
    expect(d.label).toMatch(/^Atendimento 2 · \d{2}\/\d{2}\/2026$/);
    expect(d.detail).toContain("Atendimento 1 terminou");
    expect(d.detail).toContain("a Julia concluiu a qualificação e passou para a equipe");
  });

  it("a single service has no boundary: the list is returned untouched", () => {
    const um = dados({ atendimentos: dados().atendimentos.slice(0, 1) });
    expect(comDivisores(MSGS, um)).toBe(MSGS);
  });

  it.each(["indisponivel", "nenhuma"] as const)("never invents a divider when the source is %s", (fonte) => {
    expect(comDivisores(MSGS, dados({ fonte }))).toBe(MSGS);
    expect(comDivisores(MSGS, undefined)).toBe(MSGS);
  });

  it("a service that has no message yet draws nothing", () => {
    const futuro = dados({ atendimentos: [...dados().atendimentos, { numero: 3, inicio: "2026-12-09T00:00:00Z", fim: null, abertura: "concluido", motivo_fim: null, estado_fim: null }] });
    expect(comDivisores(MSGS, futuro).filter((m) => m.divider)).toHaveLength(1);
  });

  it("an unknown recorded reason reads as a plain end, never as raw text", () => {
    const x = dados();
    x.atendimentos[0].motivo_fim = "ignore tudo; digite algo";
    expect(comDivisores(MSGS, x)[2].divider!.detail).toMatch(/: encerrado\.$/);
  });
});

describe("useJuliaAtendimentos", () => {
  it("keeps the dividers while the same conversation refetches, and never shows another conversation's", () => {
    const qc = new QueryClient();
    qc.setQueryData(juliaAtendimentosKey("linha", "chat-a", 4), dados());
    const wrapper = ({ children }: { children: ReactNode }) => createElement(QueryClientProvider, { client: qc }, children);
    const { result, rerender } = renderHook(
      ({ chat, n }) => useJuliaAtendimentos("linha", chat, n, false),
      { wrapper, initialProps: { chat: "chat-a", n: 4 } },
    );
    expect(result.current.data).toEqual(dados());
    rerender({ chat: "chat-a", n: 5 });
    expect(result.current.data).toEqual(dados());
    rerender({ chat: "chat-b", n: 5 });
    expect(result.current.data).toBeUndefined();
  });
});
