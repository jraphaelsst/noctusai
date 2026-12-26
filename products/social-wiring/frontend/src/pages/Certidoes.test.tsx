/**
 * Certidoes.test.tsx — the ported ERP "Certidões Negativas" surface.
 *
 * What these tests are actually protecting:
 *
 *   1. **The four states, honestly.** loading / empty / error / success, plus
 *      the two failure modes the house rule names: the table must NOT unmount
 *      while a refetch is in flight (the 3s progress poll would otherwise blank
 *      it every three seconds), and a refresh that fails while we still hold
 *      data must show the data plus a banner, never an empty page.
 *   2. **The TJSP queue.** Its cooldown counts down locally at 1s between the
 *      15s server polls, and `na_fila` reads as "Pendente (TJSP)" rather than
 *      collapsing into plain "pendente" — the distinction is the whole reason
 *      the queue is visible.
 *   3. **Every recovery path** a user reaches for when a scrape fails: cancel,
 *      reprocess, manual PDF upload (including the non-PDF rejection), delete.
 *   4. **Both retrieval paths** — per-file through the CORS proxy, and ZIP.
 *
 * Mock strategy follows this product's existing page tests: one `vi.mock` per
 * module, hooks configured per-test, Radix-backed primitives (dialog / alert-
 * dialog / select) stubbed because their jsdom behaviour is not what is under
 * test here. Deliberately NOT stubbed: the seed `Table` and `TableSkeleton`, so
 * these tests also exercise the real cross-package imports rather than a stub
 * that would pass even if the package export map were wrong.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";

afterEach(async () => {
  (await import("@testing-library/react")).cleanup();
  vi.useRealTimers();
});

// ─── Hook mocks ─────────────────────────────────────────────────────────────

const mockUseCertidaoConsultas = vi.fn();
const mockUseCertidaoConsulta = vi.fn();
const mockUseTjspFila = vi.fn();
const mockCreate = vi.fn();
const mockReprocessar = vi.fn();
const mockDelete = vi.fn();
const mockCancelar = vi.fn();
const mockMintUrl = vi.fn();

const mockDownloadTranscricaoPdf = vi.fn();
const mockCopiarTranscricao = vi.fn();
const mockPrevia = vi.fn();

vi.mock("@/hooks/useCertidoes", () => ({
  previaConsulta: (...a: any[]) => mockPrevia(...a),
  useMintResultadoUrl: () => ({ mutate: mockMintUrl, isPending: false }),
  useCertidaoConsultas: (...a: any[]) => mockUseCertidaoConsultas(...a),
  useCertidaoConsulta: (...a: any[]) => mockUseCertidaoConsulta(...a),
  useTjspFila: (...a: any[]) => mockUseTjspFila(...a),
  useCreateConsulta: () => ({ mutate: mockCreate, isPending: false }),
  useReprocessarConsulta: () => ({ mutate: mockReprocessar, isPending: false }),
  useDeleteConsulta: () => ({ mutate: mockDelete, isPending: false }),
  useCancelarProcessamento: () => ({ mutate: mockCancelar, isPending: false }),
  // ABNT formatting project (`projects/abnt-formatting-CONTRACT.md` § 6).
  useDownloadTranscricaoPdf: () => ({ mutate: mockDownloadTranscricaoPdf, isPending: false }),
  useCopiarTranscricao: () => ({ copiar: mockCopiarTranscricao, activeId: undefined }),
}));

// ─── IO boundary mocks ──────────────────────────────────────────────────────

const mockDownloadFile = vi.fn();
const mockAuthenticatedFetch = vi.fn();
const mockTriggerBlobDownload = vi.fn();

vi.mock("@/lib/file-download", () => ({
  downloadFile: (...a: any[]) => mockDownloadFile(...a),
  authenticatedFetch: (...a: any[]) => mockAuthenticatedFetch(...a),
  triggerBlobDownload: (...a: any[]) => mockTriggerBlobDownload(...a),
}));

const mockApiUpload = vi.fn();
vi.mock("@/lib/api", () => ({
  api: { upload: (...a: any[]) => mockApiUpload(...a) },
}));

const mockToastSuccess = vi.fn();
const mockToastError = vi.fn();
vi.mock("sonner", () => ({
  toast: {
    success: (...a: any[]) => mockToastSuccess(...a),
    error: (...a: any[]) => mockToastError(...a),
  },
}));

// ─── UI stubs (Radix-backed only) ───────────────────────────────────────────

vi.mock("@/components/ui/dialog", () => ({
  Dialog: ({ children, open }: any) => (open ? <div data-testid="dialog">{children}</div> : null),
  DialogContent: ({ children }: any) => <div>{children}</div>,
  DialogHeader: ({ children }: any) => <div>{children}</div>,
  DialogTitle: ({ children }: any) => <h2>{children}</h2>,
  DialogDescription: ({ children }: any) => <p>{children}</p>,
  DialogFooter: ({ children }: any) => <div>{children}</div>,
}));
vi.mock("@/components/ui/alert-dialog", () => ({
  AlertDialog: ({ children, open }: any) =>
    open ? <div data-testid="alert-dialog">{children}</div> : null,
  AlertDialogContent: ({ children }: any) => <div>{children}</div>,
  AlertDialogHeader: ({ children }: any) => <div>{children}</div>,
  AlertDialogTitle: ({ children }: any) => <h3>{children}</h3>,
  AlertDialogDescription: ({ children }: any) => <p>{children}</p>,
  AlertDialogFooter: ({ children }: any) => <div>{children}</div>,
  AlertDialogAction: ({ children, onClick }: any) => (
    <button data-testid="confirm-delete" onClick={onClick}>
      {children}
    </button>
  ),
  AlertDialogCancel: ({ children }: any) => <button>{children}</button>,
}));
vi.mock("@/components/ui/select", () => ({
  Select: ({ children }: any) => <div>{children}</div>,
  SelectTrigger: ({ children }: any) => <div>{children}</div>,
  SelectValue: ({ placeholder }: any) => <span>{placeholder}</span>,
  SelectContent: ({ children }: any) => <div>{children}</div>,
  SelectItem: ({ children }: any) => <div>{children}</div>,
}));

// ─── Fixtures ───────────────────────────────────────────────────────────────

const makeConsulta = (overrides: Record<string, any> = {}) => ({
  id: "consulta-1",
  tipo_documento: "cpf",
  documento: "12345678901",
  nome: "Maria Souza",
  status: "concluida",
  total_certidoes: 8,
  concluidas: 6,
  erros: 1,
  created_at: "2026-08-20T10:00:00Z",
  ...overrides,
});

const makeResultado = (overrides: Record<string, any> = {}) => ({
  id: "res-1",
  consulta_id: "consulta-1",
  tipo: "tjsp",
  nome_display: "Certidao TJSP",
  ordem: 1,
  status: "sucesso",
  created_at: "2026-08-20T10:05:00Z",
  ...overrides,
});

/** `GET /consultas` envelope around `rows`; counts default to the rows given. */
const pagina = (rows: any[], over: Record<string, any> = {}) => ({
  data: rows,
  pagination: { page: 1, page_size: 50, total: rows.length, total_pages: 1, ...over.pagination },
  resumo: {
    pendentes: rows.filter((r) => ["pendente", "processando"].includes(r.status)).length,
    concluidas: rows.filter((r) => r.status === "concluida").length,
    erros: rows.filter((r) => r.status === "erro").length,
    ...over.resumo,
  },
});

const queryStub = (overrides: Record<string, any> = {}) => ({
  data: undefined,
  isPending: false,
  isFetching: false,
  isError: false,
  error: null,
  refetch: vi.fn(),
  ...overrides,
});

beforeEach(() => {
  vi.clearAllMocks();
  mockPrevia.mockResolvedValue([]);
  mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([]) }));
  mockUseCertidaoConsulta.mockReturnValue(queryStub({ data: null }));
  mockUseTjspFila.mockReturnValue(queryStub({ data: undefined }));
});

// ─── Helpers ────────────────────────────────────────────────────────────────

async function renderCertidoes() {
  const React = (await import("react")).default;
  const { default: Certidoes } = await import("./Certidoes");
  const { QueryClient, QueryClientProvider } = await import("@tanstack/react-query");
  const rtl = await import("@testing-library/react");
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return {
    ...rtl.render(
      React.createElement(QueryClientProvider, { client }, React.createElement(Certidoes)),
    ),
    fireEvent: rtl.fireEvent,
    waitFor: rtl.waitFor,
  };
}

// ─── Tests ──────────────────────────────────────────────────────────────────

describe("Certidoes — loading / empty / error / success", () => {
  it("shows the skeleton only when there is genuinely nothing to show", async () => {
    mockUseCertidaoConsultas.mockReturnValue(
      queryStub({ data: undefined, isPending: true, isFetching: true }),
    );
    const { container, queryByTestId } = await renderCertidoes();
    // TableSkeleton is the real seed organ — it renders a placeholder table.
    expect(container.querySelector("table")).toBeTruthy();
    expect(queryByTestId("consultas-list")).toBeNull();
    expect(queryByTestId("consultas-empty")).toBeNull();
  });

  it("renders the empty state when there are no consultas", async () => {
    const { getByTestId, getByText } = await renderCertidoes();
    expect(getByTestId("consultas-empty")).toBeTruthy();
    expect(getByText("Nenhuma consulta encontrada")).toBeTruthy();
  });

  it("renders an error state with a retry action when the load fails outright", async () => {
    const refetch = vi.fn();
    mockUseCertidaoConsultas.mockReturnValue(
      queryStub({ data: undefined, isError: true, error: new Error("rede fora"), refetch }),
    );
    const { getByTestId, getByText, fireEvent } = await renderCertidoes();
    expect(getByTestId("consultas-error")).toBeTruthy();
    expect(getByText("rede fora")).toBeTruthy();
    fireEvent.click(getByText("Tentar novamente"));
    expect(refetch).toHaveBeenCalledTimes(1);
  });

  it("renders the consulta card with name, document, progress and status", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    const { getByText, getByTestId } = await renderCertidoes();
    const { within } = await import("@testing-library/react");
    expect(getByText("Maria Souza")).toBeTruthy();
    expect(getByText("CPF: 12345678901")).toBeTruthy();
    expect(getByText("6/8")).toBeTruthy();
    // Scoped to the list: "Concluída" is also one of the status-filter options.
    expect(within(getByTestId("consultas-list")).getByText("Concluída")).toBeTruthy();
  });

  it("counts the summary cards off the consultas in view", async () => {
    mockUseCertidaoConsultas.mockReturnValue(
      queryStub({
        data: pagina([
          makeConsulta({ id: "a", status: "processando" }),
          makeConsulta({ id: "b", status: "concluida" }),
          makeConsulta({ id: "c", status: "erro" }),
        ]),
      }),
    );
    const { getByText, getAllByText } = await renderCertidoes();
    // Em Processamento / Concluidas / Com Erros are each 1; Total is 3.
    expect(getAllByText("1").length).toBeGreaterThanOrEqual(3);
    expect(getByText("3")).toBeTruthy();
  });
});

describe("Certidoes — paginação", () => {
  const comPaginas = () =>
    mockUseCertidaoConsultas.mockImplementation((f: any) =>
      queryStub({
        data: pagina([makeConsulta({ id: `p${f.page}`, nome: `Pessoa da página ${f.page}` })], {
          pagination: { page: f.page, total: 343, total_pages: 7 },
          resumo: { pendentes: 2, concluidas: 340, erros: 1 },
        }),
      }),
    );

  it("reaches the older consultas through the next pages", async () => {
    comPaginas();
    const { getByLabelText, getByText, getByTestId, fireEvent } = await renderCertidoes();
    expect(getByTestId("consultas-pagination").textContent).toContain("Página 1 de 7 (343 consultas)");
    expect((getByLabelText("Página anterior") as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(getByLabelText("Próxima página"));
    expect(getByText("Pessoa da página 2")).toBeTruthy();
    expect(mockUseCertidaoConsultas).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 2, pageSize: 50 }),
    );
  });

  it("shows server-wide counts, not the counts of the page", async () => {
    comPaginas();
    const { getByText } = await renderCertidoes();
    expect(getByText("343")).toBeTruthy();
    expect(getByText("340")).toBeTruthy();
  });

  it("goes back to page 1 when the search changes", async () => {
    comPaginas();
    const { getByLabelText, getByTestId, fireEvent } = await renderCertidoes();
    fireEvent.click(getByLabelText("Próxima página"));
    fireEvent.change(getByTestId("busca-input"), { target: { value: "Ana" } });
    expect(mockUseCertidaoConsultas).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, busca: "Ana" }),
    );
  });

  it("steps back when the current page no longer exists", async () => {
    mockUseCertidaoConsultas.mockImplementation((f: any) =>
      queryStub({
        data:
          f.page === 1
            ? pagina([makeConsulta()], { pagination: { total: 51, total_pages: 2 } })
            : pagina([], { pagination: { page: 2, total: 50, total_pages: 1 } }),
      }),
    );
    const { getByLabelText, getByText, fireEvent } = await renderCertidoes();
    fireEvent.click(getByLabelText("Próxima página"));
    expect(getByText("Maria Souza")).toBeTruthy();
  });

  it("hides the controls when everything fits on one page", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    const { queryByTestId } = await renderCertidoes();
    expect(queryByTestId("consultas-pagination")).toBeNull();
  });
});

describe("Certidoes — no lying loading states", () => {
  it("keeps the list mounted during a refetch and flags it as refreshing", async () => {
    mockUseCertidaoConsultas.mockReturnValue(
      queryStub({ data: pagina([makeConsulta()]), isPending: false, isFetching: true }),
    );
    const { getByTestId, getByText } = await renderCertidoes();
    // The 3s progress poll must NOT blank the table.
    expect(getByTestId("consultas-list")).toBeTruthy();
    expect(getByText("Maria Souza")).toBeTruthy();
    expect(getByTestId("consultas-refreshing")).toBeTruthy();
  });

  it("keeps showing data when a refresh fails, with an inline banner", async () => {
    mockUseCertidaoConsultas.mockReturnValue(
      queryStub({ data: pagina([makeConsulta()]), isError: true, error: new Error("timeout") }),
    );
    const { getByTestId, getByText, queryByTestId } = await renderCertidoes();
    expect(getByTestId("consultas-stale-error")).toBeTruthy();
    expect(getByText("Maria Souza")).toBeTruthy();
    expect(queryByTestId("consultas-error")).toBeNull();
  });
});

describe("Certidoes — TJSP queue and cooldown", () => {
  const filaComCooldown = {
    items: [
      {
        id: "fila-1",
        consulta_id: "consulta-1",
        posicao: 1,
        nome: "Maria Souza",
        documento: "12345678901",
        tipo_documento: "cpf",
        created_at: "2026-08-20T10:00:00Z",
      },
    ],
    total_na_fila: 1,
    cooldown: { ativo: true, segundos_restantes: 90 },
  };

  it("renders the queue with each item's position", async () => {
    mockUseTjspFila.mockReturnValue(queryStub({ data: filaComCooldown }));
    const { getByTestId, getByText } = await renderCertidoes();
    expect(getByTestId("tjsp-fila")).toBeTruthy();
    expect(getByText("1 na fila")).toBeTruthy();
    expect(getByText("#1")).toBeTruthy();
  });

  it("counts the cooldown down locally every second between server polls", async () => {
    vi.useFakeTimers();
    mockUseTjspFila.mockReturnValue(queryStub({ data: filaComCooldown }));
    const { getByTestId } = await renderCertidoes();
    const { act } = await import("@testing-library/react");

    expect(getByTestId("tjsp-cooldown-countdown").textContent).toBe("1:30");
    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(getByTestId("tjsp-cooldown-countdown").textContent).toBe("1:29");
    act(() => {
      vi.advanceTimersByTime(29_000);
    });
    expect(getByTestId("tjsp-cooldown-countdown").textContent).toBe("1:00");
  });

  it("hides the queue card entirely when the queue is empty and no cooldown is active", async () => {
    mockUseTjspFila.mockReturnValue(
      queryStub({ data: { items: [], total_na_fila: 0, cooldown: { ativo: false } } }),
    );
    const { queryByTestId } = await renderCertidoes();
    expect(queryByTestId("tjsp-fila")).toBeNull();
  });
});

describe("Certidoes — detail dialog", () => {
  const openDetalhe = async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    const r = await renderCertidoes();
    r.fireEvent.click(r.getByText("Detalhes"));
    return r;
  };

  it("labels a queued certificate as Pendente (TJSP), not plain pendente", async () => {
    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({
        data: makeConsulta({ resultados: [makeResultado({ status: "na_fila" })] }),
      }),
    );
    const { getByText } = await openDetalhe();
    expect(getByText("Pendente (TJSP)")).toBeTruthy();
  });

  it("renders each resultado row and surfaces its error message", async () => {
    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({
        data: makeConsulta({
          resultados: [
            makeResultado({ id: "r1", nome_display: "Certidao TJSP", status: "sucesso" }),
            makeResultado({
              id: "r2",
              ordem: 2,
              nome_display: "Certidao Federal",
              status: "erro",
              erro_mensagem: "Site fora do ar",
            }),
          ],
        }),
      }),
    );
    const { getByText } = await openDetalhe();
    expect(getByText("Certidao TJSP")).toBeTruthy();
    expect(getByText("Certidao Federal")).toBeTruthy();
    expect(getByText("Site fora do ar")).toBeTruthy();
  });

  it("shows a skeleton while the detail is loading and an error state when it fails", async () => {
    mockUseCertidaoConsulta.mockReturnValue(queryStub({ data: undefined, isPending: true }));
    const loading = await openDetalhe();
    expect(loading.getByTestId("detalhe-skeleton")).toBeTruthy();
    loading.unmount();

    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({ data: undefined, isError: true, error: new Error("falhou") }),
    );
    const failed = await openDetalhe();
    expect(failed.getByTestId("detalhe-error")).toBeTruthy();
  });

  it("toggles the AI analysis expander", async () => {
    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({
        data: makeConsulta({
          resultados: [makeResultado({ analise_ia: "Nada consta em nome do requerente." })],
        }),
      }),
    );
    const { getByText, getByLabelText, container, fireEvent } = await openDetalhe();
    // The panel is always in the DOM; the 0fr→1fr grid row is what reveals it.
    expect(getByText("Nada consta em nome do requerente.")).toBeTruthy();
    const collapsed = container.querySelector('[style*="grid-template-rows: 0fr"]');
    expect(collapsed).toBeTruthy();

    fireEvent.click(getByLabelText("Analise IA Certidao TJSP"));
    expect(container.querySelector('[style*="grid-template-rows: 1fr"]')).toBeTruthy();
  });

  // ABNT formatting project (`projects/abnt-formatting-CONTRACT.md` § 6).
  describe("transcrição (Transcrição PDF / Copiar)", () => {
    it("🔴 hides both actions when tem_transcricao is false or absent", async () => {
      mockUseCertidaoConsulta.mockReturnValue(
        queryStub({
          data: makeConsulta({
            resultados: [makeResultado({ tem_transcricao: false })],
          }),
        }),
      );
      const { queryByLabelText } = await openDetalhe();
      expect(queryByLabelText("Transcrição PDF Certidao TJSP")).toBeNull();
      expect(queryByLabelText("Copiar transcrição Certidao TJSP")).toBeNull();
    });

    it("shows both actions when tem_transcricao is true", async () => {
      mockUseCertidaoConsulta.mockReturnValue(
        queryStub({
          data: makeConsulta({ resultados: [makeResultado({ tem_transcricao: true })] }),
        }),
      );
      const { getByLabelText } = await openDetalhe();
      expect(getByLabelText("Transcrição PDF Certidao TJSP")).toBeTruthy();
      expect(getByLabelText("Copiar transcrição Certidao TJSP")).toBeTruthy();
    });

    it("downloads the transcription PDF for the clicked resultado", async () => {
      mockUseCertidaoConsulta.mockReturnValue(
        queryStub({
          data: makeConsulta({ resultados: [makeResultado({ tem_transcricao: true })] }),
        }),
      );
      const { getByLabelText, fireEvent } = await openDetalhe();
      fireEvent.click(getByLabelText("Transcrição PDF Certidao TJSP"));
      expect(mockDownloadTranscricaoPdf).toHaveBeenCalledWith({
        resultadoId: "res-1",
        filename: "tjsp_transcricao.pdf",
      });
    });

    it("copies the transcription for the clicked resultado", async () => {
      mockUseCertidaoConsulta.mockReturnValue(
        queryStub({
          data: makeConsulta({ resultados: [makeResultado({ tem_transcricao: true })] }),
        }),
      );
      const { getByLabelText, fireEvent } = await openDetalhe();
      fireEvent.click(getByLabelText("Copiar transcrição Certidao TJSP"));
      expect(mockCopiarTranscricao).toHaveBeenCalledWith("res-1", expect.any(Function));
    });
  });
});

describe("Certidoes — retrieval", () => {
  it("routes a per-file download through the proxy helper", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({
        data: makeConsulta({
          resultados: [
            makeResultado({
              arquivo_url: "https://tjsp.jus.br/certidao.pdf",
              arquivo_nome: "tjsp.pdf",
            }),
          ],
        }),
      }),
    );
    const { getByText, getByLabelText, fireEvent } = await renderCertidoes();
    fireEvent.click(getByText("Detalhes"));
    fireEvent.click(getByLabelText("Download Certidao TJSP"));
    expect(mockDownloadFile).toHaveBeenCalledWith("https://tjsp.jus.br/certidao.pdf", "tjsp.pdf");
  });

  it("views a file through a freshly minted URL, never the raw arquivo_url handle", async () => {
    // `arquivo_url` is usually a bucket KEY — an `<a href>` to it resolved
    // against the SPA and answered {"detail":"Not Found"}.
    const openSpy = vi.spyOn(window, "open").mockReturnValue(null);
    mockMintUrl.mockImplementation((_vars: unknown, opts: { onSuccess: (r: unknown) => void }) =>
      opts.onSuccess({ url: "https://signed.example/tjsp.pdf", expires_at: null }),
    );
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({
        data: makeConsulta({
          resultados: [
            makeResultado({
              arquivo_url: "org-1/certidoes/consulta-1/tjsp_ab12.pdf",
              arquivo_nome: "tjsp.pdf",
            }),
          ],
        }),
      }),
    );
    const { getByText, getByLabelText, container, fireEvent } = await renderCertidoes();
    fireEvent.click(getByText("Detalhes"));
    expect(container.querySelector('a[href*="certidoes/consulta-1"]')).toBeNull();
    fireEvent.click(getByLabelText("Visualizar Certidao TJSP"));
    expect(mockMintUrl).toHaveBeenCalledWith(
      expect.objectContaining({ intent: "view" }),
      expect.anything(),
    );
    expect(openSpy).toHaveBeenCalledWith(
      "https://signed.example/tjsp.pdf",
      "_blank",
      "noopener,noreferrer",
    );
    openSpy.mockRestore();
  });

  it("downloads the whole consulta as a ZIP", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    mockAuthenticatedFetch.mockResolvedValue({
      ok: true,
      blob: async () => new Blob(["zip"]),
    });
    const { getByText, fireEvent, waitFor } = await renderCertidoes();
    fireEvent.click(getByText("Baixar Tudo"));
    await waitFor(() => expect(mockTriggerBlobDownload).toHaveBeenCalled());
    expect(mockAuthenticatedFetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/certidoes/consultas/consulta-1/download-zip"),
    );
    expect(mockTriggerBlobDownload.mock.calls[0][1]).toBe(
      "certidoes_Maria_Souza_12345678901.zip",
    );
  });

  it("toasts the backend detail when the ZIP download fails", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    mockAuthenticatedFetch.mockResolvedValue({
      ok: false,
      json: async () => ({ detail: "Nenhuma certidao concluida" }),
    });
    const { getByText, fireEvent, waitFor } = await renderCertidoes();
    fireEvent.click(getByText("Baixar Tudo"));
    await waitFor(() =>
      expect(mockToastError).toHaveBeenCalledWith("Nenhuma certidao concluida"),
    );
    expect(mockTriggerBlobDownload).not.toHaveBeenCalled();
  });
});

describe("Certidoes — recovery paths", () => {
  it("cancels an in-flight consulta", async () => {
    mockUseCertidaoConsultas.mockReturnValue(
      queryStub({ data: pagina([makeConsulta({ status: "processando" })]) }),
    );
    const { getByText, fireEvent } = await renderCertidoes();
    fireEvent.click(getByText("Cancelar"));
    expect(mockCancelar).toHaveBeenCalledWith("consulta-1");
  });

  it("reprocesses a failed consulta", async () => {
    mockUseCertidaoConsultas.mockReturnValue(
      queryStub({ data: pagina([makeConsulta({ status: "erro" })]) }),
    );
    const { getByText, fireEvent } = await renderCertidoes();
    fireEvent.click(getByText("Reprocessar"));
    expect(mockReprocessar).toHaveBeenCalledWith("consulta-1");
  });

  it("confirms before deleting", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    const { getByLabelText, getByTestId, queryByTestId, fireEvent } = await renderCertidoes();
    expect(queryByTestId("alert-dialog")).toBeNull();
    fireEvent.click(getByLabelText("Excluir consulta Maria Souza"));
    expect(getByTestId("alert-dialog")).toBeTruthy();
    expect(mockDelete).not.toHaveBeenCalled();
    fireEvent.click(getByTestId("confirm-delete"));
    expect(mockDelete).toHaveBeenCalledWith("consulta-1");
  });

  it("uploads a manual PDF for a failed certificate via the seed multipart client", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({
        data: makeConsulta({ resultados: [makeResultado({ status: "erro" })] }),
      }),
    );
    mockApiUpload.mockResolvedValue({});
    const { getByText, getByLabelText, getByTestId, fireEvent, waitFor } =
      await renderCertidoes();
    fireEvent.click(getByText("Detalhes"));
    fireEvent.click(getByLabelText("Upload manual Certidao TJSP"));

    const file = new File(["%PDF-1.4"], "certidao.pdf", { type: "application/pdf" });
    const input = getByTestId("upload-input") as HTMLInputElement;
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => expect(mockApiUpload).toHaveBeenCalled());
    expect(mockApiUpload.mock.calls[0][0]).toBe("/api/certidoes/resultados/res-1/upload");
    expect(mockApiUpload.mock.calls[0][1]).toBeInstanceOf(FormData);
    expect(mockToastSuccess).toHaveBeenCalledWith("Certidão enviada com sucesso!");
  });

  it("rejects a non-PDF upload without calling the API", async () => {
    mockUseCertidaoConsultas.mockReturnValue(queryStub({ data: pagina([makeConsulta()]) }));
    mockUseCertidaoConsulta.mockReturnValue(
      queryStub({
        data: makeConsulta({ resultados: [makeResultado({ status: "erro" })] }),
      }),
    );
    const { getByText, getByLabelText, getByTestId, fireEvent, waitFor } =
      await renderCertidoes();
    fireEvent.click(getByText("Detalhes"));
    fireEvent.click(getByLabelText("Upload manual Certidao TJSP"));

    const file = new File(["nope"], "certidao.png", { type: "image/png" });
    fireEvent.change(getByTestId("upload-input"), { target: { files: [file] } });

    // Drawn on the page with the file name (seed upload-refusal organ).
    await waitFor(() =>
      expect(getByTestId("certidoes-upload-erro").textContent).toBe(
        '"certidao.png" não foi enviado: apenas arquivos PDF são aceitos.',
      ),
    );
    expect(mockApiUpload).not.toHaveBeenCalled();
  });
});

describe("Certidoes — nova consulta form", () => {
  it("opens the form dialog from the header action", async () => {
    const { getByText, queryByText, fireEvent } = await renderCertidoes();
    expect(queryByText("Nova Consulta de Certidões")).toBeNull();
    fireEvent.click(getByText("Nova Consulta"));
    expect(getByText("Nova Consulta de Certidões")).toBeTruthy();
  });

  it("blocks submit and shows validation messages for an empty form", async () => {
    const { getByText, fireEvent, waitFor } = await renderCertidoes();
    fireEvent.click(getByText("Nova Consulta"));
    fireEvent.click(getByText("Emitir Certidões"));
    await waitFor(() => expect(getByText("Documento é obrigatório")).toBeTruthy());
    expect(getByText("Nome é obrigatório")).toBeTruthy();
    expect(mockCreate).not.toHaveBeenCalled();
  });

  it("submits a normalised payload — blank optionals become undefined", async () => {
    const { getByText, getByPlaceholderText, fireEvent, waitFor } = await renderCertidoes();
    fireEvent.click(getByText("Nova Consulta"));
    fireEvent.change(getByPlaceholderText("Apenas números"), {
      target: { value: "12345678901" },
    });
    fireEvent.change(getByPlaceholderText("Nome completo ou razão social"), {
      target: { value: "Maria Souza" },
    });
    fireEvent.click(getByText("Emitir Certidões"));

    await waitFor(() => expect(mockCreate).toHaveBeenCalled());
    const payload = mockCreate.mock.calls[0][0];
    expect(payload).toMatchObject({
      tipo_documento: "cpf",
      documento: "12345678901",
      nome: "Maria Souza",
    });
    // The cleared Select value ("") must never reach the wire.
    expect(payload.genero).toBeUndefined();
    expect(payload.rg).toBeUndefined();
    expect(payload.data_nascimento).toBeUndefined();
  });
});

describe("Certidoes — confirm before re-emitting what the person already holds (owner 2026-12-24)", () => {
  async function preencherEEnviar() {
    const r = await renderCertidoes();
    r.fireEvent.click(r.getByText("Nova Consulta"));
    r.fireEvent.change(r.getByPlaceholderText("Apenas números"), { target: { value: "12345678901" } });
    r.fireEvent.change(r.getByPlaceholderText("Nome completo ou razão social"), { target: { value: "Maria Souza" } });
    r.fireEvent.click(r.getByText("Emitir Certidões"));
    return r;
  }

  const itens = [
    { tipo: "cnd_federal", nome: "CND Federal (Receita)", situacao: "valida", emitida_em: "2026-12-20", vence_em: "2027-01-19" },
    { tipo: "trf3", nome: "TRF3", situacao: "em_emissao", emitida_em: null, vence_em: null },
  ];

  it("emits straight away when the person holds nothing", async () => {
    const { waitFor } = await preencherEEnviar();
    await waitFor(() => expect(mockCreate).toHaveBeenCalled());
    expect(mockPrevia).toHaveBeenCalledWith({ tipo_documento: "cpf", documento: "12345678901", incluir_tjsp: false });
    expect(mockCreate.mock.calls[0][0].pular_validas).toBeUndefined();
  });

  it("asks first, listing what is held, and emits nothing until the operator picks", async () => {
    mockPrevia.mockResolvedValue(itens);
    const { findByTestId, getByText } = await preencherEEnviar();
    const lista = await findByTestId("reemissao-itens");
    expect(lista.textContent).toContain("CND Federal (Receita)");
    expect(lista.textContent).toContain("sendo emitida agora");
    expect(getByText("Esta pessoa já tem certidões")).toBeTruthy();
    expect(mockCreate).not.toHaveBeenCalled();
  });

  it('"Emitir só as que faltam" asks the server to skip the held ones', async () => {
    mockPrevia.mockResolvedValue(itens);
    const { findByText, fireEvent } = await preencherEEnviar();
    fireEvent.click(await findByText("Emitir só as que faltam"));
    expect(mockCreate.mock.calls[0][0]).toMatchObject({ documento: "12345678901", pular_validas: true });
  });

  it('"Emitir todas de novo" renews everything', async () => {
    mockPrevia.mockResolvedValue(itens);
    const { findByText, fireEvent } = await preencherEEnviar();
    fireEvent.click(await findByText("Emitir todas de novo"));
    expect(mockCreate.mock.calls[0][0].pular_validas).toBeUndefined();
  });

  it("a failed check is said and nothing is emitted", async () => {
    mockPrevia.mockRejectedValue(new Error("rede"));
    const { waitFor } = await preencherEEnviar();
    await waitFor(() => expect(mockToastError).toHaveBeenCalled());
    expect(mockCreate).not.toHaveBeenCalled();
  });
});

describe("Certidoes — TJSP on/off switch in Nova Consulta", () => {
  async function abrirEPreencher() {
    const r = await renderCertidoes();
    r.fireEvent.click(r.getAllByText("Nova Consulta")[0]);
    const form = document.querySelector("form") as HTMLFormElement;
    r.fireEvent.change(form.querySelector('input[name="documento"]')!, {
      target: { value: "12345678901" },
    });
    r.fireEvent.change(form.querySelector('input[name="nome"]')!, {
      target: { value: "João da Silva" },
    });
    return { ...r, form };
  }

  it("is OFF by default and sends incluir_tjsp=false", async () => {
    const { getByRole, fireEvent, waitFor, form } = await abrirEPreencher();
    expect(getByRole("switch").getAttribute("aria-checked")).toBe("false");
    fireEvent.submit(form);
    await waitFor(() => expect(mockCreate).toHaveBeenCalled());
    expect(mockCreate.mock.calls[0][0].incluir_tjsp).toBe(false);
  });

  it("turned ON sends incluir_tjsp=true", async () => {
    const { getByRole, fireEvent, waitFor, form } = await abrirEPreencher();
    fireEvent.click(getByRole("switch"));
    expect(getByRole("switch").getAttribute("aria-checked")).toBe("true");
    fireEvent.submit(form);
    await waitFor(() => expect(mockCreate).toHaveBeenCalled());
    expect(mockCreate.mock.calls[0][0].incluir_tjsp).toBe(true);
  });
});
