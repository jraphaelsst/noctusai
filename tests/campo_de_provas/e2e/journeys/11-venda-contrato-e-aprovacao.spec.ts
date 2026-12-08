import { expect, test } from "@playwright/test";
import { PR, Venda, codigo, composicaoAVista, como, corpoDo, eventosDoProcesso, registrar } from "../support/venda";
import { world } from "../support/world";

// Processos de venda, part B2: the contract. Sent for approval, RETURNED with remarks, corrected and approved. Approving asks for NO second factor (owner decision 2026-12-08:
// only the capability matters: the dono or whoever holds minuta.aprovar). Who may and may not: a non-approver is still refused.

test.describe.configure({ mode: "serial" });

const sub = async (v: Venda) => (await v.ficha()).trilhas.contrato?.subetapa?.codigo as string | undefined;

test("contrato devolvido e depois aprovado sem codigo; quem pode e quem nao pode aprovar", async ({}, info) => {
  test.setTimeout(420_000);
  const pid = await registrar("dono", { codigo: codigo(info, 5), forma: "a_vista", corretor: "corretor", comprador: "Comprador Contrato Campo" });
  const v = new Venda(pid, "a_vista");
  await v.ok("proposta_aceita");
  await v.arquivoDoContrato("posvenda", "contrato-v1.pdf");
  await v.ok("minuta_enviada_para_aprovacao", "posvenda");
  expect(await sub(v)).toBe("aguardando_aprovacao");
  const path = `${PR}/${pid}/comandos/minuta_aprovada`;

  // who may NOT approve (each refused, nothing written)
  const antes = (await eventosDoProcesso(pid)).length;
  const it = await v.item("minuta_aprovada", "dono");
  expect(it, "a aprovacao nao carrega marca de segundo fator").not.toHaveProperty("aal2");
  const corpo = corpoDo(it, (await v.ficha()).versao, "a_vista");
  const adminComum = await como("posvenda", "POST", path, corpo);
  expect(adminComum.status, "admin sem a capacidade").toBe(403);
  expect(adminComum.json?.code).toBe("papel_insuficiente");
  const corretor = await como("corretor", "POST", path, corpo);
  expect(corretor.status, "corretor").toBe(403);
  expect(corretor.status).toBeLessThan(500);
  expect((await eventosDoProcesso(pid)).length, "nada foi escrito pelas recusas").toBe(antes);

  // the approver RETURNS the contract with remarks
  const devolver = await v.item("minuta_devolvida", "aprovador");
  const dBody = corpoDo(devolver, (await v.ficha()).versao, "a_vista");
  const dev = await como("aprovador", "POST", `${PR}/${pid}/comandos/minuta_devolvida`, dBody);
  expect(dev.status, dev.text.slice(0, 400)).toBe(200);
  expect(await sub(v)).toBe("devolvido_para_ajuste");
  let tipos = (await eventosDoProcesso(pid)).map((e: any) => e.event_type);
  expect(tipos).toContain("minuta_devolvida");
  // the contract was returned: approving it now is refused (state), even with the capability
  const aprovaDevolvido = await como("aprovador", "POST", path, corpo);
  expect(aprovaDevolvido.status, "aprovar contrato devolvido").toBe(409);

  // corrected: a NEW file version, sent again, approved by the approver (no code)
  await v.arquivoDoContrato("posvenda", "contrato-v2.pdf");
  await v.ok("minuta_enviada_para_aprovacao", "posvenda");
  expect(await sub(v)).toBe("aguardando_aprovacao");
  const it2 = await v.item("minuta_aprovada", "aprovador");
  const c2 = corpoDo(it2, (await v.ficha()).versao, "a_vista");
  const aprovou = await como("aprovador", "POST", path, c2);
  expect(aprovou.status, aprovou.text.slice(0, 400)).toBe(200);
  expect(await sub(v)).toBe("aprovado");
  const ev = await eventosDoProcesso(pid);
  tipos = ev.map((e: any) => e.event_type);
  expect(tipos.filter((t: string) => t === "minuta_aprovada").length).toBe(1);
  expect(tipos.indexOf("minuta_devolvida")).toBeLessThan(tipos.indexOf("minuta_aprovada"));
  const aprov = ev.find((e: any) => e.event_type === "minuta_aprovada");
  expect(JSON.stringify(aprov), "o aprovador consta no evento").toContain(world.people.aprovador.id);

  // two versions exist; the approved one is the second
  const versoes = await como("dono", "GET", `${PR}/${pid}/minuta/versoes`);
  expect(versoes.status, versoes.text.slice(0, 200)).toBe(200);
  expect(JSON.stringify(versoes.json).match(/"versao_n"/g)?.length ?? 0).toBeGreaterThanOrEqual(2);
  // approving twice is refused
  const dupla = await como("aprovador", "POST", path, { ...c2, expected_version: (await v.ficha()).versao });
  expect(dupla.status, "aprovar de novo").toBe(409);
});
