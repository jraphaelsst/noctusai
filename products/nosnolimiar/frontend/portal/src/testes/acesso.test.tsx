import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { abrir, guardadoNoAparelho, guardadoParaSempre, servidor } from "./montar";
import { SUPABASE, TOKEN_CONVITE } from "./servidorFalso";
import { acesso, erros, espera, geral, semConvite, termo } from "../textos/pendentes";

const digitar = (rotulo: string, valor: string) => fireEvent.change(screen.getByLabelText(rotulo), { target: { value: valor } });
const tocar = (nome: string | RegExp) => fireEvent.click(screen.getByRole("button", { name: nome }));
const conviteUrl = `/convite#${TOKEN_CONVITE}`;

describe("convite", () => {
  it("takes the token out of the address bar and keeps it only in this tab", async () => {
    abrir(conviteUrl, { dentro: false });
    expect(await screen.findByRole("heading", { name: acesso.convite.titulo })).toBeInTheDocument();
    expect(window.location.href).not.toContain(TOKEN_CONVITE);
    expect(guardadoParaSempre()).not.toContain(TOKEN_CONVITE);
    expect(sessionStorage.getItem("es.convite")).toBe(TOKEN_CONVITE);
    expect(servidor.chamadas("POST /invites/inspect")[0]?.corpo).toEqual({ token: TOKEN_CONVITE });
  });

  it("creates the account by e-mail, never sending the token in the return address", async () => {
    abrir(conviteUrl, { dentro: false });
    await screen.findByRole("heading", { name: acesso.convite.titulo });
    digitar(acesso.campos.email, "ana@example.com");
    digitar(acesso.campos.senha, "uma senha longa");
    digitar(acesso.campos.repetir, "uma senha longa");
    tocar(acesso.convite.criar);
    expect(await screen.findByRole("heading", { name: acesso.confirmeEmail.titulo })).toBeInTheDocument();
    expect(JSON.stringify(servidor.estado.chamadas.filter((c) => c.caminho.startsWith("auth:")))).not.toContain(TOKEN_CONVITE);
  });

  it("says what is wrong in each field and sends nothing", async () => {
    abrir(conviteUrl, { dentro: false });
    await screen.findByRole("heading", { name: acesso.convite.titulo });
    digitar(acesso.campos.email, "ana");
    digitar(acesso.campos.senha, "curta");
    digitar(acesso.campos.repetir, "outra");
    tocar(acesso.convite.criar);
    expect(await screen.findByText(acesso.validacao.email)).toBeInTheDocument();
    expect(screen.getByLabelText(acesso.campos.senha)).toHaveAccessibleDescription(expect.stringContaining(acesso.validacao.senhaCurta));
    expect(servidor.chamadas("POST auth:/signup")).toHaveLength(0);
  });

  it("claims by itself when she comes back from the confirmation link in the same tab, then waits for the clinic", async () => {
    servidor.estado.vinculo = false;
    sessionStorage.setItem("es.convite", TOKEN_CONVITE);
    sessionStorage.setItem("es.convite.continuar", "1");
    localStorage.setItem("entre-sessoes.auth-code-verifier", JSON.stringify("verificador"));
    abrir("/convite?code=abc", { dentro: false });
    expect(await screen.findByRole("heading", { name: espera.titulo })).toBeInTheDocument();
    expect(servidor.chamadas("POST /invites/claim")).toHaveLength(1);
    expect(guardadoNoAparelho()).not.toContain(TOKEN_CONVITE);
    expect(window.location.search).toBe("");
  });

  it("asks before linking an account that was already open on this device", async () => {
    servidor.estado.vinculo = false;
    abrir(conviteUrl);
    expect(await screen.findByRole("heading", { name: acesso.convite.outraConta.titulo })).toBeInTheDocument();
    expect(servidor.chamadas("POST /invites/claim")).toHaveLength(0);
    tocar(acesso.convite.outraConta.usar);
    expect(await screen.findByRole("heading", { name: espera.titulo })).toBeInTheDocument();
  });

  it("S2: REAUTENTICAR closes the old session here and offers a new password", async () => {
    servidor.estado.proximas["POST /invites/claim"] = [servidor.erro(409, "REAUTENTICAR")];
    abrir(conviteUrl);
    await screen.findByRole("heading", { name: acesso.convite.outraConta.titulo });
    tocar(acesso.convite.outraConta.usar);
    expect(await screen.findByRole("heading", { name: acesso.entrar.reautenticar.titulo })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: acesso.entrar.reautenticar.criarSenha })).toHaveAttribute("href", "/recuperar-senha");
    await waitFor(() => expect(localStorage.getItem("entre-sessoes.auth")).toBeNull());
  });

  it("S2: CONTA_DE_EQUIPE keeps the invite and asks for another e-mail", async () => {
    servidor.estado.proximas["POST /invites/claim"] = [servidor.erro(409, "CONTA_DE_EQUIPE")];
    abrir(conviteUrl);
    await screen.findByRole("heading", { name: acesso.convite.outraConta.titulo });
    tocar(acesso.convite.outraConta.usar);
    expect(await screen.findByText(erros.CONTA_DE_EQUIPE!)).toBeInTheDocument();
    tocar(acesso.convite.outraConta.trocar);
    expect(await screen.findByRole("heading", { name: acesso.convite.titulo })).toBeInTheDocument();
    expect(sessionStorage.getItem("es.convite")).toBe(TOKEN_CONVITE);
  });

  it("an expired invite explains itself and shows the way to Mônica", async () => {
    abrir("/convite#um-token-que-ja-venceu-0000", { dentro: false });
    expect(await screen.findByRole("heading", { name: acesso.convite.invalido.titulo })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: geral.falarComMonica })).toBeInTheDocument();
  });

  it("an invite this very account already used leads to her account, not to a dead end", async () => {
    // Found in the browser: the first tab claims by itself, then she opens the invite again in the tab of the e-mail.
    servidor.estado.proximas["POST /invites/inspect"] = [servidor.erro(404, "CONVITE_INVALIDO")];
    abrir(conviteUrl);
    expect(await screen.findByText(/que bom ter você aqui/)).toBeInTheDocument();
    expect(sessionStorage.getItem("es.convite")).toBeNull();
  });

  it("an invite that is not valid still says so to an account linked to none", async () => {
    servidor.estado.vinculo = false;
    servidor.estado.proximas["POST /invites/inspect"] = [servidor.erro(404, "CONVITE_INVALIDO")];
    abrir(conviteUrl);
    expect(await screen.findByRole("heading", { name: acesso.convite.invalido.titulo })).toBeInTheDocument();
  });

  it("a confirmation link opened in another browser asks her to open the invite again", async () => {
    abrir("/convite?code=abc", { dentro: false });
    expect(await screen.findByText(acesso.outroNavegador)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: acesso.convite.semLink.titulo })).toBeInTheDocument();
  });
});

describe("google", () => {
  it("stays hidden with the build flag off, and with the provider off", async () => {
    servidor.estado.google = true;
    const { unmount } = abrir("/entrar", { dentro: false });
    await screen.findByRole("heading", { name: acesso.entrar.titulo });
    expect(screen.queryByRole("button", { name: acesso.google })).toBeNull();
    unmount();
    servidor.estado.google = false;
    abrir("/entrar", { dentro: false, google: true });
    await waitFor(() => expect(servidor.chamadas("GET auth:/settings")).toHaveLength(1));
    expect(screen.queryByRole("button", { name: acesso.google })).toBeNull();
  });

  it("leaves by a full-page trip, with PKCE and without the token", async () => {
    servidor.estado.google = true;
    const { navegador } = abrir(conviteUrl, { dentro: false, google: true });
    fireEvent.click(await screen.findByRole("button", { name: acesso.google }));
    await waitFor(() => expect(navegador.ir).toHaveBeenCalledTimes(1));
    const destino = new URL(navegador.ir.mock.calls[0]![0]);
    expect(destino.origin).toBe(SUPABASE);
    expect(destino.searchParams.get("code_challenge")).toBeTruthy();
    expect(destino.searchParams.get("redirect_to")).toBe(`${window.location.origin}/convite`);
    expect(destino.href).not.toContain(TOKEN_CONVITE);
  });

  it("explains a trip that came back refused", async () => {
    abrir("/entrar?error=access_denied&error_description=x", { dentro: false });
    expect(await screen.findByText(acesso.googleCancelado)).toBeInTheDocument();
    expect(window.location.search).toBe("");
  });
});

describe("entrar", () => {
  it("shows a wrong password as something she can fix, then lets her in", async () => {
    abrir("/entrar", { dentro: false });
    await screen.findByRole("heading", { name: acesso.entrar.titulo });
    digitar(acesso.campos.email, "ana@example.com");
    digitar(acesso.campos.senha, "errada");
    tocar(acesso.entrar.botao);
    expect(await screen.findByText(acesso.erros.invalid_credentials!)).toBeInTheDocument();
    digitar(acesso.campos.senha, "senha-correta");
    tocar(acesso.entrar.botao);
    expect(await screen.findByText(/que bom ter você aqui!/)).toBeInTheDocument();
  });

  it("recovery: sends the link, and the link opens the new-password form", async () => {
    const { unmount } = abrir("/recuperar-senha", { dentro: false });
    fireEvent.change(await screen.findByLabelText(acesso.campos.email), { target: { value: "ana@example.com" } });
    tocar(acesso.recuperar.botao);
    expect(await screen.findByText(acesso.recuperar.enviado)).toBeInTheDocument();
    unmount();
    abrir("/recuperar-senha?code=abc", { dentro: false });
    fireEvent.change(await screen.findByLabelText(acesso.campos.senhaNova), { target: { value: "senha nova longa" } });
    digitar(acesso.campos.repetir, "senha nova longa");
    tocar(acesso.recuperar.salvar);
    await waitFor(() => expect(servidor.chamadas("PUT auth:/user")[0]?.corpo).toMatchObject({ password: "senha nova longa" }));
    expect(await screen.findByText(/que bom ter você aqui!/)).toBeInTheDocument();
  });
});

describe("porta", () => {
  it("S1: waits for the clinic and moves on by itself when she comes back to the page", async () => {
    servidor.estado.me.status = "aguardando_confirmacao";
    abrir("/");
    expect(await screen.findByRole("heading", { name: espera.titulo })).toBeInTheDocument();
    expect(document.body).not.toHaveTextContent("Ana");
    servidor.estado.me.status = "ativa";
    act(() => void document.dispatchEvent(new Event("visibilitychange", { bubbles: true })));
    expect(await screen.findByText(/que bom ter você aqui!/)).toBeInTheDocument();
  });

  it("an account without a link gets the way back, not an error", async () => {
    servidor.estado.vinculo = false;
    abrir("/diario");
    expect(await screen.findByRole("heading", { name: semConvite.titulo })).toBeInTheDocument();
  });

  // AC-5 (the screen half: no other screen opens before the current version is accepted)
  it("the consent text comes first, and accepting it opens the door", async () => {
    servidor.estado.me.consent_pending = true;
    abrir("/diario");
    expect(await screen.findByRole("heading", { name: servidor.estado.termo.title })).toBeInTheDocument();
    tocar(termo.aceitar);
    expect(await screen.findByText(/que bom ter você aqui!/)).toBeInTheDocument();
    expect(servidor.chamadas("POST /consent")[0]?.corpo).toEqual({ version: "1" });
  });

  it("a consent that changed meanwhile is shown again before she can accept", async () => {
    servidor.estado.me.consent_pending = true;
    abrir("/termo");
    await screen.findByRole("heading", { name: servidor.estado.termo.title });
    servidor.estado.termo = { ...servidor.estado.termo, version: "2", title: "Versão nova do termo" };
    tocar(termo.aceitar);
    expect(await screen.findByRole("heading", { name: "Versão nova do termo" })).toBeInTheDocument();
    expect(screen.getByText(erros.TERMO_DESATUALIZADO!)).toBeInTheDocument();
  });

  it.each(["/", "/diario", "/diario/e1", "/diario/novo", "/sessoes", "/financeiro", "/perfil", "/remarcar/s-proxima", "/termo", "/nada"])(
    "%s carries the urgency phones, and a way out when signed in",
    async (rota) => {
      abrir(rota);
      await screen.findByRole("heading", { level: 1 });
      const seguranca = screen.getByRole("region", { name: geral.textoDeSeguranca });
      expect(within(seguranca).getByRole("link", { name: "192" })).toHaveAttribute("href", "tel:192");
      expect(within(seguranca).getByRole("link", { name: "188" })).toHaveAttribute("href", "tel:188");
      if (rota !== "/nada") expect(screen.getAllByRole("button", { name: geral.sair }).length).toBeGreaterThan(0);
      expect(document.title).toMatch(/^[\p{L} ]+ · Entre Sessões$/u);
      expect(document.title).not.toContain("Ana");
    },
  );
});
