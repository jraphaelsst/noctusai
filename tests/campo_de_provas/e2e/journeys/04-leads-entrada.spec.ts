import { expect, test } from "@playwright/test";
import { caso, casoDoLead, configurar, eventosDo, hojeSP, inserirLead, telefoneNovo } from "../support/leads";
import { db, world } from "../support/world";

// Lead module (pre_venda), journey 1 -- INTAKE: Meta leads become cases through the real intake cron (every minute), never through the screen.
// Contract: products/social-wiring/projects/pre-venda-CONTRACT.md § 7.

const ligado = (extra: object = {}) => ({
  ativo: true,
  entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), conferir_ate: hojeSP(-1), fontes: ["meta"], ...extra },
  motivos: [{ chave: "sem_interesse", rotulo: "Sem interesse" }, { chave: "nao_atende", rotulo: "Nao atende mais" }],
});

test("entrada: desligado nao faz nada; ligado abre conferir/novo; telefone repetido nao duplica; nada e enviado", async ({}, info) => {
  test.setTimeout(600_000);
  const org = world.orgs.a;
  const tag = info.project.name;

  // module OFF (no `ativo`): a lead arrives and nothing opens
  await configurar({ ativo: false, entrada: { ativo: true, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), fontes: ["meta"] } });
  const desligado = await inserirLead({ nome: `Lead modulo desligado ${tag}`, diasAtras: 0 });
  // an intake tick with the module off
  expect(await casoDoLead(org, desligado.id, 3_000), "caso aberto com o modulo desligado").toBeNull();
  // module ON but INTAKE off: another tick
  await configurar({ ativo: true, entrada: { ativo: false, desde: new Date(Date.now() - 3 * 86_400_000).toISOString(), fontes: ["meta"] } });
  const semEntrada = await inserirLead({ nome: `Lead entrada desligada ${tag}`, diasAtras: 0 });
  expect(await casoDoLead(org, semEntrada.id, 3_000), "caso aberto com a entrada desligada").toBeNull();
  expect(await casoDoLead(org, desligado.id, 1_000), "o lead do modulo desligado continua sem caso").toBeNull();

  // everything ON: an OLD lead (before conferir_ate) opens as conferir, a fresh one as novo
  await configurar(ligado());
  const velho = await inserirLead({ nome: `Lead antigo ${tag}`, diasAtras: 2 });
  const telefone = telefoneNovo();
  const novo = await inserirLead({ nome: `Lead novo ${tag}`, telefone });
  const repetido = await inserirLead({ nome: `Lead novo repetido ${tag}`, telefone });

  const casoVelho = await casoDoLead(org, velho.id);
  const casoNovo = await casoDoLead(org, novo.id);
  expect(casoVelho, "o lead antigo abriu caso").toBeTruthy();
  expect(casoNovo, "o lead novo abriu caso").toBeTruthy();
  expect((await caso(casoVelho!)).situacao).toBe("conferir");
  expect((await caso(casoNovo!)).situacao).toBe("novo");
  expect((await caso(casoVelho!)).volta_em, "conferir fica para hoje").toBe(hojeSP(0));

  // the same phone twice is ONE open case for the person
  const cliente = (await caso(casoNovo!)).cliente_id;
  await casoDoLead(org, repetido.id);
  const abertos = await db(`pre_venda_casos?org_id=eq.${org}&cliente_id=eq.${cliente}&terminal=eq.false&select=caso_id`);
  expect(abertos.length, "casos abertos da mesma pessoa").toBe(1);

  // the leads switched on after the fact are picked up once the switches are on (they were never lost)
  expect(await casoDoLead(org, desligado.id), "lead que chegou com o modulo desligado entra quando liga").toBeTruthy();

  // history: the case stream carries the intake event, in the right org; nothing in it says a message went out
  const ev = await eventosDo(casoNovo!);
  expect(ev.length).toBeGreaterThan(0);
  expect(ev.every((e) => e.org_id === org)).toBe(true);
  expect(ev.map((e) => e.event_type).join(",")).not.toMatch(/enviad|mensagem|whatsapp|email/i);
  console.log("eventos da entrada:", ev.map((e) => e.event_type));
});

test("entrada agendada: o cron do proprio app (a cada minuto) abre o caso, sem ninguem chamar a entrada", async ({}, info) => {
  test.setTimeout(240_000);
  const org = world.orgs.a;
  await configurar(ligado());
  const lead = await inserirLead({ nome: `Lead do agendador ${info.project.name}` });
  const id = await casoDoLead(org, lead.id, 150_000, true);
  expect(id, "o agendador (pre_venda_entrada, * * * * *) abriu o caso em ate 2,5 minutos").toBeTruthy();
  expect((await caso(id!)).situacao).toBe("novo");
});
