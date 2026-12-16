/**
 * ImovelDetalhes — CONTRACT § 5 section surface.
 *
 * Scoped to what this slice owns: header badges (true-only), the Vista
 * provenance markers (read-only mirror), and section-hidden-when-empty
 * for the new CONTRACT § 5 sections. Real formatters/labels come through
 * `importOriginal` on `@/hooks/useImoveis`; the cartório/documentos/team
 * hooks are mocked to keep the render fast and deterministic — those are
 * pre-existing features this slice does not touch.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

afterEach(async () => {
  (await import("@testing-library/react")).cleanup();
});

const mockUseImovel = vi.fn();
vi.mock("@/hooks/useImoveis", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/hooks/useImoveis")>();
  return {
    ...actual,
    useImovel: mockUseImovel,
  };
});

const mockUseSolicitacaoDoImovel = vi.fn();
const mockUseSolicitarCampanha = vi.fn();
vi.mock("@/hooks/useCampanhas", () => ({
  useSolicitacaoDoImovel: mockUseSolicitacaoDoImovel,
  useSolicitarCampanha: mockUseSolicitarCampanha,
}));

const mockUseImovelDados = vi.fn();
const mockUseImovelDadosMutation = vi.fn();
const mockUseEnderecoManualMutation = vi.fn(() => ({
  mutate: vi.fn(),
  isPending: false,
}));
const mockUseImovelDocumentoMutations = vi.fn();
const mockUseImovelDocumentos = vi.fn();
// `useImovelExtracaoPollingInvalidation` is real `useQueryClient()`, and
// this harness renders without a `QueryClientProvider` (same reason
// `useImovelContrato`'s mock below is inert) — a no-op stand-in here; its
// own behaviour is covered by `useImovelDados.extracaoPolling.test.tsx`.
const mockUseImovelExtracaoPollingInvalidation = vi.fn();
vi.mock("@/hooks/useImovelDados", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/hooks/useImovelDados")>();
  return {
    ...actual,
    useImovelDados: mockUseImovelDados,
    useImovelDadosMutation: mockUseImovelDadosMutation,
    useEnderecoManualMutation: mockUseEnderecoManualMutation,
    useImovelDocumentoMutations: mockUseImovelDocumentoMutations,
    useImovelDocumentos: mockUseImovelDocumentos,
    useImovelExtracaoPollingInvalidation: mockUseImovelExtracaoPollingInvalidation,
    // The conflicts card (migration 154) — inert here, same no-provider
    // reason as above; its behaviour lives in `ImovelConflitosCard.test.tsx`.
    useImovelConflitos: () => ({ data: [], isPending: false, isError: false, refetch: vi.fn() }),
    useDecidirImovelConflito: () => ({ mutate: vi.fn(), isPending: false, variables: undefined }),
  };
});

// `useRotulosDeAtos` (the conflicts card's act rótulos) is a real
// `useQueries()` — inert here for the same no-provider reason; its behaviour is
// covered by `useRotulosDeAtos.test.tsx`.
vi.mock("@/hooks/useMatriculaEstrutura", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/hooks/useMatriculaEstrutura")>();
  return { ...actual, useRotulosDeAtos: () => new Map<string, string>() };
});

const mockUseTeamMembers = vi.fn();
// The relationship cards fetch on their own (tested in their own files); stub
// them so this page's tests stay about the page.
vi.mock("@/components/imovel/ImovelDuplicatasSection", () => ({
  default: () => <div data-testid="mock-duplicatas-section" />,
}));
vi.mock("@/components/imovel/ImovelVinculoBanner", () => ({
  default: ({ vinculo }: { vinculo: { manual_codigo: string } }) => (
    <div data-testid="mock-vinculo-banner">{vinculo.manual_codigo}</div>
  ),
}));
vi.mock("@/components/imovel/ImovelInteressadosCard", () => ({
  ImovelInteressadosCard: () => null,
}));
vi.mock("@/components/imovel/ImovelProprietariosCard", () => ({
  ImovelProprietariosCard: () => null,
}));
vi.mock("@/components/chaveiro/ImovelChavesCard", () => ({
  ImovelChavesCard: ({ codigo }: { codigo: string }) => <div data-testid="mock-chaves-card">{codigo}</div>,
}));
vi.mock("@/components/imovel/ImovelHistoricoCard", () => ({
  ImovelHistoricoCard: () => <div data-testid="mock-historico" />,
}));
vi.mock("@/components/imovel/ImovelPostInstagramCard", () => ({
  ImovelPostInstagramCard: () => <div data-testid="mock-post-instagram-card" />,
}));
vi.mock("@/components/imovel/ImovelNotasCard", () => ({
  ImovelNotasCard: () => <div data-testid="mock-notas-card" />,
}));
vi.mock("@/components/imovel/ImovelSimilaresCard", () => ({
  ImovelSimilaresCard: () => null,
}));
vi.mock("@/components/imovel/ImovelVideoYoutubeCard", () => ({
  ImovelVideoYoutubeCard: () => <div data-testid="mock-video-youtube-card" />,
}));
vi.mock("@/hooks/useTeam", () => ({ useTeamMembers: mockUseTeamMembers }));

// The contract reads this page now mounts (`ImovelContratoContainer`,
// migrations 115/118). Mocked for the same reason the cartório hooks are:
// this harness renders without a QueryClientProvider, so a real `useQuery`
// here would throw. The cards themselves are covered by their own colocated
// tests; what matters at THIS level is that mounting them does not break the
// page, which is exactly what these inert hooks exercise.
vi.mock("@/hooks/useImovelContrato", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/hooks/useImovelContrato")>();
  const query = () => ({ data: undefined, isPending: false, isFetching: false, isError: false });
  const mutation = () => ({
    mutate: vi.fn(),
    isPending: false,
    error: null,
    variables: undefined,
  });
  return {
    ...actual,
    useTituloAquisitivo: query,
    useEnderecoRegistro: query,
    useOnusCredor: query,
    useAntigosProprietarios: query,
    useImovelCertidoes: query,
    useConfirmarTitulo: mutation,
    useConfirmarEnderecoRegistro: mutation,
    useConfirmarOnusCredor: mutation,
    useConfirmarUltimaTransferenciaManual: mutation,
    useConfirmarDocumentoExtracao: mutation,
    // §9 manual-entry hooks (descrição do imóvel, document-less CNDs).
    useDescricaoImovel: query,
    useConfirmarDescricaoImovel: mutation,
    useSalvarCertidaoManual: mutation,
    useRemoverCertidaoManual: mutation,
  };
});

// Referências card + manual modal own their mutations (real `useMutation` needs a
// QueryClientProvider this harness does not render) — inert here, covered by
// `ImovelReferenciasCard.test.tsx` / `ImovelManualModal.test.tsx`.
const mockAtualizarReferencias = vi.fn();
const mockAtualizarManual = vi.fn();
vi.mock("@/hooks/useImovelManual", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/hooks/useImovelManual")>();
  return {
    ...actual,
    useAtualizarReferencias: () => ({ mutateAsync: mockAtualizarReferencias, isPending: false }),
    useAtualizarImovelManual: () => ({ mutateAsync: mockAtualizarManual, isPending: false }),
    useCriarImovelManual: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

const mockToastInfo = vi.fn();
// Migration 300 — the condomínio picker (CondominioSelector) queries on its own;
// this suite has no QueryClient, so its data layer is stubbed at the hook seam.
vi.mock("@/hooks/useCondominios", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/hooks/useCondominios")>()),
  useCondominioBusca: () => ({ data: undefined, isPending: false, isFetching: false, isError: false }),
  useCriarCondominio: () => ({ mutate: vi.fn(), isPending: false, isError: false, error: null }),
}));
vi.mock("sonner", () => ({
  toast: { info: (...a: unknown[]) => mockToastInfo(...a), success: vi.fn(), error: vi.fn() },
}));

import type { Imovel } from "@/hooks/useImoveis";

function makeImovel(overrides: Partial<Imovel> = {}): Imovel {
  return {
    codigo: "AP1234",
    codigo_imobiliaria: null,
    titulo: "Apartamento no centro",
    categoria: "Apartamento",
    status: "Ativo",
    finalidades: [],
    cep: null,
    logradouro: null,
    numero: null,
    complemento: null,
    bairro: null,
    cidade: null,
    uf: null,
    empreendimento: null,
    latitude: null,
    longitude: null,
    valor_venda: 500000,
    valor_locacao: null,
    area_total: null,
    area_privativa: null,
    area_construida: null,
    dormitorios: null,
    suites: null,
    vagas: null,
    banheiro_social: null,
    foto_destaque: null,
    fotos: [],
    corretores: [],
    construtora: null,
    data_cadastro: null,
    data_atualizacao: null,
    caracteristicas: [],
    sincronizado_em: null,
    descricao_web: null,
    observacoes: null,
    valor_condominio: null,
    valor_iptu: null,
    ano_construcao: null,
    situacao: null,
    ocupacao: null,
    pavimentos: null,
    posicao: null,
    elevador: null,
    portaria: null,
    exclusivo: null,
    aceita_permuta: null,
    aceita_financiamento: null,
    destaque_web: null,
    super_destaque_web: null,
    exibir_no_site: null,
    chave: null,
    zona: null,
    regiao: null,
    area_terreno: null,
    closet: null,
    frente: null,
    fundos: null,
    referencia: null,
    matricula_vista: null,
    inscricao_municipal: null,
    video_destaque: null,
    tour_360: null,
    dias_desde_atualizacao: null,
    orientacao_solar: [],
    ...overrides,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
  mockUseSolicitacaoDoImovel.mockReturnValue({ data: undefined, isPending: false, isFetching: false });
  mockUseSolicitarCampanha.mockReturnValue({ mutate: vi.fn(), isPending: false });
  mockUseImovelDados.mockReturnValue({ data: undefined, isPending: false });
  mockUseImovelDadosMutation.mockReturnValue({ mutate: vi.fn(), isPending: false, error: null });
  mockUseImovelDocumentoMutations.mockReturnValue({
    upload: { mutate: vi.fn(), isPending: false, error: null },
    remove: { mutate: vi.fn(), isPending: false, error: null },
    getUrl: { mutateAsync: vi.fn() },
    reextrair: { mutate: vi.fn(), isPending: false, error: null, variables: undefined },
  });
  mockUseImovelDocumentos.mockReturnValue({ data: undefined, isPending: false });
  mockUseTeamMembers.mockReturnValue({ data: [] });
});

async function renderDetalhes(codigo = "AP1234") {
  const React = (await import("react")).default;
  const { default: ImovelDetalhes } = await import("./ImovelDetalhes");
  const { MemoryRouter, Routes, Route } = await import("react-router-dom");
  const rtl = await import("@testing-library/react");
  return {
    ...rtl.render(
      React.createElement(
        MemoryRouter,
        { initialEntries: [`/imoveis/${codigo}`] },
        React.createElement(
          Routes,
          null,
          React.createElement(Route, { path: "/imoveis/:codigo", element: React.createElement(ImovelDetalhes) }),
        ),
      ),
    ),
    fireEvent: rtl.fireEvent,
  };
}

describe("ImovelDetalhes — header badges (true-only)", () => {
  it("shows no badges when every flag is false/null", async () => {
    mockUseImovel.mockReturnValue({ data: makeImovel(), isPending: false, isError: false });
    const { queryByText } = await renderDetalhes();

    expect(queryByText("Exclusivo")).toBeNull();
    expect(queryByText("Destaque")).toBeNull();
    expect(queryByText("Super destaque")).toBeNull();
    expect(queryByText("Tour 360°")).toBeNull();
  });

  it("shows only the badges that are true", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({ exclusivo: true, super_destaque_web: true }),
      isPending: false,
      isError: false,
    });
    const { getAllByText, queryByText } = await renderDetalhes();

    // Both also appear as Fact labels in § 5.7 Condições comerciais (the
    // same flags are header badges AND detailed facts) — at least one
    // instance, not exactly one.
    expect(getAllByText("Exclusivo").length).toBeGreaterThanOrEqual(1);
    expect(getAllByText("Super destaque").length).toBeGreaterThanOrEqual(1);
    expect(queryByText("Destaque")).toBeNull();
  });
});

describe("ImovelDetalhes — Vista provenance (mirror is read-only, CONTRACT § 4)", () => {
  it("marks the mirrored header and sections as Vista, with the last sync, and offers no dead editor", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({ sincronizado_em: new Date(Date.now() - 2 * 3_600_000).toISOString() }),
      isPending: false,
      isError: false,
    });
    const { getAllByTestId, queryByRole } = await renderDetalhes();

    const badges = getAllByTestId("source-badge");
    // header + at least one mirrored section card
    expect(badges.length).toBeGreaterThan(1);
    badges.forEach((b) => expect(b.textContent).toContain("Vista"));
    expect(badges[0].textContent).toContain("há 2 h");
    // the old "editar" pencil that only toasted is gone
    expect(queryByRole("button", { name: "Editar cabeçalho" })).toBeNull();
    expect(mockToastInfo).not.toHaveBeenCalled();
    expect(mockUseSolicitarCampanha().mutate).not.toHaveBeenCalled();
    expect(mockUseImovelDadosMutation().mutate).not.toHaveBeenCalled();
  });
});

describe("ImovelDetalhes — section-hidden-when-empty", () => {
  it("hides every optional section when the imóvel carries none of their fields", async () => {
    mockUseImovel.mockReturnValue({ data: makeImovel(), isPending: false, isError: false });
    const { queryByText } = await renderDetalhes();

    expect(queryByText("Descrição")).toBeNull();
    expect(queryByText("Cômodos")).toBeNull();
    expect(queryByText("Áreas")).toBeNull();
    expect(queryByText("Construção e estado")).toBeNull();
    expect(queryByText("Condições comerciais")).toBeNull();
    expect(queryByText("Comodidades")).toBeNull();
    expect(queryByText("Mídia")).toBeNull();
    expect(queryByText("Localização")).toBeNull();
    expect(queryByText("Registro")).toBeNull();
    expect(queryByText("Metadados")).toBeNull();
  });

  it("shows a section once it has ≥1 non-null field", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({ dormitorios: 0, descricao_web: "Um imóvel excelente com muitas vantagens." }),
      isPending: false,
      isError: false,
    });
    const { getByText, queryByText } = await renderDetalhes();

    expect(getByText("Descrição")).toBeTruthy();
    expect(getByText("Cômodos")).toBeTruthy();
    // A genuine 0 dormitórios still reads "0" here too, same distinction
    // the hook-level test covers.
    expect(getByText("0")).toBeTruthy();
    expect(queryByText("Áreas")).toBeNull();
  });

  it("shows Metadados with dias_desde_atualizacao once the sync timestamp exists", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({
        data_atualizacao: "2026-08-20T00:00:00Z",
        dias_desde_atualizacao: 15,
      }),
      isPending: false,
      isError: false,
    });
    const { getByText } = await renderDetalhes();

    expect(getByText("Metadados")).toBeTruthy();
    expect(getByText(/há 15 dias/)).toBeTruthy();
  });
});

describe("ImovelDetalhes — not found", () => {
  it("renders the not-found card when the GET 404s", async () => {
    const { ApiError } = await import("@noctusai/lib");
    mockUseImovel.mockReturnValue({
      data: undefined,
      isPending: false,
      isError: true,
      error: new ApiError(404, "Imóvel não encontrado"),
    });
    const { getByText } = await renderDetalhes();
    expect(getByText("Imóvel AP1234 não encontrado.")).toBeTruthy();
  });

  it("a 404 still offers 'Tentar novamente' (refetch) next to 'Voltar aos imóveis'", async () => {
    const { ApiError } = await import("@noctusai/lib");
    const refetch = vi.fn();
    mockUseImovel.mockReturnValue({
      data: undefined,
      isPending: false,
      isFetching: false,
      isError: true,
      failureCount: 1,
      error: new ApiError(404, "Imóvel não encontrado"),
      refetch,
    });
    const { getByRole, getByText, queryByText, fireEvent } = await renderDetalhes();
    expect(getByText("Voltar aos imóveis")).toBeTruthy();
    // A 404 is never auto-retried, so the copy never claims it was.
    expect(queryByText(/automaticamente/)).toBeNull();
    fireEvent.click(getByRole("button", { name: /Tentar novamente/ }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });
});

describe("ImovelDetalhes — transient failure after the automatic attempts", () => {
  it("a 5xx is NOT reported as 'não encontrado': it says it could not load, with the attempts and a retry", async () => {
    const { ApiError } = await import("@noctusai/lib");
    const refetch = vi.fn();
    mockUseImovel.mockReturnValue({
      data: undefined,
      isPending: false,
      isFetching: false,
      isError: true,
      failureCount: 4,
      error: new ApiError(503, "upstream connect error"),
      refetch,
    });
    const { getByTestId, getByRole, queryByText, fireEvent } = await renderDetalhes();
    const erro = getByTestId("imovel-erro");
    expect(erro.textContent).toContain("Não foi possível carregar o imóvel AP1234.");
    expect(erro.textContent).toContain("Tentamos 4 vezes automaticamente.");
    expect(erro.textContent).not.toContain("upstream");
    expect(queryByText("Imóvel AP1234 não encontrado.")).toBeNull();
    fireEvent.click(getByRole("button", { name: /Tentar novamente/ }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });

  it("the documents list failing to load shows the retry, never 'Nenhum documento enviado'", async () => {
    const { ApiError } = await import("@noctusai/lib");
    const refetch = vi.fn();
    mockUseImovel.mockReturnValue({ data: makeImovel(), isPending: false, isError: false });
    mockUseImovelDocumentos.mockReturnValue({
      data: undefined,
      isPending: false,
      isFetching: false,
      isError: true,
      failureCount: 4,
      error: new ApiError(null, "x", undefined, null, "network"),
      refetch,
    });
    const { getByTestId, queryByText, fireEvent } = await renderDetalhes();
    const erro = getByTestId("imovel-documentos-erro");
    expect(erro.textContent).toContain("Sem conexão com o servidor.");
    expect(queryByText(/Nenhum documento enviado/)).toBeNull();
    fireEvent.click(getByTestId("imovel-documentos-erro-retry"));
    expect(refetch).toHaveBeenCalledTimes(1);
  });
});

describe("ImovelDetalhes — S6 referências + manual imóvel", () => {
  const refs = {
    processo_atual_numero: "876",
    drive_folder_url: "https://drive.google.com/drive/folders/1vfD3HHF7jN8EiMwhcHkKYrvuxz5GDlEK",
    drive_folder_id: "1vfD3HHF7jN8EiMwhcHkKYrvuxz5GDlEK",
  };

  it("🔴 a manual imóvel (no foto, no preço, no flags) renders the FULL layout with Manual badge + Editar", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({
        codigo: "SW-0001",
        fonte: "manual",
        titulo: "Al. Liverpool 81",
        foto_destaque: null,
        fotos: [],
        valor_venda: null,
        valor_locacao: null,
        referencias: refs,
      }),
      isPending: false,
      isError: false,
    });
    const { getByTestId, getByText } = await renderDetalhes("SW-0001");

    expect(getByText("Al. Liverpool 81")).toBeTruthy();
    expect(getByText("Sob consulta")).toBeTruthy();
    expect(getByTestId("imovel-manual-badge").textContent).toBe("Manual");
    expect(getByTestId("imovel-editar")).toBeTruthy();
    expect(getByTestId("imovel-referencias")).toBeTruthy();
  });

  it("🔴 a registry-only manual imóvel (minimal GET: titulo null, all listing fields empty) renders the full layout with 'Sem título' and Editar", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({
        codigo: "EUROVILLE-535",
        fonte: "manual",
        titulo: null,
        categoria: null,
        status: null,
        valor_venda: null,
        referencias: { processo_atual_numero: null, drive_folder_url: null, drive_folder_id: null },
      }),
      isPending: false,
      isError: false,
    });
    const { getByTestId, getByText } = await renderDetalhes("EUROVILLE-535");
    expect(getByText("Sem título")).toBeTruthy();
    expect(getByTestId("imovel-editar")).toBeTruthy();
    expect(getByTestId("imovel-referencias")).toBeTruthy();
  });

  it("a Vista imóvel stays read-only (no Editar, no Manual badge) but still has the referências card", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({ fonte: "vista", referencias: refs }),
      isPending: false,
      isError: false,
    });
    const { queryByTestId, getByTestId } = await renderDetalhes();

    expect(queryByTestId("imovel-editar")).toBeNull();
    expect(queryByTestId("imovel-manual-badge")).toBeNull();
    expect(getByTestId("imovel-referencias-processo-valor").textContent).toBe("876");
  });

  it("Editar opens the modal prefilled from the imóvel", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({
        codigo: "SW-0001",
        fonte: "manual",
        titulo: "Al. Liverpool 81",
        logradouro: "Alameda Liverpool",
        numero: "81",
        bairro: "Reserva do Vianna",
        cidade: "Cotia",
        uf: "SP",
        referencias: refs,
      }),
      isPending: false,
      isError: false,
    });
    const { getByTestId, fireEvent } = await renderDetalhes("SW-0001");
    fireEvent.click(getByTestId("imovel-editar"));

    expect((getByTestId("imovel-manual-titulo") as HTMLInputElement).value).toBe("Al. Liverpool 81");
    expect((getByTestId("imovel-manual-end-logradouro") as HTMLInputElement).value).toBe(
      "Alameda Liverpool",
    );
    expect((getByTestId("imovel-manual-processo") as HTMLInputElement).value).toBe("876");
  });
});

describe("ImovelDetalhes — S6 duplicados + vínculo", () => {
  it("pending pair → header badge + review section; no vínculo → no banner", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({
        duplicatas_pendentes: [{ id: "d1", outro_codigo: "ONE1", score: 0.9 }],
      }),
      isPending: false,
      isError: false,
    });
    const { getByTestId, queryByTestId } = await renderDetalhes("AP1234");
    expect(getByTestId("imovel-duplicado-badge")).toBeTruthy();
    expect(getByTestId("mock-duplicatas-section")).toBeTruthy();
    expect(queryByTestId("mock-vinculo-banner")).toBeNull();
  });

  it("vínculo → banner; no pair → no badge/section", async () => {
    mockUseImovel.mockReturnValue({
      data: makeImovel({
        duplicatas_pendentes: [],
        vinculo: { manual_codigo: "SW-0001", vista_codigo: "AP1234" },
      }),
      isPending: false,
      isError: false,
    });
    const { getByTestId, queryByTestId } = await renderDetalhes("AP1234");
    expect(getByTestId("mock-vinculo-banner").textContent).toBe("SW-0001");
    expect(queryByTestId("imovel-duplicado-badge")).toBeNull();
    expect(queryByTestId("mock-duplicatas-section")).toBeNull();
  });
});
