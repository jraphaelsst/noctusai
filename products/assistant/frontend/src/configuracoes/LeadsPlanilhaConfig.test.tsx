/** The owner's two settings tabs of the leads spreadsheet: what each switch sends, what really happens with the delivery, and the canais / atendentes with their spellings. */
import { afterEach, describe, expect, it } from "vitest";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

import { corpo, golden, recusa } from "@/leads/planilha/testing/goldens";
import { desmontar, montarPlanilha } from "@/leads/planilha/testing/montar";
import { ator, semCodigoCru, textoVisivel } from "@/processos/testing/montar";
import CadastrosLeadsConfig from "./CadastrosLeadsConfig";
import RelatoriosLeadsConfig from "./RelatoriosLeadsConfig";

afterEach(() => { cleanup(); desmontar(); });
const relatorios = (o: Parameters<typeof montarPlanilha>[1] = {}) => montarPlanilha("/", { ...o, tela: <RelatoriosLeadsConfig /> });
const cadastros = (o: Parameters<typeof montarPlanilha>[1] = {}) => montarPlanilha("/", { ...o, tela: <CadastrosLeadsConfig /> });

describe("Relatórios", () => {
  it("never shows a dry run or a missing e-mail service as if it were sending", async () => {
    relatorios({ nomes: { configuracao: "configuracao_gravada" } });
    expect(await screen.findByTestId("estado-whatsapp")).toHaveTextContent("Ainda em teste: ninguém recebe");
    expect(screen.getByTestId("estado-email")).toHaveTextContent("Ainda não funciona: nada é enviado");
    semCodigoCru(textoVisivel());
  });
  it("a switch sends only itself and shows the server's answer", async () => {
    const { gravados } = relatorios();
    const semana = await screen.findByRole("switch", { name: "Relatório da semana" });
    expect(semana).not.toBeChecked();
    ator.click(semana);
    await waitFor(() => expect(screen.getByRole("switch", { name: "Relatório da semana" })).toBeChecked());
    expect(gravados).toEqual([{ metodo: "salvarConfiguracao", args: [{ semanal_ativo: true }] }]);
  });
  it("a refused switch stays as it was and says why", async () => {
    relatorios({ over: { salvarConfiguracao: async () => { throw recusa("err_403_nao_dono"); } } });
    ator.click(await screen.findByRole("switch", { name: "Relatório do mês" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Você não tem permissão para esta ação.");
    expect(screen.getByRole("switch", { name: "Relatório do mês" })).not.toBeChecked();
  });
  it("the e-mail list is a draft until Salvar, and the server's refusal is on the field", async () => {
    const { gravados } = relatorios();
    const campo = await screen.findByLabelText("Novo e-mail");
    ator.type(campo, "sem-arroba");
    ator.click(screen.getByRole("button", { name: "Adicionar" }));
    expect(screen.getByText(/Este e-mail não parece certo/)).toBeInTheDocument();
    ator.type(campo, golden("configuracao_gravada").request.body.emails[0]);
    ator.click(screen.getByRole("button", { name: "Adicionar" }));
    expect(gravados).toHaveLength(0);
    ator.click(screen.getByRole("button", { name: "Salvar lista" }));
    await waitFor(() => expect(gravados).toEqual([{ metodo: "salvarConfiguracao", args: [{ emails: ["dono@example.com"] }] }]));
    await waitFor(() => expect(screen.getByRole("button", { name: "Salvar lista" })).toBeDisabled());
    cleanup();
    relatorios({ over: { salvarConfiguracao: async () => { throw recusa("err_email_invalido"); } } });
    ator.type(await screen.findByLabelText("Novo e-mail"), "a@b.co");
    ator.click(screen.getByRole("button", { name: "Adicionar" }));
    ator.click(screen.getByRole("button", { name: "Salvar lista" }));
    expect(await screen.findByText("E-mail inválido na lista.")).toBeInTheDocument();
    expect(screen.getByLabelText("Novo e-mail")).toHaveAttribute("aria-invalid", "true");
  });
});

describe("Canais e atendentes", () => {
  it("a spelling nobody recognised is given to someone: it leaves the list and shows under the name", async () => {
    const { gravados } = cadastros();
    const b = golden("apelido_de_atendente").request.body;
    const texto = corpo("atendentes").nao_reconhecidos[0].texto;
    ator.choose(await screen.findByLabelText(`Quem é ${texto}?`), b.item_id);
    const r = corpo("apelido_de_atendente");
    expect(await screen.findByTestId("aviso")).toHaveTextContent(`${r.leads_ligados} leads agora contam em ${r.data.nome}.`);
    expect(gravados).toEqual([{ metodo: "criarApelido", args: ["atendentes", texto, b.item_id] }]);
    expect(screen.queryByTestId("nao-reconhecidos-atendentes")).toBeNull();
    expect(within(screen.getByTestId("cadastro-atendentes")).getByText(/Também escrito/)).toBeInTheDocument();
  });
  it("a repeated name is refused on its field and what was typed stays", async () => {
    cadastros({ over: { criarItem: async () => { throw recusa("err_nome_repetido"); } } });
    const caixa = within(await screen.findByTestId("cadastro-atendentes"));
    ator.type(caixa.getByLabelText("Novo atendente"), "ana teste");
    ator.click(caixa.getByRole("button", { name: "Adicionar" }));
    expect(await caixa.findByText("Já existe um atendente com este nome.")).toBeInTheDocument();
    expect(caixa.getByLabelText("Novo atendente")).toHaveValue("ana teste");
  });
  it("switching one off keeps it on the screen, said as off", async () => {
    const r = corpo("atendente_desligado").data;
    const antes = corpo("atendentes").data.find((x: { id: string }) => x.id === r.id);
    const { gravados } = cadastros();
    ator.click(await screen.findByRole("switch", { name: `Em uso: ${antes.nome}` }));
    expect(await screen.findByText(`${r.nome} (desligado)`)).toBeInTheDocument();
    expect(gravados[0]).toEqual({ metodo: "editarItem", args: ["atendentes", r.id, { ativo: false }] });
  });
  it("renaming sends only the new name", async () => {
    const { gravados } = cadastros();
    ator.click(await screen.findByRole("button", { name: "Mudar o nome de Ana Teste" }));
    ator.type(await screen.findByLabelText("Nome"), "Ana Maria");
    ator.click(screen.getByRole("button", { name: "Salvar" }));
    await waitFor(() => expect(gravados).toEqual([{ metodo: "editarItem", args: ["atendentes", corpo("atendentes").data[0].id, { nome: "Ana Maria" }] }]));
  });
});
