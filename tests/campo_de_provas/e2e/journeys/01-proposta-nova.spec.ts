import { expect, test } from "@playwright/test";
import { leadParaProposta } from "../support/leads";
import { abrirPropostaDoLead, propostaRegistradaNoLead } from "../support/telas";
import { db, entrar, world } from "../support/world";

// Journey 1 -- a sale starts: the owner registers a new proposal through the real screens, from the client's lead (a proposal is
// born from a lead), then we look at what the database and the event history recorded (not only the screen).
test("dono registra uma proposta nova (a vista) e o banco guarda o caso e o evento", async ({ page }, info) => {
  const dono = await entrar(page, "dono");
  const corretor = world.people["corretor"];
  const comprador = `Comprador Invent ${info.project.name} ${Date.now() % 100000}`;

  const casoId = await leadParaProposta({ nome: comprador });
  await abrirPropostaDoLead(page, casoId, false);

  // passo 1 -- imovel
  await page.locator("#np-imovel-busca").fill("CP0003");
  await page.getByRole("button", { name: /CP0003/ }).click();

  // passo 2 -- comprador
  await page.locator("#np-comprador").fill(comprador);
  await page.getByRole("button", { name: "Continuar" }).click();

  // passo 3 -- pagamento a vista
  // the money field is a cents mask (bank-style): typing 25000000 reads R$ 250.000,00
  await page.locator("#np-pag-valor").fill("25000000");
  await page.getByText("À vista", { exact: true }).click();
  await page.getByRole("button", { name: "Continuar" }).click();

  // passo 4 -- conferir, corretor, registrar
  await expect(page.getByTestId("conferir")).toContainText(comprador);
  await expect(page.getByTestId("conferir")).toContainText("250.000");
  // cash with no sinal/entrada/FGTS typed: each row is there and says so; the balance at the deed is the whole value
  await expect(page.getByTestId("conferir")).toContainText("Sem sinal");
  await expect(page.getByTestId("conferir")).toContainText("Saldo na escritura");
  await page.getByText(corretor.nome, { exact: true }).click();
  await page.getByRole("button", { name: "Registrar proposta" }).click();

  const processoId = await propostaRegistradaNoLead(page, casoId);
  await page.goto(`/processos/${processoId}`);
  await expect(page.getByText(comprador).first()).toBeVisible();

  // o que o banco guardou
  const [indice] = await db(`processo_indice?processo_id=eq.${processoId}&select=*`);
  expect(indice, "linha do caso em processo_indice").toBeTruthy();
  expect(indice.org_id).toBe(dono.org);
  expect(indice.imovel_codigo).toBe("CP0003");
  expect(indice.corretor_user_id).toBe(corretor.id);

  // the event history: the case's stream carries the intent-named event, in the caller's org, with the chosen broker
  const eventos = await db(`es_events?stream_id=eq.${processoId}&select=event_type,org_id,version,data&order=version.asc`);
  expect(eventos.length, "evento(s) do caso no historico").toBeGreaterThan(0);
  expect(eventos.map((e) => e.event_type)).toContain("proposta_registrada");
  expect(eventos.every((e) => e.org_id === dono.org)).toBe(true);
  // the lead it came from is named IN the first event (one write)
  expect(eventos.find((e) => e.event_type === "proposta_registrada")!.data.caso_id).toBe(casoId);
});
