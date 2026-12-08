import { expect, test } from "@playwright/test";
import { PR, Venda, codigo, composicaoAVista, como, registrar } from "../support/venda";
import { carregada, visiveis } from "../support/telas";
import { entrar } from "../support/world";

// A button the server will refuse is never offered as if it worked (a production owner pressed "Aceitar proposta" on a case whose property
// another sale already held: 409, and it read as "accepted and the card did not move"). Both devices: two proposals on one property, accept one;
// the other shows the plain sentence and a link to the holder; the server still refuses; cancel the first and the second becomes acceptable.
// Accepting normally retires the property's OTHER proposals, so the reachable case is a proposal registered AFTER the accept.

test.describe.configure({ mode: "serial" });

const FRASE = "Este imóvel já tem outra venda em andamento. Cancele ou conclua essa antes de aceitar esta proposta.";

test("duas propostas no mesmo imovel: a segunda mostra o bloqueio e o link da primeira, e abre quando a primeira cai", async ({ page }, info) => {
  test.setTimeout(240_000);
  page.setDefaultTimeout(30_000);
  const cod = codigo(info, 14);
  await entrar(page, "dono");
  const a = new Venda(await registrar("dono", { codigo: cod, comprador: "Bloqueio A Campo", corretor: "corretor" }));
  const aceita = await a.cru("proposta_aceita", { modalidade: "a_vista", composicao: composicaoAVista() });
  expect(aceita.status, aceita.text.slice(0, 200)).toBe(200);
  const b = new Venda(await registrar("dono", { codigo: cod, comprador: "Bloqueio B Campo", corretor: "corretor2" }));   // AFTER the accept: not retired

  // the server says it (the API the screen reads) ...
  const passo = (await b.passos("dono")).find((p) => p.comando === "proposta_aceita");
  expect(passo?.bloqueado).toBe(FRASE);
  expect(passo?.bloqueado_por).toEqual({ processo_id: a.pid });
  // ... and still refuses it
  const recusa = await b.cru("proposta_aceita", { modalidade: "a_vista", composicao: composicaoAVista() });
  expect(recusa.status).toBe(409);
  expect(recusa.json.code).toBe("imovel_ja_com_proposta_aceita");

  // the screen: the sentence, the link, a button that does not send
  await page.goto(`/processos/${b.pid}`);
  await carregada(page);
  const mais = page.getByRole("button", { name: "Mais ações" });
  if (!(await page.getByText(FRASE).count()) && (await mais.count())) await mais.first().click();
  await expect(page.getByText(FRASE).first(), `a frase do bloqueio; botoes: ${(await visiveis(page)).join(" | ")}`).toBeVisible();
  const botao = page.getByRole("button", { name: "Aceitar proposta", exact: true }).first();
  await expect(botao).toHaveAttribute("aria-disabled", "true");
  const antes = (await b.ficha()).versao;
  await botao.click({ force: true });
  await page.waitForTimeout(600);
  expect((await b.ficha()).versao, "o clique no botao bloqueado nao mandou nada").toBe(antes);
  const link = page.getByTestId("bloqueado-link").first();
  await expect(link).toBeVisible();
  await link.click();
  await page.waitForURL(new RegExp(`/processos/${a.pid}`));

  // the first falls; the second opens on the next read
  expect((await a.cru("processo_cancelado", { motivo: "cancelada para liberar o imovel" })).status).toBe(200);
  const livre = (await b.passos("dono")).find((p) => p.comando === "proposta_aceita");
  expect(livre?.bloqueado).toBeNull();
  expect(livre?.bloqueado_por).toBeUndefined();
  await page.goto(`/processos/${b.pid}`);
  await carregada(page);
  await expect(page.getByText(FRASE)).toHaveCount(0);
  await expect(page.getByTestId("bloqueado-link")).toHaveCount(0);
  const ok = await como("dono", "GET", `${PR}/${b.pid}`);
  expect(ok.status).toBe(200);
});
