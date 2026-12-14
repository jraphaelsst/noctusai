import { expect, test } from "@playwright/test";
import { leadParaProposta } from "../support/leads";
import { bff, db, uuidsIn, world } from "../support/world";

// Access: the same personas hitting what they must not see. Strict statuses, never `in (...)`.
// Ground truth comes from the database (service role), not from the screen under test.

test.describe("acesso (API)", () => {
  test("sem credencial nenhuma: 401 estrito", async () => {
    expect((await bff(null, "GET", "/api/processos/")).status).toBe(401);
  });

  test("membro sem acesso ao modulo: recusado, nunca 200", async () => {
    const r = await bff("membro", "GET", "/api/processos/");
    expect(r.status, r.text.slice(0, 300)).toBe(403);
  });

  test("outra organizacao (sem o modulo): nem a lista nem a ficha de um caso da organizacao A abrem", async () => {
    const casosA = await db(`processo_indice?org_id=eq.${world.orgs.a}&select=processo_id&limit=200`);
    expect(casosA.length).toBeGreaterThan(20); // volume was seeded through the product
    const lista = await bff("outra_org", "GET", "/api/processos/");
    expect(lista.status, lista.text.slice(0, 300)).toBe(403);
    expect(lista.json?.code).toBe("org_sem_processos");
    for (const c of casosA) expect(lista.text.includes(c.processo_id), `caso ${c.processo_id} da org A vazou para a org B`).toBe(false);
    const ficha = await bff("outra_org", "GET", `/api/processos/${casosA[0].processo_id}`);
    expect(ficha.status, ficha.text.slice(0, 300)).toBe(403);
  });

  test("corretor ve so os proprios casos; o outro corretor, so os dele", async () => {
    const meus = await db(`processo_indice?org_id=eq.${world.orgs.a}&corretor_user_id=eq.${world.people.corretor.id}&select=processo_id`);
    const deles = await db(`processo_indice?org_id=eq.${world.orgs.a}&corretor_user_id=eq.${world.people.corretor2.id}&select=processo_id`);
    expect(meus.length).toBeGreaterThan(5);
    expect(deles.length).toBeGreaterThan(5);
    const lista = await bff("corretor", "GET", "/api/processos/?limit=100");
    expect(lista.status, lista.text.slice(0, 300)).toBe(200);
    const vistos = uuidsIn(lista.json);
    for (const c of deles) expect(vistos.has(c.processo_id), `caso do outro corretor ${c.processo_id} visivel`).toBe(false);
    expect(meus.some((c) => vistos.has(c.processo_id)), "o corretor nao ve nenhum caso proprio").toBe(true);
    const alheio = await bff("corretor", "GET", `/api/processos/${deles[0].processo_id}`);
    expect(alheio.status, alheio.text.slice(0, 300)).toBe(403);
    expect(alheio.json?.code).toBe("sem_acesso");
  });

  test("corretor nao registra proposta em nome de outro corretor", async () => {
    const corpo = {
      caso_id: await leadParaProposta({ nome: "Teste de acesso" }),     // a real lead: the refusal under test is the broker one, not lead_obrigatorio
      imovel_codigo: "CP0010", comprador_nome: "Teste de acesso", forma: "a_vista", corretor_user_id: world.people.corretor2.id,
      composicao: { valor_proposto_centavos: 10_000_000, sinal: { valor_centavos: 0, vencimento: "na_assinatura" }, entradas: [], fgts_centavos: 0,
                    saldo: { valor_centavos: 10_000_000, via: "escritura" } },
    };
    const r = await bff("corretor", "POST", "/api/processos/", corpo, { "Idempotency-Key": crypto.randomUUID() });
    expect(r.status, r.text.slice(0, 300)).toBe(403);
  });

  test("so quem tem o direito aprova o contrato: o corretor nao chega ao comando", async () => {
    const [caso] = await db(`processo_indice?org_id=eq.${world.orgs.a}&select=processo_id&limit=1`);
    const r = await bff("corretor", "POST", `/api/processos/${caso.processo_id}/minuta_aprovada`, {}, { "Idempotency-Key": crypto.randomUUID() });
    expect([403, 404]).toContain(r.status);
    expect(r.status, "no 2xx and no 5xx for a role that must not approve").toBeLessThan(500);
  });
});
