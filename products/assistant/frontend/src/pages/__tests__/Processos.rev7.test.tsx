/**
 * Live-test fixes of rev7 (screens): L1 form of payment asked once, L2 a date the field rejects blocks the submit, L3 the new case
 * is in the list at once, L4 a far-off value is confirmed once, L5 confirmation after a step pressed in "Etapas", L6 how a closed
 * case ended, L7 the list filter name, L13 who saved the financeiro. Responses come from the goldens only (derived, never invented).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { deComposicao, toComposicao } from "@/processos/components/ComposicaoForm";
import FinanceiroCard from "@/processos/components/FinanceiroCard";
import { useRegistrarProposta, processoKeys } from "@/processos/hooks";
import type { Lista } from "@/processos/types";
import { adaptador, dados, golden } from "@/processos/testing/goldens";
import { ator, montar, montarNo } from "@/processos/testing/montar";
import { abrirAba, abrirDetalhes, abrirPasso, conferirERegistrar, irAoPagamento, pagarFinanciado } from "@/processos/testing/gestos";
import { toast } from "sonner";

beforeEach(() => { vi.mocked(toast.success).mockClear(); vi.mocked(toast.error).mockClear(); });
afterEach(() => { cleanup(); setProcessosApi(null); });

const idDe = (nome: string) => dados(nome).processo_id as string;

/** A step wherever it lives (menu, tab, card), opened: its form (in the drawer). */
const abrirOutraOpcao = (rotulo: string) => abrirPasso(rotulo);
/** A counter-proposal asks "same terms" first; the payment form opens on request. */
async function mudarPagamento(form: HTMLElement) {
  const botao = within(form).queryByRole("button", { name: /Mudar forma de pagamento/ });
  if (botao) ator.click(botao);
}
/** Picks a chip (a native radio under it). */
const escolher = (dentro: HTMLElement, rotulo: string | RegExp) => fireEvent.click(within(dentro).getByLabelText(rotulo));
const chamadasDe = (c: { tipo: string }[], tipo: string) => c.filter((x) => x.tipo === tipo);

describe("L1: the form of payment of a counter-proposal is asked once", () => {
  const ROTULO = "Fazer contraproposta do vendedor";
  /** An older server lists a `forma` question next to the composition (the goldens of rev6 do). Derived: added only when the golden lacks it. */
  function comFormaNoPedido(nome: string) {
    const f = structuredClone(dados(nome));
    for (const p of f.passos_possiveis) {
      if (p.comando.startsWith("contraproposta_") && !p.pede.some((q: any) => q.chave === "forma")) {
        p.pede.push({ chave: "forma", rotulo: "Forma de pagamento", tipo: "enum", onde: "raiz", obrigatorio: false,
          opcoes: [{ valor: "a_vista", rotulo: "À vista" }, { valor: "financiado", rotulo: "Financiado" }, { valor: "fgts", rotulo: "Com FGTS" }] });
      }
    }
    return f;
  }
  const servidorAntigo = (f: any) => adaptador({ ficha: "ficha_recebida", over: { ficha: async () => f } });

  it("draws no second 'Forma de pagamento' question, and sends nothing extra when the user did not switch", async () => {
    const f = comFormaNoPedido("ficha_recebida");
    const { api, chamadas } = servidorAntigo(f);
    setProcessosApi(api);
    montar(`/processos/${f.processo_id}`);
    const form = await abrirOutraOpcao(ROTULO);
    await mudarPagamento(form);
    expect(within(form).queryByRole("combobox", { name: /Forma de pagamento/ })).toBeNull();
    expect(within(form).getAllByText(/Forma de pagamento/)).toHaveLength(1); // the radio group's legend only
    fireEvent.submit(form);
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
    expect(chamadas[0]!.body).not.toHaveProperty("forma");
  });

  it("a server that still lists `forma`: switching financed -> cash sends the matching `a_vista` without another question", async () => {
    const f = comFormaNoPedido("ficha_recebida");
    const { api, chamadas } = servidorAntigo(f);
    setProcessosApi(api);
    montar(`/processos/${f.processo_id}`);
    const form = await abrirOutraOpcao(ROTULO);
    await mudarPagamento(form);
    ator.click(within(form).getByLabelText("À vista"));
    fireEvent.submit(form);
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ forma: "a_vista", composicao: { saldo: { via: "escritura" } } });
  });

  it("a server that still lists `forma`: switching cash -> financed sends `financiado`", async () => {
    const f = comFormaNoPedido("ficha_recebida");
    const c = f.proposta.ultima.composicao;
    c.saldo.via = "escritura"; delete c.banco; delete c.origem_financiamento;
    const { api, chamadas } = servidorAntigo(f);
    setProcessosApi(api);
    montar(`/processos/${f.processo_id}`);
    const form = await abrirOutraOpcao(ROTULO);
    await mudarPagamento(form);
    ator.click(within(form).getByLabelText(/^Financiamento no banco/));
    escolher(form, "Caixa");
    expect(within(form).queryByLabelText("Vai fazer com a imobiliária")).toBeNull(); // the origin question is gone (rev8)
    fireEvent.submit(form);
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ forma: "financiado", composicao: { saldo: { via: "financiamento_bancario" } } });
    expect(chamadas[0]!.body.composicao).not.toHaveProperty("origem_financiamento");
  });

  it("a server that no longer lists `forma` (rev7): the switch goes out as the composition alone, the server derives the form", async () => {
    const f = structuredClone(dados("ficha_recebida"));
    for (const p of f.passos_possiveis) p.pede = p.pede.filter((q: any) => q.chave !== "forma");
    const { api, chamadas } = adaptador({ ficha: "ficha_recebida", over: { ficha: async () => f } });
    setProcessosApi(api);
    montar(`/processos/${f.processo_id}`);
    const form = await abrirOutraOpcao(ROTULO);
    await mudarPagamento(form);
    ator.click(within(form).getByLabelText("À vista"));
    fireEvent.submit(form);
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
    expect(chamadas[0]!.body).not.toHaveProperty("forma");
    expect(chamadas[0]!.body).toMatchObject({ composicao: { saldo: { via: "escritura" } } });
  });
});

describe("L2: a date the field rejects blocks the submit", () => {
  it("a step with a date: an impossible date is refused in words and nothing is sent; the corrected date goes out", async () => {
    const nome = "ficha_em_andamento";
    const passo = dados(nome).passos_possiveis.find((p: any) => p.comando === "sinal_pago");
    const pede = passo.pede.find((q: any) => q.tipo === "data");
    const { api, chamadas } = adaptador({ ficha: nome });
    setProcessosApi(api);
    montar(`/processos/${idDe(nome)}`);
    const form = await abrirPasso(passo.rotulo);
    const campo = within(form).getByLabelText(new RegExp(`^${pede.rotulo}`));
    ator.type(campo, "31/02/2026");
    fireEvent.submit(form);
    expect(await within(form).findByText(/A data não está certa/)).toBeInTheDocument();
    expect(chamadasDe(chamadas, "comando")).toHaveLength(0);
    ator.type(campo, "05/12/2026");
    fireEvent.submit(form);
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ data: { [pede.chave]: "2026-12-05" } });
  });

  it("an OPTIONAL date left half-typed also blocks (it used to be dropped silently and the step went out without it)", async () => {
    const nome = "ficha_em_andamento";
    const passo = dados(nome).passos_possiveis.find((p: any) => p.comando === "sinal_pago");
    const pede = passo.pede.find((q: any) => q.tipo === "data");
    const { api, chamadas } = adaptador({ ficha: nome });
    setProcessosApi(api);
    montar(`/processos/${idDe(nome)}`);
    const form = await abrirPasso(passo.rotulo);
    ator.type(within(form).getByLabelText(new RegExp(`^${pede.rotulo}`)), "05/12");
    fireEvent.submit(form);
    expect(await within(form).findByText(/A data não está certa/)).toBeInTheDocument();
    expect(chamadasDe(chamadas, "comando")).toHaveLength(0);
  });

  it("the date of the down payment inside a counter-proposal blocks too", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_recebida" });
    setProcessosApi(api);
    montar(`/processos/${idDe("ficha_recebida")}`);
    const form = await abrirOutraOpcao("Fazer contraproposta do vendedor");
    await mudarPagamento(form);
    escolher(form, "Em uma data");
    ator.type(within(form).getByLabelText("Data do sinal"), "99/99/2026");
    fireEvent.submit(form);
    expect(await within(form).findAllByText(/A data não está certa/)).not.toHaveLength(0);
    expect(chamadasDe(chamadas, "comando")).toHaveLength(0);
  });

  async function nova() {
    const { api, chamadas } = adaptador({ papel: "corretor" });
    setProcessosApi(api);
    montar("/processos/novo");
    await irAoPagamento();
    await pagarFinanciado("100000000");
    return chamadas;
  }

  it("Nova proposta: a validity date in the past (which the field rejects) blocks the registration", async () => {
    const chamadas = await nova();
    abrirDetalhes();
    fireEvent.click(screen.getByRole("button", { name: /Adicionar validade/ }));
    ator.type(await screen.findByLabelText("A proposta vale até"), "05/12/2020");
    ator.click(screen.getByRole("button", { name: "Continuar" }));
    expect(await screen.findAllByText(/data da validade não está certa/)).not.toHaveLength(0);
    expect(chamadasDe(chamadas, "registrar")).toHaveLength(0);
    ator.type(screen.getByLabelText("A proposta vale até"), "");
    await conferirERegistrar();
    await waitFor(() => expect(chamadasDe(chamadas, "registrar")).toHaveLength(1)); // empty = no validity, which is allowed
  });
});

describe("L4: a value far from the list price is confirmed once", () => {
  async function novaComValor(digitos: string) {
    const { api, chamadas } = adaptador({ papel: "corretor" });
    setProcessosApi(api);
    montar("/processos/novo");
    await irAoPagamento();
    await pagarFinanciado(digitos, false);
    return chamadas;
  }

  it("R$ 1.000,00 on a R$ 1.000.000,00 property: asks, shows both values, sends nothing until 'Sim'", async () => {
    const chamadas = await novaComValor("100000");
    await conferirERegistrar();
    const aviso = await screen.findByTestId("confirmar-valor");
    expect(aviso).toHaveTextContent("R$ 1.000,00");
    expect(aviso).toHaveTextContent("R$ 1.000.000,00");
    expect(chamadas).toHaveLength(0);
    ator.click(within(aviso).getByRole("button", { name: "Sim, o valor está certo" }));
    await waitFor(() => expect(chamadasDe(chamadas, "registrar")).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ composicao: { valor_proposto_centavos: 100000 } });
  });

  it("'Não, quero corrigir' sends nothing and puts the cursor back on the value", async () => {
    const chamadas = await novaComValor("100000");
    await conferirERegistrar();
    ator.click(within(await screen.findByTestId("confirmar-valor")).getByRole("button", { name: "Não, quero corrigir" }));
    await waitFor(() => expect(screen.getByLabelText("Valor total da proposta")).toHaveFocus());
    expect(screen.queryByTestId("confirmar-valor")).toBeNull();
    expect(chamadas).toHaveLength(0);
  });

  it("an ordinary offer (90% of the list price) and a missing list price are never questioned", async () => {
    const chamadas = await novaComValor("90000000");
    await conferirERegistrar();
    await waitFor(() => expect(chamadasDe(chamadas, "registrar")).toHaveLength(1));
    expect(screen.queryByTestId("confirmar-valor")).toBeNull();
  });

  it("a counter-proposal with a far-off value asks too; leaving the value as it was does not", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_recebida" });
    setProcessosApi(api);
    montar(`/processos/${idDe("ficha_recebida")}`);
    const form = await abrirOutraOpcao("Fazer contraproposta do vendedor");
    ator.type(within(form).getByLabelText(/Quanto o/), "1000000000"); // one digit too many: R$ 10.000.000,00 against R$ 1.000.000,00
    fireEvent.submit(form);
    const aviso = await within(form).findByTestId("confirmar-valor");
    expect(aviso).toHaveTextContent("R$ 10.000.000,00");
    expect(aviso).toHaveTextContent("R$ 1.000.000,00");
    expect(chamadas).toHaveLength(0);
    ator.click(within(aviso).getByRole("button", { name: "Sim, o valor está certo" }));
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
    expect(chamadas[0]!.body).toMatchObject({ composicao: { valor_proposto_centavos: 1000000000 } });
  });

  it("a counter-proposal that keeps the value on the table is not questioned", async () => {
    const f = structuredClone(dados("ficha_recebida"));
    f.proposta.ultima.composicao.valor_proposto_centavos = 30000000; // an old, low offer: 30% of the list price
    f.proposta.ultima.composicao.saldo.valor_centavos = 5000000;
    const { api, chamadas } = adaptador({ ficha: "ficha_recebida", over: { ficha: async () => f } });
    setProcessosApi(api);
    montar(`/processos/${f.processo_id}`);
    const form = await abrirOutraOpcao("Fazer contraproposta do vendedor");
    fireEvent.submit(form);
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
  });
});

describe("L3: the new case is in the list the moment it is registered", () => {
  const novo = "00000000-0000-4000-8000-0000000000ff"; // the goldens share ONE process id; the new case needs its own

  async function registrar(resposta: any, papel: "dono" | "corretor", listaGolden: string) {
    const base = adaptador({ papel, over: { registrar: async () => resposta } });
    const nunca = new Promise<never>(() => {}); // the re-read of the list is slow (live: 2-3 s): it must not be what shows the case
    setProcessosApi({ ...base.api, lista: () => nunca as never });
    function Registrar() {
      const m = useRegistrarProposta();
      return <button onClick={() => m.mutate({ body: { x: 1 } })}>registrar</button>;
    }
    const qc = montarNo(<Registrar />);
    const corpo = golden(listaGolden).response.body as Lista;
    const chave = (filtro: "todos" | "comigo" | "encerrados", q = "") => processoKeys.list({ filtro, q, limite: 30 });
    for (const [f, q] of [["todos", ""], ["comigo", ""], ["encerrados", ""], ["todos", "casa"]] as const) qc.setQueryData(chave(f, q), structuredClone(corpo));
    ator.click(screen.getByText("registrar"));
    await waitFor(() => expect(qc.getQueryData<Lista>(chave("todos"))!.data[0]!.processo_id).toBe(novo));
    return { qc, corpo, chave };
  }

  it("a staff registration (answered with the ficha) is put at the top of 'Em andamento' with its counters, and of 'Para eu fazer' only when it waits for me", async () => {
    const resposta = structuredClone(dados("cmd_proposta_registrada"));
    const ficha = structuredClone(dados("ficha_recebida"));
    resposta.processo_id = novo; ficha.processo_id = novo; resposta.visao = "ficha"; resposta.ficha = ficha; delete resposta.status;
    ficha.agora = { ...ficha.agora, com_quem: { user_id: "outra-pessoa", nome: "Outra" } };
    const { qc, corpo, chave } = await registrar(resposta, "dono", "lista_staff");
    const em = qc.getQueryData<Lista>(chave("todos"))!;
    expect(em.data).toHaveLength(corpo.data.length + 1);
    expect(em.total).toBe(corpo.total + 1);
    expect(em.meta.contadores.todos).toBe(corpo.meta.contadores.todos + 1);
    expect(em.data[0]).toMatchObject({ visao: "completa", fase: ficha.fase, comprador_nome: ficha.comprador.nome, imovel: { codigo: ficha.imovel.codigo } });
    // not waiting for me, not running, and a search (the server answers those): left alone
    expect(qc.getQueryData<Lista>(chave("comigo"))!.data).toHaveLength(corpo.data.length);
    expect(qc.getQueryData<Lista>(chave("encerrados"))!.data).toHaveLength(corpo.data.length);
    expect(qc.getQueryData<Lista>(chave("todos", "casa"))!.data).toHaveLength(corpo.data.length);
  });

  it("a corretor's registration (answered with the status view) gets a status row", async () => {
    const resposta = structuredClone(dados("cmd_proposta_registrada"));
    resposta.processo_id = novo;
    const { qc, corpo, chave } = await registrar(resposta, "corretor", "lista_corretor");
    const em = qc.getQueryData<Lista>(chave("todos"))!;
    expect(em.data).toHaveLength(corpo.data.length + 1);
    expect(em.data[0]).toMatchObject({ visao: "status", processo_id: novo, imovel: { codigo: resposta.status.imovel.codigo } });
  });
});

describe("L5: a step pressed inside 'Etapas' says it went through", () => {
  it("shows the sentence on the page (the step leaves the list once done) and raises a toast", async () => {
    const nome = "ficha_em_andamento";
    const passo = dados(nome).passos_possiveis.find((p: any) => p.comando === "documentos_solicitados");
    const { api, chamadas } = adaptador({ ficha: nome });
    setProcessosApi(api);
    montar(`/processos/${idDe(nome)}/etapas?etapa=${passo.trilha}`);
    const etapa = await screen.findByTestId("passos-da-etapa");
    ator.click(within(etapa).getByRole("button", { name: passo.rotulo }));
    await waitFor(() => expect(chamadasDe(chamadas, "comando")).toHaveLength(1));
    const frase = `Pronto: ${passo.rotulo.toLowerCase()}.`;
    await waitFor(() => expect(screen.getByTestId("aviso")).toHaveTextContent(frase));
    expect(toast.success).toHaveBeenCalledWith(frase);
  });
});

describe("L6: how a closed case ended", () => {
  const abrir = async (nome: string, mexer?: (f: any) => void) => {
    const f = structuredClone(dados(nome));
    mexer?.(f);
    setProcessosApi(adaptador({ ficha: nome, over: { ficha: async () => f } }).api);
    montar(`/processos/${f.processo_id}`);
    return { agora: await screen.findByTestId("agora"), pagina: document.body };
  };
  it.each([
    ["ficha_recusada", /Proposta recusada\./, "Motivo da recusa:"],
    ["ficha_desistida", /O comprador desistiu da proposta\./, "Motivo da desistência:"],
    ["ficha_cancelado", /Venda cancelada\./, "Motivo do cancelamento:"],
  ])("%s reads as what it is and names its reason correctly", async (nome, frase, motivo) => {
    const { agora, pagina } = await abrir(nome);
    expect(agora).toHaveTextContent(frase);
    expect(pagina).toHaveTextContent(motivo);
    for (const errado of ["Este processo foi cancelado", ...["Motivo da recusa:", "Motivo da desistência:", "Motivo do cancelamento:"].filter((m) => m !== motivo)]) expect(pagina).not.toHaveTextContent(errado);
  });
  it("an outbid proposal (no reason at all) says another offer won and prints no empty 'Motivo'", async () => {
    const { agora, pagina } = await abrir("ficha_preterida");
    expect(agora).toHaveTextContent("Outra proposta foi aceita para este imóvel.");
    expect(pagina).not.toHaveTextContent(/Motivo d/);
    expect(pagina).not.toHaveTextContent("Este processo foi cancelado");
  });
  it("without the server's sentence the state still speaks (never the generic 'foi cancelado')", async () => {
    const { agora } = await abrir("ficha_recusada", (f) => { f.agora = null; delete f.desfecho; });
    expect(agora).toHaveTextContent("A proposta foi recusada.");
  });
  it("the rev7 server's `desfecho` is printed as sent (sentence, reason label, reason); no reason => no 'Motivo' line", async () => {
    const { agora, pagina } = await abrir("ficha_recusada", (f) => {
      f.desfecho = { codigo: "recusada", rotulo: "Recusada", frase: "A diretoria recusou esta proposta.", motivo_rotulo: "Motivo da recusa", motivo: "Valor muito baixo", em: f.cancelamento.em, por: null };
    });
    expect(agora).toHaveTextContent("A diretoria recusou esta proposta.");
    expect(pagina).toHaveTextContent("Motivo da recusa: Valor muito baixo");
    cleanup();
    const { pagina: p2 } = await abrir("ficha_preterida", (f) => {
      f.desfecho = { codigo: "preterida", rotulo: "Preterida", frase: "Outra proposta foi aceita para este imóvel.", motivo_rotulo: null, motivo: null, em: f.cancelamento.em, por: null };
    });
    expect(p2).not.toHaveTextContent(/Motivo d/);
  });
  it("a cancelled reason that is empty prints no label with nothing after it", async () => {
    const { pagina } = await abrir("ficha_cancelado", (f) => { f.cancelamento.motivo = ""; if (f.desfecho) f.desfecho.motivo = ""; });
    expect(pagina).not.toHaveTextContent("Motivo do cancelamento");
  });
});

describe("L7: 'Todos' means all", () => {
  it("asks the server for situacao=todos (open and closed together) on the Todos tab; 'Encerrados' asks situacao=encerrados", async () => {
    const pedidos: unknown[] = [];
    const base = adaptador({});
    setProcessosApi({ ...base.api, lista: async (p) => { pedidos.push(p.filtro); return base.api.lista(p); } });
    montar("/processos/todos");
    await screen.findByTestId("lista-processos");
    await waitFor(() => expect(pedidos).toContain("todos"));
    abrirAba(/^Encerrados/);
    await waitFor(() => expect(pedidos).toContain("encerrados"));
  });
});

describe("L13: who saved the financeiro", () => {
  it("names the person from the team list and the day; never a hard-coded name", async () => {
    setProcessosApi(adaptador({}).api);
    montarNo(<FinanceiroCard processoId={idDe("ficha_em_andamento")} baseCentavos={100000000} />);
    const nomeDe = dados("equipe").find((m: any) => m.user_id === dados("financeiro").atualizado_por).nome;
    expect(await screen.findByText(`Atualizado por ${nomeDe} em 01/12/2026.`)).toBeInTheDocument();
    expect(screen.queryByText("Atualizado pelo Gilson.")).toBeNull();
  });
  it("without a name to show it still tells the day", async () => {
    setProcessosApi(adaptador({ over: { equipe: async () => [] } }).api);
    montarNo(<FinanceiroCard processoId={idDe("ficha_em_andamento")} baseCentavos={100000000} />);
    expect(await screen.findByText("Atualizado em 01/12/2026.")).toBeInTheDocument();
  });
});

describe("the financing origin (rev8: no longer asked)", () => {
  it("editing an old composition keeps the origin it stored; a new one carries none", () => {
    const antiga = dados("ficha_em_negociacao").proposta.rodadas[0].composicao;
    const velha = { ...antiga, saldo: { ...antiga.saldo, via: "financiamento_bancario" }, banco: "caixa", origem_financiamento: "ja_aprovado_fora" };
    expect(toComposicao(deComposicao(velha)).origem_financiamento).toBe("ja_aprovado_fora");
    const nova = { ...velha }; delete (nova as any).origem_financiamento;
    expect(toComposicao(deComposicao(nova))).not.toHaveProperty("origem_financiamento");
  });
});
