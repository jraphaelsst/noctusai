/** VistaSaidaSection.test.tsx — owner only, three states (on asks first), the queue and its actions over the real hooks (only the API is faked). */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ get: vi.fn(), put: vi.fn(), post: vi.fn() }));
const papel = vi.hoisted(() => ({ role: "owner" }));
vi.mock("@/lib/api", () => ({ api }));
vi.mock("@noctusai/lib/design-system", () => ({ useEffectiveSSOContext: () => ({ org: papel }) }));

import { VistaSaidaSection } from "./VistaSaidaSection";
import { aplicarItem, type VistaSaidaItem, type VistaSaidaResumo } from "@/hooks/useVistaSaida";

const ZERO = { simulado: 0, na_fila: 0, tentando_de_novo: 0, enviado: 0, parado: 0, esperando_pessoa: 0, falhou: 0 };
const comparacao = (over: Partial<VistaSaidaResumo["comparacao"]> = {}): VistaSaidaResumo["comparacao"] => ({
  leads: 0, dias: 7, ultima_em: null, encontrados: 0, nao_encontrados: 0, duvidosos: 0, por_origem: {}, por_corretor: {}, imovel_igual: 0,
  imovel_diferente: 0, minutos_mediana: null, com_hora: 0, ...over,
});
const item = (over: Partial<VistaSaidaItem> = {}): VistaSaidaItem => ({
  id: "i1", tipo: "cliente", situacao: "esperando_pessoa", cliente_id: "c1", lead_id: null, nome: "Ana Souza", codigo_vista: "100",
  campos: [{ campo: "profissao", rotulo: "Profissão", valor: "Arquiteta", valor_vista: "Advogada", divergente: true }],
  tentativas: 1, criado_em: "2026-12-14T12:00:00Z", erro: "O Vista tem outro valor em Profissão.", decisao: "valor", verificacao: null, comparacao: null, ...over,
});
let resumo: VistaSaidaResumo;
let itens: VistaSaidaItem[];

function montar() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <VistaSaidaSection />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  papel.role = "owner";
  resumo = { modo: "desligada", alterado_em: null, contagem: { ...ZERO }, nao_enviadas: {}, aguardando_preparo: 0, parcial: false,
    corretor_padrao: "16", corretor_existente: "manter", comparacao: comparacao(),
    verificacoes: { criado: 0, ja_existia: 0, duvidoso: 0, falhou: 0, corretor_confirmado: 0, corretor_nao_confirmado: 0, corretor_mantido: 0, corretor_sem_padrao: 0 } };
  itens = [];
  api.get.mockImplementation(async (url: string) => (url.includes("/itens") ? { data: { itens } } : { data: resumo }));
  api.put.mockImplementation(async (_u: string, b: { modo: VistaSaidaResumo["modo"] }) => {
    resumo = { ...resumo, modo: b.modo };
    return { data: resumo };
  });
});
afterEach(cleanup);

describe("VistaSaidaSection", () => {
  it.each(["admin", "member"])("não aparece nem consulta nada para %s", (role) => {
    papel.role = role;
    const { container } = montar();
    expect(container.innerHTML).toBe("");
    expect(api.get).not.toHaveBeenCalled();
  });

  it("começa desligada e diz o que nunca é enviado", async () => {
    montar();
    expect(((await screen.findByTestId("vista-saida-modo-desligada")) as HTMLInputElement).checked).toBe(true);
    expect(screen.getByTestId("vista-saida").textContent).toContain("CPF, RG, documentos e dados financeiros nunca são enviados");
    expect(await screen.findByTestId("vista-saida-vazio")).toBeTruthy();
  });

  it("simulação grava na hora; ligar pergunta antes", async () => {
    montar();
    fireEvent.click(await screen.findByTestId("vista-saida-modo-simulacao"));
    await waitFor(() => expect((screen.getByTestId("vista-saida-modo-simulacao") as HTMLInputElement).checked).toBe(true));
    expect(api.put).toHaveBeenCalledWith("/api/vista-saida/modo", { modo: "simulacao" });
    fireEvent.click(screen.getByTestId("vista-saida-modo-ligada"));
    expect(api.put).toHaveBeenCalledTimes(1);
    fireEvent.click(await screen.findByTestId("vista-saida-confirmar"));
    await waitFor(() => expect(api.put).toHaveBeenLastCalledWith("/api/vista-saida/modo", { modo: "ligada" }));
  });

  it("mostra a recusa do servidor ao mudar o estado", async () => {
    api.put.mockRejectedValue({ body: { error: { message: "O envio ao Vista: exclusiva do proprietário da organização." } } });
    montar();
    fireEvent.click(await screen.findByTestId("vista-saida-modo-simulacao"));
    expect((await screen.findByTestId("vista-saida-erro-modo")).textContent).toContain("exclusiva do proprietário");
    expect((screen.getByTestId("vista-saida-modo-desligada") as HTMLInputElement).checked).toBe(true);
  });

  it("divergência: mostra os dois valores e a decisão atualiza o item sem esperar a lista", async () => {
    resumo = { ...resumo, modo: "ligada", contagem: { ...ZERO, esperando_pessoa: 1 } };
    itens = [item()];
    api.post.mockImplementation(async () => {
      itens = [item({ situacao: "na_fila", erro: null, decisao: null })];
      return { data: itens[0] };
    });
    montar();
    const linha = await screen.findByTestId("vista-saida-item-i1");
    expect(linha.textContent).toContain("aqui Arquiteta, no Vista Advogada");
    fireEvent.click(screen.getByText("Ficar com o do Vista"));
    await waitFor(() => expect(screen.getByTestId("vista-saida-item-i1").textContent).toContain("Na fila"));
    expect(api.post).toHaveBeenCalledWith("/api/vista-saida/itens/i1/decidir", { escolha: "manter_vista" });
  });

  it("falha: tenta de novo e mostra uma recusa no próprio item", async () => {
    resumo = { ...resumo, modo: "ligada", contagem: { ...ZERO, falhou: 1 } };
    itens = [item({ tipo: "lead", situacao: "falhou", decisao: null, erro: "O Vista recusou.", campos: [] })];
    api.post.mockRejectedValue({ body: { error: { message: "Este item mudou de situação. Atualize a tela." } } });
    montar();
    expect((await screen.findByTestId("vista-saida-item-i1")).textContent).toContain("O Vista recusou.");
    fireEvent.click(screen.getByText("Tentar de novo"));
    expect((await screen.findByRole("alert")).textContent).toContain("mudou de situação");
    expect(api.post).toHaveBeenCalledWith("/api/vista-saida/itens/i1/tentar-de-novo");
  });

  it("compara com o Vista mesmo desligada e mostra quem já criou o lead", async () => {
    itens = [
      item({
        tipo: "lead", situacao: "simulado", decisao: null, erro: null, campos: [],
        comparacao: { resultado: "encontrado", origem: "senseys", veiculo: "[Senseys] ONE1", codigo_vista: "500", corretores: ["59"], imovel: "ONE1",
          imovel_confere: true, minutos: -4, vista_data: "2026-12-21", em: "2026-12-21T12:00:00Z" },
      }),
    ];
    api.post.mockImplementation(async () => {
      resumo = { ...resumo, comparacao: comparacao({ leads: 20, encontrados: 14, nao_encontrados: 6, por_origem: { senseys: 14 }, por_corretor: { "59": 14 } }) };
      return { data: { comparados: 20, restantes: 3, erros: {} } };
    });
    montar();
    expect((await screen.findByTestId("vista-saida-item-i1")).textContent).toContain("Já está no Vista (cadastro 500), criado por Senseys, corretor 59, 4 min antes daqui.");
    fireEvent.click(screen.getByTestId("vista-saida-comparar"));
    await waitFor(() => expect(screen.getByTestId("vista-saida-comparacao").textContent).toContain("20 comparados, 14 no Vista, 6 fora do Vista"));
    expect(screen.getByRole("status").textContent).toContain("faltam 3");
    expect(api.post).toHaveBeenCalledWith("/api/vista-saida/comparacao", { dias: 7, limite: 20 });
    expect(api.put).not.toHaveBeenCalled();
  });

  it("mesmo telefone em outro nome: pergunta se é a mesma pessoa", async () => {
    itens = [item({ tipo: "lead", decisao: "cadastro", campos: [] })];
    api.post.mockResolvedValue({ data: item({ tipo: "lead", situacao: "na_fila", decisao: null, erro: null, campos: [] }) });
    montar();
    fireEvent.click(await screen.findByText("É a mesma pessoa"));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/vista-saida/itens/i1/decidir", { escolha: "mesma_pessoa" }));
    expect(screen.queryByText("Enviar o nosso valor")).toBeNull();
  });

  it("filtra por situação e explica em português por que algo não foi enviado", async () => {
    resumo = { ...resumo, modo: "ligada", nao_enviadas: { canal_alimenta_vista: 3 } };
    montar();
    fireEvent.click(await screen.findByTestId("vista-saida-filtro-falhou"));
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/vista-saida/itens?limit=50&situacao=falhou"));
    expect(screen.getByTestId("vista-saida-motivos").textContent).toContain("Lead de portal ou do site, que o Vista já recebe: 3");
  });

  it("erro de carregamento oferece tentar novamente", async () => {
    api.get.mockRejectedValue(new Error("fora"));
    montar();
    expect(await screen.findByTestId("vista-saida-erro")).toBeTruthy();
  });
});

describe("aplicarItem", () => {
  it("troca no lugar e tira da lista filtrada onde não cabe mais", () => {
    const novo = item({ situacao: "na_fila" });
    expect(aplicarItem([item()], novo, null)).toEqual([novo]);
    expect(aplicarItem([item()], novo, "esperando_pessoa")).toEqual([]);
    expect(aplicarItem(undefined, novo, null)).toBeUndefined();
  });
});
