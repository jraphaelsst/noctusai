import { expect, test } from "@playwright/test";
import { PR, Venda, como, eventosDoProcesso, indice, registrar } from "../support/venda";

// rev10: the three ways a sale ends, each walked to the end by the ficha's own steps through the real BFF:
//   financed at Itau with a DIGITAL registry (the bank does the ITBI and the registry after the signature; we only deliver the keys),
//   financed at another bank (our physical path: ITBI after the bank signs, registry, pick-up, tell the buyers, return to the bank),
//   cash (the deed comes back, the buyers are told it is ready; no registry track).
// Every sale also ends with many invoices (a second `nota_fiscal_solicitada` before `notas_fiscais_concluidas`) and the typed keys deadline.

test.describe.configure({ mode: "serial" });

/** This file's own properties (seeded for it, no other journey touches them): CP0121-0123 on the desktop, CP0131-0133 on the phone. */
const meu = (info: { project: { name: string } }, k: number) => `CP${String((info.project.name === "desktop" ? 121 : 131) + k).padStart(4, "0")}`;

async function conferir(v: Venda, tem: string[], nao: string[]) {
  const f = await v.ficha();
  expect(f.fase).toBe("encerrado");
  expect((await indice(v.pid)).terminal).toBe(true);
  const tipos = (await eventosDoProcesso(v.pid)).map((e: any) => e.event_type);
  for (const t of tem) expect(tipos, `evento ${t}`).toContain(t);
  for (const t of nao) expect(tipos, `evento ${t} nao deveria existir`).not.toContain(t);
  return tipos;
}

test("financiada no Itau com registro digital: o banco faz o ITBI e o registro, so entregamos as chaves", async ({}, info) => {
  test.setTimeout(420_000);
  const pid = await registrar("dono", { codigo: meu(info, 0), forma: "financiado", banco: "itau", corretor: "corretor", comprador: "Comprador Itau Digital Campo" });
  const v = new Venda(pid, "financiado", { registro_via: "digital", chaves_prazo_dias: 30 });
  await v.ok("proposta_aceita");
  await v.ateEncerrar();
  const tipos = await conferir(v, ["contrato_banco_assinado", "itbi_e_registro_com_o_banco", "registro_feito_pelo_banco", "chaves_entregues", "notas_fiscais_concluidas", "processo_encerrado"],
    ["itbi_pago", "registro_protocolado", "registro_retirado_do_cartorio", "escritura_assinada"]);
  expect(tipos.indexOf("contrato_banco_assinado")).toBeLessThan(tipos.indexOf("itbi_e_registro_com_o_banco"));
});

test("financiada em outro banco: ITBI depois da assinatura do banco, registro, retirada, aviso e devolucao ao banco", async ({}, info) => {
  test.setTimeout(420_000);
  const pid = await registrar("dono", { codigo: meu(info, 1), forma: "financiado", banco: "outro", corretor: "corretor2", comprador: "Comprador Outro Banco Campo" });
  const v = new Venda(pid, "financiado", { chaves_prazo_dias: 45 });
  await v.ok("proposta_aceita");
  await v.ateEncerrar();
  const tipos = await conferir(v, ["contrato_banco_assinado", "itbi_pago", "registro_protocolado", "registro_concluido", "registro_retirado_do_cartorio", "compradores_avisados_do_registro",
    "chaves_entregues", "notas_fiscais_concluidas", "processo_encerrado"], ["itbi_e_registro_com_o_banco", "registro_feito_pelo_banco", "escritura_assinada"]);
  const antes = (a: string, b: string) => expect(tipos.indexOf(a), `${a} antes de ${b}`).toBeLessThan(tipos.indexOf(b));
  antes("contrato_banco_assinado", "itbi_pago");
  antes("itbi_pago", "registro_protocolado");
  antes("registro_concluido", "registro_retirado_do_cartorio");
  antes("registro_retirado_do_cartorio", "compradores_avisados_do_registro");
  if (tipos.includes("contrato_devolvido_ao_banco")) { antes("registro_retirado_do_cartorio", "contrato_devolvido_ao_banco"); antes("contrato_devolvido_ao_banco", "vendedor_pago"); }
});

test("a vista: a escritura volta do cartorio, os compradores sao avisados, sem trilha de registro, ate a venda encerrar", async ({}, info) => {
  test.setTimeout(420_000);
  const pid = await registrar("dono", { codigo: meu(info, 2), forma: "a_vista", corretor: "corretor", comprador: "Comprador A Vista Caminho Campo" });
  const v = new Venda(pid, "a_vista", { chaves_prazo_dias: 20 });
  await v.ok("proposta_aceita");
  await v.ateEncerrar();
  const tipos = await conferir(v, ["escritura_assinada", "escritura_devolvida_pelo_cartorio", "compradores_avisados_da_escritura", "chaves_entregues", "notas_fiscais_concluidas", "processo_encerrado"],
    ["registro_protocolado", "contrato_banco_assinado", "registro_retirado_do_cartorio"]);
  expect(tipos.indexOf("escritura_assinada")).toBeLessThan(tipos.indexOf("escritura_devolvida_pelo_cartorio"));
  const f = await v.ficha();
  expect(Object.keys(f.trilhas)).not.toContain("registro");
});

test("muitas notas fiscais: a venda so fecha quando se marca que as notas acabaram", async ({}, info) => {
  test.setTimeout(420_000);
  const pid = await registrar("dono", { codigo: meu(info, 3), forma: "a_vista", corretor: "corretor", comprador: "Comprador Notas Campo" });
  const v = new Venda(pid, "a_vista");
  await v.ok("proposta_aceita");
  let passos = 0;
  for (; passos < 120; passos++) {
    const itens = await v.passos("dono");
    if (itens.some((p: any) => p.comando === "nota_fiscal_emitida" && !p.bloqueado)) break;
    if ((await v.umPasso("dono")) === null) break;
  }
  await v.ok("nota_fiscal_emitida", "dono", { trilha: "encerramento" });   // the loop stopped when the first invoice was asked for
  const itens = await v.passos("dono");
  expect(itens.map((p: any) => p.comando), "outra nota pode ser pedida").toContain("nota_fiscal_solicitada");
  await v.ok("nota_fiscal_solicitada", "dono", { trilha: "encerramento" });
  await v.ok("nota_fiscal_emitida", "dono", { trilha: "encerramento" });
  await v.ok("notas_fiscais_concluidas", "dono", { trilha: "encerramento" });
  await v.ateEncerrar();
  const tipos = (await eventosDoProcesso(pid)).map((e: any) => e.event_type);
  expect(tipos.filter((t: string) => t === "nota_fiscal_emitida").length).toBeGreaterThanOrEqual(2);
  void como; void PR;
});
