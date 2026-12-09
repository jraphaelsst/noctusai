import { expect, test } from "@playwright/test";
import { PR, Venda, codigo, como, eventosDoProcesso, indice, registrar } from "../support/venda";
import { entrar, world } from "../support/world";

// Processos de venda, part B1: a whole sale, proposal -> closed, cash and financed, driven by the ficha's own `passos_possiveis` through the
// real BFF; then what the database, the event history and the stored files say, and what the screen shows. One property per sale, per device.

test.describe.configure({ mode: "serial" });

const ESPERADOS_COMUNS = ["proposta_registrada", "proposta_aceita", "sinal_pago", "ccv_assinado", "certificado_de_assinatura_enviado", "itbi_pago", "chaves_entregues", "nota_fiscal_emitida", "notas_fiscais_concluidas", "processo_encerrado"];

async function conferirFim(v: Venda, esperados: string[], naoEsperados: string[]) {
  const f = await v.ficha();
  expect(f.fase).toBe("encerrado");
  expect(f.passos_possiveis.map((p: any) => p.comando), "so resta reabrir (dono)").toEqual(["processo_reaberto"]);
  const ix = await indice(v.pid);
  expect(ix.terminal, "indice").toBe(true);
  const ev = await eventosDoProcesso(v.pid);
  const tipos = ev.map((e: any) => e.event_type);
  for (const t of esperados) expect(tipos, `evento ${t}`).toContain(t);
  for (const t of naoEsperados) expect(tipos, `evento ${t} nao deveria existir`).not.toContain(t);
  expect(ev.every((e: any) => e.org_id === world.orgs.a)).toBe(true);
  expect(ev.map((e: any) => e.version), "historico contiguo").toEqual(ev.map((_: any, i: number) => i + 1));
  expect(tipos.filter((t: string) => t === "proposta_registrada").length).toBe(1);
  expect(tipos.filter((t: string) => t === "processo_encerrado").length).toBe(1);
  const h = await como("dono", "GET", `${PR}/${v.pid}/historico`);
  expect(h.status).toBe(200);
  expect(h.json.total).toBeGreaterThanOrEqual(10);
}

async function arquivosGuardados(v: Venda) {
  expect(v.arquivos.length, "o contrato foi enviado como arquivo").toBeGreaterThan(0);
  const lista = await como("dono", "GET", `${PR}/${v.pid}/documentos`);
  expect(lista.status, lista.text.slice(0, 200)).toBe(200);
  for (const a of v.arquivos) {
    expect(JSON.stringify(lista.json), "documento listado").toContain(a.documento_id);
    const acesso = await como("dono", "POST", `${PR}/${v.pid}/documentos/${a.documento_id}/acesso`, {});
    expect(acesso.status, acesso.text.slice(0, 200)).toBe(200);
    const url: string = acesso.json.data.url;
    const r = await fetch(url.startsWith("http") ? url : `${world.supabase_url}${url}`);
    expect(r.status, "arquivo lido do armazenamento").toBe(200);
    expect(Buffer.from(await r.arrayBuffer()).equals(a.bytes), "os bytes lidos sao os enviados").toBe(true);
  }
  // the corretor never gets a link to the contract
  const corr = await como("corretor", "POST", `${PR}/${v.pid}/documentos/${v.arquivos[0].documento_id}/acesso`, {});
  expect(corr.status, "corretor nao abre o arquivo").toBeGreaterThanOrEqual(403);
  expect(corr.status).toBeLessThan(500);
}

test("venda a vista: da proposta ao encerrado (dono), com historico, arquivo lido de volta e a tela dizendo concluida", async ({ browser }, info) => {
  test.setTimeout(420_000);
  const pid = await registrar("dono", { codigo: codigo(info, 0), forma: "a_vista", corretor: "corretor", comprador: "Comprador A Vista Campo" });
  const v = new Venda(pid, "a_vista");
  expect((await indice(pid)).terminal).toBe(false);
  const aceita = await v.ok("proposta_aceita");
  expect(aceita.ficha.fase).toBe("em_andamento");
  const feitos = await v.ateEncerrar();
  console.log("a vista:", feitos.length, "passos");
  await conferirFim(v, [...ESPERADOS_COMUNS, "escritura_assinada", "escritura_devolvida_pelo_cartorio", "compradores_avisados_da_escritura"], ["contrato_banco_assinado", "credito_aprovado", "registro_protocolado"]);
  await arquivosGuardados(v);
  const f = await v.ficha();
  expect(Object.keys(f.trilhas)).toContain("escritura");
  expect(Object.keys(f.trilhas)).not.toContain("financiamento");

  // the screen
  const ctx = await browser.newContext({ baseURL: info.project.use.baseURL, viewport: info.project.use.viewport ?? undefined, isMobile: info.project.use.isMobile, hasTouch: info.project.use.hasTouch, userAgent: info.project.use.userAgent, locale: "pt-BR" });
  const page = await ctx.newPage();
  await entrar(page, "dono");
  await page.goto(`/processos/${pid}`);
  await expect(page.getByText("Venda concluída", { exact: false }).first()).toBeVisible({ timeout: 20_000 });
  await ctx.close();
});

test("venda financiada: da proposta ao encerrado (dono), trilha do banco e ITBI antes do registro", async ({}, info) => {
  test.setTimeout(420_000);
  const pid = await registrar("dono", { codigo: codigo(info, 1), forma: "financiado", corretor: "corretor2", comprador: "Comprador Financiado Campo" });
  const v = new Venda(pid, "financiado");
  await v.ok("proposta_aceita");
  const feitos = await v.ateEncerrar();
  console.log("financiada:", feitos.length, "passos");
  await conferirFim(v, [...ESPERADOS_COMUNS, "contrato_banco_assinado", "laudo_emitido", "registro_concluido", "registro_retirado_do_cartorio", "compradores_avisados_do_registro"], ["escritura_assinada", "credito_aprovado"]);
  await arquivosGuardados(v);
  // the order the rules demand: the ITBI is paid before the registry protocol, the registry concludes before the seller is paid
  const tipos = (await eventosDoProcesso(pid)).map((e: any) => e.event_type);
  expect(tipos.indexOf("contrato_banco_assinado"), "rev10: the bank signs before the ITBI").toBeLessThan(tipos.indexOf("itbi_pago"));
  expect(tipos.indexOf("itbi_pago")).toBeLessThan(tipos.indexOf("registro_protocolado"));
  expect(tipos.indexOf("registro_concluido")).toBeLessThan(tipos.indexOf("registro_retirado_do_cartorio"));
  expect(tipos.indexOf("registro_concluido")).toBeLessThan(tipos.indexOf("vendedor_pago"));
  expect(tipos.indexOf("chaves_entregues")).toBeLessThan(tipos.indexOf("nota_fiscal_emitida"));
});

test("regras do fim: nao registra antes do ITBI, nao encerra sem nota fiscal, e o corretor da venda so ve o status", async ({}, info) => {
  test.setTimeout(300_000);
  const pid = await registrar("dono", { codigo: codigo(info, 2), forma: "financiado", corretor: "corretor", comprador: "Comprador Regras Campo" });   // a cash sale has no registry track: the rule is the financed one
  const v = new Venda(pid, "financiado");
  await v.ok("proposta_aceita");
  // registry protocol is refused before the signed contract / deed / paid ITBI
  const cedo = await v.cru("registro_protocolado", { trilha: "registro", data: { data_entrada_cartorio: new Date().toISOString().slice(0, 10), protocolo_numero: "123" } });
  expect(cedo.status, cedo.text.slice(0, 300)).toBe(409);
  expect(["guarda_nao_satisfeita", "transicao_invalida"]).toContain(cedo.json?.code);
  // closing needs the invoice; the dono may only close without it with a written reason (admin may not)
  const encerrarCedo = await v.cru("processo_encerrado", {});
  expect(encerrarCedo.status, encerrarCedo.text.slice(0, 300)).toBe(409);
  const admin = await v.cru("processo_encerrado", { sem_nota_fiscal: true, motivo: "sem nota por teste do campo" }, "posvenda");
  expect(admin.status, "admin nao encerra sem nota fiscal").toBe(409);
  const semMotivo = await v.cru("processo_encerrado", { sem_nota_fiscal: true });
  expect(semMotivo.status).toBe(422);
  // the broker of the sale: status yes, ficha no
  const st = await como("corretor", "GET", `${PR}/${pid}/status`);
  expect(st.status, st.text.slice(0, 200)).toBe(200);
  expect(JSON.stringify(st.json)).not.toContain("Comprador Regras Campo");
  const fi = await como("corretor", "GET", `${PR}/${pid}`);
  expect(fi.status).toBe(403);
  const fin = await como("posvenda", "GET", `${PR}/${pid}/financeiro`);
  expect(fin.status, "financeiro e so do dono").toBe(403);
});
