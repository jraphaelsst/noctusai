/**
 * Data read off the documents (2026-12-11): the screen shows what the platform read, the team confirms or corrects it, and
 * "Gerar minuta" shows, in words, what the server still refuses. Every answer comes from the SW goldens (no hand-written response).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { Arquivos } from "@/processos/components/CasoSecoes";
import { DadosLidos } from "@/processos/components/caso/DadosLidos";
import { adaptador, dados, golden } from "@/processos/testing/goldens";
import { ator, montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";

describe("Dados lidos dos documentos", () => {
  it("mostra o que foi lido e confirma com a correção, sem apagar a leitura", async () => {
    const { api, chamadas } = adaptador({ over: { documentos: async () => dados("documentos_com_leitura") } as never });
    setProcessosApi(api);
    montarNo(<DadosLidos processoId={PID} />);
    const lido = dados<{ extracao_id: string; campos: { campo: string; valor_lido: string }[] }>("doc_extracao");
    const cpfLido = lido.campos.find((c) => c.campo === "cpf")!.valor_lido;
    const cpf = await screen.findByLabelText("CPF");
    expect(cpf).toHaveValue(cpfLido);
    expect(screen.getByLabelText("Nome completo")).toHaveValue(lido.campos.find((c) => c.campo === "nome_oficial")!.valor_lido);
    const pedido = golden("partes_dados_confirmar").request.body as { campos: Record<string, string> };
    ator.type(cpf, pedido.campos.cpf);
    expect(screen.getByText(`Lido no documento: ${cpfLido}`)).toBeInTheDocument();
    ator.click(screen.getByRole("button", { name: "Confirmar dados" }));
    await waitFor(() => expect(chamadas.some((c) => c.tipo === "dados")).toBe(true));
    const enviado = chamadas.find((c) => c.tipo === "dados")!;
    expect(enviado.evento).toBe("comprador");
    expect(enviado.body.extracao_id).toBe(lido.extracao_id);
    expect((enviado.body.campos as Record<string, string>).cpf).toBe(pedido.campos.cpf);
    expect((enviado.body.campos as Record<string, string>).nome_oficial).toBe(pedido.campos.nome_oficial);
    expect(await screen.findByText("Dados do comprador confirmados.")).toBeInTheDocument();
  });
});

describe("Gerar minuta", () => {
  it("mostra a lista do que falta, em palavras, e não cria versão", async () => {
    // the readiness is complete; the click is the one that meets the refusal (somebody changed the sale in between)
    const { api, chamadas } = adaptador({ ficha: "ficha_contrato__em_redacao", over: { prontidaoMinuta: async () => dados("minuta_prontidao_pronta") } as never });
    setProcessosApi(api);
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    const btn = await screen.findByRole("button", { name: "Gerar minuta" });
    await waitFor(() => expect(btn).toBeEnabled());
    ator.click(btn);
    const lista = await screen.findByTestId("minuta-faltando");
    const faltando = (golden("err_dados_faltando").response.body as { faltando: { rotulo: string }[] }).faltando;
    expect(faltando.length).toBeGreaterThan(0);
    for (const f of faltando) expect(lista).toHaveTextContent(f.rotulo);
    expect(chamadas.filter((c) => c.tipo === "gerar")).toHaveLength(1);
  });
});
