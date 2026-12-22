import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { abrir, guardadoNoAparelho, servidor } from "./montar";
import { diario, erros, escrita, geral, leitura, saida } from "../textos/pendentes";
import { AVISO_APAGADO, irParaPasso, PASSOS, passoDe, PERGUNTAS, SALVAR_REGISTRO, SEGURANCA, VALIDACAO } from "../textos/oficiais";
import { SITE_NEUTRO } from "../infra/saida";

const TEXTO = "Um texto que só existe nesta tela";
const tocar = (nome: string | RegExp) => fireEvent.click(screen.getByRole("button", { name: nome }));
const escrever = (texto: string, rotulo: string = escrita.campo) => fireEvent.change(screen.getByLabelText(rotulo), { target: { value: texto } });
const seguir = (passo: number) => tocar(irParaPasso(passo));

async function abrirPrimeiroPasso() {
  const tela = abrir("/diario/novo");
  await screen.findByRole("heading", { name: PASSOS[1].titulo });
  return tela;
}

describe("before the first entry", () => {
  it("says Mônica reads it, and only then lets her write", async () => {
    servidor.estado.registros = [];
    abrir("/diario/novo");
    expect(await screen.findByText(leitura.paragrafos[0])).toBeInTheDocument();
    expect(screen.queryByLabelText(escrita.campo)).toBeNull();
    tocar(leitura.entendi);
    expect(await screen.findByLabelText(escrita.campo)).toBeInTheDocument();
  });

  it("shows the notice again when it cannot tell whether she has read it", async () => {
    const cai = servidor.erro(400, "X");
    servidor.estado.proximas["GET /diary"] = [cai, cai, cai, cai];
    abrir("/diario/novo");
    expect(await screen.findByText(leitura.paragrafos[0])).toBeInTheDocument();
  });
});

describe("seven steps", () => {
  it("walks all seven, stores the draft on the way and concludes it", async () => {
    await abrirPrimeiroPasso();
    seguir(2);
    expect(screen.getByRole("alert")).toHaveTextContent(VALIDACAO.passo1);
    expect(screen.getByLabelText(escrita.campo)).toHaveAccessibleDescription(expect.stringContaining(VALIDACAO.passo1));
    escrever("Minha irmã veio jantar.");
    seguir(2);
    expect(screen.getByRole("heading", { level: 1 })).toHaveFocus();
    escrever("O cheiro da cozinha.");
    seguir(3);
    fireEvent.click(screen.getByLabelText("Alegria"));
    fireEvent.click(screen.getByLabelText("Culpa"));
    seguir(4);
    seguir(5);
    seguir(6);
    expect(screen.getByRole("alert")).toHaveTextContent(VALIDACAO.passo5);
    fireEvent.click(screen.getByLabelText(PERGUNTAS[1].texto));
    escrever("Pedi ajuda.", escrita.resposta);
    seguir(6);
    fireEvent.click(screen.getByLabelText("Foi bom dedicar um momento a mim."));
    seguir(7);
    expect(screen.getByText(leitura.aoSalvar)).toBeInTheDocument();
    tocar(SALVAR_REGISTRO);
    expect(screen.getByRole("alert")).toHaveTextContent(VALIDACAO.passo7);
    fireEvent.click(screen.getByLabelText("Talvez"));
    tocar(SALVAR_REGISTRO);

    expect(await screen.findByText(new RegExp(`^Registro salvo\\. ${escrita.podeLer}`))).toBeInTheDocument();
    expect(servidor.chamadas("POST /diary")).toHaveLength(1);
    expect(servidor.estado.registros[0]).toMatchObject({
      status: "concluida", happened: "Minha irmã veio jantar.", mind: "O cheiro da cozinha.", emotions: ["alegria", "culpa"],
      question_id: "p2", answer: "Pedi ajuda.", awakened_ids: ["d6"], bring: "talvez",
    });
    expect(guardadoNoAparelho()).not.toContain("Minha irmã");
    expect(window.location.href).not.toContain("irm");
  });

  it("autosaves by itself and says so; a reload finds the draft", async () => {
    await abrirPrimeiroPasso();
    escrever(TEXTO);
    expect(await screen.findByText(escrita.situacao.salvo, {}, { timeout: 4000 })).toBeInTheDocument();
    expect(servidor.estado.registros[0]).toMatchObject({ status: "rascunho", happened: TEXTO });
    expect(window.location.pathname).toBe(`/diario/${servidor.estado.registros[0]!.id}/escrever`);
    expect(guardadoNoAparelho()).not.toContain(TEXTO);
  });

  it("a failed save is visible, keeps the text and works on the second try", async () => {
    await abrirPrimeiroPasso();
    servidor.estado.proximas["POST /diary"] = ["rede"];
    escrever(TEXTO);
    expect(await screen.findByText(new RegExp(escrita.situacao.erro), {}, { timeout: 4000 })).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(erros.semConexao!);
    expect(screen.getByLabelText(escrita.campo)).toHaveValue(TEXTO);
    tocar(escrita.guardarAgora);
    expect(await screen.findByText(escrita.situacao.salvo)).toBeInTheDocument();
    expect(servidor.estado.registros[0]!.happened).toBe(TEXTO);
  });

  it("what the server says is missing sends her to that step", async () => {
    servidor.estado.registros = [{ ...servidor.estado.registros[0]!, id: "rasc", status: "rascunho" }];
    abrir("/diario/rasc/escrever");
    expect(await screen.findByText(passoDe(7))).toBeInTheDocument();
    servidor.estado.registros[0]!.happened = null;
    tocar(SALVAR_REGISTRO);
    fireEvent.click(await screen.findByRole("button", { name: escrita.irParaPassoFaltando(1) }));
    expect(screen.getByRole("heading", { name: PASSOS[1].titulo })).toBeInTheDocument();
  });

  it("leaving by a link stores the text first; when it cannot, asks", async () => {
    await abrirPrimeiroPasso();
    escrever(TEXTO);
    servidor.estado.proximas["POST /diary"] = ["rede"];
    tocar(escrita.voltarPasso);
    expect(await screen.findByText(escrita.sairSemSalvar.texto)).toBeInTheDocument();
    await act(async () => tocar(escrita.sairSemSalvar.nao));
    expect(screen.getByLabelText(escrita.campo)).toHaveValue(TEXTO);
    tocar(escrita.voltarPasso);
    expect(await screen.findByRole("heading", { name: diario.titulo })).toBeInTheDocument();
    expect(servidor.estado.registros[0]!.happened).toBe(TEXTO);
  });
});

describe("entries", () => {
  it("shows what she wrote as plain text", async () => {
    servidor.estado.registros[0]!.happened = "<img src=x onerror=alert(1)> **forte**";
    abrir("/diario/e1");
    expect(await screen.findByText("<img src=x onerror=alert(1)> **forte**")).toBeInTheDocument();
  });

  // AC-20
  it("changes to a concluded entry are stored privately, and reach Mônica only when she sends them", async () => {
    abrir("/diario/e1/escrever");
    expect(await screen.findByText(escrita.avisoEdicao)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: escrita.enviarMudancas })).toBeNull();
    escrever("Versão nova.");
    expect(await screen.findByText(escrita.situacao.salvoEdicao, {}, { timeout: 4000 })).toBeInTheDocument();
    expect(servidor.chamadas("POST /diary/e1/conclude")).toHaveLength(0);
    expect(servidor.estado.registros[0]).toMatchObject({ happened: "Minha mãe ligou.", edited_at: null, pending: { happened: "Versão nova." } });
    tocar(escrita.enviarMudancas);
    expect(await screen.findByText(escrita.mudancasEnviadas)).toBeInTheDocument();
    expect(servidor.estado.registros[0]).toMatchObject({ happened: "Versão nova.", pending: null });
    expect(servidor.chamadas("POST /diary/e1/conclude")).toHaveLength(1);
    expect(guardadoNoAparelho()).not.toContain("Versão nova.");
  });

  // AC-20
  it("the entry shows both versions, says which one Mônica reads, and can go back to it", async () => {
    servidor.estado.registros[0]!.pending = { happened: "Versão nova." };
    abrir("/diario/e1");
    expect(await screen.findByText(diario.pendentes.texto)).toBeInTheDocument();
    expect(screen.getByText("Minha mãe ligou.")).toBeInTheDocument();
    tocar(escrita.descartarMudancas);
    tocar(escrita.confirmarDescartar.nao);
    expect(servidor.chamadas("DELETE /diary/e1/pending")).toHaveLength(0);
    servidor.estado.proximas["DELETE /diary/e1/pending"] = [servidor.erro(500, "X")];
    tocar(escrita.descartarMudancas);
    tocar(escrita.confirmarDescartar.sim);
    expect(await screen.findByText(erros.servidor!)).toBeInTheDocument();
    expect(screen.getByText(diario.pendentes.texto)).toBeInTheDocument();
    tocar(escrita.descartarMudancas);
    tocar(escrita.confirmarDescartar.sim);
    await waitFor(() => expect(screen.queryByText(diario.pendentes.texto)).toBeNull());
    expect(screen.queryByText("Versão nova.")).toBeNull();
    expect(servidor.estado.registros[0]).toMatchObject({ happened: "Minha mãe ligou.", pending: null });
  });

  // AC-20
  it("the writer reopens her private changes and can discard them there", async () => {
    servidor.estado.registros[0]!.pending = { happened: "Versão nova." };
    abrir("/diario/e1/escrever");
    expect(await screen.findByLabelText(escrita.campo)).toHaveValue("Versão nova.");
    tocar(escrita.descartarMudancas);
    tocar(escrita.confirmarDescartar.sim);
    expect(await screen.findByText(escrita.mudancasDescartadas)).toBeInTheDocument();
    expect(servidor.estado.registros[0]!.pending).toBeNull();
  });

  it("deletes only after she confirms, and only when the server agrees", async () => {
    abrir("/diario/e1");
    await screen.findByText("Minha mãe ligou.");
    servidor.estado.proximas["DELETE /diary/e1"] = [servidor.erro(500, "X")];
    tocar(diario.apagar);
    tocar(diario.confirmarApagar.nao);
    expect(servidor.chamadas("DELETE /diary/e1")).toHaveLength(0);
    tocar(diario.apagar);
    tocar(diario.confirmarApagar.sim);
    expect(await screen.findByText(erros.servidor!)).toBeInTheDocument();
    expect(screen.getByText("Minha mãe ligou.")).toBeInTheDocument();
    tocar(diario.apagar);
    tocar(diario.confirmarApagar.sim);
    expect(await screen.findByText(AVISO_APAGADO)).toBeInTheDocument();
    expect(await screen.findByText(diario.vazio.titulo)).toBeInTheDocument();
  });

  it("a list that failed to load is never shown as an empty diary", async () => {
    servidor.estado.proximas["GET /diary"] = [servidor.erro(400, "X")];
    abrir("/diario");
    expect(await screen.findByText(geral.falhaCarregar)).toBeInTheDocument();
    expect(screen.queryByText(diario.vazio.titulo)).toBeNull();
    tocar(geral.tentarDeNovo);
    expect(await screen.findByText("Minha mãe ligou.")).toBeInTheDocument();
  });
});

describe("leaving", () => {
  const passarTempo = (minutos: number) => localStorage.setItem("es.ultima-atividade", String(Date.now() - minutos * 60_000));

  // AC-20
  it.each(["tempo", "rapida"] as const)("%s: leaving a concluded entry stores the change and never publishes it", async (modo) => {
    const { navegador } = abrir("/diario/e1/escrever");
    await screen.findByText(escrita.avisoEdicao);
    escrever(TEXTO);
    if (modo === "rapida") tocar(saida.rapida);
    else {
      passarTempo(15);
      act(() => void window.dispatchEvent(new Event("focus")));
    }
    await waitFor(() => expect(navegador.substituir).toHaveBeenCalled());
    expect(servidor.estado.registros[0]).toMatchObject({ happened: "Minha mãe ligou.", edited_at: null, pending: { happened: TEXTO } });
    expect(servidor.chamadas("POST /diary/e1/conclude")).toHaveLength(0);
  });

  it("S9: after 15 minutes the draft is stored BEFORE the session ends", async () => {
    const { navegador } = await abrirPrimeiroPasso();
    escrever(TEXTO);
    passarTempo(15);
    act(() => void window.dispatchEvent(new Event("focus")));
    await waitFor(() => expect(navegador.substituir).toHaveBeenCalledWith("/entrar?saiu=tempo"));
    const ordem = servidor.estado.chamadas.map((c) => `${c.metodo} ${c.caminho}`);
    expect(ordem.indexOf("POST /diary")).toBeGreaterThan(-1);
    expect(ordem.indexOf("POST /diary")).toBeLessThan(ordem.indexOf("POST /logout"));
    expect(servidor.estado.registros[0]!.happened).toBe(TEXTO);
    expect(localStorage.getItem("entre-sessoes.auth")).toBeNull();
  });

  it("S9: when the draft cannot be stored it hides the page, keeps the session and the text", async () => {
    const { navegador } = await abrirPrimeiroPasso();
    escrever(TEXTO);
    servidor.estado.proximas["POST /diary"] = ["rede"];
    passarTempo(20);
    act(() => void window.dispatchEvent(new Event("focus")));
    expect(await screen.findByRole("alertdialog", { name: saida.falhou.titulo })).toBeInTheDocument();
    expect(screen.getByDisplayValue(TEXTO)).not.toBeVisible();
    expect(navegador.substituir).not.toHaveBeenCalled();
    expect(servidor.chamadas("POST /logout")).toHaveLength(0);
    tocar(saida.falhou.tentar);
    await waitFor(() => expect(navegador.substituir).toHaveBeenCalledWith("/entrar?saiu=tempo"));
    expect(servidor.estado.registros[0]!.happened).toBe(TEXTO);
  });

  it("S9: a visit left open too long is closed at the next opening, before anything is shown", async () => {
    passarTempo(60);
    abrir("/diario");
    expect(await screen.findByLabelText("Senha")).toBeInTheDocument();
    expect(servidor.chamadas("GET /diary")).toHaveLength(0);
    expect(localStorage.getItem("entre-sessoes.auth")).toBeNull();
  });

  it("the quick exit hides everything at once, stores the text, signs out and leaves", async () => {
    const { navegador } = await abrirPrimeiroPasso();
    escrever(TEXTO);
    tocar(saida.rapida);
    expect(screen.getByDisplayValue(TEXTO)).not.toBeVisible();
    await waitFor(() => expect(navegador.substituir).toHaveBeenCalledWith(SITE_NEUTRO));
    expect(servidor.estado.registros[0]!.happened).toBe(TEXTO);
    expect(servidor.chamadas("POST /logout")).toHaveLength(1);
    expect(localStorage.getItem("entre-sessoes.auth")).toBeNull();
  });

  it("the quick exit does not wait for a server that does not answer", async () => {
    const { navegador } = await abrirPrimeiroPasso();
    const rede = globalThis.fetch;
    vi.stubGlobal("fetch", (url: RequestInfo | URL, init?: RequestInit) => (String(url).endsWith("/diary") ? new Promise(() => undefined) : rede(url, init)));
    escrever(TEXTO);
    tocar(saida.rapida);
    await waitFor(() => expect(navegador.substituir).toHaveBeenCalledWith(SITE_NEUTRO), { timeout: 2500 });
  });

  it("a session that ended while she writes does not erase the text", async () => {
    const { navegador } = await abrirPrimeiroPasso();
    const nao = { status: 401, corpo: { detail: "x" } };
    servidor.estado.proximas["POST /diary"] = [nao, nao, nao];
    servidor.estado.proximas["POST auth:/token"] = [{ status: 400, corpo: { error_code: "refresh_token_not_found", msg: "x" } }];
    escrever(TEXTO);
    expect(await screen.findByText(escrita.erroAjudaExpirou, {}, { timeout: 4000 })).toBeInTheDocument();
    expect(screen.getByLabelText(escrita.campo)).toHaveValue(TEXTO);
    expect(navegador.substituir).not.toHaveBeenCalled();
  });

  it("keeps the urgency text on the writing screen", async () => {
    await abrirPrimeiroPasso();
    expect(screen.getByText(new RegExp(SEGURANCA.antes.slice(0, 60)))).toBeInTheDocument();
  });
});
