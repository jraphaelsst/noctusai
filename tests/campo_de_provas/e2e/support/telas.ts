import { expect, type Page } from "@playwright/test";
import { Venda, dia } from "./venda";
import { leadParaProposta, propostasDoLead } from "./leads";
import { world } from "./world";

// A sale done the way a person does it: every step is a BUTTON the ficha shows (the labels come from the server's passos_possiveis), its
// questions are the fields the drawer asks, a contract is a FILE the person picks, and the second factor is the 6-digit prompt. Nothing
// here posts to the API; the API is only read, to know which step is next and to check that the click did what it said.

const NA_TELA: Record<string, string> = { proposta_aceita: "Aceitar proposta", proposta_recusada: "Recusar" };
const EXTENSO = (s: string) => s.replace(/\s+/g, " ").trim();

/** The case screen is up: its heading is there and the app is not still showing "Carregando" (never "networkidle": the app polls). */
export async function carregada(page: Page): Promise<void> {
  await page.waitForLoadState("domcontentloaded");
  await expect(page.getByRole("heading").first()).toBeVisible({ timeout: 30_000 });
  await page.waitForTimeout(800);
}

/** "Confira o valor antes de enviar": the screen asks once when an offer is far from the list price; a person answers "sim". */
export async function confirmarValorSeAparecer(page: Page): Promise<void> {
  const caixa = page.getByTestId("confirmar-valor");
  if (await caixa.isVisible().catch(() => false)) await caixa.getByRole("button", { name: "Sim, o valor está certo" }).click();
}

export async function visiveis(page: Page): Promise<string[]> {
  const nomes = await page.getByRole("button").evaluateAll((els) => els.map((e) => (e.textContent ?? "").replace(/\s+/g, " ").trim()).filter(Boolean));
  return nomes.slice(0, 40);
}

/** The button of a step: on the page, or in "Mais ações", or in the Etapas view of its track. Returns false when nobody shows it. */
async function achar(page: Page, venda: Venda, passo: any, dentro = false): Promise<boolean> {
  const nomes = [...new Set([NA_TELA[passo.comando], passo.rotulo].filter(Boolean) as string[])];
  const tenta = async (): Promise<boolean> => {
    for (const nome of nomes) {
      const b = page.getByRole("button", { name: nome, exact: true });
      if (await b.count()) { await b.first().click(); return true; }
    }
    return false;
  };
  if (await tenta()) return true;
  const mais = page.getByRole("button", { name: "Mais ações" });
  if (await mais.count()) { await mais.first().click(); if (await tenta()) return true; await page.keyboard.press("Escape"); }
  if (passo.trilha) {
    // `dentro` = the person is already inside the app: the stage bar's own link, no page load (a reload would empty the lists' cache)
    const elo = dentro ? page.locator(`a[href="/processos/${venda.pid}/etapas?etapa=${passo.trilha}"]`) : null;
    if (elo && (await elo.count())) await elo.first().click(); else await page.goto(`/processos/${venda.pid}/etapas?etapa=${passo.trilha}`);
    await carregada(page);
    if (await tenta()) return true;
  }
  return false;
}

async function perguntar(page: Page, passo: any): Promise<void> {
  const form = page.locator(`form[aria-label="${passo.rotulo.replace(/"/g, '\\"')}"]`);
  for (const p of passo.pede) {
    if (!p.obrigatorio || (p.padrao !== undefined && p.padrao !== null) || p.chave === "forma") continue;
    if (p.tipo === "composicao") continue; // the screen starts it from the last offer ("Mesmas condições")
    if (p.tipo === "booleano") { await form.getByRole("radio", { name: "Sim" }).check(); continue; }
    const campo = form.getByLabel(p.rotulo, { exact: true }).first();
    switch (p.tipo) {
      case "enum": await campo.selectOption({ index: 1 }); break;
      case "valor": await campo.click(); await campo.pressSequentially("1500000"); break;
      case "data": {
        const d = new Date(Date.now() + (p.chave === "nova_validade" || p.chave === "prazo_legal_override" ? 10 : 0) * 86_400_000);
        await campo.click(); await campo.pressSequentially(d.toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo" })); break;
      }
      case "instante": await campo.fill(`${dia(0)}T10:00`); break;
      case "inteiro": await campo.fill("1"); break;
      default: await campo.fill(p.onde === "motivo" ? "Motivo escrito pela tela do campo de provas" : `Texto de ${p.rotulo}`);
    }
  }
}

function botaoDeEnviar(passo: any): string {
  if (passo.comando === "proposta_aceita") return "Sim, aceitar";
  if (passo.comando.startsWith("contraproposta_")) return "Registrar";
  if (passo.confirmar || passo.aviso_documentos) return "Sim, confirmar";   // missing documents only warn: the step asks once before it goes
  if (passo.tipo === "perigo") return `Sim, ${passo.rotulo.toLowerCase()}`;
  return "Confirmar";   // the drawer of a step with only an optional note ("Devolver o contrato para ajuste") also ends in "Confirmar"
}

/** Approving a contract asks for NO second factor (owner decision 2026-12-08): if the code prompt shows up after a step, that is a product bug. */
async function semSegundoFator(page: Page, comando: string): Promise<void> {
  await expect(page.getByRole("dialog", { name: "Confirme que é você" }), `${comando}: o aviso do codigo de seguranca NAO deve aparecer`).toHaveCount(0);
  await expect(page.getByText(/código de 6 números|aplicativo de segurança/), `${comando}: nenhuma tela fala do codigo`).toHaveCount(0);
}

/** One step by clicking. `quem` is the persona whose page it is. */
export async function passoPelaTela(page: Page, venda: Venda, comando: string, quem: string, o: { trilha?: string; dentro?: boolean } = {}): Promise<void> {
  const passos = await venda.passos(quem);
  const passo = passos.find((p) => p.comando === comando && (o.trilha === undefined || p.trilha === o.trilha));
  if (!passo) throw new Error(`${comando} nao esta nos passos de ${quem}: ${passos.map((p) => p.comando).join(",")}`);
  const antes = (await venda.ficha(quem)).versao;
  if (!o.dentro) {   // `dentro`: the case page is already open, reached by clicking inside the app
    await page.goto(`/processos/${venda.pid}`);
  }
  await carregada(page);
  if (passo.bloqueado) throw new Error(`${comando} esta bloqueado: ${passo.bloqueado}`);
  if (!(await achar(page, venda, passo, !!o.dentro))) throw new Error(`nenhuma tela mostra o botao "${passo.rotulo}" (${comando}); botoes vistos: ${(await visiveis(page)).join(" | ")}`);
  const temPerguntas = passo.pede.some((p: any) => p.obrigatorio && (p.padrao === undefined || p.padrao === null) && p.tipo !== "composicao" && p.chave !== "forma");
  await page.waitForTimeout(400);
  const gaveta = await page.getByRole("dialog").filter({ hasNotText: "Confirme que é você" }).isVisible().catch(() => false);   // the code prompt is not a question drawer
  const abre = temPerguntas || gaveta || passo.comando === "proposta_aceita" || passo.confirmar || passo.aviso_documentos || passo.tipo === "perigo";
  if (abre) {
    await page.waitForTimeout(300);
    await perguntar(page, passo);
    await page.getByRole("button", { name: botaoDeEnviar(passo), exact: true }).last().click({ timeout: 20_000 });
    await page.waitForTimeout(500);
    await confirmarValorSeAparecer(page);
  }
  await semSegundoFator(page, comando);
  await expect.poll(async () => (await venda.ficha(quem)).versao, { message: `${comando}: a tela mandou o passo e o servidor andou (botoes: ${(await visiveis(page)).join(" | ")})`, timeout: 20_000 }).toBeGreaterThan(antes);
  console.log(`  tela: ${quem} ${comando} ok`);
}

/** The contract is a file: pick it on the screen ("Enviar contrato" / "Enviar nova versão do contrato"), the screen registers the version. */
export async function contratoPelaTela(page: Page, venda: Venda, nome: string, quem: string): Promise<void> {
  const antes = (await venda.ficha(quem)).versao;
  await page.goto(`/processos/${venda.pid}`);
  await carregada(page);
  const conteudo = Buffer.from(`%PDF-1.4 contrato pela tela ${nome} ${Date.now()}`);
  // the contract file input is the one labelled "Escolher o arquivo: Enviar contrato" / "...Enviar nova versão do contrato"
  const rotulo = /Escolher o arquivo: Enviar (nova versão do )?contrato/;
  let entrada = page.getByLabel(rotulo);
  for (const rota of ["", "/documentos", "/etapas?etapa=contrato"]) {
    if (await entrada.count()) break;
    const mais = page.getByRole("button", { name: "Mais ações" });
    if (rota === "" && (await mais.count())) await mais.first().click();
    if (rota !== "") { await page.goto(`/processos/${venda.pid}${rota}`); await carregada(page); }
    entrada = page.getByLabel(rotulo);
  }
  if (!(await entrada.count())) throw new Error(`nenhuma tela oferece enviar o contrato; botoes vistos: ${(await visiveis(page)).join(" | ")}`);
  await entrada.first().setInputFiles({ name: nome, mimeType: "application/pdf", buffer: conteudo });
  await expect(page.getByText(EXTENSO(`Pronto: “${nome}” é a nova versão do contrato.`)).first()).toBeVisible({ timeout: 30_000 });
  await expect.poll(async () => (await venda.ficha(quem)).versao, { timeout: 20_000 }).toBeGreaterThan(antes);
  venda.arquivos.push({ documento_id: "", bytes: conteudo });
}

/**
 * "Nova proposta" opened the only way the product allows (a proposal is born from a lead, owner 2026-12-11): the lead's page, its
 * proposal button. Cash: "Quer fazer proposta" -> "À vista". Financed: the credit is already approved on the lead, so the page offers
 * "Fazer a proposta" straight away. The lead (at "Já visitou", no property named on the visit, so the form asks for it) is ARRANGED through
 * the lead module's door (`leadParaProposta`): the input of this screen, not what it proves.
 */
export async function abrirPropostaDoLead(page: Page, casoId: string, financiado: boolean): Promise<void> {
  await page.goto(`/leads/${casoId}`);
  if (financiado) {
    await page.getByRole("button", { name: "Fazer a proposta" }).first().click({ timeout: 30_000 });
  } else {
    await page.getByRole("button", { name: "Quer fazer proposta" }).click({ timeout: 30_000 });
    await page.getByRole("button", { name: "À vista" }).click();
  }
  await page.waitForURL(/\/processos\/novo/);
  await expect(page.getByRole("heading", { name: "Nova proposta" })).toBeVisible();
}

/** After "Registrar proposta" from a lead the screen goes back to the lead; the new sale is the one the lead's case now lists. */
export async function propostaRegistradaNoLead(page: Page, casoId: string): Promise<string> {
  await page.waitForURL(new RegExp(`/leads/${casoId}`), { timeout: 30_000 });
  await expect(page.getByText("Proposta registrada e ligada ao lead.").first()).toBeVisible({ timeout: 20_000 });
  let pids: string[] = [];
  await expect.poll(async () => (pids = await propostasDoLead(casoId)).length, { timeout: 20_000 }).toBe(1);
  return pids[0];
}

/** The proposal registered through the wizard (journey 01's screens), from its lead: returns the case. */
export async function propostaPelaTela(page: Page, o: { codigo: string; comprador: string; corretor: string; financiado: boolean }): Promise<Venda> {
  const casoId = await leadParaProposta({ nome: o.comprador, credito: o.financiado });
  await abrirPropostaDoLead(page, casoId, o.financiado);
  // a property outside the first 20 is found by TYPING its code, once: the page keeps what is typed while the role and nav settle.
  await page.locator("#np-imovel-busca").fill(o.codigo);
  await page.getByRole("button", { name: new RegExp(o.codigo) }).click();
  await page.locator("#np-comprador").fill(o.comprador);
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.locator("#np-pag-valor").fill("100000000");
  if (o.financiado) {
    await page.getByText("Financiado", { exact: true }).click();
    await page.getByText("Caixa", { exact: true }).click();
    await page.getByText("Sim, no aplicativo do banco", { exact: true }).click();   // rev10: credit already approved
    await expect(page.getByText("Escolha o banco.")).toHaveCount(0);
  } else {
    await page.getByText("À vista", { exact: true }).click();
  }
  await page.getByRole("button", { name: "Continuar" }).click();
  await expect(page.getByTestId("conferir")).toContainText(o.comprador);
  await expect(page.getByTestId("conferir")).toContainText(o.financiado ? "Valor do financiamento" : "Saldo na escritura");
  await page.getByText(world.people[o.corretor].nome, { exact: true }).click();
  await page.getByRole("button", { name: "Registrar proposta" }).click();
  await page.waitForTimeout(500);
  await confirmarValorSeAparecer(page);
  const pid = await propostaRegistradaNoLead(page, casoId);
  await page.goto(`/processos/${pid}`);      // where the person goes next: the new sale (the screen itself returned to the lead)
  return new Venda(pid, o.financiado ? "financiado" : "a_vista");
}
