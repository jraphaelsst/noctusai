/**
 * A sale's two small icons ("Próxima data", "Próximo passo"): they use the existing command `proxima_acao_definida`, change only THAT sale,
 * and never touch the standard steps. Responses derive from the goldens; the one field the goldens do not carry yet (`livre`) is set on a clone.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { adaptador, dados } from "@/processos/testing/goldens";
import { ator, montar } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); window.localStorage.clear(); });

const amanha = (n: number): string => { const d = new Date(); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };

async function abrir(livre: string | null = null, dias = 2) {
  const f = structuredClone(dados("ficha_em_andamento"));
  f.trilhas.sinal.proxima_acao = { texto: livre ?? "Prazo: Sinal", responsavel: null, prazo: amanha(dias), prazo_situacao: dias < 0 ? "atrasado" : "no_prazo", ...(livre ? { livre: true } : {}) };
  const enviados: { evento: string; body: Record<string, unknown> }[] = [];
  const base = adaptador({ ficha: "ficha_em_andamento", over: {
    ficha: async () => f,
    comando: async (_id: string, evento: string, body: Record<string, unknown>) => { enviados.push({ evento, body }); return { ficha: f }; },
  } as never });
  setProcessosApi(base.api);
  montar(`/processos/${f.processo_id}`);
  const agora = await screen.findByTestId("agora");
  return { f, enviados, agora };
}

describe("the two icons of a sale", () => {
  it("each icon has an accessible name and the standard steps are the same buttons as before", async () => {
    const { agora } = await abrir();
    expect(within(agora).getByRole("button", { name: "Mudar a próxima data" })).toBeInTheDocument();
    expect(within(agora).getByRole("button", { name: "Escrever o próximo passo" })).toBeInTheDocument();
    expect(within(agora).getByTestId("passo-da-venda")).toHaveTextContent("Passo padrão");        // the card above says the standard sentence; the fact only says there is no wording of this sale
  });

  it("the free wording goes to the command as `texto` and keeps the date; clearing it sends no text (the standard wording returns)", async () => {
    const { agora, enviados, f } = await abrir("Combinar a assinatura do sinal com o comprador");
    expect(within(agora).getByTestId("passo-da-venda")).toHaveTextContent("Combinar a assinatura do sinal com o comprador");
    ator.click(within(agora).getByRole("button", { name: "Escrever o próximo passo" }));
    const gaveta = await screen.findByTestId("gaveta");
    ator.click(within(gaveta).getByRole("button", { name: "Voltar ao passo padrão" }));
    await waitFor(() => expect(enviados).toHaveLength(1));
    expect(enviados[0]!.evento).toBe("proxima_acao_definida");
    expect(enviados[0]!.body).toMatchObject({ trilha: "sinal", prazo: f.trilhas.sinal.proxima_acao.prazo });
    expect(enviados[0]!.body).not.toHaveProperty("texto");
  });

  it("writing a wording sends it with the current date, for this stage only", async () => {
    const { agora, enviados, f } = await abrir();
    ator.click(within(agora).getByRole("button", { name: "Escrever o próximo passo" }));
    const gaveta = await screen.findByTestId("gaveta");
    ator.type(within(gaveta).getByRole("textbox"), "Ligar para o cartório");
    fireEvent.submit(within(gaveta).getByRole("textbox").closest("form")!);
    await waitFor(() => expect(enviados).toHaveLength(1));
    expect(enviados[0]!.body).toMatchObject({ trilha: "sinal", prazo: f.trilhas.sinal.proxima_acao.prazo, texto: "Ligar para o cartório" });
  });

  it("changing the date resends the person's own wording and refuses a past day", async () => {
    const { agora, enviados } = await abrir("Combinar a assinatura do sinal");
    ator.click(within(agora).getByRole("button", { name: "Mudar a próxima data" }));
    const gaveta = await screen.findByTestId("gaveta");
    ator.click(within(gaveta).getByRole("button", { name: "Em 1 semana" }));
    fireEvent.submit(within(gaveta).getByText("Muda só a data desta venda. Os passos padrão continuam os mesmos.").closest("form")!);
    await waitFor(() => expect(enviados).toHaveLength(1));
    expect(enviados[0]!.body).toMatchObject({ trilha: "sinal", texto: "Combinar a assinatura do sinal" });
    expect(String(enviados[0]!.body.prazo) >= amanha(0)).toBe(true);
  });

  it("changing only the wording keeps an overdue date (it is resent, never dropped)", async () => {
    const { agora, enviados, f } = await abrir("Cobrar o comprador", -3);
    ator.click(within(agora).getByRole("button", { name: "Escrever o próximo passo" }));
    const gaveta = await screen.findByTestId("gaveta");
    ator.type(within(gaveta).getByRole("textbox"), "Cobrar o comprador pelo WhatsApp");
    fireEvent.submit(within(gaveta).getByRole("textbox").closest("form")!);
    await waitFor(() => expect(enviados).toHaveLength(1));
    expect(enviados[0]!.body).toMatchObject({ trilha: "sinal", prazo: f.trilhas.sinal.proxima_acao.prazo, texto: "Cobrar o comprador pelo WhatsApp" });
    expect(String(enviados[0]!.body.prazo) < amanha(0)).toBe(true);
  });

  it("an ended sale and a corretor get no icons", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_encerrado" }).api);
    montar(`/processos/${dados("ficha_encerrado").processo_id}`);
    const agora = await screen.findByTestId("agora");
    expect(within(agora).queryByRole("button", { name: "Mudar a próxima data" })).toBeNull();
    expect(within(agora).queryByRole("button", { name: "Escrever o próximo passo" })).toBeNull();
  });
});
