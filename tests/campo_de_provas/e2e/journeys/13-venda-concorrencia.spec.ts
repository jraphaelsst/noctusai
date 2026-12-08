import { expect, test } from "@playwright/test";
import { PR, Venda, codigo, composicaoAVista, como, registrar } from "../support/venda";
import { uuidsIn } from "../support/world";

// Processos de venda: the same property taken at the same moment (truly concurrent requests, no lock in the test), and the open counter
// that an owner reads agreeing with the list at every step.

test.describe.configure({ mode: "serial" });

const aceitar = (v: Venda) => v.cru("proposta_aceita", { modalidade: "a_vista", composicao: composicaoAVista() });
const abertas = async (v: Venda[]) => {
  const f = await Promise.all(v.map((x) => x.ficha()));
  return f.filter((x) => x.fase === "em_andamento").length;
};

for (const rodada of [3, 4]) {
  test(`duas propostas aceitas no mesmo instante (rodada ${rodada}): so uma vence, a outra leva 409`, async ({}, info) => {
    test.setTimeout(200_000);
    const cod = codigo(info, rodada);
    const a = new Venda(await registrar("dono", { codigo: cod, comprador: `Corrida A ${rodada}`, corretor: "corretor" }));
    const b = new Venda(await registrar("dono", { codigo: cod, comprador: `Corrida B ${rodada}`, corretor: "corretor2" }));
    const [ra, rb] = await Promise.all([aceitar(a), aceitar(b)]);
    const status = [ra.status, rb.status].sort();
    expect(status, `a: ${ra.text.slice(0, 160)} | b: ${rb.text.slice(0, 160)}`).toEqual([200, 409]);
    expect(await abertas([a, b]), "um so processo em andamento no imovel").toBe(1);
  });
}

for (const rodada of [8, 9]) {
  test(`aceitar uma proposta e reabrir a cancelada no mesmo instante (rodada ${rodada}): uma so em andamento`, async ({}, info) => {
    test.setTimeout(200_000);
    const cod = codigo(info, rodada);
    const a = new Venda(await registrar("dono", { codigo: cod, comprador: `Reabre A ${rodada}`, corretor: "corretor" }));
    expect((await aceitar(a)).status).toBe(200);
    expect((await a.cru("processo_cancelado", { motivo: "cancelada para a corrida" })).status).toBe(200);
    const b = new Venda(await registrar("dono", { codigo: cod, comprador: `Reabre B ${rodada}`, corretor: "corretor2" }));
    const [rb, ra] = await Promise.all([aceitar(b), a.cru("processo_reaberto", { motivo: "voltou no mesmo instante" })]);
    expect([rb.status, ra.status].filter((s) => s === 200).length, `aceitar b: ${rb.text.slice(0, 160)} | reabrir a: ${ra.text.slice(0, 160)}`).toBe(1);
    expect(await abertas([a, b]), "um so processo em andamento no imovel").toBe(1);
  });
}

test("o numero de abertos que o dono le bate com a lista, a cada passo", async ({}, info) => {
  test.setTimeout(200_000);
  const lista = async () => {
    const r = await como("dono", "GET", `${PR}/?limit=100&situacao=abertos`);
    expect(r.status, r.text.slice(0, 200)).toBe(200);
    const linhas: any[] = r.json.data;
    const ids = new Set<string>(linhas.map((x) => x.processo_id ?? x.id));
    return { ids, linhas: linhas.length, meta: JSON.stringify({ ...r.json.meta, facetas: undefined }), todos: r.json.meta.contadores.todos as number, enc: r.json.meta.contadores.encerrados as number };
  };
  const confere = async (onde: string) => {
    const l = await lista();
    expect(l.todos, `${onde}: contador "todos" x linhas da lista (linhas ${l.linhas}, ids distintos ${l.ids.size}, meta ${l.meta})`).toBe(l.ids.size);
    return l;
  };
  const base = await confere("inicio");
  const cod = codigo(info, 10);
  const a = new Venda(await registrar("dono", { codigo: cod, comprador: "Contador A", corretor: "corretor" }));
  const c = new Venda(await registrar("dono", { codigo: cod, comprador: "Contador C", corretor: "corretor2" }));
  const l1 = await confere("duas propostas");
  expect([...l1.ids].filter((i) => !base.ids.has(i)).sort()).toEqual([a.pid, c.pid].sort());
  expect((await aceitar(a)).status).toBe(200);
  const l2 = await confere("a aceita (c retirada)");
  expect(l2.ids.has(a.pid) && !l2.ids.has(c.pid), "c saiu da lista aberta").toBe(true);
  expect((await a.cru("processo_cancelado", { motivo: "cancelada para contar" })).status).toBe(200);
  const l3 = await confere("a cancelada");
  expect(l3.ids.has(a.pid)).toBe(false);
  expect(l3.todos).toBe(base.todos);
  expect((await a.cru("processo_reaberto", { motivo: "reaberta para contar" })).status).toBe(200);
  const l4 = await confere("a reaberta");
  expect([...l4.ids].filter((i) => !base.ids.has(i))).toEqual([a.pid]);
  expect(l4.todos).toBe(base.todos + 1);
});
