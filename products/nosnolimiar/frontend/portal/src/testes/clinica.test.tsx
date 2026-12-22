import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { abrir, servidor } from "./montar";
import { pedido } from "./servidorFalso";
import { acessoPausado, erros, financeiro, geral, inicio, perfil, remarcar, saida, semConvite, sessoes } from "../textos/pendentes";

const tocar = (nome: string | RegExp) => fireEvent.click(screen.getByRole("button", { name: nome }));

describe("remarcar", () => {
  it("asks for one of the free hours and the home shows the open request", async () => {
    abrir("/remarcar/s-proxima");
    fireEvent.click((await screen.findAllByRole("radio", { name: "10h" }))[0]!);
    tocar(remarcar.enviar);
    expect(await screen.findByText(remarcar.enviado)).toBeInTheDocument();
    expect(servidor.chamadas("POST /reschedule")[0]?.corpo).toEqual({ session_id: "s-proxima", starts_at: servidor.estado.horarios[0]!.starts_at });
    // The page she is leaving shows the same words for a moment: wait for the home.
    await screen.findByText(/que bom ter você aqui!/);
    expect(await screen.findByText(remarcar.situacao.aguardando_clinica)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: inicio.remarcar })).toBeNull();
  });

  it("S4: the free text says nothing intimate goes there, and is sent alone", async () => {
    abrir("/remarcar/s-proxima");
    fireEvent.click(await screen.findByRole("radio", { name: remarcar.outro }));
    const campo = screen.getByRole("textbox", { name: /não escreva nada íntimo aqui/ });
    tocar(remarcar.enviar);
    expect(await screen.findByText(remarcar.validacaoTexto)).toBeInTheDocument();
    fireEvent.change(campo, { target: { value: "terças à noite" } });
    tocar(remarcar.enviar);
    await screen.findByText(remarcar.enviado);
    expect(servidor.chamadas("POST /reschedule")[0]?.corpo).toEqual({ session_id: "s-proxima", preference_text: "terças à noite" });
  });

  it("an hour taken meanwhile is explained and the list is read again", async () => {
    abrir("/remarcar/s-proxima");
    fireEvent.click((await screen.findAllByRole("radio", { name: "10h" }))[0]!);
    servidor.estado.proximas["POST /reschedule"] = [servidor.erro(409, "HORARIO_INDISPONIVEL")];
    servidor.estado.horarios.shift();
    tocar(remarcar.enviar);
    expect(await screen.findByText(erros.HORARIO_INDISPONIVEL!)).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole("radio", { name: "10h" })).toBeNull());
  });

  it("answers a counter-proposal: accept, or ask for another hour", async () => {
    servidor.estado.pedidos = [pedido({ status: "aguardando_paciente", proposed_starts_at: servidor.estado.horarios[2]!.starts_at, reply_text: "Pode ser?" })];
    const { unmount } = abrir("/remarcar/s-proxima");
    expect(await screen.findByText(/Pode ser\?/)).toBeInTheDocument();
    tocar(remarcar.sugerirOutro);
    fireEvent.click(await screen.findByRole("radio", { name: "16h30" }));
    tocar(remarcar.enviar);
    await screen.findByText(remarcar.enviado);
    expect(servidor.chamadas("POST /reschedule/r-1/reply")).toHaveLength(1);
    unmount();
    servidor.estado.pedidos[0]!.status = "aguardando_paciente";
    abrir("/remarcar/s-proxima");
    fireEvent.click(await screen.findByRole("button", { name: remarcar.aceitar }));
    expect(await screen.findByText(remarcar.aceito)).toBeInTheDocument();
  });
});

describe("sessões e financeiro", () => {
  it("lists past sessions with the entries of each", async () => {
    abrir("/sessoes");
    expect(await screen.findByText("Realizada")).toBeInTheDocument();
    fireEvent.click(screen.getByText(sessoes.registros(1)));
    expect(await screen.findByText("Minha mãe ligou.")).toBeInTheDocument();
  });

  // AC-9 (the screen half: her own entries, nothing to press)
  it("shows money in reais, overdue inside what is open, and no way to pay or edit", async () => {
    abrir("/financeiro");
    expect(await screen.findByText(/R\$\s400,00/)).toBeInTheDocument();
    // Two figures; what is overdue is part of "Em aberto", never a third one.
    expect(document.querySelectorAll("dt")).toHaveLength(2);
    const aberto = screen.getAllByText(financeiro.aberto).find((e) => e.tagName === "DT")!.parentElement!;
    expect(aberto).toHaveTextContent(/sendo R\$\s[\d.,]+ em atraso/);
    expect(screen.getAllByText(financeiro.atrasado)).toHaveLength(1);
    expect(within(screen.getByRole("main")).queryAllByRole("button")).toHaveLength(0);
  });
});

describe("perfil", () => {
  it("saves only what changed, and the e-mail cannot be edited", async () => {
    abrir("/perfil");
    const nome = await screen.findByLabelText(perfil.dados.nome);
    expect(screen.getByLabelText(perfil.dados.email)).toHaveAttribute("readonly");
    fireEvent.change(nome, { target: { value: "Ana Lima" } });
    tocar(perfil.dados.salvar);
    expect(await screen.findByText(perfil.dados.salvos)).toBeInTheDocument();
    expect(servidor.chamadas("PATCH /me")[0]?.corpo).toEqual({ name: "Ana Lima" });
  });

  it("refuses a file that is not a photo, sends one that is, and shows it", async () => {
    abrir("/perfil");
    const entrada = await screen.findByLabelText(perfil.foto.escolher, { selector: "input" });
    fireEvent.change(entrada, { target: { files: [new File(["x"], "a.pdf", { type: "application/pdf" })] } });
    expect(await screen.findByText(perfil.foto.tipo)).toBeInTheDocument();
    fireEvent.change(entrada, { target: { files: [new File(["bytes"], "nome intimo.png", { type: "image/png" })] } });
    expect(await screen.findByRole("img", { name: perfil.foto.alt })).toBeInTheDocument();
    expect(servidor.chamadas("PUT /me/photo")).toHaveLength(1);
    const leitor = new FileReader();
    leitor.readAsText(servidor.chamadas("PUT /me/photo")[0]!.corpo as Blob);
    await waitFor(() => expect(leitor.result).toMatch(/^--(\S+)\r\nContent-Disposition: form-data; name="file"; filename="foto"\r\nContent-Type: image\/png\r\n\r\nbytes\r\n--\1--\r\n$/));
  });

  it("signs out of every device, and says so when it could not", async () => {
    const { navegador } = abrir("/perfil");
    servidor.estado.proximas["POST auth:/logout"] = [{ status: 500, corpo: {} }];
    fireEvent.click(await screen.findByRole("button", { name: perfil.sessao.sairTodos }));
    tocar(perfil.sessao.confirmar.sim);
    expect(await screen.findByText(saida.falhouTodos)).toBeInTheDocument();
    expect(navegador.substituir).not.toHaveBeenCalled();
    tocar(perfil.sessao.sairTodos);
    tocar(perfil.sessao.confirmar.sim);
    await waitFor(() => expect(navegador.substituir).toHaveBeenCalledWith("/entrar?saiu=todos"));
  });

  it("S10: asks for the account to be closed, after she confirms, and says when it could not", async () => {
    abrir("/perfil");
    fireEvent.click(await screen.findByRole("button", { name: perfil.encerrar.botao }));
    tocar(perfil.encerrar.confirmar.nao);
    expect(servidor.estado.encerramento).toBe(false);
    servidor.estado.proximas["POST /me/closure-request"] = [servidor.erro(500, "X")];
    tocar(perfil.encerrar.botao);
    tocar(perfil.encerrar.confirmar.sim);
    expect(await screen.findByText(erros.servidor!)).toBeInTheDocument();
    tocar(perfil.encerrar.botao);
    tocar(perfil.encerrar.confirmar.sim);
    expect(await screen.findByText(perfil.encerrar.enviado)).toBeInTheDocument();
    expect(servidor.estado.encerramento).toBe(true);
    expect(screen.queryByRole("button", { name: perfil.encerrar.botao })).toBeNull();
  });

  it("S10: a closure asked before is still shown when she comes back", async () => {
    servidor.estado.me.closure_requested_at = "2026-12-20T09:00:00-03:00";
    abrir("/perfil");
    expect(await screen.findByText(perfil.encerrar.enviado)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: perfil.encerrar.botao })).toBeNull();
  });

  it("the circle in the header opens the profile, with initials until there is a photo", async () => {
    abrir("/");
    const circulo = await screen.findByRole("link", { name: geral.abrirPerfil });
    expect(circulo).toHaveTextContent(/^[A-Z]{1,2}$/);
    fireEvent.click(circulo);
    expect(await screen.findByRole("heading", { name: perfil.titulo })).toBeInTheDocument();
  });
});

it.each([
  ["vinculo", semConvite.titulo],
  ["suspensa", acessoPausado.titulo],
] as const)("access lost while the page is open (%s): the next answer closes the screens and says why", async (motivo, titulo) => {
  abrir("/");
  await screen.findByText(/que bom ter você aqui!/);
  servidor.estado[motivo] = motivo === "suspensa";
  await act(async () => void fireEvent.click(screen.getByRole("link", { name: "Financeiro" })));
  expect(await screen.findByRole("heading", { name: titulo })).toBeInTheDocument();
});
