/**
 * AdsControle.test.tsx — the director's "Controle" sheet.
 *
 * Load-bearing cases: the two status filters default to Campanha Ativo +
 * Anúncio Ativo and BOTH reach the server query (the owner bug was a
 * campaign-only filter); real rows render per imóvel; the gap banner shows
 * when the backend reports unlinked campaigns; "Baixar planilha" sends the
 * same filters the screen shows.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { MemoryRouter } from "react-router-dom";

afterEach(async () => {
  (await import("@testing-library/react")).cleanup();
});

const mockUseAdsControle = vi.fn();
const mockMutate = vi.fn();

vi.mock("@/hooks/useMetaAds", () => ({
  useAdsControle: mockUseAdsControle,
  useBaixarPlanilhaControle: () => ({ mutate: mockMutate, isPending: false }),
  ADS_STATUS_ROTULO: {
    ativo: "Ativo",
    pausado: "Pausado",
    em_analise: "Em análise",
    com_problema: "Com problema",
    encerrado: "Encerrado",
    outro: "Outro",
    todos: "Todos",
  },
}));
vi.mock("@noctusai/lib/components", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  QueryErrorState: () => <div data-testid="query-error" />,
}));
vi.mock("./adsShared", () => ({
  useDateRange: () => ({
    preset: "30d",
    setPreset: vi.fn(),
    range: { since: "2026-11-01", until: "2026-11-30" },
  }),
  DateRangeSelect: () => <div data-testid="periodo" />,
}));
vi.mock("@/hooks/useDebouncedValue", () => ({
  useDebouncedValue: (v: unknown) => v,
}));
vi.mock("@/components/ui/select", () => ({
  Select: ({ children }: any) => <div>{children}</div>,
  SelectTrigger: ({ children, ...p }: any) => <div {...p}>{children}</div>,
  SelectValue: () => null,
  SelectContent: ({ children }: any) => <>{children}</>,
  SelectItem: ({ children, value }: any) => <option value={value}>{children}</option>,
}));

const DADOS = {
  since: "2026-11-01",
  until: "2026-11-30",
  gerado_em: "2026-11-30T12:00:00+00:00",
  status_campanha: "ativo",
  status_anuncio: "ativo",
  sincronizado_em: "2026-11-29T21:10:00+00:00",
  campanhas: [
    {
      object_id: "camp_a",
      nome: "Lançamento Jardins",
      status: "ativo",
      orcamento_diario_cents: 10000,
      orcamento_fonte: "campanha",
      orcamento_total_cents: null,
      gasto_cents: 20000,
      leads: 4,
      custo_por_lead_cents: 5000,
      anuncios_no_filtro: 1,
      anuncios_total: 2,
      imoveis: ["AP100"],
      alteracoes: [
        { quando: "2026-11-22T13:00:00+00:00", o_que: "Status", nivel: "ad", de: "ACTIVE", para: "PAUSED", quem: "Gestor" },
      ],
    },
  ],
  imoveis: [
    {
      codigo: "AP100",
      titulo: "Apto Jardins 100",
      campanha_id: "camp_a",
      campanha_nome: "Lançamento Jardins",
      status_campanha: "ativo",
      status_anuncio: "ativo",
      anuncios_no_filtro: 1,
      anuncios_total: 1,
      primeiro_gasto: "2026-10-02",
    },
  ],
  lacunas: [] as string[],
};

beforeEach(() => {
  vi.clearAllMocks();
  mockUseAdsControle.mockReturnValue({ data: DADOS, isPending: false, isFetching: false, isError: false });
});

async function renderPage() {
  const { render, screen } = await import("@testing-library/react");
  const { default: AdsControle } = await import("./AdsControle");
  render(
    <MemoryRouter>
      <AdsControle />
    </MemoryRouter>,
  );
  return screen;
}

describe("AdsControle", () => {
  it("defaults to Campanha Ativo + Anúncio Ativo and sends BOTH to the server query", async () => {
    await renderPage();
    const filtros = mockUseAdsControle.mock.calls[0][0];
    expect(filtros).toMatchObject({
      statusCampanha: "ativo",
      statusAnuncio: "ativo",
      since: "2026-11-01",
      until: "2026-11-30",
    });
  });

  it("renders one real row per imóvel em campanha with its campaign and both statuses", async () => {
    const screen = await renderPage();
    const tabela = screen.getByTestId("controle-imoveis");
    expect(tabela.textContent).toContain("AP100");
    expect(tabela.textContent).toContain("Apto Jardins 100");
    expect(tabela.textContent).toContain("Lançamento Jardins");
    expect(tabela.textContent).toContain("02/10/2026");
    expect(screen.getByRole("link", { name: /Abrir/ }).getAttribute("href")).toBe("/imoveis/AP100");
  });

  it("'Por campanha' shows budget, spend, leads and the last change", async () => {
    const screen = await renderPage();
    const { fireEvent } = await import("@testing-library/react");
    fireEvent.click(screen.getByRole("button", { name: "Por campanha" }));
    const tabela = screen.getByTestId("controle-campanhas");
    expect(tabela.textContent).toContain("Lançamento Jardins");
    expect(tabela.textContent).toContain("1 de 2");
    expect(tabela.textContent).toContain("Status");
  });

  it("shows the backend's gap (unlinked campaign) instead of inventing a link", async () => {
    mockUseAdsControle.mockReturnValue({
      data: { ...DADOS, imoveis: [], lacunas: ["1 campanha(s) no filtro sem imóvel vinculado — vincule em Leads › Campanhas."] },
      isPending: false,
      isFetching: false,
      isError: false,
    });
    const screen = await renderPage();
    expect(screen.getByText(/sem imóvel vinculado/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Abrir Campanhas" }).getAttribute("href")).toBe("/campanhas");
    expect(screen.getByTestId("controle-imoveis-vazio")).toBeTruthy();
  });

  it("skeleton only on the first load; error state only without data", async () => {
    mockUseAdsControle.mockReturnValue({ data: undefined, isPending: true, isFetching: true, isError: false });
    let screen = await renderPage();
    expect(screen.queryByTestId("controle-imoveis")).toBeNull();
    (await import("@testing-library/react")).cleanup();
    mockUseAdsControle.mockReturnValue({ data: undefined, isPending: false, isFetching: false, isError: true });
    screen = await renderPage();
    expect(screen.getByTestId("query-error")).toBeTruthy();
  });

  it("'Baixar planilha' downloads xlsx with the same filters the screen shows", async () => {
    const screen = await renderPage();
    const { fireEvent } = await import("@testing-library/react");
    fireEvent.click(screen.getByTestId("baixar-planilha"));
    expect(mockMutate).toHaveBeenCalledTimes(1);
    expect(mockMutate.mock.calls[0][0]).toMatchObject({
      formato: "xlsx",
      statusCampanha: "ativo",
      statusAnuncio: "ativo",
      since: "2026-11-01",
      until: "2026-11-30",
    });
  });
});
