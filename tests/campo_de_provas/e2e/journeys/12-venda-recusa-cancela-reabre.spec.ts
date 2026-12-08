import { expect, test } from "@playwright/test";
import { PR, Venda, codigo, composicaoAVista, como, eventosDoProcesso, indice, registrar } from "../support/venda";
import { uuidsIn } from "../support/world";

// Processos de venda, part B3: refusal, withdrawal, cancel, reopen. After each: the database, the event history, the open lists and their
// numbers, and whether the property is free for a new accepted proposal.

test.describe.configure({ mode: "serial" });

const lista = async (qs = "") => {
  const r = await como("dono", "GET", `${PR}/?limit=100${qs}`);
  expect(r.status, r.text.slice(0, 200)).toBe(200);
  return { ids: uuidsIn(r.json.data), contadores: r.json.meta.contadores as Record<string, number> };
};
const aceitar = (v: Venda) => v.cru("proposta_aceita", { modalidade: "a_vista", composicao: composicaoAVista() });

test("recusa e desistencia na proposta: saem das listas abertas e dos numeros, o evento certo fica no historico", async ({}, info) => {
  test.setTimeout(300_000);
  const x = codigo(info, 6);
  const a = new Venda(await registrar("dono", { codigo: x, comprador: "Recusa Campo", corretor: "corretor" }));
  const b = new Venda(await registrar("dono", { codigo: x, comprador: "Desistencia Campo", corretor: "corretor2" }));
  const antes = await lista();
  expect(antes.ids.has(a.pid) && antes.ids.has(b.pid)).toBe(true);

  const rec = await a.cru("proposta_recusada", { motivo: "valor abaixo do pedido" });
  expect(rec.status, rec.text.slice(0, 300)).toBe(200);
  const des = await b.cru("proposta_desistida", { motivo: "comprador desistiu" });
  expect(des.status, des.text.slice(0, 300)).toBe(200);

  for (const [v, ev] of [[a, "proposta_recusada"], [b, "proposta_desistida"]] as const) {
    expect((await indice(v.pid)).terminal, "indice").toBe(true);
    expect((await v.ficha()).fase).toBe("cancelado");
    expect((await eventosDoProcesso(v.pid)).map((e: any) => e.event_type)).toContain(ev);
  }
  const depois = await lista();
  expect(depois.ids.has(a.pid) || depois.ids.has(b.pid), "saiu da lista aberta").toBe(false);
  expect(depois.contadores.todos, "o numero de abertos cai em 2").toBe(antes.contadores.todos - 2);
  expect(depois.contadores.encerrados, "e o de encerrados sobe em 2").toBe(antes.contadores.encerrados + 2);
  const enc = await lista("&situacao=encerrados");
  expect(enc.ids.has(a.pid) && enc.ids.has(b.pid)).toBe(true);
  // a refused/withdrawn proposal accepts no more steps, but still takes a comment
  const nova = await a.cru("proposta_aceita", { modalidade: "a_vista", composicao: composicaoAVista() });
  expect(nova.status, "aceitar proposta ja recusada").toBe(409);
  // the property was never taken: a new proposal on it is accepted
  const c = new Venda(await registrar("dono", { codigo: x, comprador: "Livre Campo", corretor: "corretor" }));
  expect((await aceitar(c)).status).toBe(200);
});

test("cancelar libera o imovel; reabrir so o dono e so se o imovel continuar livre; a aceita auto-recusa as concorrentes", async ({}, info) => {
  test.setTimeout(420_000);
  const y = codigo(info, 7);
  const a = new Venda(await registrar("dono", { codigo: y, comprador: "Primeira Campo", corretor: "corretor" }));
  const concorrente = new Venda(await registrar("dono", { codigo: y, comprador: "Concorrente Campo", corretor: "corretor2" }));
  const antes = await lista();
  const ac = await aceitar(a);
  expect(ac.status, ac.text.slice(0, 300)).toBe(200);
  // the competitor was refused in the same operation
  expect(JSON.stringify(ac.json)).toContain(concorrente.pid);
  expect((await indice(concorrente.pid)).terminal).toBe(true);
  expect((await eventosDoProcesso(concorrente.pid)).map((e: any) => e.event_type)).toContain("proposta_preterida");

  // while A holds the property, another accepted proposal is refused
  const b = new Venda(await registrar("dono", { codigo: y, comprador: "Segunda Campo", corretor: "corretor2" }));
  const bloqueada = await aceitar(b);
  expect(bloqueada.status, bloqueada.text.slice(0, 300)).toBe(409);
  expect(bloqueada.json?.code).toBe("imovel_ja_com_proposta_aceita");
  expect((await indice(b.pid)).terminal, "continua como proposta").toBe(false);

  // cancel A: who may, the list, the numbers, the property
  expect((await a.cru("processo_cancelado", { motivo: "x" }, "corretor")).status, "corretor nao cancela").toBeGreaterThanOrEqual(403);
  const semMotivo = await a.cru("processo_cancelado", {});
  expect(semMotivo.status, "cancelar sem motivo").toBe(422);
  const meio = await lista();
  const canc = await a.cru("processo_cancelado", { motivo: "comprador sem credito" });
  expect(canc.status, canc.text.slice(0, 300)).toBe(200);
  expect((await indice(a.pid)).terminal).toBe(true);
  expect((await a.ficha()).cancelamento?.motivo ?? JSON.stringify(await a.ficha())).toContain("comprador sem credito");
  const depois = await lista();
  expect(depois.ids.has(a.pid), "cancelada sai da lista aberta").toBe(false);
  expect(depois.contadores.todos).toBe(meio.contadores.todos - 1);
  expect(depois.contadores.encerrados).toBe(meio.contadores.encerrados + 1);
  expect((await lista("&situacao=encerrados")).ids.has(a.pid)).toBe(true);
  // a cancelled case accepts no step, only the comment and the reopening
  const passo = await a.cru("proposta_aceita", { modalidade: "a_vista", composicao: composicaoAVista() });
  expect(passo.status).toBe(409);
  expect(passo.json?.code).toBe("processo_cancelado");

  // the property is free: B is accepted now
  const livre = await aceitar(b);
  expect(livre.status, livre.text.slice(0, 300)).toBe(200);

  // reopening A: only the dono; and not while B holds the property
  expect((await a.cru("processo_reaberto", { motivo: "voltou" }, "posvenda")).status, "admin nao reabre").toBe(403);
  const reabrirOcupado = await a.cru("processo_reaberto", { motivo: "voltou a comprar" });
  expect(reabrirOcupado.status, `reabrir com o imovel ocupado: ${reabrirOcupado.text.slice(0, 300)}`).toBe(409);
  expect((await indice(a.pid)).terminal, "A segue cancelada").toBe(true);

  // B cancelled too: now A can be reopened, and it is back in the open list and the numbers
  expect((await b.cru("processo_cancelado", { motivo: "desistiu tambem" })).status).toBe(200);
  const antesDeReabrir = await lista();
  expect(antesDeReabrir.ids.has(a.pid) || antesDeReabrir.ids.has(b.pid), "nenhuma das duas esta aberta").toBe(false);
  const re = await a.cru("processo_reaberto", { motivo: "voltou a comprar" });
  expect(re.status, re.text.slice(0, 300)).toBe(200);
  expect((await indice(a.pid)).terminal).toBe(false);
  const final = await lista();
  expect(final.ids.has(a.pid), "reaberta volta a lista aberta").toBe(true);
  expect(final.contadores.todos, `reabrir soma 1 aos abertos (antes ${JSON.stringify(antesDeReabrir.contadores)}, depois ${JSON.stringify(final.contadores)})`).toBe(antesDeReabrir.contadores.todos + 1);
  expect(final.contadores.encerrados).toBe(antesDeReabrir.contadores.encerrados - 1);
  expect(final.ids.has(concorrente.pid) || final.ids.has(b.pid)).toBe(false);
  expect((await eventosDoProcesso(a.pid)).map((e: any) => e.event_type)).toEqual(expect.arrayContaining(["proposta_aceita", "processo_cancelado", "processo_reaberto"]));
});
