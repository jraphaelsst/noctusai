import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";
import { PV, caso, casoDoLead, comando, configurar, darPapeis, eventosDo, hojeSP, inserirLead, swDirect, vencerHoje } from "../support/leads";
import { bff, db, uuidsIn, world } from "../support/world";

// Lead module, journeys 3 and 4 -- the rest of the lifecycle (API as each role, DB + events read back), the role matrix, and row isolation
// with a SECOND licensed org. Strict statuses, never `in (...)`. Contract: products/social-wiring/projects/pre-venda-CONTRACT.md § 2, 5.

const desde = () => new Date(Date.now() - 3 * 86_400_000).toISOString();
const ligado = () => ({
  ativo: true, entrada: { ativo: true, desde: desde(), conferir_ate: hojeSP(-1), fontes: ["meta"] },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }, { chave: "nao_atende", rotulo: "Nao atende mais" }],
});

async function casosNovos(n: number, diasAtras = 0, tag = "x"): Promise<string[]> {
  const leads = [];
  for (let i = 0; i < n; i++) leads.push(await inserirLead({ nome: `Lead ${tag} ${i} ${randomUUID().slice(0, 6)}`, diasAtras }));
  const out: string[] = [];
  for (const l of leads) out.push((await casoDoLead(world.orgs.a, l.id))!);
  expect(out.every(Boolean), "o intake abriu todos os casos").toBe(true);
  return out;
}

test.describe.configure({ mode: "serial" });
test.beforeAll(async () => {
  await configurar(ligado());
  await darPapeis("coordenacao", ["coordenacao"]);
  await darPapeis("gerencia", ["gerencia"]);
});

test("ciclo completo por papel: designar, conversa, sem resposta, respondeu, tentar depois, encerrar, reabrir", async () => {
  test.setTimeout(420_000);
  const [id] = await casosNovos(1, 0, "ciclo");
  const outros = world.roster.a;

  // the manager cannot do the coordinator's step; the coordinator can
  expect((await comando("gerencia", id, "designar", { corretor_id: outros[0] })).status).toBe(403);
  const d = await comando("coordenacao", id, "designar", { corretor_id: outros[0] });
  expect(d.status, d.text.slice(0, 300)).toBe(200);
  expect((await caso(id)).situacao).toBe("com_corretor");
  // ...and the coordinator cannot do the manager's
  const nao = await comando("coordenacao", id, "marcar_visita", { data: hojeSP(1) });
  expect(nao.status).toBe(403);
  expect(nao.json?.code).toBe("papel_insuficiente");
  // choosing another broker changes only the broker
  const trocou = await comando("coordenacao", id, "designar", { corretor_id: outros[1] });
  expect(trocou.status).toBe(200);
  expect((await caso(id)).corretor_id).toBe(outros[1]);
  expect((await caso(id)).situacao).toBe("com_corretor");

  await vencerHoje(id);
  const tarefas = await bff("gerencia", "GET", `${PV}/?aba=tarefas`);
  expect(uuidsIn(tarefas.json).has(id), "o caso vencido aparece nas tarefas da gerencia").toBe(true);
  const conv = await comando("gerencia", id, "continuar_conversa", { proximo_passo: "O corretor vai ligar", volta_em: hojeSP(2) });
  expect(conv.status, conv.text.slice(0, 300)).toBe(200);
  expect((await caso(id)).situacao).toBe("conversando");
  expect((await comando("gerencia", id, "continuar_conversa", { proximo_passo: "ontem", volta_em: hojeSP(-1) })).status, "dia no passado").toBe(422);

  const sr = await comando("gerencia", id, "marcar_sem_resposta");
  expect(sr.status).toBe(200);
  expect((await caso(id)).situacao).toBe("sem_resposta");
  expect((await caso(id)).volta_em, "sem resposta volta hoje").toBe(hojeSP(0));
  const resp = await comando("gerencia", id, "cliente_respondeu");
  expect(resp.status).toBe(200);
  const c = await caso(id);
  expect(c.situacao).toBe("com_corretor");
  expect(c.corretor_id, "o mesmo corretor").toBe(outros[1]);
  expect(c.volta_em).toBe(hojeSP(1));

  const td = await comando("gerencia", id, "tentar_depois", { volta_em: hojeSP(3) });
  expect(td.status).toBe(200);
  expect((await caso(id)).volta_em).toBe(hojeSP(3));

  // closing needs a reason from the configured list
  expect((await comando("gerencia", id, "encerrar", {})).status, "encerrar sem motivo").toBe(422);
  // no interest closes it alone, with a configured reason
  const enc = await comando("gerencia", id, "encerrar", { motivo_chave: "sem_interesse" });
  expect(enc.status, enc.text.slice(0, 300)).toBe(200);
  const e = await caso(id);
  expect(e.situacao).toBe("encerrado");
  expect(e.terminal).toBe(true);
  expect(e.motivo_chave).toBe("sem_interesse");
  expect((await comando("gerencia", id, "encerrar", { motivo_chave: "sem_interesse" })).status, "encerrar caso ja encerrado").toBe(409);
  const reab = await comando("gerencia", id, "reabrir");
  expect(reab.status, reab.text.slice(0, 300)).toBe(200);
  const r = await caso(id);
  expect(r.situacao).toBe("com_corretor");
  expect(r.terminal).toBe(false);
  expect(r.volta_em, "reaberto volta hoje").toBe(hojeSP(0));

  // the history says what happened, in order, all in the right org
  const ev = await eventosDo(id);
  expect(ev.every((x) => x.org_id === world.orgs.a)).toBe(true);
  expect(ev.map((x) => x.version)).toEqual(ev.map((_, i) => i + 1));
  console.log("historico do ciclo:", ev.map((x) => x.event_type));
});

test("conferir: sem corretor so vale para 'novo'; com corretor, para o resto; encerrar e proposta sem corretor", async () => {
  test.setTimeout(420_000);
  const [velho, velho2] = await casosNovos(2, 2, "conferir");
  expect((await caso(velho)).situacao).toBe("conferir");
  const semCorretor = await comando("gerencia", velho, "conferir", { situacao: "visitou" });
  expect(semCorretor.status, "visitou sem corretor").toBe(422);
  const ok = await comando("gerencia", velho, "conferir", { situacao: "visitou", corretor_id: world.roster.a[0] });
  expect(ok.status, ok.text.slice(0, 300)).toBe(200);
  const c = await caso(velho);
  expect(c.situacao).toBe("visitou");
  expect(c.visitas).toBe(1);
  expect(c.corretor_id).toBe(world.roster.a[0]);
  // "novo" needs no broker and has no due day
  const novo = await comando("gerencia", velho2, "conferir", { situacao: "novo" });
  expect(novo.status, novo.text.slice(0, 300)).toBe(200);
  const n = await caso(velho2);
  expect(n.situacao).toBe("novo");
  expect(n.volta_em).toBeNull();
  // from conferir, closing needs no broker either
  const [terceiro] = await casosNovos(1, 2, "conferir-encerra");
  const enc = await comando("gerencia", terceiro, "encerrar", { motivo: "cliente comprou em outro lugar" });
  expect(enc.status, enc.text.slice(0, 300)).toBe(200);
  expect((await caso(terceiro)).situacao).toBe("encerrado");
});

test("papeis: dono faz tudo, admin so le, membro comum e corretor nao tem nada (tela e API)", async ({ browser }, info) => {
  test.setTimeout(420_000);
  const [id] = await casosNovos(1, 0, "papeis");
  // owner does both roles' steps
  expect((await comando("dono", id, "designar", { corretor_id: world.roster.a[0] })).status).toBe(200);
  await vencerHoje(id);
  expect((await comando("dono", id, "marcar_visita", { data: hojeSP(1) })).status).toBe(200);
  // admin only reads
  const lista = await bff("posvenda", "GET", `${PV}/`);
  expect(lista.status, lista.text.slice(0, 200)).toBe(200);
  expect((await bff("posvenda", "GET", `${PV}/${id}`)).status).toBe(200);
  const adm = await comando("posvenda", id, "anotar", { texto: "admin nao anota" });
  expect(adm.status).toBe(403);
  expect(adm.json?.code).toBe("papel_insuficiente");
  // an ordinary member and a broker's login get 404 on everything of this module
  for (const quem of ["corretor", "documentos2"].filter((q) => world.people[q])) {
    expect((await bff(quem, "GET", `${PV}/`)).status, `${quem} lista`).toBe(404);
    expect((await bff(quem, "GET", `${PV}/${id}`)).status, `${quem} caso`).toBe(404);
    expect((await comando(quem, id, "anotar", { texto: "x" }, 1)).status, `${quem} comando`).toBe(404);
  }
  expect((await bff(null, "GET", `${PV}/`)).status, "sem credencial").toBe(401);
  // the screen: a broker sees the calm sentence, never the list
  const { comoPessoa } = await import("../support/pessoas");
  const corr = await comoPessoa(browser, info, "corretor");
  await corr.page.goto("/leads");
  await expect(corr.page.getByTestId("sem-acesso")).toBeVisible({ timeout: 20_000 });
  await corr.ctx.close();
});

test("outra organizacao licenciada: nunca ve nem toca os casos da A (no proprio social-wiring)", async () => {
  test.setTimeout(420_000);
  const orgB = world.orgs.b;
  const donoB = world.people.outra_org;
  const base = "/api/assistant/pre-venda";
  const g = await swDirect("b", donoB.id, orgB, "GET", `${base}/configuracao`);
  expect(g.status, g.text.slice(0, 200)).toBe(200);
  const put = await swDirect("b", donoB.id, orgB, "PUT", `${base}/configuracao`, { versao_base: g.json.data.versao ?? 0, conteudo: ligado() });
  expect(put.status, put.text.slice(0, 300)).toBe(200);
  const eq = await swDirect("b", donoB.id, orgB, "PUT", `${base}/equipe/${world.people.gerencia_b.id}`, { papeis: ["gerencia"] });
  expect(eq.status, eq.text.slice(0, 300)).toBe(200);
  const leadB = await inserirLead({ org: orgB, nome: "Lead da outra organizacao", codigo: "OB0002" });
  const casoB = await casoDoLead(orgB, leadB.id);
  expect(casoB, "a org B tem o seu caso").toBeTruthy();

  const [casoA] = await casosNovos(1, 0, "isolamento");
  const todosA = (await db(`pre_venda_casos?org_id=eq.${world.orgs.a}&select=caso_id&limit=500`)).map((r) => r.caso_id);
  const listaB = await swDirect("b", world.people.gerencia_b.id, orgB, "GET", `${base}/?aba=todos&limit=100`);
  expect(listaB.status, listaB.text.slice(0, 300)).toBe(200);
  const vistos = uuidsIn(listaB.json);
  expect(vistos.has(casoB!), "a org B ve o proprio caso").toBe(true);
  for (const a of todosA) expect(vistos.has(a), `caso ${a} da org A visivel na org B`).toBe(false);
  expect((await swDirect("b", world.people.gerencia_b.id, orgB, "GET", `${base}/${casoA}`)).status, "ficha de caso da A na B").toBe(404);
  const escrita = await swDirect("b", world.people.gerencia_b.id, orgB, "POST", `${base}/${casoA}/comandos/anotar`, { expected_version: 1, texto: "invasao" });
  expect(escrita.status, "comando em caso da A pela B").toBe(404);
  // a token of org A with an assertion for org B (and the reverse) is refused
  expect((await swDirect("a", world.people.gerencia_b.id, orgB, "GET", `${base}/`)).status).toBe(403);
  expect((await swDirect("b", world.people.gerencia.id, world.orgs.a, "GET", `${base}/`)).status).toBe(403);
  // and the A case is unchanged (no note landed)
  expect((await eventosDo(casoA)).map((e) => e.event_type)).not.toContain("anotado");
});

test("duas pessoas no mesmo lead: a segunda, com a versao velha, recebe 409; a mesma chave repetida nao escreve de novo", async () => {
  test.setTimeout(420_000);
  const [id] = await casosNovos(1, 0, "concorrencia");
  const versao = (await bff("dono", "GET", `${PV}/${id}`)).json.data.versao;
  const a = await comando("coordenacao", id, "designar", { corretor_id: world.roster.a[0] }, versao);
  expect(a.status, a.text.slice(0, 300)).toBe(200);
  const b = await comando("dono", id, "designar", { corretor_id: world.roster.a[1] }, versao);
  expect(b.status).toBe(409);
  expect(b.json?.code).toBe("versao_desatualizada");
  expect((await caso(id)).corretor_id, "a primeira escolha vale").toBe(world.roster.a[0]);
  // the same click twice (same Idempotency-Key, same body) writes once
  const atual = (await bff("gerencia", "GET", `${PV}/${id}`)).json.data.versao;
  const chave = randomUUID();
  const corpo = { expected_version: atual, texto: "anotacao unica" };
  const antes = (await eventosDo(id)).length;
  const um = await bff("gerencia", "POST", `${PV}/${id}/comandos/anotar`, corpo, { "Idempotency-Key": chave });
  const dois = await bff("gerencia", "POST", `${PV}/${id}/comandos/anotar`, corpo, { "Idempotency-Key": chave });
  expect(um.status).toBe(200);
  expect(dois.status).toBe(200);
  expect((await eventosDo(id)).length - antes, "eventos escritos por duas chamadas iguais").toBe(1);
});
