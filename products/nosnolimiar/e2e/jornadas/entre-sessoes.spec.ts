import { expect, test, type Browser, type Page } from "@playwright/test";

import { abrir, chamar, CLINICA, dia, entrarNaClinica, entrarNoServidor, foto, guardadoNoBanco, linkDoEmail, mundo, Ouvidos, PACIENTE, porExtenso, palavrasInteiras, semRolagemLateral, SUPABASE, TELA, tokenDoNavegador } from "./apoio";

test.describe.configure({ mode: "serial" });

const ouvidos = new Ouvidos();
const ANA = { nome: "Ana Paciente Teste", email: "ana@paciente.test", senha: "caderno-azul-42" };
/** Ana's weekly hour, a weekly free hour and a one-off free hour, all inside the 14 days a patient is offered. */
const DELA = dia(3), LIVRE_SEMANAL = dia(4), LIVRE_UNICO = dia(5);

let dona: Page, ana: Page;
let fichaDaAna = "", convite = "";

async function criarPaciente(page: Page, nome: string): Promise<string> {
  await page.goto(`${CLINICA}/pacientes`);
  await page.getByTestId("clients-new").click();
  await page.getByLabel(/^Nome/).fill(nome);
  await page.getByLabel(/Valor da sessão/).fill("250,00");
  await page.getByTestId("client-form-save").click();
  await page.waitForURL(/\/pacientes\/[0-9a-f-]{36}/);
  return new URL(page.url()).pathname;
}

async function criarHorario(page: Page, o: { dia: string; hora: string; repete: "Toda semana" | "Só uma vez"; paciente?: string }): Promise<void> {
  await page.getByRole("button", { name: "Criar horário" }).click();
  const gaveta = page.getByRole("dialog");
  await gaveta.getByRole("button", { name: o.paciente ? "De uma paciente" : "Livre", exact: true }).click();
  await gaveta.getByRole("button", { name: o.repete }).click();
  await gaveta.getByLabel(/^(A partir do dia|Dia)$/).fill(o.dia);
  await gaveta.getByLabel("Hora", { exact: true }).fill(o.hora);
  if (o.paciente) {
    await gaveta.getByLabel("Paciente", { exact: true }).fill(o.paciente);
    await gaveta.getByRole("list", { name: "Pacientes encontradas" }).getByRole("button", { name: o.paciente }).click();
  }
  await gaveta.getByRole("button", { name: "Criar", exact: true }).click();
  await expect(gaveta).toBeHidden();
}

async function criarConvite(page: Page, ficha: string): Promise<string> {
  await page.goto(`${CLINICA}${ficha}?aba=acesso`);
  await page.getByRole("button", { name: "Criar link de convite" }).click();
  const campo = page.getByLabel("Link de convite");
  await expect(campo).toHaveValue(/\/convite#/);
  return campo.inputValue();
}

async function criarConta(page: Page, link: string, quem: { email: string; senha: string }): Promise<void> {
  await page.goto(link);
  await page.getByLabel("E-mail").fill(quem.email);
  await page.getByLabel("Senha", { exact: true }).fill(quem.senha);
  await page.getByLabel("Repita a senha").fill(quem.senha);
  await page.getByRole("button", { name: "Criar minha conta" }).click();
  await expect(page.getByRole("heading", { name: "Confirme seu e-mail" })).toBeVisible();
}

/** After an e-mail link the invite asks for the password once (contract §14). */
async function entrarPeloConvite(page: Page, senha: string): Promise<void> {
  await expect(page.getByRole("heading", { name: "Agora, entre com sua senha" })).toBeVisible();
  await page.getByLabel("Senha", { exact: true }).fill(senha);
  await page.getByRole("button", { name: "Entrar e usar o convite" }).click();
}

/** From the "new password" link on the screen to the saved password, through her mailbox. */
async function criarSenhaNova(page: Page, email: string, senha: string): Promise<void> {
  await page.getByRole("link", { name: "Criar uma senha nova" }).click();
  await page.getByLabel("E-mail").fill(email);
  await page.getByRole("button", { name: "Enviar o link" }).click();
  await expect(page.getByText(/o link chega em alguns minutos/)).toBeVisible();
  await page.goto(await linkDoEmail(email, "recovery"));
  await page.getByLabel("Senha nova").fill(senha);
  await page.getByLabel("Repita a senha").fill(senha);
  await page.getByRole("button", { name: "Salvar a senha nova" }).click();
}

/** The last word of the page is the server's: what a screen shows must survive a reload. */
async function proximaSessao(page: Page, quando: string, hora: string): Promise<void> {
  await page.goto(PACIENTE);
  const proxima = page.getByRole("region", { name: "Sua próxima sessão" });
  await expect(proxima.getByText(new RegExp(`^${porExtenso(quando)}$`, "i"))).toBeVisible();
  await expect(proxima.getByText(`${hora} · 50 minutos`, { exact: true })).toBeVisible();
}

test("1. clinic: patient, weekly hour, free hours, invite", async ({ browser }) => {
  dona = await entrarNaClinica(browser, ouvidos, "dona");
  await foto(dona, "1-inicio-da-clinica");
  fichaDaAna = await criarPaciente(dona, ANA.nome);

  await dona.goto(`${CLINICA}/pacientes/agenda?v=lista&d=${dia(0)}`);
  await criarHorario(dona, { dia: DELA, hora: "10:00", repete: "Toda semana", paciente: ANA.nome });
  await criarHorario(dona, { dia: LIVRE_SEMANAL, hora: "15:00", repete: "Toda semana" });
  await criarHorario(dona, { dia: LIVRE_UNICO, hora: "16:00", repete: "Só uma vez" });
  // what the screen drew from its own cache must be what the server says
  await dona.reload();
  await expect(dona.getByRole("button", { name: new RegExp(ANA.nome) })).toHaveCount(2); // this week's session and next week's forecast
  await expect(dona.getByRole("button", { name: /Livre/ })).toHaveCount(3);
  await foto(dona, "1-agenda-lista");
  await dona.goto(`${CLINICA}/pacientes/agenda?v=semana&d=${DELA}`);
  await expect(dona.getByRole("button", { name: new RegExp(ANA.nome) }).first()).toBeVisible();
  await foto(dona, "1-agenda-semana");

  convite = await criarConvite(dona, fichaDaAna);
  expect(convite).toMatch(new RegExp(`^${PACIENTE}/convite#`));
  await foto(dona, "1-convite");
  await dona.getByRole("button", { name: "Copiar link" }).click();
  await expect(dona.getByText("Link copiado.")).toBeVisible();
  expect(await dona.evaluate(() => navigator.clipboard.readText())).toBe(convite);
});

test("2. patient: invite, account, wait, confirmation, consent, next session", async ({ browser }) => {
  ana = await abrir(browser, ouvidos, "ana", TELA.celular);
  await ana.goto(convite);
  await expect(ana.getByRole("heading", { name: "Crie sua conta" })).toBeVisible();
  expect(ana.url()).toBe(`${PACIENTE}/convite`); // the token left the address
  await semRolagemLateral(ana);
  await foto(ana, "2-convite");
  await criarConta(ana, convite, ANA);
  await ana.goto(await linkDoEmail(ANA.email, "signup"));

  // the link proves the mailbox, not the password: the server refuses the invite and the invite stays good
  await expect(ana.getByRole("heading", { name: "Agora, entre com sua senha" })).toBeVisible();
  await expect(ana.getByLabel("E-mail")).toHaveValue(ANA.email);
  const recusado = await chamar(PACIENTE, "POST", "/api/portal/invites/claim", await tokenDoNavegador(ana), { token: convite.split("#")[1] });
  expect([recusado.status, recusado.corpo.error?.code ?? recusado.corpo.code]).toEqual([409, "ENTRE_COM_SENHA"]);
  await semRolagemLateral(ana);
  await foto(ana, "2-senha-depois-do-link", true);
  await ana.reload(); // she may come back to it later
  await entrarPeloConvite(ana, ANA.senha);

  await expect(ana.getByRole("heading", { name: "Sua conta foi criada" })).toBeVisible();
  await foto(ana, "2-espera");
  await ana.getByRole("button", { name: "Conferir agora" }).click();
  await expect(ana.getByText("A Mônica ainda não confirmou.")).toBeVisible();

  await dona.goto(`${CLINICA}${fichaDaAna}?aba=acesso`);
  await expect(dona.getByText("Esperando sua confirmação")).toBeVisible();
  await expect(dona.getByText(ANA.email)).toBeVisible();
  await foto(dona, "2-confirmar-conta");
  await dona.getByRole("button", { name: "Confirmar conta" }).click();
  await expect(dona.getByText("Acesso ativo")).toBeVisible();

  await ana.getByRole("button", { name: "Conferir agora" }).click();
  await expect(ana).toHaveURL(`${PACIENTE}/termo`);
  await foto(ana, "2-termo", true);
  await ana.goto(`${PACIENTE}/diario`); // no way around the consent
  await expect(ana).toHaveURL(`${PACIENTE}/termo`);
  await ana.getByRole("button", { name: "Li e concordo" }).click();

  await expect(ana.getByRole("heading", { name: /Olá, Ana/ })).toBeVisible();
  const proxima = ana.getByRole("region", { name: "Sua próxima sessão" });
  await expect(proxima.getByText(new RegExp(porExtenso(DELA), "i"))).toBeVisible();
  await expect(proxima.getByText(/^10h · 50 minutos$/)).toBeVisible();
  await semRolagemLateral(ana);
  await foto(ana, "2-inicio", true);
});

const TEXTO = { antes: "Minha irmã ligou no domingo.", mente: "Lembrei da casa antiga.", resposta: "Desenhar sem mostrar para ninguém.", depois: "Minha irmã ligou no domingo e eu desliguei.", descartado: "Isto eu não quero guardar." };
let registro = "";
let terapeuta: Page;
const avancar = (n: number) => ana.getByRole("button", { name: `Ir para o passo ${n}` }).click();
const lerNaClinica = async (page: Page) => {
  await page.goto(`${CLINICA}${fichaDaAna}?aba=anotacoes`);
  return page.getByTestId("anotacoes-da-paciente");
};

test("2b. the mail link in a new tab, the first one closed; the clinic refuses the account", async ({ browser }) => {
  const cida = { nome: "Cida Terceira Paciente", email: "cida@paciente.test", senha: "porta-amarela-19" };
  const ficha = await criarPaciente(dona, cida.nome);
  const link = await criarConvite(dona, ficha);
  const primeira = await abrir(browser, ouvidos, "cida", TELA.celular);
  await criarConta(primeira, link, cida);
  const page = await primeira.context().newPage();
  await primeira.close();
  await page.goto(await linkDoEmail(cida.email, "signup"));
  await expect(page.getByText(/Falta um passo\. Abra de novo o link do convite/)).toBeVisible();
  await foto(page, "2b-link-em-outra-aba");
  await page.goto(link);
  await entrarPeloConvite(page, cida.senha);
  await expect(page.getByRole("heading", { name: "Sua conta foi criada" })).toBeVisible();
  await dona.goto(`${CLINICA}${ficha}?aba=acesso`);
  await dona.getByRole("button", { name: "Recusar conta" }).click();
  await dona.getByRole("dialog").getByRole("button", { name: /^Recusar/ }).click();
  await expect(dona.getByText("Sem acesso", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Falta ligar sua conta" })).toBeVisible();
  await page.context().close();
});

for (const antes of [true, false]) {
  test(`2c. a password planted on her address ${antes ? "before" : "after"} the invite is dead once she is in`, async ({ browser }) => {
    const ela = { nome: antes ? "Dora Quarta Paciente" : "Eva Quinta Paciente", email: antes ? "dora@paciente.test" : "eva@paciente.test", senha: "escada-verde-31" };
    const plantada = "senha-de-outra-pessoa-1", nova = "telhado-claro-58", ultima = "varanda-longa-93";
    const cabecalhos = { "Content-Type": "application/json", apikey: mundo.publishable };
    const plantar = async () => expect((await fetch(`${SUPABASE}/auth/v1/signup`, { method: "POST", headers: cabecalhos, body: JSON.stringify({ email: ela.email, password: plantada }) })).status).toBe(200);
    const ficha = await criarPaciente(dona, ela.nome);
    if (antes) await plantar();
    const link = await criarConvite(dona, ficha);
    if (!antes) await plantar();

    const page = await abrir(browser, ouvidos, "plantada", TELA.celular);
    await criarConta(page, link, ela); // the auth service keeps the first password and says nothing
    await page.goto(await linkDoEmail(ela.email, "signup"));
    await entrarPeloConvite(page, ela.senha);
    await expect(page.getByText(/este e-mail pode já ter tido outra/)).toBeVisible();
    await foto(page, `2c-senha-recusada-${antes ? "antes" : "depois"}`, true);

    // her click on the confirmation link made the planted password work: the other person is inside her login
    const intrusa = (await entrarNoServidor(ela.email, plantada)) as { access_token: string; refresh_token: string };
    const comAIntrusa = await chamar(PACIENTE, "POST", "/api/portal/invites/claim", intrusa.access_token, { token: "um-convite-que-ela-nao-tem" });
    expect(comAIntrusa.status).toBe(404); // but holds no invite

    await criarSenhaNova(page, ela.email, nova);
    await expect(page.getByText("Senha nova salva.")).toBeVisible();
    // one more mail link, asked for before the invite is used
    await fetch(`${SUPABASE}/auth/v1/recover?redirect_to=${PACIENTE}/recuperar-senha`, { method: "POST", headers: cabecalhos, body: JSON.stringify({ email: ela.email }) });
    const linkVelho = await linkDoEmail(ela.email, "recovery");
    await entrarPeloConvite(page, nova);
    if (antes) {
      // an address that already had an account: every old way in is closed, her own included
      await expect(page.getByRole("heading", { name: "Falta confirmar que é você" })).toBeVisible();
      await foto(page, "2c-reautenticar", true);
      await expect(entrarNoServidor(ela.email, nova)).rejects.toThrow(/invalid_credentials/);
      const velho = await fetch(linkVelho, { redirect: "manual" });
      expect(velho.headers.get("location")).toContain("otp_expired");
      await criarSenhaNova(page, ela.email, ultima);
    }
    await expect(page.getByRole("heading", { name: "Sua conta foi criada" })).toBeVisible();

    await expect(entrarNoServidor(ela.email, plantada)).rejects.toThrow(/invalid_credentials/);
    const renovar = await fetch(`${SUPABASE}/auth/v1/token?grant_type=refresh_token`, { method: "POST", headers: cabecalhos, body: JSON.stringify({ refresh_token: intrusa.refresh_token }) });
    expect(renovar.status).toBe(400);
    // the validator may remember a token it already checked for up to 30 s (token_cache.py, the owner's trade-off): in that
    // window it opens no data, and after it the token is dead
    expect([401, 403]).toContain((await chamar(PACIENTE, "GET", "/api/portal/diary", intrusa.access_token)).status);
    await expect.poll(async () => (await chamar(PACIENTE, "GET", "/api/portal/me", intrusa.access_token)).status, { timeout: 40_000 }).toBe(401);
    await entrarNoServidor(ela.email, antes ? ultima : nova); // and hers opens
    await page.context().close();
  });
}

test("3. seven steps, leave half way, conclude; only who was authorised reads", async ({ browser }) => {
  await ana.getByRole("link", { name: "Escrever um registro" }).click();
  await ana.getByRole("button", { name: "Entendi, quero escrever" }).click();
  await avancar(2);
  await expect(ana.getByRole("alert")).toHaveText("Escreva ao menos uma frase para continuar.");
  await ana.getByLabel("Seu texto").fill(TEXTO.antes);
  await expect(ana.getByText("Rascunho guardado")).toBeVisible();
  await foto(ana, "3-passo-1", true);
  await avancar(2);
  await ana.getByLabel("Seu texto").fill(TEXTO.mente);
  await avancar(3);
  await ana.getByRole("checkbox", { name: "Tristeza" }).check();
  await expect(ana.getByText("Rascunho guardado")).toBeVisible();

  // she closes the page half way: the draft is hers, in the account, and the clinic does not see it
  await ana.goto(PACIENTE);
  await expect(ana.getByRole("heading", { name: "Você tem um rascunho" })).toBeVisible();
  await dona.goto(`${CLINICA}/configuracoes/leitura`);
  await dona.getByRole("button", { name: `Autorizar leitura de ${mundo.equipe.terapeuta.nome}` }).click();
  await dona.getByRole("button", { name: "Autorizar leitura", exact: true }).click();
  await expect(dona.getByRole("button", { name: `Autorizar leitura de ${mundo.equipe.terapeuta.nome}` })).toBeHidden();
  await foto(dona, "3-quem-le");
  terapeuta = await entrarNaClinica(browser, ouvidos, "terapeuta", TELA.clinicaCelular);
  await expect((await lerNaClinica(terapeuta)).getByText("Ela ainda não concluiu nenhuma anotação.")).toBeVisible();

  await ana.getByRole("link", { name: "Terminar o rascunho" }).click();
  // it reopens at the first required step still missing; what she had written is all there
  await expect(ana.getByRole("heading", { name: "Uma pergunta para hoje" })).toBeVisible();
  const voltar = () => ana.getByRole("button", { name: "Voltar um passo" }).click();
  await voltar();
  await voltar();
  await expect(ana.getByRole("checkbox", { name: "Tristeza" })).toBeChecked();
  const ansiedade = ana.getByRole("checkbox", { name: "Ansiedade" });
  await ansiedade.check();
  await palavrasInteiras(ana); // the longest words, ticked (bold) too
  await ansiedade.uncheck();
  await foto(ana, "3-passo-3", true);
  await voltar();
  await expect(ana.getByLabel("Seu texto")).toHaveValue(TEXTO.mente);
  await voltar();
  await expect(ana.getByLabel("Seu texto")).toHaveValue(TEXTO.antes);
  for (const n of [2, 3, 4, 5]) await avancar(n);
  await avancar(6);
  await expect(ana.getByRole("alert")).toHaveText("Escolha uma pergunta para continuar.");
  await ana.getByRole("radio", { name: /simplesmente porque sente prazer/ }).check();
  await ana.getByLabel("Sua resposta (opcional)").fill(TEXTO.resposta);
  await foto(ana, "3-passo-5", true);
  await avancar(6);
  await ana.getByRole("checkbox", { name: "Lembrei de uma situação que vivi." }).check();
  await avancar(7);
  await ana.getByRole("radio", { name: "Sim" }).check();
  await foto(ana, "3-passo-7", true);
  await ana.getByRole("button", { name: "Salvar registro" }).click();
  await expect(ana).toHaveURL(/\/diario\/[0-9a-f-]{36}$/);
  registro = new URL(ana.url()).pathname;
  await expect(ana.getByText(/Registro salvo e marcado para levar à análise/)).toBeVisible();
  await foto(ana, "3-registro", true);

  const lido = await lerNaClinica(terapeuta);
  for (const texto of [TEXTO.antes, TEXTO.mente, "Tristeza", TEXTO.resposta, "Lembrei de uma situação que vivi.", "Sim"]) await expect(lido.getByText(texto, { exact: true })).toBeVisible();
  await semRolagemLateral(terapeuta);
  await foto(terapeuta, "3-leitura-390", true);

  // in the database neither what she typed nor what she picked can be read (contract §14, AC25)
  const linha = JSON.parse(guardadoNoBanco(`SELECT row_to_json(d) FROM nosnolimiar.diary_entries d WHERE id = '${registro.split("/").at(-1)}'`)) as Record<string, unknown>;
  for (const coluna of ["happened", "mind", "answer", "emotions", "question_id", "awakened_ids", "bring"]) expect(String(linha[coluna]), coluna).toMatch(/^[^\s]{40,}$/);
  expect(JSON.stringify(linha)).not.toMatch(/tristeza|irm[ãa]|casa antiga|desenhar|"p\d+"|"sim"/i);

  // an administrator, and the owner herself, without the grant
  const admin = await entrarNaClinica(browser, ouvidos, "admin");
  for (const page of [admin, dona]) {
    await lerNaClinica(page);
    await expect(page.getByTestId("anotacoes-sem-permissao")).toBeVisible();
    await expect(page.getByText(TEXTO.antes)).toBeHidden();
  }
  await foto(admin, "3-sem-permissao");
  const { access_token } = await entrarNoServidor(mundo.equipe.admin.email, mundo.equipe.admin.senha);
  expect((await chamar(CLINICA, "GET", `/api/portal-admin/clients/${fichaDaAna.split("/")[2]}/diary`, access_token)).status).toBe(403);
  await admin.context().close();
});

test("4. an edit is hers until she sends it; discard; delete", async () => {
  const mudar = async (de: string, para: string) => {
    await ana.goto(`${PACIENTE}${registro}`);
    await ana.getByRole("link", { name: "Mudar este registro" }).click();
    await expect(ana.getByLabel("Seu texto")).toHaveValue(de);
    await ana.getByLabel("Seu texto").fill(para);
    await expect(ana.getByText("Mudanças guardadas. Só você vê por enquanto.")).toBeVisible();
    await ana.goto(`${PACIENTE}${registro}`);
    await expect(ana.getByText("Você tem mudanças que a Mônica ainda não vê")).toBeVisible();
  };
  await mudar(TEXTO.antes, TEXTO.depois);
  await foto(ana, "4-mudancas-so-dela", true);
  await expect((await lerNaClinica(terapeuta)).getByText(TEXTO.antes, { exact: true })).toBeVisible();
  await expect(terapeuta.getByText(TEXTO.depois)).toBeHidden();
  await expect(terapeuta.getByText(/Editada em/)).toBeHidden();

  await ana.getByRole("button", { name: "Enviar mudanças para a Mônica" }).click();
  await expect(ana.getByText("Você tem mudanças que a Mônica ainda não vê")).toBeHidden();
  await expect((await lerNaClinica(terapeuta)).getByText(TEXTO.depois, { exact: true })).toBeVisible();
  await expect(terapeuta.getByText(/Editada em/)).toBeVisible();

  await mudar(TEXTO.depois, TEXTO.descartado);
  await ana.getByRole("button", { name: "Descartar mudanças" }).click();
  await ana.getByRole("button", { name: "Descartar", exact: true }).click();
  await expect(ana.getByText("Você tem mudanças que a Mônica ainda não vê")).toBeHidden();
  await ana.reload();
  await expect(ana.getByText(TEXTO.depois, { exact: true })).toBeVisible();
  await expect((await lerNaClinica(terapeuta)).getByText(TEXTO.depois, { exact: true })).toBeVisible();

  await ana.getByRole("button", { name: "Apagar este registro" }).click();
  await ana.getByRole("button", { name: "Apagar", exact: true }).click();
  await expect(ana).toHaveURL(`${PACIENTE}/diario`);
  await expect(ana.getByText("Nenhum registro ainda")).toBeVisible();
  await expect((await lerNaClinica(terapeuta)).getByText(/Uma anotação foi apagada em/)).toBeVisible();
  await expect(terapeuta.getByText(TEXTO.depois)).toBeHidden();
  await foto(terapeuta, "4-apagada-390");
});

// ---- 5. rescheduling ---------------------------------------------------------------------------------
async function pedir(o: { livre: { dia: string; hora: string } } | { texto: string }): Promise<void> {
  await ana.goto(PACIENTE);
  await ana.getByRole("link", { name: "Pedir para remarcar" }).click();
  if ("livre" in o) await ana.getByRole("group", { name: porExtenso(o.livre.dia) }).getByRole("radio", { name: o.livre.hora }).check();
  else {
    await ana.getByRole("radio", { name: "Outro horário" }).check();
    await ana.getByLabel(/Quais dias e horários funcionam/).fill(o.texto);
  }
  await semRolagemLateral(ana);
  await foto(ana, "livre" in o ? "5-pedido-horario-livre" : "5-pedido-texto", true);
  await ana.getByRole("button", { name: "Enviar pedido" }).click();
  await expect(ana.getByText("Esperando a resposta da Mônica")).toBeVisible();
}
const pedidoAberto = async (page: Page) => {
  await page.goto(`${CLINICA}/pacientes/remarcacoes`);
  return page.getByRole("region", { name: /Esperando você/ }).getByRole("article");
};
/** What the patient is offered and what the clinic's calendar shows, straight from the two servers. */
async function horariosLivres(): Promise<string[]> {
  const { access_token } = await entrarNoServidor(ANA.email, ANA.senha);
  const proxima = (await chamar(PACIENTE, "GET", "/api/portal/sessions", access_token)).corpo.data.next.id;
  return (await chamar(PACIENTE, "GET", `/api/portal/reschedule/slots?session_id=${proxima}`, access_token)).corpo.data.map((h: { starts_at: string }) => h.starts_at.slice(0, 16));
}
async function calendario(): Promise<{ kind: string; quando: string; status: string | null }[]> {
  const { access_token } = await entrarNoServidor(mundo.equipe.dona.email, mundo.equipe.dona.senha);
  const r = await chamar(CLINICA, "GET", `/api/portal-admin/calendar?from=${dia(0)}&to=${dia(14)}`, access_token);
  return r.corpo.data.map((e: { kind: string; starts_at: string; status: string | null }) => ({ kind: e.kind, quando: e.starts_at.slice(0, 16), status: e.status }));
}

test("5. rescheduling: free hour confirmed, text answered, counter-proposal accepted, refusal", async ({ browser }) => {
  // (a) one of the free hours -> confirmed
  await pedir({ livre: { dia: LIVRE_SEMANAL, hora: "15h" } });
  await (await pedidoAberto(dona)).getByRole("button", { name: "Confirmar", exact: true }).click();
  await foto(dona, "5-confirmar");
  await dona.getByRole("button", { name: "Confirmar horário" }).click();
  await expect(dona.getByText("Nenhum pedido esperando você.")).toBeVisible();
  await proximaSessao(ana, LIVRE_SEMANAL, "15h");
  expect(await horariosLivres()).not.toContain(`${LIVRE_SEMANAL}T15:00`);
  expect(await calendario()).toContainEqual({ kind: "sessao", quando: `${LIVRE_SEMANAL}T15:00`, status: "agendada" });
  expect((await calendario()).filter((e) => e.kind === "livre").map((e) => e.quando)).not.toContain(`${LIVRE_SEMANAL}T15:00`);

  // (b) free text -> the clinic picks the hour
  await pedir({ texto: "Depois das 18h, em qualquer dia." });
  const cartao = await pedidoAberto(dona);
  await expect(cartao.getByText("“Depois das 18h, em qualquer dia.”")).toBeVisible();
  await cartao.getByRole("button", { name: "Marcar horário" }).click();
  await dona.getByLabel("Dia", { exact: true }).fill(dia(6));
  await dona.getByLabel("Hora", { exact: true }).fill("18:00");
  await dona.getByRole("button", { name: "Confirmar horário" }).click();
  await expect(dona.getByText("Nenhum pedido esperando você.")).toBeVisible();
  await proximaSessao(ana, dia(6), "18h");
  expect(await horariosLivres()).toContain(`${LIVRE_SEMANAL}T15:00`); // the hour she left is free again

  // (c) a free hour, answered with another one, which she accepts
  await pedir({ livre: { dia: LIVRE_UNICO, hora: "16h" } });
  await (await pedidoAberto(dona)).getByRole("button", { name: "Propor outro horário" }).click();
  await dona.getByLabel("Dia", { exact: true }).fill(dia(7));
  await dona.getByLabel("Hora", { exact: true }).fill("11:00");
  await dona.getByLabel(/Recado para ela/).fill("Consegue mais cedo?");
  await dona.getByRole("button", { name: "Enviar proposta" }).click();
  await expect(dona.getByRole("region", { name: /Esperando a paciente/ })).toBeVisible();
  await proximaSessao(ana, dia(6), "18h"); // nothing moves before she answers
  await expect(ana.getByText("Recado da Mônica: Consegue mais cedo?")).toBeVisible();
  await foto(ana, "5-contraproposta", true);
  await ana.getByRole("link", { name: "Ver o pedido" }).click();
  await ana.getByRole("button", { name: "Aceitar este horário" }).click();
  await expect(ana.getByText("Sessão remarcada.")).toBeVisible();
  await proximaSessao(ana, dia(7), "11h");
  expect(await horariosLivres()).toContain(`${LIVRE_UNICO}T16:00`);

  // (d) refused, from the clinic's phone
  await pedir({ livre: { dia: LIVRE_UNICO, hora: "16h" } });
  const celular = await entrarNaClinica(browser, ouvidos, "dona", TELA.clinicaCelular);
  await (await pedidoAberto(celular)).getByRole("button", { name: "Recusar" }).click();
  await celular.getByLabel(/Recado para ela/).fill("Este horário não dá.");
  await foto(celular, "5-recusar-390");
  await celular.getByRole("button", { name: "Recusar pedido" }).click();
  await expect(celular.getByText("Nenhum pedido esperando você.")).toBeVisible();
  await semRolagemLateral(celular);
  await foto(celular, "5-remarcacoes-390", true);
  await proximaSessao(ana, dia(7), "11h");
  await ana.goto(`${PACIENTE}/sessoes`);
  await expect(ana.getByText("Não foi possível remarcar")).toBeVisible();
  await expect(ana.getByText("Recado da Mônica: Este horário não dá.")).toBeVisible();
  await foto(ana, "5-sessoes", true);

  // the three sides agree
  const agora = await calendario();
  expect(agora.filter((e) => e.kind === "sessao" && e.status === "agendada").map((e) => e.quando)).toEqual([`${dia(7)}T11:00`]);
  expect(agora.filter((e) => e.kind === "livre").map((e) => e.quando)).toEqual([`${LIVRE_SEMANAL}T15:00`, `${LIVRE_UNICO}T16:00`, `${dia(11)}T15:00`]);
  expect(await horariosLivres()).toEqual([`${LIVRE_SEMANAL}T15:00`, `${LIVRE_UNICO}T16:00`, `${dia(11)}T15:00`]);
  // a session that moved counts once in the month, where it now is
  const { access_token } = await entrarNoServidor(mundo.equipe.dona.email, mundo.equipe.dona.senha);
  let movidas = 0;
  for (const mes of new Set([dia(0), dia(7), dia(14)].map((d) => d.slice(0, 7)))) {
    const { corpo } = await chamar(CLINICA, "GET", `/api/clients/summary?month=${mes}`, access_token);
    const { sessions, by_status } = corpo.data as { sessions: number; by_status: Record<string, number> };
    movidas += by_status.remarcada;
    expect(sessions, mes).toBe(Object.values(by_status).reduce((a, b) => a + b, 0) - by_status.remarcada);
  }
  expect(movidas).toBeGreaterThan(1);
  await celular.goto(`${CLINICA}/pacientes/agenda?v=lista&d=${dia(0)}`);
  await expect(celular.getByRole("button", { name: /Livre/ }).first()).toBeVisible();
  await semRolagemLateral(celular);
  await foto(celular, "5-agenda-390", true);
  await celular.context().close();
});

// ---- 6 to 8 ------------------------------------------------------------------------------------------
const BIA = { nome: "Beatriz Outra Paciente", email: "bia@paciente.test", senha: "janela-verde-77" };
let bia: Page;
let fichaDaBia = "";
const idDe = (ficha: string) => ficha.split("/")[2];

test("6a. finance and photo", async () => {
  const { access_token } = await entrarNoServidor(mundo.equipe.dona.email, mundo.equipe.dona.senha);
  expect((await chamar(CLINICA, "POST", "/api/finance/accounts", access_token, { kind: "cash", name: "Caixa de teste" })).status).toBe(201); // set-up, not a journey

  await dona.goto(`${CLINICA}${fichaDaAna}?aba=sessoes`);
  await dona.getByTestId("sessions-new").click();
  const sessao = dona.getByTestId("session-form");
  await sessao.getByLabel(/^Data/).fill(dia(-3));
  await sessao.getByLabel(/^Horário/).fill("09:00");
  await sessao.getByLabel("Situação").selectOption({ label: "Realizada" });
  await sessao.getByTestId("session-save").click();
  await expect(sessao).toBeHidden();
  await dona.goto(`${CLINICA}${fichaDaAna}?aba=financeiro`);
  await dona.getByTestId("finance-pay").click();
  const pagamento = dona.getByTestId("payment-form");
  await pagamento.getByLabel(/Valor recebido/).fill("100,00");
  await pagamento.getByLabel(/^Conta/).selectOption({ label: "Caixa de teste" });
  await pagamento.getByLabel(/Forma de pagamento/).selectOption({ index: 1 });
  await pagamento.getByTestId("payment-submit").click();
  await expect(dona.getByTestId("finance-paid")).toContainText("100,00");
  await foto(dona, "6-financeiro-clinica");

  await ana.getByRole("link", { name: "Financeiro" }).click();
  const totais = ana.getByRole("main");
  await expect(totais.getByText("Pago", { exact: true }).locator("..")).toContainText(/R\$\s100,00/);
  await expect(totais.getByText("Em aberto", { exact: true }).locator("..")).toContainText(/R\$\s150,00/);
  await expect(totais.getByRole("listitem").filter({ hasText: porExtenso(dia(-3)) })).toContainText(/Já pago: R\$\s100,00.*R\$\s250,00/s);
  await expect(totais.getByRole("listitem")).toHaveCount(1);
  await semRolagemLateral(ana);
  await foto(ana, "6-financeiro", true);

  await ana.goto(`${PACIENTE}/perfil`);
  await ana.getByLabel("Escolher foto").setInputFiles({ name: "eu.png", mimeType: "image/png", buffer: await ana.screenshot() });
  await expect(ana.getByText("Foto salva.")).toBeVisible();
  await ana.reload();
  const retrato = ana.getByRole("img", { name: "Sua foto" }).first();
  await expect(retrato).toBeVisible();
  await expect.poll(() => retrato.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBeGreaterThan(0); // it really loaded, from the private bucket
  await semRolagemLateral(ana);
  await foto(ana, "6-perfil", true);
});

test("7. isolation between patients and between the two apps", async ({ browser }) => {
  // the second patient comes in by the same door; her mail link opens in another tab of the same phone
  await dona.goto(`${CLINICA}/pacientes`);
  fichaDaBia = await criarPaciente(dona, BIA.nome);
  const convite = await criarConvite(dona, fichaDaBia);
  bia = await abrir(browser, ouvidos, "bia", TELA.celular);
  await criarConta(bia, convite, BIA);
  const aba = await bia.context().newPage();
  await aba.goto(await linkDoEmail(BIA.email, "signup"));
  await expect(aba.getByText(/Falta um passo\. Abra de novo o link do convite/)).toBeVisible();
  await entrarPeloConvite(bia, BIA.senha); // the first tab, still open, is where she goes on
  await expect(bia.getByRole("heading", { name: "Sua conta foi criada" })).toBeVisible();
  await aba.goto(convite); // and the used link, opened again, leads to her account too
  await expect(aba.getByRole("heading", { name: "Sua conta foi criada" })).toBeVisible();
  await bia.close();
  bia = aba;
  const { access_token: doToken } = await entrarNoServidor(BIA.email, BIA.senha);
  // linked, not confirmed yet: nothing
  for (const rota of ["/sessions", "/diary", "/finance", "/reschedule"]) expect((await chamar(PACIENTE, "GET", `/api/portal${rota}`, doToken)).status, rota).toBe(403);
  await dona.goto(`${CLINICA}${fichaDaBia}?aba=acesso`);
  await dona.getByRole("button", { name: "Confirmar conta" }).click();
  await expect(dona.getByText("Acesso ativo")).toBeVisible();
  await bia.getByRole("button", { name: "Conferir agora" }).click();
  await bia.getByRole("button", { name: "Li e concordo" }).click();
  await expect(bia.getByRole("heading", { name: /Olá, Beatriz/ })).toBeVisible();
  await expect(bia.getByText("Nenhuma sessão marcada por aqui ainda.")).toBeVisible();

  // Ana leaves something of every kind to look for
  const { access_token: daAna } = await entrarNoServidor(ANA.email, ANA.senha);
  const segredo = "Segredo da Ana 7f3a";
  const nova = await chamar(PACIENTE, "POST", "/api/portal/diary", daAna, { happened: segredo, question_id: "p1", bring: "nao" });
  expect(nova.status).toBe(201);
  const entrada = nova.corpo.data.id as string;
  expect((await chamar(PACIENTE, "POST", `/api/portal/diary/${entrada}/conclude`, daAna)).status).toBe(200);
  const sessaoDaAna = (await chamar(PACIENTE, "GET", "/api/portal/sessions", daAna)).corpo.data.next.id as string;
  const pedidoDaAna = (await chamar(PACIENTE, "GET", "/api/portal/reschedule", daAna)).corpo.data[0].id as string;

  // by screen
  for (const [rota, texto] of [["/diario", "Nenhum registro ainda"], ["/sessoes", "Suas sessões passadas vão aparecer aqui."], ["/financeiro", "Nenhum valor lançado ainda."], [`/diario/${entrada}`, "Isto não existe mais"], [`/remarcar/${sessaoDaAna}`, "Esta sessão não pode ser remarcada por aqui."]]) {
    await bia.goto(`${PACIENTE}${rota}`);
    await expect(bia.getByText(texto)).toBeVisible();
    await expect(bia.getByText(/Ana Paciente|Segredo da Ana/)).toHaveCount(0);
  }
  await foto(bia, "7-remarcar-de-outra");

  // by the API, with her own valid token
  const dela: [string, string, unknown?][] = [
    ["GET", `/diary/${entrada}`], ["PATCH", `/diary/${entrada}`, { happened: "x" }], ["DELETE", `/diary/${entrada}`], ["POST", `/diary/${entrada}/conclude`],
    ["DELETE", `/diary/${entrada}/pending`], ["GET", `/reschedule/slots?session_id=${sessaoDaAna}`], ["POST", "/reschedule", { session_id: sessaoDaAna, preference_text: "x" }],
    ["POST", `/reschedule/${pedidoDaAna}/accept`, {}], ["POST", `/reschedule/${pedidoDaAna}/cancel`, {}], ["POST", `/reschedule/${pedidoDaAna}/reply`, { preference_text: "x" }],
  ];
  for (const [metodo, rota, corpo] of dela) expect((await chamar(PACIENTE, metodo, `/api/portal${rota}`, doToken, corpo)).status, `${metodo} ${rota}`).toBe(404);
  for (const rota of ["/sessions", "/diary", "/finance", "/reschedule", "/me"]) expect(JSON.stringify((await chamar(PACIENTE, "GET", `/api/portal${rota}`, doToken)).corpo), rota).not.toMatch(/Ana Paciente|Segredo|ana@/);
  expect((await chamar(PACIENTE, "GET", `/api/portal/diary/${entrada}`, daAna)).corpo.data.happened).toBe(segredo); // nothing of the above touched it

  // straight at the database door the browser can also reach, with either patient's token
  const tabelas = ["diary_entries", "portal_accounts", "portal_invites", "portal_consents", "portal_events", "portal_notices", "clinician_grants", "reschedule_requests", "availability_slots", "cripto_chaves_org", "cripto_cofres", "clients", "client_sessions", "fin_entries"];
  for (const t of tabelas) {
    const r = await fetch(`${SUPABASE}/rest/v1/${t}?select=*`, { headers: { apikey: mundo.publishable, Authorization: `Bearer ${doToken}`, "Accept-Profile": "nosnolimiar" } });
    const corpo = await r.text();
    expect(r.ok ? corpo : "[]", `${t}: ${r.status} ${corpo.slice(0, 120)}`).toBe("[]");
  }

  // the two apps do not answer for each other, and a wrong person is refused by the right one
  const { access_token: daDona } = await entrarNoServidor(mundo.equipe.dona.email, mundo.equipe.dona.senha);
  for (const rota of ["/api/clients", "/api/portal-admin/calendar", `/api/portal-admin/clients/${idDe(fichaDaAna)}/diary`, "/api/leads", "/api/team", "/api/finance/accounts"]) {
    for (const token of [undefined, doToken, daDona]) expect((await chamar(PACIENTE, "GET", rota, token)).status, `patient app ${rota}`).toBe(404);
    expect([401, 403], `patient token on the clinic's ${rota}`).toContain((await chamar(CLINICA, "GET", rota, doToken)).status);
    expect((await chamar(CLINICA, "GET", rota)).status, `no token on the clinic's ${rota}`).toBe(401);
  }
  // every read of the clinic's app, listed by the app itself, with a patient's token
  expect(mundo.leituras_clinica.length).toBeGreaterThan(50);
  const abertas: string[] = [];
  for (const rota of mundo.leituras_clinica) {
    const r = await chamar(CLINICA, "GET", rota.replace(/\{[^}]+\}/g, idDe(fichaDaAna)), doToken);
    if (r.status < 300) abertas.push(rota);
    expect(JSON.stringify(r.corpo), rota).not.toMatch(/Ana Paciente|ana@|Segredo/);
  }
  // these six answer about the caller alone (her own empty bell, her own account, no organisation); a seventh is a finding
  expect(abertas).toEqual(["/api/auth/mfa/status", "/api/health", "/api/me/access", "/api/me/org-choices", "/api/notificacoes", "/api/notificacoes/contagem"]);
  expect((await chamar(CLINICA, "GET", "/api/me/org-choices", doToken)).corpo.orgs).toEqual([]);
  expect((await chamar(CLINICA, "GET", "/api/notificacoes", doToken)).corpo.data).toEqual([]);
  for (const rota of ["/api/portal/me", "/api/portal/diary", "/api/portal/sessions"]) {
    for (const token of [undefined, doToken, daDona]) expect((await chamar(CLINICA, "GET", rota, token)).status, `clinic app ${rota}`).toBe(404);
    expect((await chamar(PACIENTE, "GET", rota)).status, `no token on ${rota}`).toBe(401);
  }
  expect((await chamar(PACIENTE, "GET", "/api/portal/diary", daDona)).status).toBe(403);
  // another clinic's owner
  const { access_token: daOutra } = await entrarNoServidor(mundo.equipe.outra.email, mundo.equipe.outra.senha);
  for (const rota of [`/api/clients/${idDe(fichaDaAna)}`, `/api/portal-admin/clients/${idDe(fichaDaAna)}/access`]) expect((await chamar(CLINICA, "GET", rota, daOutra)).status, rota).toBe(404);
  expect((await chamar(CLINICA, "GET", "/api/portal-admin/reschedule", daOutra)).corpo.data).toEqual([]);
});

test("8. the bell opens the right page", async () => {
  // the staff app's scheduler moves the notices once a minute; the bell shows the newest 10
  const { access_token } = await entrarNoServidor(mundo.equipe.dona.email, mundo.equipe.dona.senha);
  const noSino = async (titulos: string[]) => {
    const ler = async () => JSON.stringify((await chamar(CLINICA, "GET", "/api/notificacoes?page_size=10", access_token)).corpo);
    await expect.poll(async () => { const t = await ler(); return titulos.filter((titulo) => !t.includes(`"${titulo}"`)); }, { timeout: 100_000, intervals: [3_000] }).toEqual([]);
  };
  const abrir = async (titulo: string, pagina: string) => {
    await dona.goto(CLINICA);
    await dona.getByRole("button", { name: "Notificacoes" }).click();
    const aviso = dona.getByRole("link").filter({ has: dona.getByText(titulo, { exact: true }) }).first();
    await expect(aviso).toBeVisible();
    await expect(aviso).not.toContainText(new RegExp(`Ana|Beatriz|${mundo.equipe.admin.nome}|${mundo.equipe.terapeuta.nome}`)); // neutral
    if (titulo === "Pedido de remarcação") await foto(dona, "8-sino");
    await aviso.click();
    await expect(dona).toHaveURL(new RegExp(`^${CLINICA}${pagina.replace("?", "\\?")}$`));
  };
  const paginas: [string, string][] = [
    ["Pedido de remarcação", "/pacientes/remarcacoes"], ["Remarcação aceita", "/pacientes/remarcacoes"], ["Nova anotação", `${fichaDaAna}?aba=anotacoes`],
    ["Anotação alterada", `${fichaDaAna}?aba=anotacoes`], ["Anotação apagada", `${fichaDaAna}?aba=anotacoes`], ["Acesso para confirmar", `/pacientes/[0-9a-f-]{36}?aba=acesso`],
  ];
  await noSino(paginas.map(([titulo]) => titulo));
  for (const [titulo, pagina] of paginas) {
    await abrir(titulo, pagina);
    await expect(dona.getByTestId(pagina.endsWith("remarcacoes") ? "remarcacoes-page" : pagina.endsWith("acesso") ? "acesso-da-paciente" : "anotacoes-da-paciente")).toBeVisible();
  }
  // a new reader is announced to every administrator, without a name
  await dona.goto(`${CLINICA}/configuracoes/leitura`);
  await dona.getByRole("button", { name: `Autorizar leitura de ${mundo.equipe.admin.nome}` }).click();
  await dona.getByRole("button", { name: "Autorizar leitura", exact: true }).click();
  await expect(dona.getByRole("button", { name: `Autorizar leitura de ${mundo.equipe.admin.nome}` })).toBeHidden();
  await noSino(["Leitura autorizada"]);
  await abrir("Leitura autorizada", "/configuracoes/leitura");
  await expect(dona.getByTestId("leitura-page").getByText(mundo.equipe.admin.nome)).toBeVisible();
});

test("9. platform support, inside the clinic, cannot move anyone's access", async ({ browser }) => {
  const suporte = await entrarNaClinica(browser, ouvidos, "suporte");
  await suporte.getByRole("button", { name: "Clinica de Teste", exact: true }).click();
  const semAcesso = await criarPaciente(dona, "Flora Sexta Paciente");
  const recusa = suporte.getByText("Só quem administra esta clínica pode mudar o acesso da paciente. O suporte não pode fazer isto.");
  await suporte.goto(`${CLINICA}${semAcesso}?aba=acesso`);
  await expect(suporte.getByText("Sem acesso", { exact: true })).toBeVisible(); // support does see the state
  await suporte.getByRole("button", { name: "Criar link de convite" }).click();
  await expect(recusa).toBeVisible();
  await foto(suporte, "9-suporte-recusado");
  await suporte.goto(`${CLINICA}${fichaDaAna}?aba=acesso`);
  await suporte.getByRole("button", { name: "Suspender acesso" }).click();
  await suporte.getByRole("dialog").getByRole("button", { name: "Suspender acesso" }).click();
  await expect(recusa).toBeVisible();
  await suporte.getByRole("button", { name: "Apagar anotações e acesso" }).click();
  await suporte.getByLabel("Digite APAGAR para continuar").fill("APAGAR");
  await suporte.getByRole("button", { name: "Apagar para sempre" }).click();
  await expect(recusa).toBeVisible();

  // every button, straight at the API with the same session; the clinic's own admin is the proof that the door exists
  const token = await suporte.evaluate(() => Object.keys(localStorage).map((k) => { try { return JSON.parse(localStorage.getItem(k)!).access_token; } catch { return undefined; } }).find(Boolean)) as string;
  const id = idDe(fichaDaAna);
  expect((await chamar(CLINICA, "GET", `/api/portal-admin/clients/${id}/access`, token)).status).toBe(200);
  for (const [metodo, rota] of [["POST", "invite"], ["DELETE", "invite"], ["POST", "access/confirm"], ["POST", "access/reject"], ["POST", "suspend"], ["POST", "reactivate"], ["DELETE", "portal-data"]])
    expect((await chamar(CLINICA, metodo, `/api/portal-admin/clients/${id}/${rota}`, token, metodo === "POST" ? {} : undefined)).status, `${metodo} ${rota}`).toBe(403);
  for (const [metodo, quem] of [["PUT", "suporte"], ["DELETE", "terapeuta"]] as const)
    expect((await chamar(CLINICA, metodo, `/api/portal-admin/clinicians/${mundo.equipe[quem].id}`, token, metodo === "PUT" ? {} : undefined)).status, `${metodo} clinicians`).toBe(403);
  expect((await chamar(CLINICA, "GET", `/api/portal-admin/clients/${id}/diary`, token)).status).toBe(403);
  await suporte.context().close();
  const admin = await entrarNaClinica(browser, ouvidos, "admin");
  await admin.goto(`${CLINICA}${fichaDaAna}?aba=acesso`);
  await expect(admin.getByText("Acesso ativo")).toBeVisible(); // nothing moved
  await admin.getByRole("button", { name: "Suspender acesso" }).click();
  await admin.getByRole("dialog").getByRole("button", { name: "Suspender acesso" }).click();
  await expect(admin.getByText("Acesso suspenso", { exact: true })).toBeVisible();
  await ana.goto(PACIENTE);
  await expect(ana.getByRole("heading", { name: "Seu acesso está pausado" })).toBeVisible();
  await foto(ana, "9-suspensa");
  await admin.getByRole("button", { name: "Reativar acesso" }).click();
  await expect(admin.getByText("Acesso ativo")).toBeVisible();
  await admin.context().close();
  await ana.goto(PACIENTE);
  await expect(ana.getByRole("heading", { name: /Olá, Ana/ })).toBeVisible();
});

test("10. deleting a patient who still has data in the patients' app is refused, with the way out", async ({ browser }) => {
  const gil = { nome: "Gilda Setima Paciente", email: "gilda@paciente.test", senha: "mesa-redonda-64" };
  const ficha = await criarPaciente(dona, gil.nome);
  const page = await abrir(browser, ouvidos, "gilda", TELA.celular);
  await criarConta(page, await criarConvite(dona, ficha), gil);
  await page.goto(await linkDoEmail(gil.email, "signup"));
  await entrarPeloConvite(page, gil.senha);
  await expect(page.getByRole("heading", { name: "Sua conta foi criada" })).toBeVisible();
  await page.context().close();

  const excluir = async () => {
    await dona.goto(`${CLINICA}${ficha}?aba=dados`);
    await dona.getByTestId("client-delete").click();
    await dona.getByRole("button", { name: "Excluir", exact: true }).click();
  };
  const resposta = dona.waitForResponse((r) => r.request().method() === "DELETE" && r.url().endsWith(`/api/clients/${idDe(ficha)}`));
  await excluir();
  const negada = await resposta;
  expect(negada.status()).toBe(409);
  expect(await negada.text()).toContain("TEM_DADOS_NO_PORTAL");
  const aviso = dona.getByRole("alert").filter({ hasText: "ainda tem conta, anotações ou foto no Entre Sessões" });
  await expect(aviso).toBeVisible();
  await foto(dona, "10-excluir-recusado");
  await aviso.getByRole("link", { name: /Acesso da paciente/ }).click();
  await expect(dona).toHaveURL(`${CLINICA}${ficha}?aba=acesso`);
  await dona.getByRole("button", { name: "Apagar anotações e acesso" }).click();
  await dona.getByLabel("Digite APAGAR para continuar").fill("APAGAR");
  await dona.getByRole("button", { name: "Apagar para sempre" }).click();
  await expect(dona.getByText("Sem acesso", { exact: true })).toBeVisible();
  await excluir();
  await expect(dona).toHaveURL(`${CLINICA}/pacientes`);
  await expect(dona.getByText("Flora Sexta Paciente")).toBeVisible(); // the list is there, without her
  await expect(dona.getByText(gil.nome)).toHaveCount(0);
});

test("6b. closure request on both sides; the clinic erases; she is out", async () => {
  await ana.goto(`${PACIENTE}/perfil`);
  await ana.getByRole("button", { name: "Pedir para encerrar minha conta" }).click();
  await ana.getByRole("button", { name: "Enviar o pedido" }).click();
  await expect(ana.getByText("Pedido enviado. A Mônica vai falar com você.")).toBeVisible();
  await ana.reload();
  await expect(ana.getByText("Pedido enviado. A Mônica vai falar com você.")).toBeVisible();
  await foto(ana, "6-encerramento", true);
  await dona.goto(`${CLINICA}${fichaDaAna}?aba=acesso`);
  await expect(dona.getByText(/Ela pediu para encerrar a conta em/)).toBeVisible();
  await foto(dona, "6-encerramento-clinica", true);

  const { access_token: antes } = await entrarNoServidor(ANA.email, ANA.senha);
  await dona.getByRole("button", { name: "Apagar anotações e acesso" }).click();
  await dona.getByLabel("Digite APAGAR para continuar").fill("APAGAR");
  await dona.getByRole("button", { name: "Apagar para sempre" }).click();
  await expect(dona.getByText("Sem acesso", { exact: true })).toBeVisible();
  await dona.reload();
  await expect(dona.getByText("Sem acesso", { exact: true })).toBeVisible();
  await expect(dona.getByText(/Ela pediu para encerrar/)).toBeHidden();
  await foto(dona, "6-apagada", true);

  // she is out at once: the open page and a token from before the erasure reach nothing. The login itself stays (contract §14:
  // the address may serve another product), and signing in again leads nowhere
  expect((await chamar(PACIENTE, "GET", "/api/portal/diary", antes)).status).toBe(403);
  await ana.goto(`${PACIENTE}/diario`);
  await expect(ana.getByRole("heading", { name: "Falta ligar sua conta" })).toBeVisible();
  await foto(ana, "6-fora");
  await ana.getByRole("button", { name: "Sair" }).first().click();
  await expect(ana.getByRole("heading", { name: "Entre na sua conta" })).toBeVisible();
  await ana.getByLabel("E-mail").fill(ANA.email);
  await ana.getByLabel("Senha", { exact: true }).fill(ANA.senha);
  await ana.getByRole("button", { name: "Entrar", exact: true }).click();
  await expect(ana.getByRole("heading", { name: "Falta ligar sua conta" })).toBeVisible();
  const { access_token: depois } = await entrarNoServidor(ANA.email, ANA.senha);
  for (const rota of ["/me", "/sessions", "/diary", "/finance"]) expect((await chamar(PACIENTE, "GET", `/api/portal${rota}`, depois)).status, rota).toBe(403);
  await expect((await lerNaClinica(terapeuta)).getByText("Ela ainda não concluiu nenhuma anotação.")).toBeVisible();
  await expect(terapeuta.getByText(TEXTO.antes)).toBeHidden();
  // the record of the patient stays, and so does the other patient
  await dona.goto(`${CLINICA}${fichaDaAna}?aba=financeiro`);
  await expect(dona.getByTestId("finance-paid")).toContainText("100,00");
  await bia.goto(PACIENTE);
  await expect(bia.getByRole("heading", { name: /Olá, Beatriz/ })).toBeVisible();
});

test("nothing went wrong behind the screens", async ({ browser }) => {
  const esperadas = [
    /^bia: 404 POST \S+\/invites\/inspect$/, // 7: the used invite opened again
    /^bia: 404 GET \S+\/diary\/[0-9a-f-]{36}$/, // 7: Ana's entry, by its address
    /^ana: 404 GET \S+\/diary\/[0-9a-f-]{36}$/, // 4: the page asks once more for the entry she just deleted, then leaves
    /^dona: 404 GET \S+\/api\/clients\/[0-9a-f-]{36}$/, // 10: the same, on the clinic's side, for the patient just deleted
  ];
  expect(ouvidos.respostas.filter((r) => !esperadas.some((e) => e.test(r)))).toEqual([]);
  expect(ouvidos.respostas.length).toBeLessThanOrEqual(esperadas.length);
  expect(ouvidos.erros).toEqual([]);
  expect(ouvidos.csp).toEqual([]);
  // the clinic's policy only reports; what it reports here is this stack's own core and Supabase on localhost, never anything else
  const aqui = new RegExp(`^\\w+: report connect-src (${mundo.url.core}|${mundo.url.supabase})/`);
  expect(ouvidos.cspRelatada.filter((v) => !aqui.test(v))).toEqual([]);
  // and the ear does hear: a script from elsewhere is refused by the enforced policy and reported
  const provas = new Ouvidos();
  const page = await abrir(browser, provas, "prova", TELA.celular);
  await page.goto(PACIENTE);
  await page.evaluate(() => void document.head.append(Object.assign(document.createElement("script"), { src: "http://localhost:18054/x.js" })));
  await expect.poll(() => provas.csp.join()).toContain("script-src");
});
