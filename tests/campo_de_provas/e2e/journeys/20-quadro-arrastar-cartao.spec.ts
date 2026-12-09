import { expect, test, type Page } from "@playwright/test";
import { vista } from "../support/kanban";
import { comoPessoa } from "../support/pessoas";
import { Venda, como, PR, registrar } from "../support/venda";

// THE CARD OF A SALE CAN BE DRAGGED (and moved with "Mover para…"), by staff only. Dragging moves ONLY the card: the sale's real steps and
// notices stay as they are. Forward needs no reason; going back asks for one in a small dialog; a corretor sees the board and is not offered the
// move (and the server refuses him with a 403). Properties CP0142 (desktop) / CP0152 (phone) are this file's own.

test.describe.configure({ mode: "serial" });

const meu = (info: { project: { name: string } }) => (info.project.name === "desktop" ? "CP0142" : "CP0152");
const naColuna = (page: Page, pid: string, coluna: string) => page.locator(`[data-kanban-column-id="${coluna}"] [data-kanban-card-id="${pid}"]`);

/** A real mouse drag: press the card, move in steps (the board only starts a drag after 8 px), release over the column. */
async function arrastar(page: Page, pid: string, coluna: string): Promise<void> {
  const cartao = page.locator(`[data-kanban-card-id="${pid}"]`).first();
  const alvo = page.locator(`[data-kanban-column-id="${coluna}"]`).first();
  await cartao.scrollIntoViewIfNeeded();
  const a = (await cartao.boundingBox())!;
  await page.mouse.move(a.x + a.width / 2, a.y + 12);
  await page.mouse.down();
  await page.mouse.move(a.x + a.width / 2 + 12, a.y + 24, { steps: 4 });
  // A long column keeps the target column out of the screen (as for a person): scroll the page while holding the card, then aim at the column (also sideways on a phone).
  // Bring the target column into view by scrolling the board itself (sideways) and the page (up) - not by moving the whole page's viewport.
  await alvo.evaluate((el) => {
    const quadro = el.closest('[data-testid="quadro-processos"]') as HTMLElement;
    const coluna = el.parentElement as HTMLElement;
    quadro.scrollLeft += coluna.getBoundingClientRect().left - quadro.getBoundingClientRect().left - 16;
    window.scrollTo(0, Math.max(0, quadro.getBoundingClientRect().top + window.scrollY - 80));
  });
  await page.waitForTimeout(300);
  const b = (await alvo.boundingBox())!;
  await page.mouse.move(b.x + b.width / 2, b.y + Math.min(b.height / 2, 60), { steps: 18 });
  await page.mouse.up();
  console.log("viewport apos arrastar", JSON.stringify(await page.evaluate(() => ({ iw: innerWidth, vw: visualViewport?.width, scale: visualViewport?.scale, ox: visualViewport?.offsetLeft, sx: scrollX, sw: document.documentElement.scrollWidth }))));
}

/** The list is paged (30 first, by stage): search the property code so the sale is among the rows the board draws. */
async function achar(page: Page, codigo: string): Promise<void> {
  await page.getByPlaceholder("Procurar imóvel ou comprador").fill(codigo);
}

test("venda: arrastar o cartao para a frente nao pede motivo, voltar pede; o corretor nao arrasta", async ({ browser }, info) => {
  test.setTimeout(300_000);
  const pid = await registrar("dono", { codigo: meu(info), forma: "a_vista", corretor: "corretor", comprador: `Arrasta Cartao ${info.project.name}` });
  const v = new Venda(pid, "a_vista");
  await v.ok("proposta_aceita");
  const antes = await v.ficha();
  const real = antes.etapa_principal.trilha as string;

  const { page, ctx } = await comoPessoa(browser, info, "dono");
  page.setDefaultTimeout(30_000);
  const corretor = await comoPessoa(browser, info, "corretor");
  corretor.page.setDefaultTimeout(30_000);
  try {
    await page.goto("/processos/vendas");
    await vista(page, "Kanban");
    await expect(naColuna(page, pid, real)).toBeVisible();

    // 1. forward: no reason, the card is in the new column at once and the sale's own work did not move
    await arrastar(page, pid, "escritura");
    await expect(naColuna(page, pid, "escritura")).toBeVisible({ timeout: 15_000 });
    expect((await v.ficha()).status.codigo).toBe("escritura");
    expect((await v.ficha()).etapa_principal.trilha, "o trabalho da venda continua onde estava").toBe(real);
    await expect(page.getByTestId("quadro-contagem-escritura")).toHaveText("1");

    // 2. back with the keyboard alternative: the menu on the card, then the reason dialog (empty reason is refused on screen)
    await page.locator(`[data-kanban-card-id="${pid}"]`).getByRole("button", { name: /Mover para…/ }).click();
    await page.getByRole("menuitem", { name: "Mover para Documentos" }).click();
    const dialogo = page.getByRole("form", { name: "Voltar para Documentos" });
    await expect(dialogo).toBeVisible();
    await dialogo.getByRole("button", { name: "Mover" }).click();
    await expect(dialogo.getByText("Escreva o motivo para continuar.")).toBeVisible();
    await dialogo.getByLabel("Motivo").fill("O comprador pediu para rever os documentos");
    await dialogo.getByRole("button", { name: "Mover" }).click();
    await expect(naColuna(page, pid, "documentos")).toBeVisible({ timeout: 15_000 });
    const depois = await v.ficha();
    expect(depois.status.codigo).toBe("documentos");
    expect(depois.etapa_manual.motivo).toBe("O comprador pediu para rever os documentos");

    // 3. a corretor sees the board, is not offered the move, and the server refuses him
    await corretor.page.goto("/processos/vendas");
    await vista(corretor.page, "Kanban");
    await achar(corretor.page, meu(info));
    await expect(corretor.page.locator(`[data-kanban-card-id="${pid}"]`).first()).toBeVisible();
    await expect(corretor.page.getByRole("button", { name: /Mover para…/ })).toHaveCount(0);
    await expect(corretor.page.locator(`[data-kanban-card-id="${pid}"]`).first()).not.toHaveAttribute("aria-roledescription", "sortable");
    const r = await como("corretor", "POST", `${PR}/${pid}/comandos/etapa_movida_manualmente`, { expected_version: depois.versao, etapa: "escritura" });
    expect(r.status).toBe(403);
    await corretor.page.goto("/processos/vendas");
    await vista(corretor.page, "Kanban");
    await achar(corretor.page, meu(info));
    await expect(naColuna(corretor.page, pid, "documentos")).toBeVisible();
  } finally {
    await ctx.close();
    await corretor.ctx.close();
  }
});
