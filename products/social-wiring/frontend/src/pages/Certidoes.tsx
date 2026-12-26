/**
 * Certidões Negativas — automated certificate issuance with AI analysis.
 *
 * Ported from `erp-imobiliario/frontend/src/pages/Certidoes.tsx` as ERP is
 * retired. The workflow is deliberately identical, down to the pt-BR copy:
 * the same person runs this page every day and the port must not re-teach it.
 *
 * The surface has four live sub-systems, all driven by the polling contract in
 * `@/hooks/useCertidoes`:
 *
 *   1. Per-consulta progress — a two-segment bar (success / error) that fills
 *      as each tribunal scrape lands.
 *   2. TJSP queue + cooldown — TJSP allows one request per 30 minutes, so
 *      certificates queue with a visible position and the cooldown runs a
 *      local 1s countdown between the 15s server polls (a bar that only moved
 *      every 15 seconds reads as frozen).
 *   3. Recovery — cancel an in-flight run, reprocess the failed certificates,
 *      or hand-upload a PDF for one that will never succeed automatically.
 *   4. Retrieval — per-file download through the backend CORS proxy, or the
 *      whole consulta as a ZIP.
 *
 * Import sourcing, which differs from the ERP original in two places:
 *   - `Table` comes from `@noctusai/seed/components/ui/table`. social-wiring
 *     had no local table; the primitive was promoted to the seed for this port
 *     precisely so neither consuming product forks one.
 *   - Every OTHER primitive comes from this product's `@/components/ui/*`,
 *     NOT from the seed. social-wiring's local copies carry product design-
 *     system decisions the seed copies do not — its `dialog.tsx` sets
 *     `overflow-x-hidden` as a deliberate default, for one — so importing the
 *     seed variants here would silently opt this page out of them and leave it
 *     looking subtly unlike every other page in the product.
 */
import { UploadErro } from "@noctusai/lib/components";
import { useUploadDocumento } from "@noctusai/lib/upload-refusal";
import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import {
  AlertCircle,
  Building2,
  Check,
  CheckCircle,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Clock,
  Copy,
  Download,
  ExternalLink,
  Eye,
  FileCheck,
  FileDown,
  FileText,
  Loader2,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Timer,
  Trash2,
  Upload,
  User,
  XCircle,
} from "lucide-react";
import { toast } from "sonner";

import { TableSkeleton } from "@noctusai/lib/design-system";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@noctusai/seed/components/ui/table";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  previaConsulta,
  useCancelarProcessamento,
  useCertidaoConsulta,
  useCertidaoConsultas,
  useCopiarTranscricao,
  useCreateConsulta,
  useDeleteConsulta,
  useDownloadTranscricaoPdf,
  useMintResultadoUrl,
  useReprocessarConsulta,
  useTjspFila,
} from "@/hooks/useCertidoes";
import type { CertidaoConsulta, CertidaoJaValida, ConsultaCreateData } from "@/hooks/useCertidoes";
import { api } from "@/lib/api";
import { apiUrl } from "@/lib/apiBase";
import { authenticatedFetch, downloadFile, triggerBlobDownload } from "@/lib/file-download";
import { formatDate } from "@/lib/utils";
import { RESULTADO_VALOR_LABELS, RESULTADO_VALOR_VARIANT } from "@/types/certidoesEstruturadas";

// --------------- Constants ---------------

const PAGE_SIZE = 50;

const CONSULTA_STATUS_CONFIG: Record<
  string,
  { label: string; variant: "default" | "secondary" | "outline" | "destructive" }
> = {
  pendente: { label: "Pendente", variant: "outline" },
  processando: { label: "Processando", variant: "secondary" },
  concluida: { label: "Concluída", variant: "default" },
  erro: { label: "Erro", variant: "destructive" },
};

const RESULTADO_STATUS_ICON: Record<
  string,
  { icon: typeof Clock; color: string; label?: string }
> = {
  pendente: { icon: Clock, color: "text-muted-foreground" },
  processando: { icon: Loader2, color: "text-info" },
  // `na_fila` is the TJSP rate-limit queue, not generic pending — the label
  // says so, otherwise a queued certificate looks indistinguishable from a
  // stalled one.
  na_fila: { icon: Clock, color: "text-muted-foreground", label: "Pendente (TJSP)" },
  sucesso: { icon: CheckCircle, color: "text-success" },
  erro: { icon: XCircle, color: "text-destructive" },
};

// --------------- Form Schema ---------------

const consultaSchema = z.object({
  tipo_documento: z.enum(["cpf", "cnpj"]),
  documento: z.string().min(11, "Documento é obrigatório").max(18),
  nome: z.string().min(2, "Nome é obrigatório").max(200),
  data_nascimento: z.string().optional(),
  // `''` is the Select's cleared value — allowed through validation and
  // normalised to `undefined` in `handleCreate`.
  genero: z.enum(["M", "F"]).optional().or(z.literal("")),
  rg: z.string().optional(),
  nome_mae: z.string().optional(),
  nome_pai: z.string().optional(),
});

type ConsultaFormData = z.infer<typeof consultaSchema>;

// --------------- Component ---------------

export default function Certidoes() {
  const [busca, setBusca] = useState("");
  const [filtroStatus, setFiltroStatus] = useState("todos");
  const [page, setPage] = useState(1);
  const [dialogAberto, setDialogAberto] = useState(false);
  // TJSP automation is opt-in per consulta and OFF by default — the office
  // does not use it yet. Off ⇒ the backend creates no TJSP resultado at all.
  const [incluirTjsp, setIncluirTjsp] = useState(false);
  const [detalheId, setDetalheId] = useState<string | null>(null);
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [expandedAnalise, setExpandedAnalise] = useState<string | null>(null);

  const consultasQuery = useCertidaoConsultas({
    busca: busca || undefined,
    status: filtroStatus !== "todos" ? filtroStatus : undefined,
    page,
    pageSize: PAGE_SIZE,
  });
  // Memoised, not a bare `?? []`: the fallback allocates a new array on every
  // render, which would make the `summary` memo below recompute every render
  // (it is keyed on this) — ERP carries that bug and eslint flags it.
  const consultas = useMemo(() => consultasQuery.data?.data ?? [], [consultasQuery.data]);
  const totalConsultas = consultasQuery.data?.pagination.total ?? 0;
  const totalPages = Math.max(1, consultasQuery.data?.pagination.total_pages ?? 1);

  // Deleting the last row of the last page leaves `page` past the end: step
  // back instead of showing "nenhuma consulta" over a populated list. Not
  // while the previous page's data stands in for the one being loaded.
  useEffect(() => {
    if (consultasQuery.data && !consultasQuery.isPlaceholderData && page > totalPages) {
      setPage(totalPages);
    }
  }, [consultasQuery.data, consultasQuery.isPlaceholderData, page, totalPages]);

  // Two loading signals off `data`, never `isLoading` and never a bare
  // `isFetching` — KB § PATTERNS/frontend/lying-loading-state.md. The skeleton
  // shows only when there is genuinely nothing to show; a refetch (the 3s
  // progress poll, or a filter change) shows the existing table plus a
  // discreet spinner. Gating the table on `isFetching` would unmount it every
  // three seconds while a consulta processes.
  const showConsultasSkeleton = consultasQuery.isPending && !consultasQuery.data;
  const isRefreshingConsultas = consultasQuery.isFetching && !!consultasQuery.data;

  const detalheQuery = useCertidaoConsulta(detalheId || undefined);
  const detalhe = detalheQuery.data;
  const showDetalheSkeleton = !!detalheId && detalheQuery.isPending && !detalheQuery.data;

  const { data: tjspFila } = useTjspFila();
  const createMutation = useCreateConsulta();
  const reprocessarMutation = useReprocessarConsulta();
  const deleteMutation = useDeleteConsulta();
  const cancelarMutation = useCancelarProcessamento();

  // ABNT formatting project (`projects/abnt-formatting-CONTRACT.md` § 6) —
  // transcript retrieval for a resultado with `tem_transcricao === true`.
  // `copiedId` mirrors Matrículas' own "Copiado" checkmark: a per-row flash,
  // not a `Set` — only one row can be mid-copy at a time from a single click.
  const downloadTranscricaoPdf = useDownloadTranscricaoPdf();
  const { copiar: copiarTranscricao, activeId: copiandoId } = useCopiarTranscricao();
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const handleCopiarTranscricao = (resultadoId: string) => {
    copiarTranscricao(resultadoId, () => {
      setCopiedId(resultadoId);
      setTimeout(() => setCopiedId((current) => (current === resultadoId ? null : current)), 2000);
    });
  };

  // Live countdown for TJSP cooldown. The server is polled every 15s; without
  // a local 1s tick between polls the bar sits still long enough to read as
  // broken. Re-seeded (not accumulated) from each server value, so the local
  // clock can never drift away from the truth.
  const [cooldownSegs, setCooldownSegs] = useState(0);
  useEffect(() => {
    if (!tjspFila?.cooldown?.ativo || !tjspFila.cooldown.segundos_restantes) {
      setCooldownSegs(0);
      return;
    }
    setCooldownSegs(tjspFila.cooldown.segundos_restantes);
    // poll-budget: 1s; 0 calls/tick (TJSP cooldown countdown, re-seeded from the server); worst 0/day per open tab; hidden=runs
    const interval = setInterval(() => {
      setCooldownSegs((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(interval);
  }, [tjspFila?.cooldown?.ativo, tjspFila?.cooldown?.segundos_restantes]);

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    watch,
    setValue,
  } = useForm<ConsultaFormData>({
    resolver: zodResolver(consultaSchema),
    defaultValues: {
      tipo_documento: "cpf",
      documento: "",
      nome: "",
      data_nascimento: "",
      genero: "",
      rg: "",
      nome_mae: "",
      nome_pai: "",
    },
  });

  const tipoDocumento = watch("tipo_documento");

  // Counted by the server over every page, not over the rows on screen.
  const summary = consultasQuery.data?.resumo ?? { pendentes: 0, concluidas: 0, erros: 0 };

  const handleCreate = (data: ConsultaFormData) => {
    // Built field-by-field rather than `{...data, overrides}` (ERP's shape) for
    // two reasons: a spread ships every form-only field to the API forever
    // after, and the explicit annotation is what makes the compiler check the
    // form type against the wire type at all. `genero` is a plain truthiness
    // test — `""` is falsy, so the extra `!== ""` ERP carries is dead code the
    // compiler rejects, and truthiness stays correct whether zod infers the
    // cleared value as `""` or `undefined`.
    const payload: ConsultaCreateData = {
      tipo_documento: data.tipo_documento,
      documento: data.documento,
      nome: data.nome,
      genero: data.genero || undefined,
      data_nascimento: data.data_nascimento || undefined,
      rg: data.rg || undefined,
      nome_mae: data.nome_mae || undefined,
      nome_pai: data.nome_pai || undefined,
      incluir_tjsp: incluirTjsp,
    };
    // [Owner 2026-12-24] Ask before buying again what this person already
    // holds — never a block: the office re-emits valid certidões on purpose
    // to renew the deadline. A failed check is said, never skipped silently.
    setConferindo(true);
    previaConsulta({ tipo_documento: payload.tipo_documento, documento: payload.documento, incluir_tjsp: incluirTjsp })
      .then((itens) => {
        if (itens.length) setReemissao({ payload, itens });
        else emitir(payload);
      })
      .catch((e: unknown) => {
        toast.error("Não consegui conferir as certidões já emitidas desta pessoa", {
          description: e instanceof Error ? e.message : "Tente novamente.",
        });
      })
      .finally(() => setConferindo(false));
  };

  const [conferindo, setConferindo] = useState(false);
  const [reemissao, setReemissao] = useState<{ payload: ConsultaCreateData; itens: CertidaoJaValida[] } | null>(null);

  const emitir = (payload: ConsultaCreateData) => {
    createMutation.mutate(payload, {
      onSuccess: () => {
        setReemissao(null);
        setDialogAberto(false);
        reset();
      },
    });
  };

  const handleDelete = () => {
    if (deleteId) {
      deleteMutation.mutate(deleteId);
      setDeleteId(null);
    }
  };

  const handleReprocessar = (id: string) => {
    reprocessarMutation.mutate(id);
  };

  const [downloadingZip, setDownloadingZip] = useState<string | null>(null);

  const handleDownloadAll = async (consulta: CertidaoConsulta) => {
    setDownloadingZip(consulta.id);
    try {
      // Raw fetch, not the `api` client: the response is a ZIP, and the client
      // parses every response as JSON.
      const url = apiUrl(`/api/certidoes/consultas/${consulta.id}/download-zip`);
      const resp = await authenticatedFetch(url);
      if (!resp.ok) {
        const err = await resp.json().catch(() => null);
        throw new Error(err?.detail || "Erro ao baixar certidões");
      }
      const blob = await resp.blob();
      const zipName = `certidoes_${consulta.nome.replace(/\s+/g, "_").slice(0, 50)}_${consulta.documento ?? "sem_documento"}.zip`;
      triggerBlobDownload(blob, zipName);
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Erro ao baixar certidões";
      toast.error(msg);
    } finally {
      setDownloadingZip(null);
    }
  };

  const handleDownload = (url: string, filename: string) => downloadFile(url, filename);

  // `arquivo_url` is an opaque handle — usually a bucket KEY, not a URL — so an
  // `<a href>` to it resolved against this SPA and answered "Not Found". Viewing
  // goes through the same signed-URL mint (LGPD-logged) the per-parte panel uses.
  const mintUrl = useMintResultadoUrl();
  const handleVisualizar = (resultadoId: string) =>
    mintUrl.mutate(
      { resultadoId, intent: "view" },
      { onSuccess: (res) => window.open(res.url, "_blank", "noopener,noreferrer") },
    );

  const uploadInputRef = useRef<HTMLInputElement>(null);
  const [uploadingId, setUploadingId] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const handleUploadClick = (resultadoId: string) => {
    setUploadingId(resultadoId);
    uploadInputRef.current?.click();
  };

  // Every refusal — the client-side PDF check and the server's — is drawn
  // on the page with the file name (seed upload-refusal organ), not only a
  // toast. KB § PATTERNS/frontend/silent-refusal.md.
  const envio = useUploadDocumento(
    async (file: File, resultadoId: string) => {
      const formData = new FormData();
      formData.append("file", file);
      // `api.upload`, not a hand-rolled multipart fetch: `api.post` would
      // JSON.stringify the FormData into `"{}"` and the endpoint would 422.
      // ERP hand-rolled this because it predates the seed's `upload` method.
      await api.upload(`/api/certidoes/resultados/${resultadoId}/upload`, formData);
      toast.success("Certidão enviada com sucesso!");
      queryClient.invalidateQueries({ queryKey: ["certidao-consulta"] });
      queryClient.invalidateQueries({ queryKey: ["certidao-consultas"] });
    },
    { aceitos: ["application/pdf"], mensagemTipo: () => "apenas arquivos PDF são aceitos." },
  );

  const handleFileSelected = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    // Reset immediately so re-picking the SAME file still fires `change`.
    e.target.value = "";
    if (!file || !uploadingId) return;
    try {
      await envio.enviar(file, uploadingId);
    } finally {
      setUploadingId(null);
    }
  };

  const closeDetalhe = () => {
    setDetalheId(null);
    setExpandedAnalise(null);
  };

  return (
    <div className="container mx-auto p-6 space-y-6">
      {/* Hidden file input for manual certificate upload */}
      <input
        ref={uploadInputRef}
        type="file"
        accept="application/pdf"
        className="hidden"
        data-testid="upload-input"
        onChange={handleFileSelected}
      />
      <UploadErro erro={envio.erro} onDismiss={envio.limpar} className="text-sm" data-testid="certidoes-upload-erro" />

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Certidões Negativas</h1>
          <p className="text-muted-foreground">
            Emissão automatizada de certidões com análise por IA
          </p>
        </div>
        <div className="flex items-center gap-3">
          {/* Indicator only — never an early return. */}
          {isRefreshingConsultas && (
            <span
              className="flex items-center gap-1.5 text-xs text-muted-foreground"
              data-testid="consultas-refreshing"
            >
              <Loader2 className="h-3 w-3 animate-spin" />
              Atualizando...
            </span>
          )}
          <Button
            onClick={() => {
              reset();
              setIncluirTjsp(false);
              setDialogAberto(true);
            }}
          >
            <Plus className="h-4 w-4 mr-2" />
            Nova Consulta
          </Button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Em Processamento</CardTitle>
            <Loader2 className="h-4 w-4 text-info" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{summary.pendentes}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Concluídas</CardTitle>
            <CheckCircle className="h-4 w-4 text-success" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{summary.concluidas}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Com Erros</CardTitle>
            <AlertCircle className="h-4 w-4 text-destructive" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{summary.erros}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total</CardTitle>
            <FileCheck className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalConsultas}</div>
          </CardContent>
        </Card>
      </div>

      {/* TJSP Queue Status */}
      {tjspFila && (tjspFila.total_na_fila > 0 || tjspFila.cooldown.ativo) && (
        <Card
          className="border-warning/40 bg-warning-light/50"
          data-testid="tjsp-fila"
        >
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Timer className="h-4 w-4 text-warning-foreground" />
              Fila TJSP
              <Badge variant="outline" className="ml-auto text-warning-foreground border-warning/40">
                {tjspFila.total_na_fila} na fila
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {/* Cooldown bar */}
            {tjspFila.cooldown.ativo && cooldownSegs > 0 && (
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>Cooldown TJSP (limite: 1 request / 30 min)</span>
                  <span
                    className="font-mono font-medium text-warning-foreground"
                    data-testid="tjsp-cooldown-countdown"
                  >
                    {Math.floor(cooldownSegs / 60)}:{String(cooldownSegs % 60).padStart(2, "0")}
                  </span>
                </div>
                <Progress
                  value={
                    ((tjspFila.cooldown.segundos_restantes! - cooldownSegs) /
                      tjspFila.cooldown.segundos_restantes!) *
                    100
                  }
                  className="h-1.5"
                />
              </div>
            )}

            {/* Queue items */}
            {tjspFila.items.length > 0 && (
              <div className="space-y-1.5">
                {tjspFila.items.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center gap-3 text-sm rounded-md bg-white dark:bg-background px-3 py-2 border"
                  >
                    <span className="font-mono text-xs text-muted-foreground w-5 text-center">
                      #{item.posicao}
                    </span>
                    <span className="font-medium truncate flex-1">{item.nome}</span>
                    <span className="text-xs text-muted-foreground">
                      {item.tipo_documento.toUpperCase()}: {item.documento ?? "não informado"}
                    </span>
                    <Clock className="h-3 w-3 text-muted-foreground shrink-0" />
                  </div>
                ))}
              </div>
            )}

            {!tjspFila.cooldown.ativo && tjspFila.total_na_fila > 0 && (
              <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                <Loader2 className="h-3 w-3 animate-spin" />
                Processando proximo item da fila...
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Buscar por nome ou documento..."
                value={busca}
                onChange={(e) => {
                  setBusca(e.target.value);
                  setPage(1);
                }}
                className="pl-10"
                data-testid="busca-input"
              />
            </div>
            <Select
              value={filtroStatus}
              onValueChange={(v) => {
                setFiltroStatus(v);
                setPage(1);
              }}
            >
              <SelectTrigger className="w-[180px]">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="todos">Todos os status</SelectItem>
                <SelectItem value="pendente">Pendente</SelectItem>
                <SelectItem value="processando">Processando</SelectItem>
                <SelectItem value="concluida">Concluída</SelectItem>
                <SelectItem value="erro">Erro</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* A refresh that fails while we still hold data: keep showing the data,
          say so inline. Blanking a populated table on a transient poll error
          would be the lying-loading-state failure in its other direction. */}
      {consultasQuery.isError && !!consultasQuery.data && (
        <div
          className="flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm text-destructive"
          data-testid="consultas-stale-error"
        >
          <AlertCircle className="h-4 w-4 shrink-0" />
          Não foi possível atualizar a lista. Exibindo os dados anteriores.
        </div>
      )}

      {/* Consultas List */}
      {showConsultasSkeleton ? (
        <Card>
          <CardContent className="pt-6">
            <TableSkeleton rows={4} columns={4} />
          </CardContent>
        </Card>
      ) : consultasQuery.isError && !consultasQuery.data ? (
        <Card data-testid="consultas-error">
          <CardContent className="py-12 text-center text-muted-foreground">
            <AlertCircle className="h-12 w-12 mx-auto mb-4 text-destructive opacity-70" />
            <p className="text-lg">Erro ao carregar consultas</p>
            <p className="text-sm mt-1">
              {consultasQuery.error instanceof Error
                ? consultasQuery.error.message
                : "Tente novamente em instantes."}
            </p>
            <Button
              variant="outline"
              className="mt-4"
              onClick={() => consultasQuery.refetch()}
            >
              <RefreshCw className="h-4 w-4 mr-2" />
              Tentar novamente
            </Button>
          </CardContent>
        </Card>
      ) : consultas.length === 0 ? (
        <Card data-testid="consultas-empty">
          <CardContent className="py-12 text-center text-muted-foreground">
            <ShieldCheck className="h-12 w-12 mx-auto mb-4 opacity-50" />
            <p className="text-lg">Nenhuma consulta encontrada</p>
            <p className="text-sm mt-1">Crie uma nova consulta para emitir certidões</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3" data-testid="consultas-list">
          {consultas.map((consulta) => {
            const statusConfig =
              CONSULTA_STATUS_CONFIG[consulta.status] || CONSULTA_STATUS_CONFIG.pendente;
            const total = consulta.total_certidoes || 1;
            const successPct = (consulta.concluidas / total) * 100;
            const errorPct = ((consulta.erros || 0) / total) * 100;
            const isProcessing =
              consulta.status === "pendente" || consulta.status === "processando";

            return (
              <Card key={consulta.id} className="hover:shadow-md transition-shadow">
                <CardContent className="pt-6">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 mb-2">
                        {consulta.tipo_documento === "cpf" ? (
                          <User className="h-5 w-5 text-muted-foreground shrink-0" />
                        ) : (
                          <Building2 className="h-5 w-5 text-muted-foreground shrink-0" />
                        )}
                        <h3 className="font-semibold text-lg truncate">{consulta.nome}</h3>
                        <Badge variant={statusConfig.variant}>{statusConfig.label}</Badge>
                      </div>

                      <div className="flex items-center gap-4 text-sm text-muted-foreground mb-3">
                        <span>
                          {consulta.tipo_documento.toUpperCase()}: {consulta.documento ?? "não informado"}
                        </span>
                        <span>{formatDate(consulta.created_at)}</span>
                      </div>

                      <div className="flex items-center gap-3">
                        {/* Two-segment bar: success fills from the left, errors
                            stack immediately after it, so "6 of 8 done, 1 of
                            those failed" is one glance rather than two. */}
                        <div className="relative flex-1 h-2 overflow-hidden rounded-full bg-secondary/20">
                          <div
                            className="absolute inset-y-0 left-0 bg-primary transition-all duration-500"
                            style={{ width: `${successPct}%` }}
                          />
                          <div
                            className="absolute inset-y-0 bg-destructive transition-all duration-500"
                            style={{ left: `${successPct}%`, width: `${errorPct}%` }}
                          />
                        </div>
                        <span className="text-sm text-muted-foreground whitespace-nowrap">
                          {consulta.concluidas}/{consulta.total_certidoes}
                        </span>
                        {isProcessing && (
                          <Loader2 className="h-4 w-4 animate-spin text-info" />
                        )}
                      </div>
                    </div>

                    <div className="flex gap-2 shrink-0">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setDetalheId(consulta.id)}
                      >
                        <Eye className="h-3 w-3 mr-1" />
                        Detalhes
                      </Button>
                      {consulta.concluidas > 0 && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleDownloadAll(consulta)}
                          disabled={downloadingZip === consulta.id}
                        >
                          {downloadingZip === consulta.id ? (
                            <Loader2 className="h-3 w-3 mr-1 animate-spin" />
                          ) : (
                            <Download className="h-3 w-3 mr-1" />
                          )}
                          Baixar Tudo
                        </Button>
                      )}
                      {isProcessing && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => cancelarMutation.mutate(consulta.id)}
                          disabled={cancelarMutation.isPending}
                        >
                          {cancelarMutation.isPending ? (
                            <Loader2 className="h-3 w-3 mr-1 animate-spin" />
                          ) : (
                            <XCircle className="h-3 w-3 mr-1" />
                          )}
                          Cancelar
                        </Button>
                      )}
                      {consulta.status === "erro" && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleReprocessar(consulta.id)}
                          disabled={reprocessarMutation.isPending}
                        >
                          <RefreshCw className="h-3 w-3 mr-1" />
                          Reprocessar
                        </Button>
                      )}
                      <Button
                        size="sm"
                        variant="ghost"
                        aria-label={`Excluir consulta ${consulta.nome}`}
                        onClick={() => setDeleteId(consulta.id)}
                      >
                        <Trash2 className="h-3 w-3 text-muted-foreground" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Hidden on a single page; stays while the next page loads. */}
      {consultas.length > 0 && totalPages > 1 && (
        <div className="flex items-center justify-between" data-testid="consultas-pagination">
          <p className="text-sm text-muted-foreground">
            Página {page} de {totalPages} ({totalConsultas} consultas)
          </p>
          <div className="flex gap-1">
            <Button
              variant="outline"
              size="icon"
              aria-label="Página anterior"
              disabled={page === 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button
              variant="outline"
              size="icon"
              aria-label="Próxima página"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}

      {/* Create Consulta Dialog */}
      <Dialog open={dialogAberto} onOpenChange={setDialogAberto}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Nova Consulta de Certidões</DialogTitle>
            <DialogDescription>
              Preencha os dados para emitir as certidões negativas automaticamente.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmit(handleCreate)} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>Tipo de Documento</Label>
                <Select
                  value={tipoDocumento}
                  onValueChange={(v) => setValue("tipo_documento", v as "cpf" | "cnpj")}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="cpf">CPF - Pessoa Física</SelectItem>
                    <SelectItem value="cnpj">CNPJ - Pessoa Jurídica</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Documento</Label>
                <Input {...register("documento")} placeholder="Apenas números" />
                {errors.documento && (
                  <p className="text-sm text-destructive mt-1">{errors.documento.message}</p>
                )}
              </div>
            </div>

            <div>
              <Label>Nome Completo / Razão Social</Label>
              <Input {...register("nome")} placeholder="Nome completo ou razão social" />
              {errors.nome && (
                <p className="text-sm text-destructive mt-1">{errors.nome.message}</p>
              )}
            </div>

            {tipoDocumento === "cpf" && (
              <>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>Data de Nascimento</Label>
                    <Input type="date" {...register("data_nascimento")} />
                  </div>
                  <div>
                    <Label>Gênero</Label>
                    <Select
                      value={watch("genero") || ""}
                      onValueChange={(v) => setValue("genero", v as "M" | "F" | "")}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Selecione" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="M">Masculino</SelectItem>
                        <SelectItem value="F">Feminino</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div>
                  <Label>RG (opcional - melhora resultados TJSP)</Label>
                  <Input {...register("rg")} placeholder="Número do RG" />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>Nome da Mãe</Label>
                    <Input {...register("nome_mae")} />
                  </div>
                  <div>
                    <Label>Nome do Pai</Label>
                    <Input {...register("nome_pai")} />
                  </div>
                </div>
              </>
            )}

            <div className="flex items-center justify-between rounded-md border p-3">
              <div className="space-y-0.5">
                <Label htmlFor="nova-consulta-incluir-tjsp">Certidões TJSP: e-SAJ e e-PROC (automação)</Label>
                <p className="text-xs text-muted-foreground">
                  {incluirTjsp
                    ? "Ativada — os pedidos são feitos ao TJSP. O PDF do e-SAJ é buscado sozinho (pessoa física exige RG); o do e-PROC chega por e-mail e é anexado à mão."
                    : "Desativada — a certidão TJSP não será solicitada nesta consulta."}
                </p>
              </div>
              <Switch
                id="nova-consulta-incluir-tjsp"
                checked={incluirTjsp}
                onCheckedChange={setIncluirTjsp}
              />
            </div>

            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setDialogAberto(false)}>
                Cancelar
              </Button>
              <Button type="submit" disabled={createMutation.isPending || conferindo}>
                {createMutation.isPending || conferindo ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Iniciando...
                  </>
                ) : (
                  <>
                    <FileCheck className="h-4 w-4 mr-2" />
                    Emitir Certidões
                  </>
                )}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Detail Dialog */}
      <Dialog open={!!detalheId} onOpenChange={closeDetalhe}>
        <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Detalhes da Consulta</DialogTitle>
            {detalhe && (
              <DialogDescription>
                {detalhe.nome} - {detalhe.tipo_documento.toUpperCase()}: {detalhe.documento ?? "não informado"}
              </DialogDescription>
            )}
          </DialogHeader>

          {showDetalheSkeleton && (
            <div data-testid="detalhe-skeleton">
              <TableSkeleton rows={5} columns={4} />
            </div>
          )}

          {!showDetalheSkeleton && detalheQuery.isError && !detalhe && (
            <div
              className="py-8 text-center text-muted-foreground"
              data-testid="detalhe-error"
            >
              <AlertCircle className="h-10 w-10 mx-auto mb-3 text-destructive opacity-70" />
              <p>Erro ao carregar os detalhes da consulta</p>
              <Button
                variant="outline"
                className="mt-4"
                onClick={() => detalheQuery.refetch()}
              >
                <RefreshCw className="h-4 w-4 mr-2" />
                Tentar novamente
              </Button>
            </div>
          )}

          {detalhe && (
            <div className="space-y-4">
              {/* Progress */}
              {(() => {
                const total = detalhe.total_certidoes || 1;
                const sPct = (detalhe.concluidas / total) * 100;
                const ePct = ((detalhe.erros || 0) / total) * 100;
                return (
                  <div className="flex items-center gap-3">
                    <div className="relative flex-1 h-3 overflow-hidden rounded-full bg-secondary/20">
                      <div
                        className="absolute inset-y-0 left-0 bg-primary transition-all duration-500"
                        style={{ width: `${sPct}%` }}
                      />
                      <div
                        className="absolute inset-y-0 bg-destructive transition-all duration-500"
                        style={{ left: `${sPct}%`, width: `${ePct}%` }}
                      />
                    </div>
                    <Badge variant={CONSULTA_STATUS_CONFIG[detalhe.status]?.variant || "outline"}>
                      {CONSULTA_STATUS_CONFIG[detalhe.status]?.label || detalhe.status}
                    </Badge>
                  </div>
                );
              })()}

              {/* Results Table */}
              {(detalhe.resultados || []).length === 0 ? (
                <p
                  className="py-8 text-center text-sm text-muted-foreground"
                  data-testid="detalhe-empty"
                >
                  Nenhuma certidao nesta consulta ainda.
                </p>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-8">#</TableHead>
                      <TableHead>Certidão</TableHead>
                      <TableHead className="w-24">Status</TableHead>
                      <TableHead className="w-24">Ações</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {(detalhe.resultados || []).map((resultado) => {
                      const statusIcon =
                        RESULTADO_STATUS_ICON[resultado.status] || RESULTADO_STATUS_ICON.pendente;
                      const StatusIcon = statusIcon.icon;
                      const isExpanded = expandedAnalise === resultado.id;

                      return (
                        <Fragment key={resultado.id}>
                          <TableRow>
                            <TableCell className="font-mono text-sm">{resultado.ordem}</TableCell>
                            <TableCell>
                              <div className="flex items-center gap-2">
                                <FileText className="h-4 w-4 text-muted-foreground shrink-0" />
                                <span className="font-medium">{resultado.nome_display}</span>
                              </div>
                              {resultado.erro_mensagem && (
                                <p className="text-xs text-destructive mt-1">
                                  {resultado.erro_mensagem}
                                </p>
                              )}
                              {/* Structured fields (contract automation F1,
                                  migration 107) — read-only here; editing and
                                  confirming lives in `CertidoesPartePanel`,
                                  the per-parte surface this page's consultas
                                  can be linked to via `vincular-parte`. */}
                              {(resultado.resultado || resultado.numero || resultado.validade_ate) && (
                                <div className="flex flex-wrap items-center gap-1.5 mt-1">
                                  {resultado.resultado && (
                                    <Badge
                                      variant={RESULTADO_VALOR_VARIANT[resultado.resultado]}
                                      className="text-[10px]"
                                    >
                                      {RESULTADO_VALOR_LABELS[resultado.resultado]}
                                    </Badge>
                                  )}
                                  {resultado.numero && (
                                    <span className="text-xs text-muted-foreground">
                                      Nº {resultado.numero}
                                    </span>
                                  )}
                                  {resultado.validade_ate && (
                                    <span className="text-xs text-muted-foreground">
                                      Válida até {formatDate(resultado.validade_ate)}
                                    </span>
                                  )}
                                </div>
                              )}
                            </TableCell>
                            <TableCell>
                              <div className={`flex items-center gap-1.5 ${statusIcon.color}`}>
                                <StatusIcon
                                  className={`h-4 w-4 ${resultado.status === "processando" ? "animate-spin" : ""}`}
                                />
                                <span className="text-sm capitalize">
                                  {statusIcon.label || resultado.status}
                                </span>
                              </div>
                            </TableCell>
                            <TableCell>
                              <div className="flex gap-1">
                                {resultado.analise_ia && (
                                  <Button
                                    size="sm"
                                    variant="ghost"
                                    aria-label={`Analise IA ${resultado.nome_display}`}
                                    onClick={() =>
                                      setExpandedAnalise(isExpanded ? null : resultado.id)
                                    }
                                  >
                                    <ChevronDown
                                      className={`h-3 w-3 transition-transform duration-300 ${isExpanded ? "rotate-180" : ""}`}
                                    />
                                  </Button>
                                )}
                                {resultado.arquivo_url && (
                                  <>
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      title="Abrir em nova guia"
                                      aria-label={`Visualizar ${resultado.nome_display}`}
                                      disabled={mintUrl.isPending}
                                      onClick={() => handleVisualizar(resultado.id)}
                                    >
                                      <ExternalLink className="h-3 w-3" />
                                    </Button>
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      title="Download"
                                      aria-label={`Download ${resultado.nome_display}`}
                                      onClick={() =>
                                        handleDownload(
                                          resultado.arquivo_url!,
                                          resultado.arquivo_nome || "certidao.pdf",
                                        )
                                      }
                                    >
                                      <Download className="h-3 w-3" />
                                    </Button>
                                  </>
                                )}
                                {resultado.tem_transcricao === true && (
                                  <>
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      title="Transcrição PDF"
                                      aria-label={`Transcrição PDF ${resultado.nome_display}`}
                                      disabled={
                                        downloadTranscricaoPdf.isPending &&
                                        downloadTranscricaoPdf.variables?.resultadoId === resultado.id
                                      }
                                      onClick={() =>
                                        downloadTranscricaoPdf.mutate({
                                          resultadoId: resultado.id,
                                          filename: `${resultado.tipo}_transcricao.pdf`,
                                        })
                                      }
                                    >
                                      {downloadTranscricaoPdf.isPending &&
                                      downloadTranscricaoPdf.variables?.resultadoId === resultado.id ? (
                                        <Loader2 className="h-3 w-3 animate-spin" />
                                      ) : (
                                        <FileDown className="h-3 w-3" />
                                      )}
                                    </Button>
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      title="Copiar transcrição"
                                      aria-label={`Copiar transcrição ${resultado.nome_display}`}
                                      disabled={copiandoId === resultado.id}
                                      onClick={() => handleCopiarTranscricao(resultado.id)}
                                    >
                                      {copiedId === resultado.id ? (
                                        <Check className="h-3 w-3" />
                                      ) : (
                                        <Copy className="h-3 w-3" />
                                      )}
                                    </Button>
                                  </>
                                )}
                                {resultado.status !== "sucesso" &&
                                  resultado.status !== "processando" && (
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      title="Upload manual"
                                      aria-label={`Upload manual ${resultado.nome_display}`}
                                      onClick={() => handleUploadClick(resultado.id)}
                                      disabled={uploadingId === resultado.id}
                                    >
                                      {uploadingId === resultado.id ? (
                                        <Loader2 className="h-3 w-3 animate-spin" />
                                      ) : (
                                        <Upload className="h-3 w-3" />
                                      )}
                                    </Button>
                                  )}
                              </div>
                            </TableCell>
                          </TableRow>
                          {resultado.analise_ia && (
                            <TableRow>
                              <TableCell colSpan={4} className="p-0">
                                {/* grid-template-rows 0fr→1fr: animates to the
                                    content's natural height without measuring it. */}
                                <div
                                  className="grid transition-[grid-template-rows] duration-300 ease-in-out"
                                  style={{ gridTemplateRows: isExpanded ? "1fr" : "0fr" }}
                                >
                                  <div className="overflow-hidden">
                                    <div className="bg-muted/50 rounded-lg p-4 m-2 text-sm whitespace-pre-wrap">
                                      <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-muted-foreground uppercase">
                                        <ShieldCheck className="h-3 w-3" />
                                        Analise IA
                                      </div>
                                      {resultado.analise_ia}
                                    </div>
                                  </div>
                                </div>
                              </TableCell>
                            </TableRow>
                          )}
                        </Fragment>
                      );
                    })}
                  </TableBody>
                </Table>
              )}

              {/* Action buttons */}
              <div className="flex justify-end gap-2">
                {detalhe.concluidas > 0 && (
                  <Button
                    variant="outline"
                    onClick={() => handleDownloadAll(detalhe)}
                    disabled={downloadingZip === detalhe.id}
                  >
                    {downloadingZip === detalhe.id ? (
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <Download className="h-4 w-4 mr-2" />
                    )}
                    Baixar Tudo (.zip)
                  </Button>
                )}
                {(detalhe.status === "pendente" || detalhe.status === "processando") && (
                  <Button
                    variant="outline"
                    onClick={() => cancelarMutation.mutate(detalhe.id)}
                    disabled={cancelarMutation.isPending}
                  >
                    {cancelarMutation.isPending ? (
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <XCircle className="h-4 w-4 mr-2" />
                    )}
                    Cancelar Processamento
                  </Button>
                )}
                {detalhe.resultados?.some((r) => r.status === "erro") && (
                  <Button
                    variant="outline"
                    onClick={() => handleReprocessar(detalhe.id)}
                    disabled={reprocessarMutation.isPending}
                  >
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Reprocessar Certidões com Erro
                  </Button>
                )}
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={closeDetalhe}>
              Fechar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Re-emission confirmation (owner 2026-12-24) */}
      <AlertDialog open={!!reemissao} onOpenChange={(aberto) => !aberto && setReemissao(null)}>
        <AlertDialogContent data-testid="confirmar-reemissao">
          <AlertDialogHeader>
            <AlertDialogTitle>Esta pessoa já tem certidões</AlertDialogTitle>
            <AlertDialogDescription>
              Estas certidões ainda estão válidas ou sendo emitidas. Emitir de novo renova o prazo, mas cada
              uma é cobrada outra vez.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <ul className="space-y-1 text-sm" data-testid="reemissao-itens">
            {reemissao?.itens.map((i) => (
              <li key={i.tipo} className="flex justify-between gap-3">
                <span>{i.nome}</span>
                <span className="text-muted-foreground">
                  {i.situacao === "valida"
                    ? `válida até ${i.vence_em ? formatDate(i.vence_em) : "—"}`
                    : i.situacao === "em_emissao"
                      ? "sendo emitida agora"
                      : "pedido ao TJSP aguardando"}
                </span>
              </li>
            ))}
          </ul>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={createMutation.isPending}>Cancelar</AlertDialogCancel>
            <Button
              variant="outline"
              disabled={createMutation.isPending}
              onClick={() => reemissao && emitir({ ...reemissao.payload, pular_validas: true })}
            >
              Emitir só as que faltam
            </Button>
            <Button
              disabled={createMutation.isPending}
              onClick={() => reemissao && emitir(reemissao.payload)}
            >
              Emitir todas de novo
            </Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Excluir Consulta</AlertDialogTitle>
            <AlertDialogDescription>
              Tem certeza que deseja excluir esta consulta e todas as certidões associadas? Esta
              acao nao pode ser desfeita.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-destructive hover:bg-destructive/90"
            >
              Excluir
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
