/**
 * NegociacaoEstruturadaPanel.test.tsx — the four states, the saldo indicator,
 * and the dividir-saldo 400 path.
 *
 * Follows the established mock-the-hook pattern (`pages/Permutas.test.tsx`):
 * `@/hooks/useNegociacaoEstruturada` and `@/hooks/usePermutas` are mocked
 * directly, so no QueryClientProvider is needed and the real
 * `@noctusai/seed/components/ui/table` import is exercised unmocked, same as
 * `pages/Certidoes.test.tsx`.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

afterEach(async () => {
  (await import("@testing-library/react")).cleanup();
});

vi.mock("sonner", () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}));

// The real `Select` is a Radix popover (pointer-capture + portal) that jsdom
// does not model faithfully — same mock convention `ContratosPanel.test.tsx`
// uses: every `SelectItem` renders inline (no open/close step) so a click
// reaches `onValueChange` directly.
vi.mock("@/components/ui/select", async () => {
  const React = await import("react");
  const Ctx = React.createContext<{ onValueChange?: (v: string) => void }>({});
  return {
    Select: ({ value, onValueChange, children }: any) =>
      React.createElement(
        Ctx.Provider,
        { value: { onValueChange } },
        React.createElement("div", { "data-value": value }, children),
      ),
    SelectTrigger: ({ children, ...rest }: any) =>
      React.createElement("div", { role: "combobox", ...rest }, children),
    SelectValue: () => null,
    SelectContent: ({ children }: any) => React.createElement("div", null, children),
    SelectItem: ({ value, children }: any) => {
      const ctx = React.useContext(Ctx);
      return React.createElement(
        "button",
        { type: "button", onClick: () => ctx.onValueChange?.(value) },
        children,
      );
    },
  };
});

const mockUseNegociacaoEstruturada = vi.fn();
const mockCreateParcela = vi.fn();
const mockUpdateParcela = vi.fn();
const mockDeleteParcela = vi.fn();
const mockDividirSaldo = vi.fn();
const mockReordenarParcelas = vi.fn();
const mockSelecionarFavorecido = vi.fn();
const mockDeleteFavorecido = vi.fn();
const mockCreateIntermediario = vi.fn();
const mockUpdateIntermediario = vi.fn();
const mockDeleteIntermediario = vi.fn();
const mockPosseMutation = vi.fn();
const mockAtualizarTermos = vi.fn();

vi.mock("@/hooks/useNegociacaoEstruturada", async () => {
  const actual = await vi.importActual<
    typeof import("@/hooks/useNegociacaoEstruturada")
  >("@/hooks/useNegociacaoEstruturada");
  return {
    ...actual,
    useNegociacaoEstruturada: mockUseNegociacaoEstruturada,
    useCreateParcela: () => ({ mutate: mockCreateParcela, isPending: false }),
    useUpdateParcela: () => ({ mutate: mockUpdateParcela, isPending: false }),
    useDeleteParcela: () => ({ mutate: mockDeleteParcela, isPending: false }),
    useDividirSaldo: () => ({ mutate: mockDividirSaldo, isPending: false }),
    useReordenarParcelas: () => ({ mutate: mockReordenarParcelas, isPending: false }),
    useSelecionarFavorecidoRegistro: () => ({
      mutate: mockSelecionarFavorecido,
      isPending: false,
    }),
    useDeleteFavorecido: () => ({
      mutate: mockDeleteFavorecido,
      isPending: false,
    }),
    useCreateIntermediario: () => ({
      mutate: mockCreateIntermediario,
      isPending: false,
    }),
    useUpdateIntermediario: () => ({
      mutate: mockUpdateIntermediario,
      isPending: false,
    }),
    useDeleteIntermediario: () => ({
      mutate: mockDeleteIntermediario,
      isPending: false,
    }),
    useNegociacaoPosseMutation: () => ({
      mutate: mockPosseMutation,
      isPending: false,
    }),
    useAtualizarTermos: () => ({
      mutate: mockAtualizarTermos,
      isPending: false,
    }),
  };
});

// The deal-closing card (migration negocio_fechamento) reads its own query —
// its behaviour is `negociacao/NegocioFechamentoCard.test.tsx`'s; here it only
// has to mount without a QueryClientProvider.
vi.mock("@/hooks/useNegocioFechamento", () => ({
  useNegocioEstado: () => ({ data: undefined, isPending: true, isError: false, refetch: vi.fn() }),
  useConfirmarSinal: () => ({ mutate: vi.fn(), isPending: false }),
  useEstornarSinal: () => ({ mutate: vi.fn(), isPending: false }),
  useDistratar: () => ({ mutate: vi.fn(), isPending: false }),
}));

// The Favorecidos subtab's registry combobox + the shared create dialog read
// the org registry (`useFavorecidosRegistro`) — mocked like every other hook.
const mockUseFavorecidosRegistro = vi.fn();
const mockCreateFavorecidoRegistro = vi.fn();
vi.mock("@/hooks/useFavorecidosRegistro", async () => {
  const actual = await vi.importActual<
    typeof import("@/hooks/useFavorecidosRegistro")
  >("@/hooks/useFavorecidosRegistro");
  return {
    ...actual,
    useFavorecidos: mockUseFavorecidosRegistro,
    useFavorecido: () => ({ data: undefined, isPending: false, isError: false }),
    useCreateFavorecidoRegistro: () => ({
      mutate: mockCreateFavorecidoRegistro,
      isPending: false,
    }),
    useUpdateFavorecidoRegistro: () => ({ mutate: vi.fn(), isPending: false }),
  };
});

const mockUsePermutaAtivos = vi.fn();
vi.mock("@/hooks/usePermutas", async () => {
  const actual =
    await vi.importActual<typeof import("@/hooks/usePermutas")>(
      "@/hooks/usePermutas",
    );
  return {
    ...actual,
    usePermutaAtivos: mockUsePermutaAtivos,
  };
});

// Migration 171 (`sw-negociacao-extracao-contract.md` §F) — the conflict
// banner's own hooks, mocked the same way the panel's other queries are:
// no QueryClientProvider anywhere in this file.
const mockUseNegociacaoConflitos = vi.fn();
const mockResolverConflito = vi.fn();
vi.mock("@/hooks/useNegociacao", async () => {
  const actual =
    await vi.importActual<typeof import("@/hooks/useNegociacao")>(
      "@/hooks/useNegociacao",
    );
  return {
    ...actual,
    useNegociacaoConflitos: mockUseNegociacaoConflitos,
    useResolverNegociacaoConflito: () => ({
      mutate: mockResolverConflito,
      isPending: false,
    }),
  };
});

function query(over: Record<string, unknown> = {}) {
  return {
    data: undefined,
    isPending: false,
    isFetching: false,
    isError: false,
    error: null,
    refetch: vi.fn(),
    ...over,
  };
}

function termosVazios() {
  return {
    posse_prazo_dias: null,
    posse_marco: null,
    posse_marco_parcela_id: null,
    posse_data: null,
    permuta_posse_prazo_dias: null,
    permuta_posse_marco: null,
    permuta_posse_marco_parcela_id: null,
    permuta_obrigacoes_entrega: null,
    itens_integrantes: null,
    itens_integrantes_ausente_confirmado: false,
    ad_corpus: null,
    obrigacoes_vendedor: null,
    onus_quitacao: null,
    onus_prazo_dias: null,
    confissao_juros_am: null,
    confissao_garantia: null,
    corretagem_contratantes: null,
    corretagem_num_parcelas: null,
  };
}

function aggregate(over: Record<string, unknown> = {}) {
  return {
    atendimento_id: "at-1",
    valor_negociado: "850000.00",
    valor_negociado_origem: null,
    valor_negociado_documento_id: null,
    valor_negociado_em: null,
    valor_negociado_confirmado_por: null,
    valor_negociado_confirmado_em: null,
    a_distribuir: null,
    saldo_nao_alocado: "0.00",
    posse_data: null,
    posse_condicoes: null,
    permuta_ativo_id: null,
    parcelas: [],
    favorecidos: [],
    intermediarios: [],
    termos: termosVazios(),
    completude: { completo: true, faltando: [] },
    ...over,
  };
}

// Each section lives in its own subtab (only the active one is mounted), so a
// test names the subtab it exercises. Default = "parcelas", the first tab.
async function render(
  defaultSubtab:
    | "parcelas"
    | "favorecidos"
    | "intermediarios"
    | "posse"
    | "termos" = "parcelas",
  especificacoes: string[] | null = null,
) {
  const { render: rtlRender } = await import("@testing-library/react");
  const { default: NegociacaoEstruturadaPanel } = await import(
    "./NegociacaoEstruturadaPanel"
  );
  return rtlRender(
    <NegociacaoEstruturadaPanel
      clienteId="cli-1"
      defaultSubtab={defaultSubtab}
      especificacoes={especificacoes}
    />,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  mockUseNegociacaoEstruturada.mockReturnValue(query({ data: aggregate() }));
  mockUsePermutaAtivos.mockReturnValue(query({ data: [] }));
  mockUseFavorecidosRegistro.mockReturnValue(query({ data: { items: [] } }));
  mockUseNegociacaoConflitos.mockReturnValue(query({ data: [] }));
});

describe("os quatro estados", () => {
  it("mostra o esqueleto só antes do primeiro carregamento", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ isPending: true, isFetching: true, data: undefined }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-skeleton")).toBeTruthy();
  });

  it("distingue erro de vazio", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ isError: true, error: { message: "boom" }, data: undefined }),
    );
    const { getByTestId, getByText } = await render();
    expect(getByTestId("negest-error")).toBeTruthy();
    expect(getByText(/Não foi possível carregar/)).toBeTruthy();
  });

  it("🔴 um refetch não desmonta o painel existente", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate(), isFetching: true }),
    );
    const { queryByTestId, getByTestId } = await render();
    expect(queryByTestId("negest-skeleton")).toBeNull();
    expect(getByTestId("negest-refreshing")).toBeTruthy();
    expect(getByTestId("negociacao-estruturada-panel")).toBeTruthy();
  });

  it("renderiza os dados quando a carga termina", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          parcelas: [
            {
              id: "p1",
              tipo: "sinal",
              valor: "50000.00",
              vencimento: "2026-10-01",
              evento: null,
              forma_pagamento: "PIX",
              favorecido_id: null,
              confissao_divida: false,
              ordem: 1,
              created_at: null,
              updated_at: null,
            },
          ],
        }),
      }),
    );
    const { getByText, getByTestId } = await render();
    expect(getByTestId("parcela-p1")).toBeTruthy();
    expect(getByText("Sinal")).toBeTruthy();
  });
});

describe("o indicador de saldo não alocado", () => {
  it("fica neutro quando o saldo é zero", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ saldo_nao_alocado: "0.00" }) }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-saldo").className).toContain("text-muted-foreground");
    expect(getByTestId("negest-saldo").className).not.toContain("text-destructive");
  });

  it("🔴 fica em destaque (vermelho) quando o saldo é diferente de zero", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ saldo_nao_alocado: "1250.50" }) }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-saldo").className).toContain("text-destructive");
  });

  it("trata `null` como zerado (nada ainda a alocar)", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ saldo_nao_alocado: null }) }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-saldo").className).not.toContain("text-destructive");
  });
});

describe("completude", () => {
  it("lista o que falta quando incompleto, traduzido para pt-BR", async () => {
    // 🔴 Real backend keys (`negociacao_estruturada_service._completude`),
    // not raw literals — the operator must never see `parcelas_nao_cobrem_
    // valor_negociado` printed verbatim. An UNRECOGNISED key still falls back
    // to itself (never silently dropped) — `rotuloNegociacaoFaltando`.
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          completude: {
            completo: false,
            faltando: ["valor_negociado", "posse", "chave_desconhecida"],
          },
        }),
      }),
    );
    const { getByText } = await render();
    expect(getByText("Valor negociado não informado")).toBeTruthy();
    expect(getByText("Termos de posse não preenchidos")).toBeTruthy();
    expect(getByText("chave_desconhecida")).toBeTruthy();
    expect(getByText("Pendente")).toBeTruthy();
  });

  it("não lista nada quando completo", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ completude: { completo: true, faltando: [] } }) }),
    );
    const { getByText, queryByRole } = await render();
    expect(getByText("Completo")).toBeTruthy();
    expect(queryByRole("list")).toBeNull();
  });
});

describe("dividir saldo — o caminho de erro 400", () => {
  it("🔴 o 400 do backend ('sem valor_negociado ou sem saldo') chega via toast E no diálogo", async () => {
    mockDividirSaldo.mockImplementation(
      (_payload: unknown, opts?: { onError?: (e: unknown) => void }) => {
        opts?.onError?.({
          message: "[400] Não há saldo não alocado para dividir.",
        });
      },
    );

    const { getByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-dividir-saldo-abrir"));
    fireEvent.click(getByTestId("negest-dividir-saldo-salvar"));

    expect(mockDividirSaldo).toHaveBeenCalled();
    const { toast } = await import("sonner");
    const call = (toast.error as unknown as { mock: { calls: unknown[][] } })
      .mock.calls[0];
    expect(String(call[0])).toContain("saldo não alocado para dividir");
    // 🔴 A toast alone can be missed (behind the dialog overlay, or timed
    // out by the time the operator looks back) — the dialog STAYS OPEN and
    // renders the same message inline.
    expect(getByTestId("negest-dividir-saldo-erro").textContent).toContain(
      "saldo não alocado para dividir",
    );
  });
});

describe("nova parcela — o 422 do backend é renderizado NO DIÁLOGO (não só toast)", () => {
  it("🔴 um 422 real (forma_pagamento > 50 chars) fica visível no diálogo, que permanece aberto", async () => {
    mockCreateParcela.mockImplementation(
      (_payload: unknown, opts?: { onError?: (e: unknown) => void }) => {
        opts?.onError?.({
          message:
            "[422] String should have at most 50 characters",
        });
      },
    );

    const { getByTestId, queryByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-parcela-nova"));
    fireEvent.change(getByTestId("parc-valor"), { target: { value: "1000" } });
    fireEvent.click(getByTestId("negest-parcela-salvar"));

    expect(mockCreateParcela).toHaveBeenCalledTimes(1);
    // The dialog is STILL OPEN (onSuccess never fires on a mutation error) —
    // this is the whole point: an operator watching only the dialog (no
    // devtools) must see why nothing happened, without it silently closing.
    expect(queryByTestId("negest-parcela-erro")).toBeTruthy();
    expect(getByTestId("negest-parcela-erro").textContent).toContain(
      "at most 50 characters",
    );
    const { toast } = await import("sonner");
    expect(toast.error).toHaveBeenCalled();
  });

  it("reopening the dialog for a new parcela clears a previous error", async () => {
    mockCreateParcela.mockImplementation(
      (_payload: unknown, opts?: { onError?: (e: unknown) => void }) => {
        opts?.onError?.({ message: "[422] erro qualquer" });
      },
    );
    const { getByTestId, queryByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-parcela-nova"));
    fireEvent.change(getByTestId("parc-valor"), { target: { value: "1000" } });
    fireEvent.click(getByTestId("negest-parcela-salvar"));
    expect(getByTestId("negest-parcela-erro")).toBeTruthy();

    // Close (Radix Dialog's onOpenChange(false) — simulated by re-clicking
    // "Nova parcela", which this component always treats as a fresh open).
    fireEvent.click(getByTestId("negest-parcela-nova"));
    expect(queryByTestId("negest-parcela-erro")).toBeNull();
  });

  it("🔴 forma_pagamento e evento carregam o mesmo cap do backend (max_length) — forma é prosa (2000, não 50)", async () => {
    const { getByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-parcela-nova"));

    expect(getByTestId("parc-forma")).toHaveProperty("maxLength", 2000);
    // evento: the free-text fallback ("Outro") carries the cap.
    fireEvent.click(
      (await import("@testing-library/react")).screen.getByText("Outro (texto livre)"),
    );
    expect(getByTestId("parc-evento-texto")).toHaveProperty("maxLength", 200);
  });

  it("🔴 uma recusa do servidor (ApiError 422, envelope pt-BR) aparece NO diálogo, com a frase do servidor", async () => {
    const { ApiError } = await import("@noctusai/lib");
    mockCreateParcela.mockImplementation(
      (_payload: unknown, opts?: { onError?: (e: unknown) => void }) => {
        opts?.onError?.(
          new ApiError(422, "forma_pagamento: Deve ter no máximo 2000 caracteres", {
            error: {
              code: "VALIDATION_ERROR",
              message: "forma_pagamento: Deve ter no máximo 2000 caracteres",
            },
          }),
        );
      },
    );
    const { getByTestId, getByRole } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-parcela-nova"));
    fireEvent.change(getByTestId("parc-valor"), { target: { value: "1000" } });
    fireEvent.click(getByTestId("negest-parcela-salvar"));

    const alerta = getByRole("alert");
    expect(alerta.textContent).toContain("forma_pagamento: Deve ter no máximo 2000 caracteres");
    expect(alerta.textContent).not.toContain("[422]");
  });
});

describe("nova parcela — fgts, permuta e corretagem", () => {
  it("🔴 'fgts' volta a ser oferecido numa parcela NOVA (migração 192)", async () => {
    const { getByTestId, getByRole } = await render();
    const { fireEvent, within } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-parcela-nova"));

    expect(within(getByRole("dialog")).queryByText("FGTS")).toBeTruthy();
  });

  it("🔴 uma parcela de tipo fgts não carrega mais aviso de bloqueio na tabela", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          parcelas: [
            {
              id: "pf1",
              tipo: "fgts",
              valor: "10000.00",
              vencimento: null,
              evento: null,
              forma_pagamento: null,
              favorecido_id: null,
              confissao_divida: false,
              dispara_corretagem: false,
              permuta_ativo_ids: [],
              ordem: 1,
              created_at: null,
              updated_at: null,
            },
          ],
        }),
      }),
    );
    const { queryByTestId, getByTestId } = await render();
    expect(getByTestId("parcela-pf1")).toBeTruthy();
    expect(queryByTestId("parcela-fgts-aviso-pf1")).toBeNull();
  });

  it("o multi-select de imóveis de permuta só aparece quando tipo = permuta", async () => {
    mockUsePermutaAtivos.mockReturnValue(
      query({
        data: [
          {
            id: "ativo-1",
            natureza: "permuta_imovel",
            imovel_codigo: "IM-01",
            codigo: null,
            corretor_id: null,
            proprietario_nome: null,
            proprietario_telefone: null,
            tipo_imovel: "Casa",
            cidade: "Sorocaba",
            bairro: null,
            uf: null,
            zona: null,
            valor: null,
            observacoes: null,
            status: "disponivel",
            origem: "manual",
            tem_embedding: false,
            tem_embedding_interesses: false,
            interesses: [],
          },
        ],
      }),
    );
    const { getByTestId, getByText, queryByTestId } = await render();
    const { fireEvent, within } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-parcela-nova"));
    expect(queryByTestId("parc-permuta-ativos")).toBeNull();

    fireEvent.click(getByText("Permuta"));
    const grupo = getByTestId("parc-permuta-ativos");
    expect(grupo).toBeTruthy();
    expect(within(grupo).getByText(/IM-01/)).toBeTruthy();
  });

  it("🔴 o payload de criação inclui dispara_corretagem e permuta_ativo_ids", async () => {
    mockUsePermutaAtivos.mockReturnValue(
      query({
        data: [
          {
            id: "ativo-1",
            natureza: "permuta_imovel",
            imovel_codigo: "IM-01",
            codigo: null,
            corretor_id: null,
            proprietario_nome: null,
            proprietario_telefone: null,
            tipo_imovel: "Casa",
            cidade: "Sorocaba",
            bairro: null,
            uf: null,
            zona: null,
            valor: null,
            observacoes: null,
            status: "disponivel",
            origem: "manual",
            tem_embedding: false,
            tem_embedding_interesses: false,
            interesses: [],
          },
        ],
      }),
    );
    const { getByTestId, getByText } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-parcela-nova"));
    fireEvent.change(getByTestId("parc-valor"), { target: { value: "1000" } });
    fireEvent.click(getByText("Permuta"));
    fireEvent.click(getByTestId("parc-permuta-ativo-ativo-1"));
    fireEvent.click(getByTestId("parc-dispara-corretagem"));
    fireEvent.click(getByTestId("negest-parcela-salvar"));

    expect(mockCreateParcela).toHaveBeenCalledTimes(1);
    const payload = mockCreateParcela.mock.calls[0][0];
    expect(payload.tipo).toBe("permuta");
    expect(payload.permuta_ativo_ids).toEqual(["ativo-1"]);
    expect(payload.dispara_corretagem).toBe(true);
  });
});

describe("diálogos de registro — reset ao trocar de alvo (edição -> novo)", () => {
  // 🔴 Found live 2026-09-22: creating "RENATA DIAS GONÇALVES" right after
  // editing "ONE CONSULTORIA IMOBILIÁRIA LTDA" must NEVER carry ONE's
  // address/e-mail onto Renata's row. These pin the three shapes the report
  // named: edit shows that record, a fresh "novo" after an edit starts
  // empty, and a second edit of a DIFFERENT record never shows the first
  // one's values.

  const UM = {
    id: "int-one",
    nome: "ONE CONSULTORIA IMOBILIARIA LTDA",
    creci: null,
    tipo: "percentual" as const,
    valor: "50",
    corretor_id: null,
    favorecido_id: null,
    pessoa_tipo: "pj" as const,
    documento: "11222333000181",
    email: "gilson@oneconsultoriaimobiliaria.com.br",
    endereco_cep: "06709015",
    endereco_logradouro: "Rodovia Raposo Tavares",
    endereco_numero: "km 22",
    endereco_complemento: null,
    endereco_bairro: "Parque Frondoso",
    endereco_cidade: "Cotia",
    endereco_uf: "SP",
    representante_nome: null,
    representante_cpf: null,
    representante_creci: null,
    representante_creci_regiao: null,
    created_at: null,
    updated_at: null,
  };
  const DOIS = {
    ...UM,
    id: "int-two",
    nome: "SEGUNDA CORRETORA EXEMPLO",
    documento: "22333444000199",
    email: "segunda@exemplo.test",
    endereco_cidade: "Barueri",
  };

  it("editar ONE mostra os valores de ONE", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ intermediarios: [UM] }) }),
    );
    const { getByLabelText } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByLabelText(/Editar ONE/));
    expect((document.getElementById("int-nome") as HTMLInputElement).value).toBe(UM.nome);
    expect((document.getElementById("int-email") as HTMLInputElement).value).toBe(UM.email);
    expect((document.getElementById("int-cidade") as HTMLInputElement).value).toBe(
      UM.endereco_cidade,
    );
  });

  it("o CRECI do representante (migração 285) aparece e é enviado ao salvar", async () => {
    const COM_REP = {
      ...UM,
      representante_nome: "Sócia Exemplo",
      representante_creci: "145830-F",
      representante_creci_regiao: "2ª região",
    };
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ intermediarios: [COM_REP] }) }),
    );
    const { getByLabelText, getByTestId } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByLabelText(/Editar ONE/));
    expect((document.getElementById("int-rep-creci") as HTMLInputElement).value).toBe(
      "145830-F",
    );
    fireEvent.change(document.getElementById("int-rep-creci-regiao") as HTMLInputElement, {
      target: { value: "2ª Região" },
    });
    fireEvent.click(getByTestId("negest-intermediario-salvar"));
    expect(mockUpdateIntermediario).toHaveBeenCalledWith(
      expect.objectContaining({
        patch: expect.objectContaining({
          representante_creci: "145830-F",
          representante_creci_regiao: "2ª Região",
        }),
      }),
      expect.anything(),
    );
  });

  it("🔴 abrir 'Novo intermediário' logo após editar ONE começa vazio", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ intermediarios: [UM] }) }),
    );
    mockUpdateIntermediario.mockImplementation(
      (_vars: unknown, opts?: { onSuccess?: () => void }) => opts?.onSuccess?.(),
    );
    const { getByLabelText, getByTestId } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByLabelText(/Editar ONE/));
    expect((document.getElementById("int-nome") as HTMLInputElement).value).toBe(UM.nome);
    fireEvent.click(getByTestId("negest-intermediario-salvar"));
    expect(mockUpdateIntermediario).toHaveBeenCalledTimes(1);

    fireEvent.click(getByTestId("negest-intermediario-novo"));
    expect((document.getElementById("int-nome") as HTMLInputElement).value).toBe("");
    expect((document.getElementById("int-email") as HTMLInputElement).value).toBe("");
    expect((document.getElementById("int-cidade") as HTMLInputElement).value).toBe("");
    expect((document.getElementById("int-cep") as HTMLInputElement).value).toBe("");
  });

  it("F89: 'Novo intermediário' shows representante fields once a CNPJ is typed (Pessoa automática)", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(query({ data: aggregate({ intermediarios: [] }) }));
    const { getByTestId, queryByTestId } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");
    fireEvent.click(getByTestId("negest-intermediario-novo"));
    expect(queryByTestId("int-representante")).toBeNull();
    fireEvent.change(document.getElementById("int-documento") as HTMLInputElement, {
      target: { value: "12345678000199" },
    });
    expect(queryByTestId("int-representante")).toBeTruthy();
  });

  it("🔴 editar DOIS logo após editar UM mostra os valores de DOIS, não de UM", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ intermediarios: [UM, DOIS] }) }),
    );
    const { getByLabelText } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByLabelText(/Editar ONE/));
    expect((document.getElementById("int-nome") as HTMLInputElement).value).toBe(UM.nome);
    fireEvent.click(getByLabelText(/Editar SEGUNDA/));
    expect((document.getElementById("int-nome") as HTMLInputElement).value).toBe(DOIS.nome);
    expect((document.getElementById("int-email") as HTMLInputElement).value).toBe(DOIS.email);
    expect((document.getElementById("int-cidade") as HTMLInputElement).value).toBe(
      DOIS.endereco_cidade,
    );
  });
});

describe("Valor (%) do intermediário — a base é o valor do imóvel, não a comissão", () => {
  it("🔴 o rótulo nomeia a base para não ser confundido com % da comissão", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ valor_negociado: "1450000.00" }) }),
    );
    const { getByTestId, getByText } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-intermediario-novo"));
    expect(getByText("Valor (%) — do valor do imóvel")).toBeTruthy();
  });

  it("🔴 mostra o valor calculado para o percentual digitado", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ valor_negociado: "1450000.00" }) }),
    );
    const { getByTestId, getByText } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-intermediario-novo"));
    fireEvent.change(document.getElementById("int-valor") as HTMLInputElement, {
      target: { value: "6" },
    });
    // 6% de R$ 1.450.000,00 = R$ 87.000,00 — the exact commission-vs-price
    // mismatch this fix exists to prevent (R$ 1.377.500,00 was what an
    // operator once got from reading this as "% of the commission").
    expect(getByText(/R\$\s*87\.000,00/)).toBeTruthy();
  });
});

describe("[sw-comissao-parceiro-sem-creci] natureza do intermediário — parceiro sem CRECI", () => {
  it("por padrão é 'intermediario' e mostra o campo CRECI (não papel)", async () => {
    const { getByTestId, getByLabelText, queryByLabelText } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-intermediario-novo"));
    expect(getByLabelText("CRECI")).toBeTruthy();
    expect(queryByLabelText("Papel/descrição (opcional)")).toBeNull();
  });

  it("🔴 trocar para 'parceiro sem CRECI' esconde o CRECI e mostra o papel", async () => {
    const { getByTestId, getByText, getByLabelText, queryByLabelText } =
      await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-intermediario-novo"));
    fireEvent.click(getByText("Parceiro sem CRECI (recebe parte da comissão)"));

    expect(queryByLabelText("CRECI")).toBeNull();
    expect(getByLabelText("Papel/descrição (opcional)")).toBeTruthy();
  });

  it("o payload de criação de um parceiro sem CRECI envia natureza + papel, creci null", async () => {
    const { getByTestId, getByText } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("negest-intermediario-novo"));
    fireEvent.click(getByText("Parceiro sem CRECI (recebe parte da comissão)"));
    fireEvent.change(document.getElementById("int-nome") as HTMLInputElement, {
      target: { value: "SBCM Parceiros Imobiliários LTDA" },
    });
    fireEvent.change(document.getElementById("int-papel") as HTMLInputElement, {
      target: { value: "indicação" },
    });
    fireEvent.click(getByTestId("negest-intermediario-salvar"));

    expect(mockCreateIntermediario).toHaveBeenCalledTimes(1);
    const payload = mockCreateIntermediario.mock.calls[0][0];
    expect(payload.natureza).toBe("parceiro_split");
    expect(payload.papel).toBe("indicação");
    expect(payload.creci).toBeNull();
  });

  it("editar um intermediário existente com natureza 'parceiro_split' mostra o papel salvo", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          intermediarios: [
            {
              id: "int-parceiro",
              nome: "SBCM Parceiros Imobiliários LTDA",
              creci: null,
              tipo: "percentual" as const,
              valor: "5",
              corretor_id: null,
              favorecido_id: null,
              natureza: "parceiro_split" as const,
              papel: "indicação",
              pessoa_tipo: "pj" as const,
              documento: "45646535000172",
              email: null,
              endereco_cep: null,
              endereco_logradouro: null,
              endereco_numero: null,
              endereco_complemento: null,
              endereco_bairro: null,
              endereco_cidade: null,
              endereco_uf: null,
              representante_nome: null,
              representante_cpf: null,
              representante_creci: null,
              representante_creci_regiao: null,
              created_at: null,
              updated_at: null,
            },
          ],
        }),
      }),
    );
    const { getByLabelText, queryByLabelText } = await render("intermediarios");
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByLabelText(/Editar SBCM/));
    expect((document.getElementById("int-papel") as HTMLInputElement).value).toBe(
      "indicação",
    );
    expect(queryByLabelText("CRECI")).toBeNull();
  });
});

describe("diálogo de parcela — reset ao trocar de alvo", () => {
  it("🔴 abrir 'Nova parcela' logo após editar uma parcela existente começa vazio", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          parcelas: [
            {
              id: "p1",
              tipo: "sinal",
              valor: "50000.00",
              vencimento: "2026-10-01",
              evento: "um evento qualquer",
              forma_pagamento: "PIX",
              favorecido_id: null,
              confissao_divida: false,
              dispara_corretagem: false,
              permuta_ativo_ids: [],
              ordem: 1,
              created_at: null,
              updated_at: null,
            },
          ],
        }),
      }),
    );
    mockUpdateParcela.mockImplementation(
      (_vars: unknown, opts?: { onSuccess?: () => void }) => opts?.onSuccess?.(),
    );
    const { getByLabelText, getByTestId, queryByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByLabelText("Editar parcela"));
    expect((getByTestId("parc-evento-texto") as HTMLInputElement).value).toBe("um evento qualquer");
    fireEvent.click(getByTestId("negest-parcela-salvar"));
    expect(mockUpdateParcela).toHaveBeenCalledTimes(1);

    fireEvent.click(getByTestId("negest-parcela-nova"));
    expect(queryByTestId("parc-evento-texto")).toBeNull();
    expect((getByTestId("parc-valor") as HTMLInputElement).value).toBe("");
  });
});

// ─── Migration 171 (`sw-negociacao-extracao-contract.md` §F) — valor
// negociado provenance, "a distribuir", conflitos, parcela valor=null and
// the H4 intermediária suggestion. ──────────────────────────────────────

function parcelaBase(over: Record<string, unknown> = {}) {
  return {
    id: "p1",
    tipo: "sinal",
    valor: "50000.00",
    vencimento: null,
    evento: null,
    forma_pagamento: null,
    favorecido_id: null,
    confissao_divida: false,
    dispara_corretagem: false,
    permuta_ativo_ids: [],
    ordem: 1,
    origem: null,
    documento_id: null,
    extraido_em: null,
    confirmado_por: null,
    confirmado_em: null,
    created_at: null,
    updated_at: null,
    ...over,
  };
}

describe("valor negociado — provenance e a distribuir", () => {
  it("mostra o valor negociado sem selo quando não há proveniência", async () => {
    const { queryByTestId, getByTestId } = await render();
    expect(getByTestId("negest-valor-negociado-valor").textContent).toContain("850.000,00");
    expect(queryByTestId("negest-valor-negociado-origem")).toBeNull();
  });

  it("🔴 marca como pendente um valor extraído ainda não confirmado", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ valor_negociado_origem: "extraido" }) }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-valor-negociado-origem").textContent).toMatch(/pendente/);
  });

  it("não marca pendente um valor extraído já confirmado", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          valor_negociado_origem: "extraido",
          valor_negociado_confirmado_em: "2026-09-25T00:00:00+00:00",
        }),
      }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-valor-negociado-origem").textContent).not.toMatch(/pendente/);
  });

  it("🔴 a linha 'a distribuir' só aparece quando o servidor a calcula", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ a_distribuir: "120000.00" }) }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-a-distribuir").textContent).toContain("120.000,00");
  });

  it("nenhuma linha 'a distribuir' quando o valor ainda não existe", async () => {
    const { queryByTestId } = await render();
    expect(queryByTestId("negest-a-distribuir")).toBeNull();
  });
});

describe("parcela — valor null (migration 171) e proveniência", () => {
  it("🔴 uma parcela extraída pendente de confirmação renderiza 'falta', não '—'", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          parcelas: [parcelaBase({ valor: null, origem: "extraido" })],
        }),
      }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("parcela-valor-p1").textContent).toMatch(/falta/);
  });

  it("badge de proveniência na parcela extraída", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          parcelas: [parcelaBase({ origem: "extraido" })],
        }),
      }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("parcela-origem-p1")).toBeTruthy();
  });

  it("sem badge numa parcela sem proveniência (legada)", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ parcelas: [parcelaBase({ origem: null })] }) }),
    );
    const { queryByTestId } = await render();
    expect(queryByTestId("parcela-origem-p1")).toBeNull();
  });
});

describe("favorecido — proveniência (H5)", () => {
  it("badge de proveniência num favorecido preenchido pela leitura do Quadro Resumo", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          favorecidos: [
            {
              id: "f1",
              nome: "Vendedor Ltda",
              cpf_cnpj: null,
              banco: "Itaú",
              agencia: "1234",
              conta: "56789-0",
              pix: null,
              origem: "extraido",
              documento_id: "doc-1",
              confirmado_em: null,
              created_at: null,
              updated_at: null,
            },
          ],
        }),
      }),
    );
    const { getByTestId } = await render("favorecidos");
    expect(getByTestId("favorecido-origem-f1")).toBeTruthy();
  });
});

describe("sugestão de parcela intermediária (H4)", () => {
  it("🔴 sugere a intermediária como valor − sinal − financiamento, nunca aplica sozinha", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          valor_negociado: "850000.00",
          parcelas: [
            parcelaBase({ id: "p-sinal", tipo: "sinal", valor: "50000.00" }),
            parcelaBase({ id: "p-fin", tipo: "financiamento", valor: "600000.00" }),
          ],
        }),
      }),
    );
    const { getByTestId } = await render();
    // Never applied without a click — no parcela intermediária exists yet.
    expect(mockCreateParcela).not.toHaveBeenCalled();
    expect(getByTestId("negest-sugestao-intermediaria").textContent).toContain("200.000,00");

    const { fireEvent } = await import("@testing-library/react");
    fireEvent.click(getByTestId("negest-sugestao-intermediaria-usar"));
    expect(mockCreateParcela).toHaveBeenCalledWith(
      { tipo: "intermediaria", valor: "200000.00" },
      expect.anything(),
    );
  });

  it("nenhuma sugestão quando já existe uma parcela intermediária", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          valor_negociado: "850000.00",
          parcelas: [parcelaBase({ id: "p-int", tipo: "intermediaria", valor: "200000.00" })],
        }),
      }),
    );
    const { queryByTestId } = await render();
    expect(queryByTestId("negest-sugestao-intermediaria")).toBeNull();
  });

  it("nenhuma sugestão sem valor negociado", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ valor_negociado: null, parcelas: [] }) }),
    );
    const { queryByTestId } = await render();
    expect(queryByTestId("negest-sugestao-intermediaria")).toBeNull();
  });
});

describe("conflitos (migration 171 atendimento_campo_conflitos)", () => {
  it("nenhum banner quando não há conflitos pendentes", async () => {
    mockUseNegociacaoConflitos.mockReturnValue(query({ data: [] }));
    const { queryByTestId } = await render();
    expect(queryByTestId("negest-conflitos")).toBeNull();
  });

  it("🔴 lista um conflito pendente e resolve via aceitar/rejeitar", async () => {
    mockUseNegociacaoConflitos.mockReturnValue(
      query({
        data: [
          {
            id: "c1",
            atendimento_id: "at-1",
            campo: "valor_negociado",
            valor_anterior: "800000.00",
            origem_anterior: "manual",
            valor_proposto: "850000.00",
            origem_proposto: "extraido",
            documento_id_proposto: "doc-1",
            status: "pendente",
            created_at: "2026-09-25T00:00:00+00:00",
          },
        ],
      }),
    );
    const { getByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");

    expect(getByTestId("negest-conflitos")).toBeTruthy();
    fireEvent.click(getByTestId("negest-conflito-c1-aceitar"));
    expect(mockResolverConflito).toHaveBeenCalledWith(
      { conflitoId: "c1", decisao: "aceitar" },
      expect.anything(),
    );
  });

  it("um conflito já decidido não aparece no banner", async () => {
    mockUseNegociacaoConflitos.mockReturnValue(
      query({
        data: [
          {
            id: "c1",
            atendimento_id: "at-1",
            campo: "valor_negociado",
            valor_anterior: "800000.00",
            origem_anterior: "manual",
            valor_proposto: "850000.00",
            origem_proposto: "extraido",
            documento_id_proposto: "doc-1",
            status: "aceito",
            created_at: "2026-09-25T00:00:00+00:00",
          },
        ],
      }),
    );
    const { queryByTestId } = await render();
    expect(queryByTestId("negest-conflitos")).toBeNull();
  });
});

// ─── Reordenar parcelas (migration 195, owner 2026-10-03) ─────────────────

describe("reordenar parcelas", () => {
  function comTres() {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          parcelas: [
            parcelaBase({ id: "p-fin", tipo: "financiamento", valor: "400000.00", ordem: 0 }),
            parcelaBase({ id: "p-int", tipo: "intermediaria", valor: "50000.00", ordem: 1 }),
            parcelaBase({ id: "p-sinal", tipo: "sinal", valor: "50000.00", ordem: 2 }),
          ],
        }),
      }),
    );
  }

  it("🔴 cada linha mostra o seu número de contrato ('Parcela NN'), na ordem", async () => {
    comTres();
    const { getByTestId } = await render();
    expect(getByTestId("parcela-numero-p-fin").textContent).toBe("Parcela 01");
    expect(getByTestId("parcela-numero-p-sinal").textContent).toBe("Parcela 03");
  });

  it("🔴 subir o sinal envia a ordem COMPLETA nova num único pedido", async () => {
    comTres();
    const { getByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");

    fireEvent.click(getByTestId("parcela-p-sinal-subir"));

    expect(mockReordenarParcelas).toHaveBeenCalledTimes(1);
    expect(mockReordenarParcelas.mock.calls[0][0]).toEqual(["p-fin", "p-sinal", "p-int"]);
  });

  it("a primeira não sobe e a última não desce", async () => {
    comTres();
    const { getByTestId } = await render();
    expect(getByTestId("parcela-p-fin-subir")).toHaveProperty("disabled", true);
    expect(getByTestId("parcela-p-sinal-descer")).toHaveProperty("disabled", true);
    expect(getByTestId("parcela-p-int-subir")).toHaveProperty("disabled", false);
  });

  it("uma recusa do servidor chega por toast com a frase do servidor", async () => {
    comTres();
    mockReordenarParcelas.mockImplementation(
      (_ids: unknown, opts?: { onError?: (e: unknown) => void }) => {
        opts?.onError?.({ body: { error: { message: "a nova ordem deve listar exatamente as parcelas atuais" } } });
      },
    );
    const { getByTestId } = await render();
    const { fireEvent } = await import("@testing-library/react");
    const { toast } = await import("sonner");

    fireEvent.click(getByTestId("parcela-p-int-descer"));

    expect(toast.error).toHaveBeenCalledWith("a nova ordem deve listar exatamente as parcelas atuais");
  });
});

describe("subtabs — uma seção por aba, sem rolagem entre seções", () => {
  const SECOES = {
    parcelas: "negest-parcelas",
    favorecidos: "negest-favorecidos",
    intermediarios: "negest-intermediarios",
    posse: "negest-posse",
  } as const;

  async function clicarAba(key: string) {
    const { default: userEvent } = await import("@testing-library/user-event");
    const { screen } = await import("@testing-library/react");
    await userEvent.setup().click(screen.getByTestId(`negest-subtab-${key}`));
  }

  it("abre na aba Parcelas e monta SÓ a seção ativa", async () => {
    const { queryByTestId, getByTestId } = await render();
    expect(getByTestId("negest-subtabs")).toBeTruthy();
    expect(getByTestId("negest-subtab-parcelas").getAttribute("data-state")).toBe("active");
    expect(queryByTestId(SECOES.parcelas)).toBeTruthy();
    expect(queryByTestId(SECOES.favorecidos)).toBeNull();
    expect(queryByTestId(SECOES.intermediarios)).toBeNull();
    expect(queryByTestId(SECOES.posse)).toBeNull();
  });

  it("trocar de aba mostra a outra seção e esconde a anterior", async () => {
    const { queryByTestId } = await render();
    await clicarAba("favorecidos");
    expect(queryByTestId(SECOES.favorecidos)).toBeTruthy();
    expect(queryByTestId(SECOES.parcelas)).toBeNull();
    await clicarAba("posse");
    expect(queryByTestId(SECOES.posse)).toBeTruthy();
    expect(queryByTestId(SECOES.favorecidos)).toBeNull();
  });

  it("🔴 a aba escolhida sobrevive a um refetch e a um re-render", async () => {
    const { queryByTestId, rerender } = await render();
    await clicarAba("intermediarios");
    expect(queryByTestId(SECOES.intermediarios)).toBeTruthy();

    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ valor_negociado: "900000.00" }), isFetching: true }),
    );
    const { default: Panel } = await import("./NegociacaoEstruturadaPanel");
    rerender(<Panel clienteId="cli-1" />);

    expect(queryByTestId(SECOES.intermediarios)).toBeTruthy();
    expect(queryByTestId(SECOES.parcelas)).toBeNull();
  });

  it("os rótulos das abas trazem a contagem", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          favorecidos: [
            {
              id: "f",
              nome: "X",
              cpf_cnpj: null,
              banco: null,
              agencia: null,
              conta: null,
              pix: null,
              origem: null,
              documento_id: null,
              confirmado_em: null,
              created_at: null,
              updated_at: null,
            },
          ],
        }),
      }),
    );
    const { getByTestId } = await render();
    expect(getByTestId("negest-subtab-favorecidos").textContent).toContain("(1)");
    expect(getByTestId("negest-subtab-intermediarios").textContent).toContain("(0)");
  });
});

describe("aba Favorecidos — seleção do cadastro (sem digitar à mão)", () => {
  const REG = [
    {
      id: "reg-1",
      nome: "Maria da Silva",
      tipo_pessoa: "PF",
      cpf_cnpj_mascarado: "***.456.789-**",
      banco: "Itaú",
      pix_tipo: "cpf",
      pix_mascarado: "***.456.789-**",
      ativo: true,
    },
    {
      id: "reg-2",
      nome: "Construtora Alfa Ltda",
      tipo_pessoa: "PJ",
      cpf_cnpj_mascarado: "**.***.***/0001-**",
      banco: "Bradesco",
      pix_tipo: null,
      pix_mascarado: null,
      ativo: true,
    },
  ];

  beforeEach(() => {
    mockUseFavorecidosRegistro.mockReturnValue(query({ data: { items: REG } }));
  });

  it("não há campos de digitação livre de dados bancários na aba", async () => {
    await render("favorecidos");
    expect(document.getElementById("fav-nome")).toBeNull();
    expect(document.getElementById("fav-doc")).toBeNull();
    expect(document.getElementById("fav-pix")).toBeNull();
  });

  it("🔴 escolhe do cadastro e envia favorecido_id (+ intermediario_id) para a seleção", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({
        data: aggregate({
          intermediarios: [
            {
              id: "int-1",
              nome: "Corretor Beta",
              creci: null,
              tipo: "percentual",
              valor: "5",
              corretor_id: null,
              favorecido_id: null,
              created_at: null,
              updated_at: null,
            },
          ],
        }),
      }),
    );
    const { default: userEvent } = await import("@testing-library/user-event");
    const { screen, fireEvent } = await import("@testing-library/react");
    await render("favorecidos");
    const user = userEvent.setup();

    expect(
      (screen.getByTestId("negest-favorecido-adicionar") as HTMLButtonElement).disabled,
    ).toBe(true);

    await user.click(screen.getByTestId("favorecido-combobox"));
    // masked document only in the options
    expect(screen.getByTestId("favorecido-opcao-reg-1").textContent).toContain("***.456.789-**");
    await user.click(screen.getByTestId("favorecido-opcao-reg-1"));
    expect(screen.getByTestId("favorecido-combobox").textContent).toContain("Maria da Silva");

    // intermediário link (optional) — the Select mock renders items inline
    fireEvent.click(screen.getByText("Corretor Beta"));
    await user.click(screen.getByTestId("negest-favorecido-adicionar"));

    expect(mockSelecionarFavorecido).toHaveBeenCalledTimes(1);
    expect(mockSelecionarFavorecido.mock.calls[0][0]).toEqual({
      atendimentoId: "at-1",
      favorecidoId: "reg-1",
      intermediarioId: "int-1",
    });
  });

  it("a busca filtra por nome, no cliente", async () => {
    const { default: userEvent } = await import("@testing-library/user-event");
    const { screen } = await import("@testing-library/react");
    await render("favorecidos");
    const user = userEvent.setup();
    await user.click(screen.getByTestId("favorecido-combobox"));
    await user.type(screen.getByTestId("favorecido-combobox-busca"), "alfa");
    expect(screen.queryByTestId("favorecido-opcao-reg-1")).toBeNull();
    expect(screen.getByTestId("favorecido-opcao-reg-2")).toBeTruthy();
    await user.clear(screen.getByTestId("favorecido-combobox-busca"));
    await user.type(screen.getByTestId("favorecido-combobox-busca"), "zzz");
    expect(screen.getByTestId("favorecido-combobox-vazio")).toBeTruthy();
  });

  it("🔴 'Novo favorecido' abre o diálogo de cadastro e seleciona o resultado", async () => {
    mockCreateFavorecidoRegistro.mockImplementation(
      (_p: unknown, opts?: { onSuccess?: (f: unknown) => void }) =>
        opts?.onSuccess?.({ ...REG[0], id: "reg-novo", nome: "Novo Pagador" }),
    );
    // the new record is in the (refetched) registry list
    mockUseFavorecidosRegistro.mockReturnValue(
      query({
        data: { items: [...REG, { ...REG[0], id: "reg-novo", nome: "Novo Pagador" }] },
      }),
    );
    const { default: userEvent } = await import("@testing-library/user-event");
    const { screen, fireEvent } = await import("@testing-library/react");
    await render("favorecidos");
    const user = userEvent.setup();

    await user.click(screen.getByTestId("favorecido-combobox"));
    await user.click(screen.getByTestId("favorecido-combobox-novo"));
    expect(screen.getByTestId("favorecido-dialog")).toBeTruthy();

    fireEvent.change(document.getElementById("favreg-nome") as HTMLInputElement, {
      target: { value: "Novo Pagador" },
    });
    await user.click(screen.getByTestId("favorecido-dialog-salvar"));

    expect(mockCreateFavorecidoRegistro).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("favorecido-combobox").textContent).toContain("Novo Pagador");
  });

  it("registro vazio: avisa e oferece o atalho", async () => {
    mockUseFavorecidosRegistro.mockReturnValue(query({ data: { items: [] } }));
    const { default: userEvent } = await import("@testing-library/user-event");
    const { screen } = await import("@testing-library/react");
    await render("favorecidos");
    await userEvent.setup().click(screen.getByTestId("favorecido-combobox"));
    expect(screen.getByTestId("favorecido-combobox-vazio").textContent).toContain(
      "Nenhum favorecido cadastrado",
    );
    expect(screen.getByTestId("favorecido-combobox-novo")).toBeTruthy();
  });

  it("estado de erro do cadastro tem retry", async () => {
    const refetch = vi.fn();
    mockUseFavorecidosRegistro.mockReturnValue(
      query({ data: undefined, isError: true, refetch }),
    );
    const { default: userEvent } = await import("@testing-library/user-event");
    const { screen } = await import("@testing-library/react");
    await render("favorecidos");
    const user = userEvent.setup();
    await user.click(screen.getByTestId("favorecido-combobox"));
    expect(screen.getByTestId("favorecido-combobox-erro")).toBeTruthy();
    await user.click(screen.getByText("Tentar novamente"));
    expect(refetch).toHaveBeenCalled();
  });

  it("esqueleto só antes do primeiro carregamento (isPending && !data)", async () => {
    mockUseFavorecidosRegistro.mockReturnValue(
      query({ data: undefined, isPending: true, isFetching: true }),
    );
    const { default: userEvent } = await import("@testing-library/user-event");
    const { screen } = await import("@testing-library/react");
    await render("favorecidos");
    await userEvent.setup().click(screen.getByTestId("favorecido-combobox"));
    expect(screen.getByTestId("favorecido-combobox-skeleton")).toBeTruthy();
  });
});

describe("§10 — subtabs scoped by the contract specifications", () => {
  const INTERMEDIARIO = {
    id: "int-x",
    nome: "CORRETORA X",
    creci: null,
    tipo: "percentual" as const,
    valor: "5",
    corretor_id: null,
    favorecido_id: null,
    pessoa_tipo: "pj" as const,
    documento: "11222333000181",
    email: null,
    endereco_cep: null,
    endereco_logradouro: null,
    endereco_numero: null,
    endereco_complemento: null,
    endereco_bairro: null,
    endereco_cidade: null,
    endereco_uf: null,
    representante_nome: null,
    representante_cpf: null,
    representante_creci: null,
    representante_creci_regiao: null,
    created_at: null,
    updated_at: null,
  };

  it("legacy (no stored specifications) scopes nothing — every subtab shows", async () => {
    const { getByTestId } = await render("parcelas", null);
    expect(getByTestId("negest-subtab-intermediarios")).toBeTruthy();
  });

  it("hides Intermediários when intermediação is not selected AND there are no rows", async () => {
    const { queryByTestId, getByTestId } = await render("parcelas", ["compra_venda", "a_vista"]);
    expect(queryByTestId("negest-subtab-intermediarios")).toBeNull();
    expect(getByTestId("negest-subtab-parcelas")).toBeTruthy();
    expect(getByTestId("negest-subtab-posse")).toBeTruthy();
  });

  it("shows Intermediários when intermediação is selected", async () => {
    const { getByTestId, queryByTestId } = await render("intermediarios", ["compra_venda", "intermediacao"]);
    expect(getByTestId("negest-subtab-intermediarios")).toBeTruthy();
    expect(queryByTestId("negest-fora-especificacoes")).toBeNull();
  });

  it("🔴 never hides data that exists — rows outside the selection show with a 'fora das especificações' note", async () => {
    mockUseNegociacaoEstruturada.mockReturnValue(
      query({ data: aggregate({ intermediarios: [INTERMEDIARIO] }) }),
    );
    const { getByTestId } = await render("intermediarios", ["compra_venda", "a_vista"]);
    expect(getByTestId("negest-subtab-intermediarios").textContent).toContain("(1)");
    expect(getByTestId("negest-fora-especificacoes").textContent).toContain("Intermediação (corretagem)");
  });

  it("a hidden default subtab falls back to Parcelas", async () => {
    const { getByTestId } = await render("intermediarios", ["compra_venda"]);
    expect(getByTestId("negest-subtab-parcelas").getAttribute("data-state")).toBe("active");
  });

  it("visibilidadeSubtab — the rule in isolation", async () => {
    const { visibilidadeSubtab } = await import("./NegociacaoEstruturadaPanel");
    expect(visibilidadeSubtab("intermediarios", null, 0)).toBe("visivel");
    expect(visibilidadeSubtab("intermediarios", ["compra_venda"], 0)).toBe("oculta");
    expect(visibilidadeSubtab("intermediarios", ["compra_venda"], 2)).toBe("fora");
    expect(visibilidadeSubtab("intermediarios", ["compra_venda", "intermediacao"], 0)).toBe("visivel");
    expect(visibilidadeSubtab("parcelas", ["compra_venda"], 0)).toBe("visivel");
  });
});
