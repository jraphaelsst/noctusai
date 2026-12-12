/**
 * `<NegociacaoEstruturadaPanel/>` — itemised deal terms: parcelas, quem
 * recebe cada uma, intermediários, posse and permuta. This is the source a
 * generated contract is drafted from — `completude.faltando` names exactly
 * what a contract cannot be drafted without yet.
 *
 * Self-contained: takes only `clienteId`, owns every query/mutation itself
 * via `@/hooks/useNegociacaoEstruturada`, and renders all four states.
 *
 * 🔴 EVERY MONEY VALUE STAYS A STRING, END TO END.
 * Same rule as `@/hooks/useNegociacao` and `@/types/negociacaoEstruturada` —
 * `Decimal` on the wire, never `Number()`'d except for the two DISPLAY-ONLY
 * exceptions below (never composed into a new amount):
 *   - `exibirMoeda` — formats for READING (pt-BR currency), value untouched.
 *   - `isZeroDecimal` — a pure STRING pattern match, not a float comparison,
 *     used only to decide the saldo indicator's colour.
 */
import { useEffect, useState } from "react";
import { toast } from "sonner";
import {
  AlertCircle,
  AlertTriangle,
  Check,
  Handshake,
  Loader2,
  Pencil,
  Plus,
  Scissors,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
// `Table` has no local copy in this product — the seed primitive is the
// canonical source, same sourcing decision `pages/Certidoes.tsx` documents.
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@noctusai/seed/components/ui/table";

import { usePermutaAtivos } from "@/hooks/usePermutas";
import { formatarDocumento, limparDocumento } from "@/lib/utils";
import {
  useNegociacaoConflitos,
  useResolverNegociacaoConflito,
  rotuloConflitoCampo,
  type NegociacaoConflito,
} from "@/hooks/useNegociacao";
import {
  useCreateIntermediario,
  useCreateParcela,
  useDeleteFavorecido,
  useDeleteIntermediario,
  useDeleteParcela,
  useDividirSaldo,
  useReordenarParcelas,
  useNegociacaoEstruturada,
  useNegociacaoPosseMutation,
  useSelecionarFavorecidoRegistro,
  useUpdateIntermediario,
  useUpdateParcela,
} from "@/hooks/useNegociacaoEstruturada";
import {
  INTERMEDIARIO_NATUREZA_LABELS,
  INTERMEDIARIO_TIPO_LABELS,
  PARCELA_TIPO_LABELS,
  type DividirSaldoPayload,
  type IntermediarioCreate,
  type IntermediarioNatureza,
  type IntermediarioTipo,
  type NegociacaoCompletude,
  type NegociacaoEstruturada,
  type NegociacaoFavorecido,
  type NegociacaoIntermediario,
  type NegociacaoParcela,
  type ParcelaCreate,
  type ParcelaTipo,
  type PessoaTipo,
  rotuloNegociacaoFaltando,
  rotuloNegociacaoOrigem,
} from "@/types/negociacaoEstruturada";
import TermosNegocioSection from "@/components/card/TermosNegocioSection";
import NegocioFechamentoCard from "@/components/card/negociacao/NegocioFechamentoCard";
import { FavorecidoCombobox } from "@/components/favorecidos/FavorecidoCombobox";
import { FavorecidoDialog } from "@/components/favorecidos/FavorecidoDialog";
import {
  PARCELA_FORMA_PAGAMENTO_MAX,
  ParcelaFormDialog,
} from "@/components/card/negociacao/ParcelaFormDialog";
import { BotoesOrdem } from "@/components/card/negociacao/BotoesOrdem";
import {
  moverNaLista,
  numeroParcela,
  ordenarPorOrdem,
} from "@/components/card/negociacao/parcelaOrdem";
import { exibirMarco } from "@/components/card/negociacao/marcoPrazo";
import { mensagemErroServidor } from "@/lib/erroServidor";
import { rotuloEspecificacao } from "@/lib/especificacoes";
import { exibirMoeda, exibirVencimento, lerValorDigitado } from "@/lib/moedaDecimal";

type NegociacaoSubtab =
  | "parcelas"
  | "favorecidos"
  | "intermediarios"
  | "posse"
  | "termos";

interface Props {
  clienteId: string;
  /** Subtab shown first. Defaults to "parcelas". */
  defaultSubtab?: NegociacaoSubtab;
  /** §10 — the contract specifications that scope this card
   *  (`especificacoesDoCard`). `null`/absent = legacy: nothing is scoped. */
  especificacoes?: string[] | null;
}

// One section per subtab — no scrolling between sections. The Radix `Tabs`
// spine is the same one `SocialDashboardShell` (YouTube / Meta pages) and the
// card's Certidões subtabs use; the shell itself is a page-level container
// (h1 + `container max-w-7xl`) and cannot be embedded in a modal.
const NEGOCIACAO_SUBTABS: {
  key: NegociacaoSubtab;
  label: string;
  contar?: (d: NegociacaoEstruturada) => number;
}[] = [
  { key: "parcelas", label: "Parcelas", contar: (d) => d.parcelas.length },
  { key: "favorecidos", label: "Favorecidos", contar: (d) => d.favorecidos.length },
  { key: "intermediarios", label: "Intermediários", contar: (d) => d.intermediarios.length },
  { key: "posse", label: "Posse e permuta" },
  { key: "termos", label: "Termos do negócio" },
];

/** §10 — subtabs that exist only for one specification. A subtab not listed
 *  here is about every contract and always shows. */
const SUBTAB_ESPECIFICACAO: Partial<Record<NegociacaoSubtab, string>> = {
  intermediarios: "intermediacao",
};

type VisibilidadeSubtab = "visivel" | "oculta" | "fora";

/**
 * 🔴 NEVER HIDE DATA THAT EXISTS. A subtab whose specification is not
 * selected hides only while it is EMPTY; with rows it stays, flagged "fora
 * das especificações" (`fora`) so the operator sees the contradiction.
 * Legacy (`especificacoes` null) scopes nothing.
 */
export function visibilidadeSubtab(
  key: NegociacaoSubtab,
  especificacoes: readonly string[] | null | undefined,
  quantidade: number | undefined,
): VisibilidadeSubtab {
  const exige = SUBTAB_ESPECIFICACAO[key];
  if (!exige || !especificacoes || especificacoes.includes(exige)) return "visivel";
  return (quantidade ?? 0) > 0 ? "fora" : "oculta";
}

function ForaDasEspecificacoes({ especificacao }: { especificacao: string }) {
  return (
    <p
      className="mb-3 rounded-md border border-warning/40 bg-warning-light p-2 text-xs text-warning-foreground"
      data-testid="negest-fora-especificacoes"
    >
      Fora das especificações do contrato: "{rotuloEspecificacao(especificacao)}" não está
      selecionada, mas há registros aqui. Selecione a especificação na aba Contratos ou remova
      os registros.
    </p>
  );
}

// ─── Backend `max_length` caps, mirrored so a 422 can't be hit by typing ───
// (`ParcelaCreateBody`/`ParcelaPatchBody`, `FavorecidoCreateBody`/
// `FavorecidoPatchBody`, `_IntermediarioQualificacao` — card_hub/schemas.py).
// `maxLength` on the `<Input>`/`<Textarea>` truncates on type AND on paste,
// so these are a hard prevention, not just a hint.
const INTERMEDIARIO_NOME_MAX = 255;
const INTERMEDIARIO_CRECI_MAX = 64;
const INTERMEDIARIO_EMAIL_MAX = 254;
const INTERMEDIARIO_CEP_MAX = 16;
const INTERMEDIARIO_LOGRADOURO_MAX = 255;
const INTERMEDIARIO_NUMERO_MAX = 32;
const INTERMEDIARIO_COMPLEMENTO_MAX = 120;
const INTERMEDIARIO_BAIRRO_MAX = 120;
const INTERMEDIARIO_CIDADE_MAX = 120;
const INTERMEDIARIO_REPRESENTANTE_NOME_MAX = 255;
/** `schemas.py` `representante_creci` / `_regiao` (migration 285). */
const INTERMEDIARIO_REPRESENTANTE_CRECI_MAX = 64;
const INTERMEDIARIO_PAPEL_MAX = 160;

function errorMessage(err: unknown, fallback: string): string {
  return (err as { message?: string } | null)?.message ?? fallback;
}

// ─── Money / date display helpers — READING ONLY, never re-composed ────────
// `exibirMoeda` / `lerValorDigitado` / `exibirVencimento` live in `@/lib/moedaDecimal`
// (shared with the aditivo schedule editor).

/** DISPLAY-ONLY preview of "X% do valor do imóvel" — mirrors `contexto.py`'s
 *  `d.valor_negociado * it.valor / 100` (the intermediário's own base) so an
 *  operator can see the amount BEFORE saving, never composed into a stored
 *  value. `null` when either side isn't a parseable number yet (mid-typing,
 *  or no negotiated value on the card). Found live 2026-09-22: this same
 *  "Valor (%)" field is ALSO used, unlabelled, on the "Divisão da comissão"
 *  panel — where the base is the COMMISSION, not the property price — and a
 *  contract once stated R$ 1.377.500,00 of commission instead of
 *  R$ 87.000,00 because the two panels share the word "%" with different
 *  bases. */
function exibirPercentualDoValor(
  valorNegociado: string | null | undefined,
  pctTexto: string,
): string | null {
  const base = Number(valorNegociado);
  const pct = Number(lerValorDigitado(pctTexto));
  if (!Number.isFinite(base) || !Number.isFinite(pct) || pctTexto.trim() === "") return null;
  return exibirMoeda(String((base * pct) / 100));
}

/** Pure STRING pattern — never floats a decimal to compare it to zero. */
function isZeroDecimal(v: string | null | undefined): boolean {
  if (v == null || v.trim() === "") return true;
  return /^-?0+(\.0+)?$/.test(v.trim());
}

/** A parcela's Valor cell — migration 171 lets `valor` be `null` (a D2
 *  rejection empties it rather than deleting the row, contract §C.4). A
 *  bare "—" reads as "nothing to say"; a null parcela is missing something
 *  it is EXPECTED to have, so it says so. */
function exibirValorParcela(v: string | null | undefined): string {
  if (v == null) return "—, falta";
  return exibirMoeda(v);
}

/** The provenance pill on `valor_negociado` and every parcela/favorecido
 *  row (contract §F). `pendente` = a machine reading nobody has acted on
 *  yet (`origem === "extraido"` and no `confirmado_em`); an already
 *  confirmed reading, a derived suggestion once accepted, and a manual
 *  entry all read as their own label with no "pendente" qualifier. */
function OrigemBadge({
  origem,
  confirmadoEm,
  testId,
}: {
  origem: string | null | undefined;
  confirmadoEm?: string | null;
  testId?: string;
}) {
  if (!origem) return null;
  const pendente = origem === "extraido" && !confirmadoEm;
  return (
    <Badge
      variant={pendente ? "outline" : "secondary"}
      className="text-[10px]"
      data-testid={testId}
    >
      {rotuloNegociacaoOrigem(origem)}
      {pendente ? " — pendente" : ""}
    </Badge>
  );
}

/** H4 pure computation — `valor_negociado − Σsinal − Σ(financiamento+fgts)`,
 *  clamped to never-negative and never offered once an intermediária
 *  already exists (there is nothing left to suggest a REPLACEMENT for; the
 *  operator edits the existing row instead). `null` when there isn't
 *  enough to compute yet, mirroring `NegociacaoCalculo.calculavel`'s own
 *  "not yet, not an error" posture. Returned as a decimal STRING — see the
 *  file header's money rule. */
function calcularSugestaoIntermediaria(data: NegociacaoEstruturada): string | null {
  if (data.valor_negociado == null) return null;
  const total = Number(data.valor_negociado);
  if (!Number.isFinite(total)) return null;
  if (data.parcelas.some((p) => p.tipo === "intermediaria")) return null;

  const somaTipos = (tipos: ParcelaTipo[]) =>
    data.parcelas
      .filter((p) => tipos.includes(p.tipo) && p.valor != null)
      .reduce((acc, p) => acc + Number(p.valor), 0);

  const sinal = somaTipos(["sinal"]);
  const financiamento = somaTipos(["financiamento", "fgts"]);
  const restante = total - sinal - financiamento;
  if (!Number.isFinite(restante) || restante <= 0) return null;
  return restante.toFixed(2);
}

function mascarar(v: string | null | undefined): string {
  if (!v) return "—";
  if (v.length <= 4) return "••••";
  return `••••${v.slice(-4)}`;
}

// ─── Root ───────────────────────────────────────────────────────────────────

export default function NegociacaoEstruturadaPanel({
  clienteId,
  defaultSubtab = "parcelas",
  especificacoes = null,
}: Props) {
  const query = useNegociacaoEstruturada(clienteId);
  // The selected subtab lives ABOVE the loading/error early returns, so a
  // refetch (or a transient error) never resets it to the first one.
  const [subtab, setSubtab] = useState<NegociacaoSubtab>(defaultSubtab);

  // 🔴 Two signals, never `isLoading`. → KB § PATTERNS/frontend/lying-loading-state.md
  const showSkeleton = query.isPending && !query.data;
  const isRefreshing = query.isFetching && !!query.data;

  if (showSkeleton) {
    return (
      <Card data-testid="negest-skeleton">
        <CardHeader>
          <CardTitle>Termos da negociação</CardTitle>
        </CardHeader>
        <CardContent className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" />
          Carregando termos da negociação…
        </CardContent>
      </Card>
    );
  }

  if (query.isError && !query.data) {
    return (
      <Card data-testid="negest-error">
        <CardHeader>
          <CardTitle>Termos da negociação</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-destructive">
            Não foi possível carregar os termos da negociação.
          </p>
          <Button size="sm" variant="outline" onClick={() => query.refetch()}>
            Tentar novamente
          </Button>
        </CardContent>
      </Card>
    );
  }

  const data = query.data as NegociacaoEstruturada;
  const visibilidade = Object.fromEntries(
    NEGOCIACAO_SUBTABS.map(({ key, contar }) => [
      key,
      visibilidadeSubtab(key, especificacoes, contar?.(data)),
    ]),
  ) as Record<NegociacaoSubtab, VisibilidadeSubtab>;
  // A subtab the selection just hid falls back to the first one.
  const subtabAtiva: NegociacaoSubtab = visibilidade[subtab] === "oculta" ? "parcelas" : subtab;

  return (
    <div className="space-y-6" data-testid="negociacao-estruturada-panel">
      {isRefreshing && (
        <p
          className="text-xs text-muted-foreground"
          data-testid="negest-refreshing"
        >
          Atualizando…
        </p>
      )}
      <ConflitosNegociacaoBanner clienteId={clienteId} />
      <CompletudeCard completude={data.completude} />
      <ValorNegociadoCard data={data} />
      <NegocioFechamentoCard clienteId={clienteId} />
      <Tabs
        value={subtabAtiva}
        onValueChange={(v) => setSubtab(v as NegociacaoSubtab)}
      >
        <TabsList
          className="h-auto flex-wrap gap-0.5"
          data-testid="negest-subtabs"
        >
          {NEGOCIACAO_SUBTABS.filter(({ key }) => visibilidade[key] !== "oculta").map(
            ({ key, label, contar }) => (
              <TabsTrigger
                key={key}
                value={key}
                data-testid={`negest-subtab-${key}`}
              >
                {label}
                {contar ? ` (${contar(data)})` : ""}
                {visibilidade[key] === "fora" && (
                  <AlertTriangle
                    className="ml-1 h-3 w-3 text-warning-foreground"
                    aria-label="fora das especificações"
                  />
                )}
              </TabsTrigger>
            ),
          )}
        </TabsList>
        <TabsContent value="parcelas" className="mt-4">
          <ParcelasSection clienteId={clienteId} data={data} />
        </TabsContent>
        <TabsContent value="favorecidos" className="mt-4">
          <FavorecidosSection
            clienteId={clienteId}
            atendimentoId={data.atendimento_id}
            favorecidos={data.favorecidos}
            intermediarios={data.intermediarios}
          />
        </TabsContent>
        <TabsContent value="intermediarios" className="mt-4">
          {visibilidade.intermediarios === "fora" && (
            <ForaDasEspecificacoes especificacao="intermediacao" />
          )}
          <IntermediariosSection
            clienteId={clienteId}
            intermediarios={data.intermediarios}
            favorecidos={data.favorecidos}
            valorNegociado={data.valor_negociado}
          />
        </TabsContent>
        <TabsContent value="posse" className="mt-4">
          <PosseSection clienteId={clienteId} data={data} />
        </TabsContent>
        <TabsContent value="termos" className="mt-4">
          <TermosNegocioSection clienteId={clienteId} data={data} />
        </TabsContent>
      </Tabs>
    </div>
  );
}

// ─── Completude ─────────────────────────────────────────────────────────────

function CompletudeCard({ completude }: { completude: NegociacaoCompletude }) {
  return (
    <Card data-testid="negest-completude">
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base">Completude</CardTitle>
        <Badge variant={completude.completo ? "default" : "outline"}>
          {completude.completo ? "Completo" : "Pendente"}
        </Badge>
      </CardHeader>
      {!completude.completo && completude.faltando.length > 0 && (
        <CardContent>
          <ul className="space-y-1 text-sm text-muted-foreground">
            {completude.faltando.map((item) => (
              <li
                key={item}
                className="flex items-center gap-2"
                data-testid={`negest-completude-faltando-${item}`}
              >
                <AlertCircle className="h-3.5 w-3.5 text-warning-foreground" />
                {rotuloNegociacaoFaltando(item)}
              </li>
            ))}
          </ul>
        </CardContent>
      )}
    </Card>
  );
}

// ─── Valor negociado (read-only here — edited on the Negociação tab,
//     `NegociacaoPanel.tsx`) — provenance badge + the H4 "a distribuir"
//     read-only line (contract §B/§F) ─────────────────────────────────────

function ValorNegociadoCard({ data }: { data: NegociacaoEstruturada }) {
  return (
    <Card data-testid="negest-valor-negociado">
      <CardContent className="flex flex-wrap items-center justify-between gap-2 py-4">
        <div className="flex items-center gap-2">
          <span className="text-sm text-muted-foreground">Valor negociado</span>
          <span className="text-sm font-semibold" data-testid="negest-valor-negociado-valor">
            {exibirMoeda(data.valor_negociado)}
          </span>
          <OrigemBadge
            origem={data.valor_negociado_origem}
            confirmadoEm={data.valor_negociado_confirmado_em}
            testId="negest-valor-negociado-origem"
          />
        </div>
        {data.a_distribuir != null && (
          <span className="text-xs text-muted-foreground" data-testid="negest-a-distribuir">
            Recursos próprios a distribuir: {exibirMoeda(data.a_distribuir)}
          </span>
        )}
      </CardContent>
    </Card>
  );
}

// ─── Conflitos (migration 171 `atendimento_campo_conflitos`, contract
//     §C.6/§E.5) — H2: no document is authoritative, so ANY disagreement
//     opens a conflict here rather than silently overwriting. ────────────

function ConflitosNegociacaoBanner({ clienteId }: { clienteId: string }) {
  const query = useNegociacaoConflitos(clienteId);
  const resolver = useResolverNegociacaoConflito(clienteId);
  const [resolvingId, setResolvingId] = useState<string | null>(null);

  const pendentes = (query.data ?? []).filter((c) => c.status === "pendente");
  if (pendentes.length === 0) return null;

  function handleResolver(c: NegociacaoConflito, decisao: "aceitar" | "rejeitar") {
    setResolvingId(c.id);
    resolver.mutate(
      { conflitoId: c.id, decisao },
      {
        onSettled: () => setResolvingId(null),
        onError: (err: unknown) =>
          toast.error(errorMessage(err, "Não foi possível resolver o conflito.")),
      },
    );
  }

  return (
    <Card data-testid="negest-conflitos">
      <CardHeader className="pb-3">
        <div className="flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-warning-foreground" />
          <CardTitle className="text-sm">
            Conflitos aguardando decisão ({pendentes.length})
          </CardTitle>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {pendentes.map((c) => {
          const resolving = resolvingId === c.id;
          return (
            <div
              key={c.id}
              className="rounded-md border p-3 text-sm"
              data-testid={`negest-conflito-${c.id}`}
            >
              <div className="mb-1 flex items-center justify-between gap-2">
                <span className="font-medium">{rotuloConflitoCampo(c.campo)}</span>
                <Badge variant="outline" className="text-[11px]">
                  {c.origem_proposto}
                </Badge>
              </div>
              <p className="text-xs text-muted-foreground">
                Atual: <span className="font-mono">{c.valor_anterior ?? "—"}</span>
                {" → "}
                proposto: <span className="font-mono">{c.valor_proposto}</span>
              </p>
              <div className="mt-2 flex gap-2">
                <Button
                  size="sm"
                  variant="default"
                  disabled={resolving}
                  onClick={() => handleResolver(c, "aceitar")}
                  data-testid={`negest-conflito-${c.id}-aceitar`}
                >
                  <Check className="mr-1 h-3.5 w-3.5" />
                  Aceitar
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={resolving}
                  onClick={() => handleResolver(c, "rejeitar")}
                  data-testid={`negest-conflito-${c.id}-rejeitar`}
                >
                  <X className="mr-1 h-3.5 w-3.5" />
                  Rejeitar
                </Button>
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}

// ─── Parcelas ───────────────────────────────────────────────────────────────

function ParcelasSection({
  clienteId,
  data,
}: {
  clienteId: string;
  data: NegociacaoEstruturada;
}) {
  const criar = useCreateParcela(clienteId);
  const atualizar = useUpdateParcela(clienteId);
  const excluir = useDeleteParcela(clienteId);
  const dividir = useDividirSaldo(clienteId);
  const reordenar = useReordenarParcelas(clienteId);
  // Only the swap-CURRENCY ativos (natureza permuta_imovel) — a catalog
  // listing or an automóvel is not something a parcela can be "paid" with.
  const permutaAtivos = usePermutaAtivos("permuta_imovel");

  const [formOpen, setFormOpen] = useState(false);
  const [editando, setEditando] = useState<NegociacaoParcela | null>(null);
  // 🔴 Rendered ON THE DIALOG, not just a toast — a toast can be missed
  // behind the modal overlay or time out before the operator looks back;
  // the dialog stays open on a 422/409/etc, so the banner stays with it.
  const [formError, setFormError] = useState<string | null>(null);
  const [dividirOpen, setDividirOpen] = useState(false);
  const [dividirError, setDividirError] = useState<string | null>(null);

  const favorecidoNome = (id: string | null) =>
    data.favorecidos.find((f) => f.id === id)?.nome ?? "—";

  const parcelasOrdenadas = ordenarPorOrdem(data.parcelas);
  const saldoZerado = isZeroDecimal(data.saldo_nao_alocado);

  // H4 (owner, 2026-09-25) — "intermediária = valor − sinal − financiamento"
  // offered as a SUGGESTION to confirm, never applied silently: nothing is
  // written until this deal's own person clicks "Usar sugestão", which is
  // the confirmation itself (a real D2-pending parcela is created,
  // `origem: "derivado"`). Computed purely client-side off the parcelas
  // already on screen — no new server field required.
  const sugestaoIntermediaria = calcularSugestaoIntermediaria(data);

  function abrirNova() {
    setEditando(null);
    setFormError(null);
    setFormOpen(true);
  }

  function abrirEdicao(p: NegociacaoParcela) {
    setEditando(p);
    setFormError(null);
    setFormOpen(true);
  }

  // `ordem` IS the contract's "Parcela NN" — a sinal created after an
  // auto-suggested financiamento must be movable to the front (owner,
  // 2026-10-03). The whole order goes in one request (migration 195).
  function mover(i: number, delta: -1 | 1) {
    const nova = moverNaLista(parcelasOrdenadas, i, delta);
    if (!nova) return;
    reordenar.mutate(
      nova.map((p) => p.id),
      {
        onError: (err: unknown) =>
          toast.error(mensagemErroServidor(err, "Não foi possível reordenar as parcelas.")),
      },
    );
  }

  function remover(p: NegociacaoParcela) {
    excluir.mutate(p.id, {
      onError: (err: unknown) =>
        toast.error(errorMessage(err, "Não foi possível remover a parcela.")),
    });
  }

  return (
    <Card data-testid="negest-parcelas" id="negest-parcelas" tabIndex={-1}>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
        <CardTitle className="text-base">Parcelas</CardTitle>
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={
              saldoZerado
                ? "text-sm text-muted-foreground"
                : "text-sm font-semibold text-destructive"
            }
            data-testid="negest-saldo"
          >
            Saldo não alocado: {exibirMoeda(data.saldo_nao_alocado)}
          </span>
          <Button
            size="sm"
            variant="outline"
            onClick={() => {
              setDividirError(null);
              setDividirOpen(true);
            }}
            data-testid="negest-dividir-saldo-abrir"
          >
            <Scissors className="mr-1 h-4 w-4" />
            Dividir saldo
          </Button>
          <Button size="sm" onClick={abrirNova} data-testid="negest-parcela-nova">
            <Plus className="mr-1 h-4 w-4" />
            Nova parcela
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        {sugestaoIntermediaria && (
          <div
            className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-md border border-dashed border-primary/40 bg-primary/5 p-2.5 text-sm"
            data-testid="negest-sugestao-intermediaria"
          >
            <span className="flex items-center gap-1.5">
              <Sparkles className="h-4 w-4 text-primary" />
              Sugestão: parcela intermediária de {exibirMoeda(sugestaoIntermediaria)}
              {" "}(valor negociado − sinal − financiamento).
            </span>
            <Button
              size="sm"
              variant="outline"
              disabled={criar.isPending}
              onClick={() =>
                criar.mutate(
                  { tipo: "intermediaria", valor: sugestaoIntermediaria },
                  {
                    onSuccess: () => toast.success("Parcela intermediária criada."),
                    onError: (err: unknown) =>
                      toast.error(errorMessage(err, "Não foi possível criar a parcela.")),
                  },
                )
              }
              data-testid="negest-sugestao-intermediaria-usar"
            >
              Usar sugestão
            </Button>
          </div>
        )}
        {parcelasOrdenadas.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhuma parcela cadastrada.
          </p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-24">Nº</TableHead>
                <TableHead>Tipo</TableHead>
                <TableHead>Valor</TableHead>
                <TableHead>Vencimento / evento</TableHead>
                <TableHead>Favorecido</TableHead>
                <TableHead>Confissão</TableHead>
                <TableHead className="w-36">Ações</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {parcelasOrdenadas.map((p, i) => (
                <TableRow key={p.id} data-testid={`parcela-${p.id}`}>
                  <TableCell className="whitespace-nowrap text-xs text-muted-foreground" data-testid={`parcela-numero-${p.id}`}>
                    {numeroParcela(i + 1)}
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1.5">
                      {PARCELA_TIPO_LABELS[p.tipo]}
                    </div>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1.5">
                      <span
                        className={p.valor == null ? "text-destructive" : undefined}
                        data-testid={`parcela-valor-${p.id}`}
                      >
                        {exibirValorParcela(p.valor)}
                      </span>
                      {p.valor_fgts && (
                        <span
                          className="text-xs text-muted-foreground"
                          data-testid={`parcela-valor-fgts-${p.id}`}
                        >
                          (FGTS {exibirMoeda(p.valor_fgts)})
                        </span>
                      )}
                      <OrigemBadge
                        origem={p.origem}
                        confirmadoEm={p.confirmado_em}
                        testId={`parcela-origem-${p.id}`}
                      />
                    </div>
                  </TableCell>
                  <TableCell>
                    {exibirMarco(p.vencimento_marco, p.vencimento_prazo_dias, data.termos_opcoes?.marcos_prazo) ??
                      exibirVencimento(p.vencimento, p.vencimento_precisao) ??
                      p.evento ??
                      "—"}
                  </TableCell>
                  <TableCell>
                    {(p.favorecidos_divisao?.length ?? 0) > 0 ? (
                      <ul className="space-y-0.5 text-xs" data-testid={`parcela-divisao-${p.id}`}>
                        {[...(p.favorecidos_divisao ?? [])]
                          .sort((a, b) => a.ordem - b.ordem)
                          .map((d) => (
                            <li key={d.id}>
                              {d.favorecido_id ? favorecidoNome(d.favorecido_id) : "favorecido removido"} —{" "}
                              {d.percentual != null
                                ? `${d.percentual.replace(".", ",")}%`
                                : d.valor != null
                                  ? exibirMoeda(d.valor)
                                  : "a definir"}
                            </li>
                          ))}
                      </ul>
                    ) : (
                      favorecidoNome(p.favorecido_id)
                    )}
                  </TableCell>
                  <TableCell>
                    <Badge variant={p.confissao_divida ? "default" : "outline"}>
                      {p.confissao_divida ? "Sim" : "Não"}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <div className="flex gap-1">
                      <BotoesOrdem
                        indice={i}
                        total={parcelasOrdenadas.length}
                        onMover={(d) => mover(i, d)}
                        disabled={reordenar.isPending}
                        testIdPrefixo={`parcela-${p.id}`}
                        className="h-8 w-8 p-0"
                      />
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => abrirEdicao(p)}
                        aria-label="Editar parcela"
                      >
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => remover(p)}
                        aria-label="Remover parcela"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>

      <ParcelaFormDialog
        open={formOpen}
        onOpenChange={(v) => {
          setFormOpen(v);
          if (!v) setFormError(null);
        }}
        parcela={editando}
        favorecidos={data.favorecidos}
        permutaAtivos={permutaAtivos.data ?? []}
        permiteVencimentoMes
        permitePagamentoDetalhado
        marcosPrazo={data.termos_opcoes?.marcos_prazo}
        saving={criar.isPending || atualizar.isPending}
        error={formError}
        onSubmit={(payload) => {
          setFormError(null);
          const onSuccess = () => setFormOpen(false);
          const onError = (err: unknown) => {
            // The server's own sentence (`{error: {message}}` — e.g. the 400
            // "a parcela já tem um favorecido único…" or a split 422), never
            // the `[400]`-prefixed `ApiError.message`.
            const msg = mensagemErroServidor(err, "Não foi possível salvar a parcela.");
            setFormError(msg);
            toast.error(msg);
          };
          if (editando) {
            atualizar.mutate(
              { id: editando.id, patch: payload },
              { onSuccess, onError },
            );
          } else {
            criar.mutate(payload as ParcelaCreate, { onSuccess, onError });
          }
        }}
      />

      <DividirSaldoDialog
        open={dividirOpen}
        onOpenChange={(v) => {
          setDividirOpen(v);
          if (!v) setDividirError(null);
        }}
        favorecidos={data.favorecidos}
        saving={dividir.isPending}
        error={dividirError}
        onSubmit={(payload) => {
          setDividirError(null);
          dividir.mutate(payload, {
            onSuccess: () => setDividirOpen(false),
            onError: (err: unknown) => {
              const msg = errorMessage(err, "Não foi possível dividir o saldo.");
              setDividirError(msg);
              toast.error(msg);
            },
          });
        }}
      />
    </Card>
  );
}

interface DividirDraft {
  num_parcelas: string;
  tipo: ParcelaTipo;
  forma_pagamento: string;
  favorecido_id: string;
  vencimento_inicial: string;
}

const DIVIDIR_DRAFT_INICIAL: DividirDraft = {
  num_parcelas: "1",
  tipo: "direta",
  forma_pagamento: "",
  favorecido_id: "",
  vencimento_inicial: "",
};

function DividirSaldoDialog({
  open,
  onOpenChange,
  favorecidos,
  onSubmit,
  saving,
  error,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  favorecidos: NegociacaoFavorecido[];
  onSubmit: (payload: DividirSaldoPayload) => void;
  saving: boolean;
  error: string | null;
}) {
  const [draft, setDraft] = useState<DividirDraft>(DIVIDIR_DRAFT_INICIAL);

  useEffect(() => {
    if (open) setDraft(DIVIDIR_DRAFT_INICIAL);
  }, [open]);

  const num = Number(draft.num_parcelas);
  const podeSalvar = Number.isInteger(num) && num >= 1 && num <= 360;

  function submit() {
    if (!podeSalvar) return;
    onSubmit({
      num_parcelas: num,
      tipo: draft.tipo,
      forma_pagamento: draft.forma_pagamento.trim() || null,
      favorecido_id: draft.favorecido_id || null,
      vencimento_inicial: draft.vencimento_inicial || null,
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Dividir saldo não alocado</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="div-num">Número de parcelas</Label>
            <Input
              id="div-num"
              type="number"
              min={1}
              max={360}
              value={draft.num_parcelas}
              onChange={(e) =>
                setDraft((d) => ({ ...d, num_parcelas: e.target.value }))
              }
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="div-tipo">Tipo</Label>
            <Select
              value={draft.tipo}
              onValueChange={(v) =>
                setDraft((d) => ({ ...d, tipo: v as ParcelaTipo }))
              }
            >
              <SelectTrigger id="div-tipo">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {(Object.keys(PARCELA_TIPO_LABELS) as ParcelaTipo[]).map((t) => (
                  <SelectItem key={t} value={t}>
                    {PARCELA_TIPO_LABELS[t]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="div-forma">Forma de pagamento</Label>
            <Input
              id="div-forma"
              value={draft.forma_pagamento}
              maxLength={PARCELA_FORMA_PAGAMENTO_MAX}
              onChange={(e) =>
                setDraft((d) => ({ ...d, forma_pagamento: e.target.value }))
              }
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="div-favorecido">Favorecido</Label>
            <Select
              value={draft.favorecido_id || "__none__"}
              onValueChange={(v) =>
                setDraft((d) => ({
                  ...d,
                  favorecido_id: v === "__none__" ? "" : v,
                }))
              }
            >
              <SelectTrigger id="div-favorecido">
                <SelectValue placeholder="Nenhum" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__none__">Nenhum</SelectItem>
                {favorecidos.map((f) => (
                  <SelectItem key={f.id} value={f.id}>
                    {f.nome}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="div-venc">Vencimento inicial</Label>
            <Input
              id="div-venc"
              type="date"
              value={draft.vencimento_inicial}
              onChange={(e) =>
                setDraft((d) => ({ ...d, vencimento_inicial: e.target.value }))
              }
            />
          </div>
          {error && (
            <div
              className="rounded-md border border-destructive/30 bg-destructive/5 p-2.5 text-xs"
              data-testid="negest-dividir-saldo-erro"
            >
              <p className="flex items-center gap-1.5 text-destructive">
                <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                {error}
              </p>
            </div>
          )}
        </div>
        <DialogFooter>
          <Button
            onClick={submit}
            disabled={!podeSalvar || saving}
            data-testid="negest-dividir-saldo-salvar"
          >
            {saving ? "Dividindo…" : "Dividir"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Favorecidos ────────────────────────────────────────────────────────────
//
// Payees are picked from the org REGISTRY (`pages/Favorecidos.tsx`), never
// free-typed per negociação. The list below is what this card already uses
// (masked; "Revelar" is an explicit, per-row act). Bank data is edited in the
// registry, not here.

function FavorecidosSection({
  clienteId,
  atendimentoId,
  favorecidos,
  intermediarios,
}: {
  clienteId: string;
  atendimentoId: string;
  favorecidos: NegociacaoFavorecido[];
  intermediarios: NegociacaoIntermediario[];
}) {
  const selecionar = useSelecionarFavorecidoRegistro(clienteId);
  const excluir = useDeleteFavorecido(clienteId);

  const [escolhido, setEscolhido] = useState<string | null>(null);
  const [intermediarioId, setIntermediarioId] = useState<string>("");
  const [novoOpen, setNovoOpen] = useState(false);
  const [revelados, setRevelados] = useState<Set<string>>(new Set());

  function alternarRevelar(id: string) {
    setRevelados((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function vincular(favorecidoId: string) {
    selecionar.mutate(
      {
        atendimentoId,
        favorecidoId,
        intermediarioId: intermediarioId || null,
      },
      {
        onSuccess: () => {
          toast.success("Favorecido selecionado.");
          setEscolhido(null);
          setIntermediarioId("");
        },
        onError: (err: unknown) =>
          toast.error(
            mensagemErroServidor(err, "Não foi possível selecionar o favorecido."),
          ),
      },
    );
  }

  function remover(f: NegociacaoFavorecido) {
    excluir.mutate(f.id, {
      onError: (err: unknown) =>
        toast.error(errorMessage(err, "Não foi possível remover o favorecido.")),
    });
  }

  return (
    <Card data-testid="negest-favorecidos">
      <CardHeader>
        <CardTitle className="text-base">Favorecidos</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div
          className="space-y-3 rounded-md border border-dashed p-3"
          data-testid="negest-favorecido-selecao"
        >
          <div className="space-y-1.5">
            <Label htmlFor="negest-favorecido-select">
              Selecionar do cadastro de favorecidos
            </Label>
            <FavorecidoCombobox
              id="negest-favorecido-select"
              value={escolhido}
              onChange={setEscolhido}
              onNovo={() => setNovoOpen(true)}
              disabled={selecionar.isPending}
            />
          </div>
          {intermediarios.length > 0 && (
            <div className="space-y-1.5">
              <Label htmlFor="negest-favorecido-intermediario">
                Vincular a um intermediário (opcional)
              </Label>
              <Select
                value={intermediarioId || "__none__"}
                onValueChange={(v) => setIntermediarioId(v === "__none__" ? "" : v)}
              >
                <SelectTrigger id="negest-favorecido-intermediario">
                  <SelectValue placeholder="Nenhum" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__none__">Nenhum</SelectItem>
                  {intermediarios.map((i) => (
                    <SelectItem key={i.id} value={i.id}>
                      {i.nome}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}
          <div className="flex justify-end">
            <Button
              size="sm"
              disabled={!escolhido || selecionar.isPending}
              onClick={() => escolhido && vincular(escolhido)}
              data-testid="negest-favorecido-adicionar"
            >
              {selecionar.isPending ? "Adicionando…" : "Adicionar à negociação"}
            </Button>
          </div>
        </div>

        {favorecidos.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhum favorecido cadastrado.
          </p>
        ) : (
          <div className="space-y-2">
            {favorecidos.map((f) => {
              const revelado = revelados.has(f.id);
              return (
                <div
                  key={f.id}
                  className="flex items-center justify-between rounded-md border p-3"
                  data-testid={`favorecido-${f.id}`}
                >
                  <div className="space-y-0.5">
                    <p className="flex items-center gap-1.5 text-sm font-medium">
                      {f.nome}
                      {/* H5 (owner, 2026-09-25) — filled from the Quadro
                          Resumo's seller-credit account, matched by CPF. */}
                      <OrigemBadge
                        origem={f.origem}
                        confirmadoEm={f.confirmado_em}
                        testId={`favorecido-origem-${f.id}`}
                      />
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {f.cpf_cnpj ? (revelado ? f.cpf_cnpj : mascarar(f.cpf_cnpj)) : "—"}
                      {" · "}
                      {f.banco ?? "—"} · Ag{" "}
                      {f.agencia ? (revelado ? f.agencia : "••••") : "—"} · Cc{" "}
                      {f.conta ? (revelado ? f.conta : mascarar(f.conta)) : "—"}
                      {f.pix
                        ? ` · PIX ${revelado ? f.pix : mascarar(f.pix)}`
                        : ""}
                    </p>
                  </div>
                  <div className="flex items-center gap-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => alternarRevelar(f.id)}
                      data-testid={`favorecido-revelar-${f.id}`}
                    >
                      {revelado ? "Ocultar" : "Revelar"}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => remover(f)}
                      aria-label={`Remover ${f.nome}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>

      {/* The SAME create dialog the Favorecidos page opens; the saved record
          is selected for this card straight away. */}
      <FavorecidoDialog
        open={novoOpen}
        onOpenChange={setNovoOpen}
        favorecidoId={null}
        onSaved={(f) => setEscolhido(f.id)}
      />
    </Card>
  );
}

// ─── Intermediários ─────────────────────────────────────────────────────────

function IntermediariosSection({
  clienteId,
  intermediarios,
  favorecidos,
  valorNegociado,
}: {
  clienteId: string;
  intermediarios: NegociacaoIntermediario[];
  favorecidos: NegociacaoFavorecido[];
  valorNegociado: string;
}) {
  const criar = useCreateIntermediario(clienteId);
  const atualizar = useUpdateIntermediario(clienteId);
  const excluir = useDeleteIntermediario(clienteId);

  const [open, setOpen] = useState(false);
  const [editando, setEditando] = useState<NegociacaoIntermediario | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  function abrirNovo() {
    setEditando(null);
    setFormError(null);
    setOpen(true);
  }

  function abrirEdicao(i: NegociacaoIntermediario) {
    setEditando(i);
    setFormError(null);
    setOpen(true);
  }

  function remover(i: NegociacaoIntermediario) {
    excluir.mutate(i.id, {
      onError: (err: unknown) =>
        toast.error(errorMessage(err, "Não foi possível remover o intermediário.")),
    });
  }

  return (
    <Card data-testid="negest-intermediarios">
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base">Intermediários</CardTitle>
        <Button
          size="sm"
          onClick={abrirNovo}
          data-testid="negest-intermediario-novo"
        >
          <Plus className="mr-1 h-4 w-4" />
          Novo intermediário
        </Button>
      </CardHeader>
      <CardContent className="space-y-2">
        {intermediarios.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhum intermediário cadastrado.
          </p>
        ) : (
          intermediarios.map((i) => (
            <div
              key={i.id}
              className="flex items-center justify-between rounded-md border p-3"
              data-testid={`intermediario-${i.id}`}
            >
              <div>
                <p className="text-sm font-medium">
                  {i.nome}
                  {i.creci ? ` — ${i.creci}` : ""}
                </p>
                <p className="text-xs text-muted-foreground">
                  {i.natureza === "parceiro_split"
                    ? INTERMEDIARIO_NATUREZA_LABELS.parceiro_split
                    : INTERMEDIARIO_TIPO_LABELS[i.tipo]}
                  {i.natureza === "parceiro_split"
                    ? ` · ${INTERMEDIARIO_TIPO_LABELS[i.tipo]}`
                    : ""}
                  {i.valor != null
                    ? ` · ${
                        i.tipo === "percentual"
                          ? `${i.valor}%`
                          : exibirMoeda(i.valor)
                      }`
                    : ""}
                </p>
                {i.natureza === "parceiro_split" && i.papel ? (
                  <p className="text-xs text-muted-foreground">{i.papel}</p>
                ) : null}
              </div>
              <div className="flex gap-1">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => abrirEdicao(i)}
                  aria-label={`Editar ${i.nome}`}
                >
                  <Pencil className="h-4 w-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => remover(i)}
                  aria-label={`Remover ${i.nome}`}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </div>
          ))
        )}
      </CardContent>

      <IntermediarioFormDialog
        open={open}
        onOpenChange={(v) => {
          setOpen(v);
          if (!v) setFormError(null);
        }}
        intermediario={editando}
        favorecidos={favorecidos}
        valorNegociado={valorNegociado}
        saving={criar.isPending || atualizar.isPending}
        error={formError}
        onSubmit={(payload) => {
          setFormError(null);
          const onSuccess = () => setOpen(false);
          const onError = (err: unknown) => {
            const msg = errorMessage(err, "Não foi possível salvar o intermediário.");
            setFormError(msg);
            toast.error(msg);
          };
          if (editando) {
            atualizar.mutate(
              { id: editando.id, patch: payload },
              { onSuccess, onError },
            );
          } else {
            criar.mutate(payload as IntermediarioCreate, { onSuccess, onError });
          }
        }}
      />
    </Card>
  );
}

interface IntermediarioDraft {
  nome: string;
  creci: string;
  tipo: IntermediarioTipo;
  valorTexto: string;
  corretor_id: string;
  favorecido_id: string;
  natureza: IntermediarioNatureza;
  papel: string;
  /** "" = automático (o backend infere a partir do documento). */
  pessoaTipo: PessoaTipo | "";
  documento: string;
  email: string;
  endereco_cep: string;
  endereco_logradouro: string;
  endereco_numero: string;
  endereco_complemento: string;
  endereco_bairro: string;
  endereco_cidade: string;
  endereco_uf: string;
  representante_nome: string;
  representante_cpf: string;
  representante_creci: string;
  representante_creci_regiao: string;
}

function toIntermediarioDraft(
  i: NegociacaoIntermediario | null,
): IntermediarioDraft {
  return {
    nome: i?.nome ?? "",
    creci: i?.creci ?? "",
    tipo: i?.tipo ?? "percentual",
    valorTexto: i?.valor ?? "",
    corretor_id: i?.corretor_id ?? "",
    favorecido_id: i?.favorecido_id ?? "",
    natureza: i?.natureza ?? "intermediario",
    papel: i?.papel ?? "",
    pessoaTipo: i?.pessoa_tipo ?? "",
    documento: i?.documento ?? "",
    email: i?.email ?? "",
    endereco_cep: i?.endereco_cep ?? "",
    endereco_logradouro: i?.endereco_logradouro ?? "",
    endereco_numero: i?.endereco_numero ?? "",
    endereco_complemento: i?.endereco_complemento ?? "",
    endereco_bairro: i?.endereco_bairro ?? "",
    endereco_cidade: i?.endereco_cidade ?? "",
    endereco_uf: i?.endereco_uf ?? "",
    representante_nome: i?.representante_nome ?? "",
    representante_cpf: i?.representante_cpf ?? "",
    representante_creci: i?.representante_creci ?? "",
    representante_creci_regiao: i?.representante_creci_regiao ?? "",
  };
}

const SEM_FAVORECIDO = "__none__";

function IntermediarioFormDialog({
  open,
  onOpenChange,
  intermediario,
  favorecidos,
  valorNegociado,
  onSubmit,
  saving,
  error,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  intermediario: NegociacaoIntermediario | null;
  favorecidos: NegociacaoFavorecido[];
  valorNegociado: string;
  onSubmit: (payload: IntermediarioCreate) => void;
  saving: boolean;
  error: string | null;
}) {
  const [draft, setDraft] = useState<IntermediarioDraft>(() =>
    toIntermediarioDraft(intermediario),
  );

  useEffect(() => {
    if (open) setDraft(toIntermediarioDraft(intermediario));
  }, [open, intermediario]);

  function submit() {
    // 🔴 `pessoa_tipo` IS OMITTED (not sent as `null`) when "automático" is
    // selected — the service only infers it from `documento` when the KEY IS
    // ABSENT from the body (`"pessoa_tipo" not in valores`). Sending an
    // explicit `null` blocks that inference on a PATCH. See
    // `IntermediarioCreate`'s doc comment.
    const payload: IntermediarioCreate = {
      nome: draft.nome.trim(),
      // 'parceiro_split' never carries a CRECI (see `IntermediarioNatureza`)
      // — send null even if a stale draft value lingers from a natureza
      // switch, so the payload never contradicts itself.
      creci: draft.natureza === "parceiro_split" ? null : draft.creci.trim() || null,
      tipo: draft.tipo,
      valor: draft.valorTexto.trim() || null,
      corretor_id: draft.natureza === "parceiro_split" ? null : draft.corretor_id.trim() || null,
      favorecido_id: draft.favorecido_id || null,
      natureza: draft.natureza,
      papel: draft.papel.trim() || null,
      documento: limparDocumento(draft.documento) || null,
      email: draft.email.trim() || null,
      endereco_cep: draft.endereco_cep.trim() || null,
      endereco_logradouro: draft.endereco_logradouro.trim() || null,
      endereco_numero: draft.endereco_numero.trim() || null,
      endereco_complemento: draft.endereco_complemento.trim() || null,
      endereco_bairro: draft.endereco_bairro.trim() || null,
      endereco_cidade: draft.endereco_cidade.trim() || null,
      endereco_uf: draft.endereco_uf.trim() || null,
      representante_nome: draft.representante_nome.trim() || null,
      representante_cpf: draft.representante_cpf.trim() || null,
      representante_creci: draft.representante_creci.trim() || null,
      representante_creci_regiao: draft.representante_creci_regiao.trim() || null,
    };
    if (draft.pessoaTipo) payload.pessoa_tipo = draft.pessoaTipo;
    onSubmit(payload);
  }

  // F89: with Pessoa on "Automático" a typed 14-digit CNPJ is PJ too (the
  // backend infers it), so the representante fields must show on create.
  const ehPj =
    draft.pessoaTipo === "pj" ||
    (draft.pessoaTipo === "" && limparDocumento(draft.documento).length === 14);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {intermediario ? "Editar intermediário" : "Novo intermediário"}
          </DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="int-natureza">Natureza</Label>
            <Select
              value={draft.natureza}
              onValueChange={(v) =>
                setDraft((d) => ({ ...d, natureza: v as IntermediarioNatureza }))
              }
            >
              <SelectTrigger id="int-natureza" data-testid="int-natureza">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {(
                  Object.keys(INTERMEDIARIO_NATUREZA_LABELS) as IntermediarioNatureza[]
                ).map((n) => (
                  <SelectItem key={n} value={n}>
                    {INTERMEDIARIO_NATUREZA_LABELS[n]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {/* 🔴 [parceiro-sem-creci] "parceiro_split" is a commission-split
                beneficiary the generated contract never qualifies as a
                contracted party (matches reference contract 08's own
                shape) — it never needs a CRECI, so that field is hidden
                below instead of asking the operator for data nothing uses. */}
            {draft.natureza === "parceiro_split" && (
              <p className="text-xs text-muted-foreground">
                Recebe parte da comissão, mas não é qualificado como parte
                contratada na cláusula de intermediação — sem exigência de
                CRECI.
              </p>
            )}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="int-nome">Nome</Label>
            <Input
              id="int-nome"
              value={draft.nome}
              maxLength={INTERMEDIARIO_NOME_MAX}
              onChange={(e) => setDraft((d) => ({ ...d, nome: e.target.value }))}
            />
          </div>
          {draft.natureza === "intermediario" ? (
            <div className="space-y-1.5">
              <Label htmlFor="int-creci">CRECI</Label>
              <Input
                id="int-creci"
                value={draft.creci}
                maxLength={INTERMEDIARIO_CRECI_MAX}
                onChange={(e) => setDraft((d) => ({ ...d, creci: e.target.value }))}
              />
            </div>
          ) : (
            <div className="space-y-1.5">
              <Label htmlFor="int-papel">Papel/descrição (opcional)</Label>
              <Input
                id="int-papel"
                value={draft.papel}
                maxLength={INTERMEDIARIO_PAPEL_MAX}
                placeholder="Ex.: indicação, parceria comercial"
                onChange={(e) => setDraft((d) => ({ ...d, papel: e.target.value }))}
              />
              <p className="text-xs text-muted-foreground">
                Uso interno — nunca aparece no contrato gerado.
              </p>
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="int-tipo">Tipo</Label>
              <Select
                value={draft.tipo}
                onValueChange={(v) =>
                  setDraft((d) => ({ ...d, tipo: v as IntermediarioTipo }))
                }
              >
                <SelectTrigger id="int-tipo">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {(Object.keys(INTERMEDIARIO_TIPO_LABELS) as IntermediarioTipo[]).map(
                    (t) => (
                      <SelectItem key={t} value={t}>
                        {INTERMEDIARIO_TIPO_LABELS[t]}
                      </SelectItem>
                    ),
                  )}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="int-valor">
                {draft.tipo === "percentual"
                  ? "Valor (%) — do valor do imóvel"
                  : "Valor (R$)"}
              </Label>
              <Input
                id="int-valor"
                value={draft.valorTexto}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, valorTexto: e.target.value }))
                }
              />
              {/* 🔴 [pct-base-imovel-vs-comissao] This "%" is of the SALE
                  PRICE (contexto.py: `valor_negociado * it.valor / 100`) —
                  the "Divisão da comissão" panel's own "%" is of the
                  COMMISSION instead, and typing the same number into both
                  once produced R$ 1.377.500,00 where R$ 87.000,00 was
                  meant. The computed amount makes the base unmistakable
                  before saving. */}
              {draft.tipo === "percentual" &&
                exibirPercentualDoValor(valorNegociado, draft.valorTexto) && (
                  <p className="text-xs text-muted-foreground">
                    ≈ {exibirPercentualDoValor(valorNegociado, draft.valorTexto)} do
                    valor do imóvel ({exibirMoeda(valorNegociado)})
                  </p>
                )}
            </div>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="int-favorecido">Favorecido da comissão</Label>
            <Select
              value={draft.favorecido_id || SEM_FAVORECIDO}
              onValueChange={(v) =>
                setDraft((d) => ({
                  ...d,
                  favorecido_id: v === SEM_FAVORECIDO ? "" : v,
                }))
              }
            >
              <SelectTrigger id="int-favorecido">
                <SelectValue placeholder="Nenhum" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={SEM_FAVORECIDO}>Nenhum</SelectItem>
                {favorecidos.map((f) => (
                  <SelectItem key={f.id} value={f.id}>
                    {f.nome}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="int-pessoa-tipo">Pessoa</Label>
              <Select
                value={draft.pessoaTipo || "__auto__"}
                onValueChange={(v) =>
                  setDraft((d) => ({
                    ...d,
                    pessoaTipo: v === "__auto__" ? "" : (v as PessoaTipo),
                  }))
                }
              >
                <SelectTrigger id="int-pessoa-tipo">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__auto__">Automático (pelo documento)</SelectItem>
                  <SelectItem value="pf">Pessoa física (PF)</SelectItem>
                  <SelectItem value="pj">Pessoa jurídica (PJ)</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="int-documento">CPF/CNPJ</Label>
              <Input
                id="int-documento"
                value={formatarDocumento(draft.documento)}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, documento: e.target.value }))
                }
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="int-email">E-mail</Label>
            <Input
              id="int-email"
              type="email"
              value={draft.email}
              maxLength={INTERMEDIARIO_EMAIL_MAX}
              onChange={(e) => setDraft((d) => ({ ...d, email: e.target.value }))}
            />
          </div>
          {ehPj && (
            <div className="grid grid-cols-2 gap-3" data-testid="int-representante">
              <div className="space-y-1.5">
                <Label htmlFor="int-rep-nome">Nome do representante</Label>
                <Input
                  id="int-rep-nome"
                  value={draft.representante_nome}
                  maxLength={INTERMEDIARIO_REPRESENTANTE_NOME_MAX}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, representante_nome: e.target.value }))
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="int-rep-cpf">CPF do representante</Label>
                <Input
                  id="int-rep-cpf"
                  value={formatarDocumento(draft.representante_cpf)}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, representante_cpf: e.target.value }))
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="int-rep-creci">CRECI do representante</Label>
                <Input
                  id="int-rep-creci"
                  placeholder="145830-F"
                  value={draft.representante_creci}
                  maxLength={INTERMEDIARIO_REPRESENTANTE_CRECI_MAX}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, representante_creci: e.target.value }))
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="int-rep-creci-regiao">Região do CRECI</Label>
                <Input
                  id="int-rep-creci-regiao"
                  placeholder="2ª região"
                  value={draft.representante_creci_regiao}
                  maxLength={INTERMEDIARIO_REPRESENTANTE_CRECI_MAX}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, representante_creci_regiao: e.target.value }))
                  }
                />
              </div>
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="int-cep">CEP</Label>
              <Input
                id="int-cep"
                value={draft.endereco_cep}
                maxLength={INTERMEDIARIO_CEP_MAX}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, endereco_cep: e.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="int-uf">UF</Label>
              <Input
                id="int-uf"
                maxLength={2}
                value={draft.endereco_uf}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, endereco_uf: e.target.value }))
                }
              />
            </div>
          </div>
          <div className="grid grid-cols-[2fr_1fr] gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="int-logradouro">Logradouro</Label>
              <Input
                id="int-logradouro"
                value={draft.endereco_logradouro}
                maxLength={INTERMEDIARIO_LOGRADOURO_MAX}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, endereco_logradouro: e.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="int-numero">Número</Label>
              <Input
                id="int-numero"
                value={draft.endereco_numero}
                maxLength={INTERMEDIARIO_NUMERO_MAX}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, endereco_numero: e.target.value }))
                }
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="int-complemento">Complemento</Label>
              <Input
                id="int-complemento"
                value={draft.endereco_complemento}
                maxLength={INTERMEDIARIO_COMPLEMENTO_MAX}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, endereco_complemento: e.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="int-bairro">Bairro</Label>
              <Input
                id="int-bairro"
                value={draft.endereco_bairro}
                maxLength={INTERMEDIARIO_BAIRRO_MAX}
                onChange={(e) =>
                  setDraft((d) => ({ ...d, endereco_bairro: e.target.value }))
                }
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="int-cidade">Cidade</Label>
            <Input
              id="int-cidade"
              value={draft.endereco_cidade}
              maxLength={INTERMEDIARIO_CIDADE_MAX}
              onChange={(e) =>
                setDraft((d) => ({ ...d, endereco_cidade: e.target.value }))
              }
            />
          </div>
          {error && (
            <div
              className="rounded-md border border-destructive/30 bg-destructive/5 p-2.5 text-xs"
              data-testid="negest-intermediario-erro"
            >
              <p className="flex items-center gap-1.5 text-destructive">
                <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                {error}
              </p>
            </div>
          )}
        </div>
        <DialogFooter>
          <Button
            onClick={submit}
            disabled={!draft.nome.trim() || saving}
            data-testid="negest-intermediario-salvar"
          >
            {saving ? "Salvando…" : "Salvar"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Posse / permuta ────────────────────────────────────────────────────────

function PosseSection({
  clienteId,
  data,
}: {
  clienteId: string;
  data: NegociacaoEstruturada;
}) {
  const mutation = useNegociacaoPosseMutation(clienteId);
  const ativos = usePermutaAtivos();

  const original = {
    posse_data: data.posse_data ?? "",
    posse_condicoes: data.posse_condicoes ?? "",
    permuta_ativo_id: data.permuta_ativo_id ?? "",
  };
  const [draft, setDraft] = useState(original);

  useEffect(() => {
    setDraft(original);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data.posse_data, data.posse_condicoes, data.permuta_ativo_id]);

  const sujo =
    draft.posse_data !== original.posse_data ||
    draft.posse_condicoes !== original.posse_condicoes ||
    draft.permuta_ativo_id !== original.permuta_ativo_id;

  function submit() {
    mutation.mutate(
      {
        posse_data: draft.posse_data || null,
        posse_condicoes: draft.posse_condicoes.trim() || null,
        permuta_ativo_id: draft.permuta_ativo_id || null,
      },
      {
        onSuccess: () => toast.success("Posse e permuta atualizadas."),
        onError: (err: unknown) =>
          toast.error(
            errorMessage(err, "Não foi possível salvar posse/permuta."),
          ),
      },
    );
  }

  const ativosList = ativos.data ?? [];

  return (
    <Card data-testid="negest-posse">
      <CardHeader>
        <CardTitle className="text-base">Posse e permuta</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="posse-data">Data da posse</Label>
            <Input
              id="posse-data"
              type="date"
              value={draft.posse_data}
              onChange={(e) =>
                setDraft((d) => ({ ...d, posse_data: e.target.value }))
              }
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="posse-permuta">
              <Handshake className="mr-1 inline h-3.5 w-3.5" />
              Imóvel de permuta vinculado
            </Label>
            <Select
              value={draft.permuta_ativo_id || "__none__"}
              onValueChange={(v) =>
                setDraft((d) => ({
                  ...d,
                  permuta_ativo_id: v === "__none__" ? "" : v,
                }))
              }
            >
              <SelectTrigger id="posse-permuta">
                <SelectValue placeholder="Nenhum" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__none__">Nenhum</SelectItem>
                {ativosList.map((a) => (
                  <SelectItem key={a.id} value={a.id}>
                    {a.imovel_codigo ?? a.codigo ?? a.id}
                    {a.tipo_imovel ? ` — ${a.tipo_imovel}` : ""}
                    {a.cidade ? `, ${a.cidade}` : ""}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="posse-condicoes">Condições da posse</Label>
          <Textarea
            id="posse-condicoes"
            value={draft.posse_condicoes}
            onChange={(e) =>
              setDraft((d) => ({ ...d, posse_condicoes: e.target.value }))
            }
          />
        </div>
        <div className="flex justify-end">
          <Button
            onClick={submit}
            disabled={!sujo || mutation.isPending}
            data-testid="negest-posse-salvar"
          >
            {mutation.isPending ? "Salvando…" : "Salvar"}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
