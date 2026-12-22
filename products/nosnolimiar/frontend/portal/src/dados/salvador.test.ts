import { describe, expect, it, vi } from "vitest";
import { Salvador, type SituacaoSalvar } from "./salvador";

type C = { a?: string; b?: string };
function criar(enviar: (c: Partial<C>) => Promise<void>, extra: object = {}) {
  const situacoes: SituacaoSalvar[] = [];
  const s = new Salvador<C>({ automatico: true, passageiro: () => true, esperaMs: 10, novaTentativaMs: 20, aoMudar: (x) => situacoes.push(x), enviar, ...extra });
  return { s, situacoes };
}

describe("Salvador", () => {
  it("never has two requests in the air, and sends what arrived meanwhile", async () => {
    const enviados: C[] = [];
    let noAr = 0;
    const { s } = criar(async (c) => {
      expect(++noAr).toBe(1);
      enviados.push(c);
      await new Promise((ok) => setTimeout(ok, 5));
      noAr--;
    });
    s.definir({ a: "1" });
    const primeiro = s.salvarAgora();
    s.definir({ a: "2", b: "x" });
    await Promise.all([primeiro, s.salvarAgora()]);
    expect(enviados).toEqual([{ a: "1" }, { a: "2", b: "x" }]);
    expect(s.temPendencia()).toBe(false);
  });

  it("puts a failed batch back under what was typed later, and tries again by itself", async () => {
    const enviar = vi.fn<(c: Partial<C>) => Promise<void>>().mockRejectedValueOnce(new Error("rede")).mockResolvedValue(undefined);
    const { s, situacoes } = criar(enviar);
    s.definir({ a: "velho", b: "guardar" });
    const tentativa = s.salvarAgora();
    s.definir({ a: "novo" });
    await expect(tentativa).rejects.toThrow("rede");
    expect(s.temPendencia()).toBe(true);
    await vi.waitFor(() => expect(situacoes.at(-1)).toBe("salvo"));
    expect(enviar).toHaveBeenLastCalledWith({ a: "novo", b: "guardar" });
  });

  it("with autosave off, sends only when told", async () => {
    const enviar = vi.fn(async () => undefined);
    const { s } = criar(enviar, { automatico: false });
    s.definir({ a: "1" });
    await new Promise((ok) => setTimeout(ok, 30));
    expect(enviar).not.toHaveBeenCalled();
    await s.salvarAgora();
    expect(enviar).toHaveBeenCalledOnce();
  });
});
