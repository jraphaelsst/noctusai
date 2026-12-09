import { expect, type Page } from "@playwright/test";

// Where a card is, on both ways of reading a module's lists (Lista | Kanban), read from the screen. Used by the journeys that walk a sale or
// a lead and ask, after EVERY click and without a page load, "is the card where the server says it is?". Works for Processos and Leads
// (the same kit draws both): the list is `lista-<modulo>`, the board `quadro-<modulo>`, a row links to `/<modulo>/<id>`, a card carries
// `data-kanban-card-id` and sits in `data-kanban-column-id`, the column count is `quadro-contagem-<coluna>`.

export type Modulo = "processos" | "leads";
export type Vista = "Lista" | "Kanban";

/** Holds the lists' reads (GET `/api/processos/`, `/api/pre-venda/`) while `segurar()` is on, so only what the app wrote into its cache can move a card. */
export class Listas {
  private livre = true;
  private porta: Promise<void> = Promise.resolve();
  private abrir: () => void = () => {};
  seguradas = 0;
  constructor(page: Page) {
    void page.route((u) => /^\/api\/(processos|pre-venda)\/?$/.test(u.pathname), async (route) => {
      if (this.livre || route.request().method() !== "GET") return route.continue();
      this.seguradas += 1;
      await this.porta;
      return route.continue().catch(() => {});
    });
  }
  segurar(): void {
    if (!this.livre) return;
    this.livre = false;
    this.seguradas = 0;
    this.porta = new Promise<void>((r) => { this.abrir = () => { this.livre = true; r(); }; });
  }
  soltar(): void { this.abrir(); }
}

export async function vista(page: Page, v: Vista): Promise<void> {
  const b = page.getByRole("button", { name: v, exact: true });
  if ((await b.getAttribute("aria-pressed")) !== "true") await b.click();
}

export async function irParaAba(page: Page, aba: string): Promise<void> {
  await page.getByTestId(`section-tab-${aba}`).click();
  await expect(page.getByTestId(`section-tab-${aba}`)).toHaveAttribute("aria-selected", "true");
}

const linhas = (page: Page, m: Modulo, id: string) => page.locator(`[data-testid="lista-${m}"] a[href="/${m}/${id}"]`);
const cartoes = (page: Page, id: string) => page.locator(`[data-kanban-card-id="${id}"]`);

export interface Onde { vezes: number; sob: string | null }

/** The row in the list: how many times it is drawn and under which stage heading (Processos draws one per stage; null where there is none). */
export async function naLista(page: Page, m: Modulo, id: string): Promise<Onde> {
  const r = linhas(page, m, id);
  const vezes = await r.count();
  if (!vezes) return { vezes, sob: null };
  const sob = await r.first().evaluate((a) => {
    let el = a.closest("li")?.previousElementSibling ?? null;
    while (el && el.getAttribute("data-testid") !== "grupo-lista") el = el.previousElementSibling;
    return el ? (el.textContent ?? "") : null;
  });
  return { vezes, sob };
}

/** The card on the board: how many times and in which column. */
export async function noQuadro(page: Page, id: string): Promise<Onde> {
  const c = cartoes(page, id);
  const vezes = await c.count();
  if (!vezes) return { vezes, sob: null };
  return { vezes, sob: await c.first().evaluate((el) => el.closest("[data-kanban-column-id]")?.getAttribute("data-kanban-column-id") ?? null) };
}

/** Every stage heading of the list once at most, and every column count equal to the cards drawn in it. */
export async function coerente(page: Page, m: Modulo, v: Vista): Promise<string | null> {
  if (v === "Lista") {
    const t = (await page.getByTestId("grupo-lista").allTextContents()).map((x) => x.replace(/\d+$/, "").trim());
    const dup = t.find((x, i) => t.indexOf(x) !== i);
    return dup ? `titulo de etapa repetido: "${dup}" (${t.join(" | ")})` : null;
  }
  const colunas = page.locator("[data-kanban-column-id]");
  for (let i = 0; i < (await colunas.count()); i++) {
    const col = colunas.nth(i);
    const id = await col.getAttribute("data-kanban-column-id");
    const contagem = (await page.getByTestId(`quadro-contagem-${id}`).first().textContent())?.trim();
    const n = await col.locator("[data-kanban-card-id]").count();
    if (contagem === undefined || contagem === String(n)) continue;
    // a paged board (the leads one) shows the server's total for the stage: more than the cards drawn is right while the screen offers "Mostrar mais";
    // fewer than the cards drawn, or more with nothing left to load, is still a lie
    const falta = Number(contagem) > n && (await page.getByRole("button", { name: /Mostrar mais/ }).count()) > 0;
    if (!falta) return `a coluna ${id} diz ${contagem} e desenha ${n}`;
  }
  void m;
  return null;
}

/** "Is the card where it should be (or nowhere)?" on the CURRENT view. Returns what is wrong, or null. */
export async function conferirVista(page: Page, m: Modulo, v: Vista, id: string, esperado: { coluna: string; rotulo: string } | null): Promise<string | null> {
  if (v === "Lista") {
    const o = await naLista(page, m, id);
    if (!esperado) return o.vezes ? `a linha continua na lista (${o.vezes}x, sob "${o.sob}")` : null;
    if (o.vezes !== 1) return `a linha aparece ${o.vezes}x na lista`;
    if (o.sob !== null && !o.sob.replace(/\d+$/, "").includes(esperado.rotulo) && o.sob.replace(/\d+$/, "").trim() !== "Encerrados") return `a linha esta sob "${o.sob}", o servidor diz "${esperado.rotulo}"`;
  } else {
    const o = await noQuadro(page, id);
    if (!esperado) return o.vezes ? `o cartao continua no quadro (${o.vezes}x, coluna ${o.sob})` : null;
    if (o.vezes !== 1) return `o cartao aparece ${o.vezes}x no quadro`;
    if (o.sob !== esperado.coluna) return `o cartao esta na coluna ${o.sob}, o servidor diz ${esperado.coluna}`;
  }
  return await coerente(page, m, v);
}

/** Both ways of reading, one after the other; `ms` is how long the screen may take to get there (a cache write is immediate). */
export async function conferirNasDuas(page: Page, m: Modulo, id: string, esperado: { coluna: string; rotulo: string } | null, ms: number, vistas: readonly Vista[] = ["Lista", "Kanban"]): Promise<string | null> {
  for (const v of vistas) {
    await vista(page, v);
    let erro: string | null = "nao conferido";
    const fim = Date.now() + ms;
    do {
      erro = await conferirVista(page, m, v, id, esperado);
      if (!erro) break;
      await page.waitForTimeout(250);
    } while (Date.now() < fim);
    if (erro) return `${v}: ${erro}`;
  }
  return null;
}
