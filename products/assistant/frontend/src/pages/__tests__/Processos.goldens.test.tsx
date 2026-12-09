/**
 * The screens of Processos de venda rendered from the backend's REAL goldens (`processos/__goldens__`, written by the SW suite from
 * the real router). The loops run over the files, so a golden added tomorrow is covered tomorrow:
 *  - every `ficha_*`, `status_*`, `lista_*` renders without a crash and shows no raw code, "undefined", "NaN" or "[object";
 *  - every command the screen can send builds a body whose SHAPE equals the golden request (`cmd_*`);
 *  - every error golden reads as a plain sentence; every closed enum in the goldens has its words.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { abrirAba, abrirPasso, botoesDe } from "@/processos/testing/gestos";
import { mensagemDoErro } from "@/processos/errors";
import { Historico, LADO, PAPEL, QuemAcompanha, RESPOSTA, Arquivos } from "@/processos/components/CasoSecoes";
import FinanceiroCard from "@/processos/components/FinanceiroCard";
import { adaptador, dados, golden, nomes, recusa } from "@/processos/testing/goldens";
import { ator, montar, montarNo, semCodigoCru, textoVisivel } from "@/processos/testing/montar";
import { toast } from "sonner";

const forma = (v: unknown): unknown =>
  Array.isArray(v) ? (v.length ? [forma(v[0])] : []) : v && typeof v === "object"
    ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, forma((v as Record<string, unknown>)[k])])) : v === null ? "null" : typeof v;

beforeEach(() => { vi.mocked(toast.error).mockClear(); });
afterEach(() => { cleanup(); setProcessosApi(null); });

const fichas = nomes("ficha_");
const status = nomes("status_");

describe("goldens: every screen renders what the server sends", () => {
  it("found the goldens", () => {
    expect(fichas.length).toBeGreaterThan(40);
    expect(status.length).toBeGreaterThan(8);
  });

  it.each(fichas)("%s (dono): no crash, no raw code, every section opened", async (nome) => {
    const { api } = adaptador({ ficha: nome });
    setProcessosApi(api);
    montar(`/processos/${dados(nome).processo_id}`);
    await screen.findByTestId("agora");
    expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
    semCodigoCru(textoVisivel());
    expect(toast.error).not.toHaveBeenCalled();
  });

  it.each(status)("%s (corretor): no crash, no raw code", async (nome) => {
    const { api } = adaptador({ status: nome, papel: "corretor" });
    setProcessosApi(api);
    montar(`/processos/${dados(nome).processo_id}`);
    await screen.findByTestId("agora");
    semCodigoCru(textoVisivel());
  });

  it.each([["lista_staff", "dono"], ["lista_corretor", "corretor"]] as const)("%s renders every row", async (nome, papel) => {
    setProcessosApi(adaptador({ papel }).api);
    montar("/processos");
    const lista = await screen.findByTestId("lista-processos");
    expect(within(lista).getAllByRole("link")).toHaveLength(dados(nome).length);
    semCodigoCru(textoVisivel());
  });

  it("lista_encerrados is reached by the 'Encerrados' tab", async () => {
    setProcessosApi(adaptador({}).api);
    montar("/processos");
    await screen.findByTestId("lista-processos");
    abrirAba(/^Encerrados/);
    await waitFor(() => expect(within(screen.getByTestId("lista-processos")).getAllByRole("link")).toHaveLength(dados("lista_encerrados").length));
    semCodigoCru(textoVisivel());
  });

  it("every enumeration the goldens carry has its words", () => {
    for (const f of fichas) {
      for (const r of dados(f).proposta?.rodadas ?? []) {
        expect(LADO[r.lado], `lado ${r.lado} (${f})`).toBeTruthy();
        if (r.resposta) expect(RESPOSTA[r.resposta], `resposta ${r.resposta} (${f})`).toBeTruthy();
      }
    }
    for (const n of ["participantes", "equipe"]) for (const p of dados(n)) expect(PAPEL[p.papel], `papel ${p.papel} (${n})`).toBeTruthy();
    for (const p of dados("historico")) expect(PAPEL[p.ator.papel], `papel ${p.ator.papel}`).toBeTruthy();
    for (const p of dados("propostas")) expect(LADO[p.lado]).toBeTruthy();
  });

  it("the read-only pieces render from their goldens (historico, participantes, documentos, minuta, financeiro)", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_contrato__em_redacao" }).api);
    montarNo(<><Historico processoId="p" /><QuemAcompanha processoId="p" /><Arquivos processoId="p" etapaAtual="contrato" comContrato /><FinanceiroCard processoId="p" baseCentavos={100000000} /></>);
    expect(await screen.findByTestId("historico")).toBeInTheDocument();
    expect(await screen.findByTestId("versoes-contrato")).toHaveTextContent("contrato-v1.pdf");
    // the only file the golden lists is that contract version: shown under "Versões do contrato" only, never a second time among the files
    await waitFor(() => expect(screen.queryByTestId("lista-documentos")).toBeNull());
    expect(screen.getAllByText(/contrato-v1\.pdf/)).toHaveLength(1);
    await waitFor(() => expect(document.body.textContent).toMatch(/Comissão/i));
    semCodigoCru(textoVisivel());
  });

  it.each(nomes("err_"))("%s reads as a plain sentence", (nome) => {
    const g = golden(nome);
    const msg = mensagemDoErro(recusa(g.response.status, g.response.body));
    expect(msg.length).toBeGreaterThan(8);
    semCodigoCru(msg);
  });

  it("an org the module does not serve gets one calm screen on the list and on a case, with no toast", async () => {
    const g = golden("err_org_sem_processos");
    const nega = async () => { throw recusa(g.response.status, g.response.body); };
    setProcessosApi(adaptador({ over: { eu: nega, lista: nega, ficha: nega } }).api);
    montar("/processos");
    expect(await screen.findByText(g.response.body.detail.replace(/\.$/, ""), { exact: false })).toBeInTheDocument();
    expect(toast.error).not.toHaveBeenCalled();
  });
});

describe("goldens: the body the screen builds has the shape of the golden request", () => {
  const casos = new Map<string, { ficha: string; passo: any }>();
  // The request goldens were recorded on cases whose bank is a known one (no typed name). `ficha_banco_outro` prefills a typed bank
  // name, which the counter-offer RIGHTLY resends: it is checked on its own below, with the same strict equality.
  for (const f of fichas.filter((x) => x !== "ficha_banco_outro")) {
    for (const p of dados(f).passos_possiveis) {
      if (p.bloqueado || casos.has(p.comando)) continue;
      try { golden(`cmd_${p.comando}`); casos.set(p.comando, { ficha: f, passo: p }); } catch { /* no golden request for this command */ }
    }
  }

  it("covers the commands of the goldens", () => {
    expect(casos.size).toBeGreaterThan(30);
  });

  it.each([...casos.entries()])("%s", async (comando, { ficha, passo }) => {
    const { api, chamadas } = adaptador({ ficha });
    setProcessosApi(api);
    montar(`/processos/${dados(ficha).processo_id}`);
    await screen.findByTestId("agora");
    ator.click(botoesDe(passo.rotulo, { hidden: true })[0]!);
    const perguntas = passo.pede.filter((q: any) => q.padrao === undefined || q.padrao === null);
    const aberto = perguntas.length > 0 || passo.confirmar || passo.aviso_documentos || passo.tipo === "perigo" || comando === "proposta_aceita";
    if (aberto) {
      const form = await screen.findByRole("form", { name: passo.rotulo, hidden: true });
      // An optional question is answered only when the golden request answered it too (the goldens differ on optional fields).
      const pedido = golden(`cmd_${comando}`).request.body as Record<string, any>;
      const noPedido = (q: any) => (q.onde === "data" ? pedido.data?.[q.chave] : q.onde === "motivo" ? pedido.motivo : pedido[q.chave]) !== undefined;
      for (const q of perguntas) {
        if (!q.obrigatorio && !noPedido(q)) continue;
        // The form of payment is asked ONCE, inside the composition: a `forma` question next to it is never drawn (rev7 L1).
        if (q.chave === "forma" && passo.pede.some((o: any) => o.tipo === "composicao")) continue;
        const rotulo = new RegExp(`^${q.rotulo.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`);
        if (q.tipo === "composicao") continue; // prefilled from the last round
        const campo = within(form).getByLabelText(rotulo, { selector: "input,select,textarea" });
        if (q.tipo === "texto") ator.type(campo, "Texto de teste");
        else if (q.tipo === "data") ator.type(campo, "07/12/2026");
        else if (q.tipo === "valor") ator.type(campo, "1500000");
        else if (q.tipo === "inteiro") ator.type(campo, "3");
        else if (q.tipo === "enum") ator.choose(campo, q.opcoes[0].valor);
        else if (q.tipo === "instante") ator.type(campo, "2026-12-07T10:00");
      }
      fireEvent.submit(form);
    }
    await waitFor(() => expect(chamadas.filter((c) => c.tipo === "comando")).toHaveLength(1));
    const feito = golden(`cmd_${comando}`);
    expect(feito.request.path.endsWith(`/comandos/${comando}`)).toBe(true);
    // `forma` follows the composition and is sent only when the user switched financed <-> cash (covered in Processos.rev7.test.tsx).
    const { forma: _f, ...semForma } = feito.request.body as Record<string, unknown>;
    expect(forma(chamadas[0]!.body)).toEqual(forma(passo.pede.some((o: any) => o.tipo === "composicao") ? semForma : feito.request.body));
    expect(chamadas[0]!.evento).toBe(comando);
  });
});

describe("a counter-offer on an \"outro\" bank case", () => {
  const ROTULO = "Registrar contraproposta do comprador";
  const pedido = golden("cmd_contraproposta_do_comprador_registrada").request.body as Record<string, any>;

  it("resends the typed bank name that was prefilled, and the rest of the body keeps the shape of the golden request", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_banco_outro" });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_banco_outro").processo_id}`);
    await screen.findByTestId("agora");
    fireEvent.submit(await abrirPasso(ROTULO));
    await waitFor(() => expect(chamadas.filter((c) => c.tipo === "comando")).toHaveLength(1));
    const comp = (chamadas[0]!.body as any).composicao;
    expect(comp.banco).toBe("outro");
    expect(comp.banco_texto).toBe(dados("ficha_banco_outro").proposta.ultima.composicao.banco_texto);
    const { banco_texto: _t, ...semTexto } = comp;
    const { banco_texto: _g, ...pedidoSemTexto } = pedido.composicao;
    expect(forma(semTexto)).toEqual(forma(pedidoSemTexto));
  });

  it("switching to a known bank drops the typed name", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_banco_outro" });
    setProcessosApi(api);
    montar(`/processos/${dados("ficha_banco_outro").processo_id}`);
    await screen.findByTestId("agora");
    const form = await abrirPasso(ROTULO);
    fireEvent.click(within(form).getByRole("button", { name: "Mudar forma de pagamento" }));
    fireEvent.click(await within(form).findByLabelText("Caixa"));
    fireEvent.submit(form);
    await waitFor(() => expect(chamadas.filter((c) => c.tipo === "comando")).toHaveLength(1));
    const comp = (chamadas[0]!.body as any).composicao;
    expect(comp.banco).toBe("caixa");
    expect(comp).not.toHaveProperty("banco_texto");
    expect(forma(comp)).toEqual(forma(pedido.composicao));
  });
});
