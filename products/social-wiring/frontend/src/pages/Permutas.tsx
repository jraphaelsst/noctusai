/**
 * Permutas — the property-swap match board (migration 101).
 *
 * The absorbed Permutas platform, rebuilt on the bilateral scorer promoted to
 * `noctusai_lib.domain.real_estate.matching`. The legacy app's own matching
 * was hard filters over near-empty columns; its funnel closed 74 of 82 matches
 * as rejected, which is what a filter producing noise looks like from the
 * inside.
 *
 * 🔴 THE BANNER IS NOT A NICETY. A run with no embeddings returns a full list
 * of perfectly plausible matches, scored on rules alone — and rules cannot
 * read the sentences this corpus keeps its real constraints in ("casa sem
 * escada", "rua do condomínio sem ladeira", "quintal amplo", "estuda permuta
 * de 30% a 50% do valor"). erp shipped exactly that state for months, because
 * a rule-only score looks completely normal. So `sem_semantica` is rendered as
 * a warning the user has to read, not logged where nobody will.
 *
 * 🔴 DESCARTAR IS PERMANENT-ISH, AND THE PAGE SAYS SO. Moving a match off
 * `sugerido` marks it as a human decision, and the generator will never
 * rewrite it again — that is what stops a re-scan from resurrecting every
 * discarded pair forever. Moving it BACK to sugerido hands it to the engine
 * again, which is why that transition is offered rather than hidden.
 *
 * Two tabs: "Matches" (the board) and "Imóveis em permuta" (the registry —
 * `PermutaAtivosLista`, where ativos are registered, edited and removed).
 */
import { useMemo, useState } from "react";
import { toast } from "sonner";
import {
  ArrowLeftRight,
  Ban,
  Building2,
  Loader2,
  RefreshCw,
  Sparkles,
  TriangleAlert,
} from "lucide-react";

import {
  ETAPAS,
  ETAPA_LABELS,
  type AtivoResumo,
  type Etapa,
  type PermutaMatch,
  useGerarEmbeddings,
  useGerarMatches,
  useMotivosRejeicao,
  useMoverEtapa,
  type MoverEtapaInput,
  usePermutaAtivos,
  usePermutaMatches,
} from "@/hooks/usePermutas";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton, TableSkeleton } from "@noctusai/lib/design-system";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { MotivoRejeicaoDialog } from "@/components/permutas/MotivoRejeicaoDialog";
import { PermutaAtivosLista } from "@/components/permutas/PermutaAtivosLista";
import { QualificacaoFila } from "@/components/permutas/QualificacaoFila";

const BRL = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  maximumFractionDigits: 0,
});

function moeda(v: number | null | undefined): string {
  return v == null ? "—" : BRL.format(v);
}

/** The server's own message wins — it names what actually happened. */
function erroDoServidor(err: unknown, fallback: string): string {
  const msg = (err as { message?: string } | null)?.message;
  return msg && msg.trim() ? msg : fallback;
}

/** Score bands. Deliberately three, not a gradient: the number is a heuristic
 *  and a 12-step colour ramp would imply a precision it does not have. */
function faixaDoScore(score: number): { rotulo: string; classe: string } {
  if (score >= 75) return { rotulo: "Forte", classe: "bg-success/15 text-success" };
  if (score >= 55) return { rotulo: "Bom", classe: "bg-warning/15 text-warning-foreground" };
  return { rotulo: "Parcial", classe: "bg-muted text-muted-foreground" };
}

function LadoDoMatch({ ativo, papel }: { ativo: AtivoResumo | null; papel: string }) {
  if (!ativo) {
    // The row exists but its ativo was deleted — say that, rather than
    // rendering an empty card that reads as a loading state.
    return (
      <div className="flex-1 rounded-md border border-dashed p-3 text-sm text-muted-foreground">
        {papel}: imóvel removido do registro
      </div>
    );
  }

  const codigo = ativo.imovel_codigo || ativo.codigo || "—";
  const titulo = ativo.titulo || ativo.tipo_imovel || "Imóvel";
  // Each place name is shown ONCE. The catalog's `empreendimento` (folded in
  // as `condominio_nome`) is frequently the bairro string itself — e.g.
  // "Fazendinha - Km 23" — and a title can be too, so a line that repeats
  // something already on the card is dropped rather than printed twice.
  const chave = (s: string) => s.trim().toLocaleLowerCase("pt-BR");
  const partesLocal = [ativo.bairro, ativo.cidade, ativo.uf].filter(
    (p): p is string => !!p && chave(p) !== chave(titulo),
  );
  const local = partesLocal.join(", ");
  const jaMostrado = new Set([chave(titulo), ...partesLocal.map(chave)]);
  const condominio =
    ativo.condominio_nome && !jaMostrado.has(chave(ativo.condominio_nome))
      ? ativo.condominio_nome
      : null;
  const specs = [
    ativo.quartos ? `${ativo.quartos} dorm.` : null,
    ativo.vagas ? `${ativo.vagas} vaga${ativo.vagas > 1 ? "s" : ""}` : null,
    ativo.area_total ? `${ativo.area_total} m²` : null,
  ].filter(Boolean);

  return (
    <div className="flex-1 rounded-md border p-3">
      <div className="mb-1 flex items-center gap-2 text-xs uppercase tracking-wide text-muted-foreground">
        <Building2 className="h-3.5 w-3.5" />
        {papel}
        <span className="font-mono normal-case tracking-normal">{codigo}</span>
      </div>
      <div className="font-medium">{titulo}</div>
      {local && <div className="text-sm text-muted-foreground">{local}</div>}
      {condominio && <div className="text-sm text-muted-foreground">{condominio}</div>}
      <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="font-semibold tabular-nums">{moeda(ativo.valor)}</span>
        {specs.length > 0 && (
          <span className="text-sm text-muted-foreground">{specs.join(" · ")}</span>
        )}
      </div>
      {ativo.proprietario_nome && (
        <div className="mt-1 text-sm text-muted-foreground">
          Proprietário: {ativo.proprietario_nome}
        </div>
      )}
      {ativo.observacoes && (
        <p className="mt-2 border-l-2 pl-2 text-sm italic text-muted-foreground">
          “{ativo.observacoes}”
        </p>
      )}
    </div>
  );
}

const LADO_ROTULOS = { origem: "Origem", destino: "Destino", ambos: "Ambos" } as const;

/** Shows why a rejected pair was rejected. Legacy rejected rows carry no
 *  motivo and render nothing extra. */
function MotivoDaRejeicao({ match }: { match: PermutaMatch }) {
  const motivos = useMotivosRejeicao();
  if (match.etapa !== "rejeitado" || !match.motivo_rejeicao) return null;
  const rotulo =
    motivos.data?.find((m) => m.codigo === match.motivo_rejeicao)?.rotulo ?? match.motivo_rejeicao;
  return (
    <div className="rounded-md border border-dashed p-3 text-sm" data-testid="motivo-rejeicao">
      <div>
        <span className="font-medium">Motivo do descarte:</span> {rotulo}
        {match.motivo_lado && (
          <span className="text-muted-foreground"> · Recusou: {LADO_ROTULOS[match.motivo_lado]}</span>
        )}
      </div>
      {match.motivo_rejeicao_detalhe && (
        <p className="mt-1 text-muted-foreground">{match.motivo_rejeicao_detalhe}</p>
      )}
    </div>
  );
}

function LinhaDeMatch({
  match,
  onMover,
  movendo,
}: {
  match: PermutaMatch;
  onMover: (etapa: Etapa) => void;
  movendo: boolean;
}) {
  const faixa = faixaDoScore(match.score);
  const herdado = match.origem === "permutas_legacy";
  const semSemantica = match.detalhes?.semantica_disponivel === false;

  return (
    <Card>
      <CardContent className="space-y-3 p-4">
        <div className="flex flex-wrap items-center gap-2">
          {herdado ? (
            // Score 0 on these rows is not a judgement — they were never run
            // through this engine. Rendering "0" beside real scores would
            // read as "we scored this and it is terrible".
            <Badge variant="outline">Decisão herdada do Permutas</Badge>
          ) : (
            <>
              <span className={`rounded px-2 py-0.5 text-sm font-semibold tabular-nums ${faixa.classe}`}>
                {match.score.toFixed(0)} · {faixa.rotulo}
              </span>
              {match.is_bilateral && (
                <Badge variant="secondary" className="gap-1">
                  <Sparkles className="h-3 w-3" />
                  Bilateral
                </Badge>
              )}
              {semSemantica && (
                <Badge variant="outline" className="gap-1 text-warning-foreground">
                  <TriangleAlert className="h-3 w-3" />
                  Sem análise semântica
                </Badge>
              )}
            </>
          )}
          <Badge variant="outline" className="ml-auto">
            {ETAPA_LABELS[match.etapa]}
          </Badge>
        </div>

        {match.justificativa && !herdado && (
          <p className="text-sm text-muted-foreground">{match.justificativa}</p>
        )}

        <div className="flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
          <LadoDoMatch ativo={match.ativo_origem} papel="Oferece" />
          <ArrowLeftRight className="mx-auto h-5 w-5 shrink-0 text-muted-foreground" />
          <LadoDoMatch ativo={match.ativo_destino} papel="Recebe" />
        </div>

        <MotivoDaRejeicao match={match} />

        <div className="flex flex-wrap gap-2">
          {ETAPAS.filter((e) => e !== match.etapa).map((etapa) => (
            <Button
              key={etapa}
              size="sm"
              variant={etapa === "rejeitado" ? "outline" : "secondary"}
              disabled={movendo}
              onClick={() => onMover(etapa)}
            >
              {etapa === "rejeitado" && <Ban className="mr-1 h-3.5 w-3.5" />}
              {ETAPA_LABELS[etapa]}
            </Button>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

export default function Permutas() {
  const [aba, setAba] = useState<"matches" | "imoveis" | "qualificar">("matches");
  const [etapa, setEtapa] = useState<Etapa | undefined>(undefined);
  const [aviso, setAviso] = useState<string | null>(null);
  const [rejeitandoId, setRejeitandoId] = useState<string | null>(null);
  const [erroRejeicao, setErroRejeicao] = useState<string | null>(null);

  const matchesQuery = usePermutaMatches(etapa);
  const ativosQuery = usePermutaAtivos();
  const gerar = useGerarMatches();
  const embutir = useGerarEmbeddings();
  const mover = useMoverEtapa();

  const matches = matchesQuery.data ?? [];
  const ativos = ativosQuery.data ?? [];

  // Two signals, never `isLoading`, and never a bare `isFetching` gating an
  // early return — that unmounts a list that already exists on every refetch.
  // → KB § PATTERNS/frontend/lying-loading-state.md
  const showSkeleton = matchesQuery.isPending && !matchesQuery.data;
  const isRefreshing = matchesQuery.isFetching && !!matchesQuery.data;
  // The header counts obey the same rule: "0 imóveis · 0 matches" while the
  // requests are in flight is a lying count, so they wait for real data.
  const contagensProntas = !!ativosQuery.data && !!matchesQuery.data;
  const contagensFalharam =
    (ativosQuery.isError && !ativosQuery.data) || (matchesQuery.isError && !matchesQuery.data);

  const semVetores = useMemo(
    () =>
      (ativosQuery.data ?? []).filter(
        (a) => !a.tem_embedding || !a.tem_embedding_interesses,
      ).length,
    [ativosQuery.data],
  );

  async function handleGerar() {
    try {
      const r = await gerar.mutateAsync({});
      const partes = [
        `${r.gravados} match(es) gravado(s) de ${r.encontrados} encontrado(s)`,
      ];
      if (r.protegidos > 0) {
        partes.push(`${r.protegidos} preservado(s) por já terem decisão`);
      }
      const sync = r.sincronizacao_vista;
      if (sync && sync.inseridos + sync.pausados + sync.reativados > 0) {
        partes.push(
          `Vista: ${sync.inseridos} imóvel(is) novo(s), ${sync.pausados} pausado(s), ${sync.reativados} reativado(s)`,
        );
      }
      const v = r.vetores;
      if (v?.disponivel) {
        partes.push(
          `Vetores: ${v.processados} gerado(s)` +
            (v.sem_texto > 0 ? `, ${v.sem_texto} sem desejos descritos` : ""),
        );
      }
      toast.success("Matching concluído", { description: partes.join(" · ") });

      // 🔴 SURFACED, NOT LOGGED. See the file header — a rule-only run looks
      // exactly like a good one from the output alone.
      const avisos: string[] = [];
      if (v && v.disponivel === false) {
        avisos.push(
          `Camada semântica indisponível (${v.motivo.replace("semantic layer unavailable: ", "")})` +
            (v.ativos_sem_vetor != null ? ` — ${v.ativos_sem_vetor} ativo(s) sem vetores.` : "."),
        );
      }
      if (r.sem_semantica > 0) {
        avisos.push(
          `${r.sem_semantica} par(es) foram pontuados só por regras — sem os vetores, ` +
            `o texto livre das intenções não é lido. Gere os embeddings para incluir a análise semântica.`,
        );
      }
      if (r.imoveis_nao_resolvidos.length > 0) {
        avisos.push(
          `${r.imoveis_nao_resolvidos.length} intenção(ões) ficaram de fora porque o imóvel ` +
            `não está mais no catálogo: ${r.imoveis_nao_resolvidos.slice(0, 5).join(", ")}` +
            `${r.imoveis_nao_resolvidos.length > 5 ? "…" : ""}`,
        );
      }
      const indisponiveis = Object.keys(r.imoveis_indisponiveis);
      if (indisponiveis.length > 0) {
        avisos.push(
          `${indisponiveis.length} imóvel(is) ficaram fora do matching por não estarem disponíveis para ` +
            `permuta (fora do Vista, vendido ou suspenso, só aluguel ou o proprietário não aceita permuta): ` +
            `${indisponiveis.slice(0, 5).join(", ")}${indisponiveis.length > 5 ? "…" : ""}`,
        );
      }
      setAviso(avisos.length ? avisos.join(" ") : null);
    } catch (err) {
      toast.error("Erro ao gerar matches", {
        description: erroDoServidor(err, "Tente novamente"),
      });
    }
  }

  async function handleEmbeddings() {
    try {
      const r = await embutir.mutateAsync({});
      toast.success("Embeddings gerados", {
        description:
          `${r.processados} ativo(s) vetorizado(s)` +
          (r.sem_texto > 0 ? ` · ${r.sem_texto} sem texto suficiente` : ""),
      });
    } catch (err) {
      toast.error("Erro ao gerar embeddings", {
        description: erroDoServidor(err, "Verifique a chave da OpenAI em Configurações"),
      });
    }
  }

  async function handleMover(matchId: string, novaEtapa: Etapa) {
    // Rejecting needs a reason first (tuning data for the scorer) — see the dialog.
    if (novaEtapa === "rejeitado") {
      setErroRejeicao(null);
      setRejeitandoId(matchId);
      return;
    }
    try {
      await mover.mutateAsync({ matchId, etapa: novaEtapa });
      toast.success(`Movido para ${ETAPA_LABELS[novaEtapa]}`);
    } catch (err) {
      toast.error("Erro ao mover", {
        description: erroDoServidor(err, "Tente novamente"),
      });
    }
  }

  async function handleConfirmarRejeicao(
    dados: Pick<MoverEtapaInput, "motivo_rejeicao" | "motivo_rejeicao_detalhe" | "motivo_lado">,
  ) {
    if (!rejeitandoId) return;
    try {
      await mover.mutateAsync({ matchId: rejeitandoId, etapa: "rejeitado", ...dados });
      toast.success(`Movido para ${ETAPA_LABELS.rejeitado}`);
      setRejeitandoId(null);
    } catch (err) {
      // The refusal stays in the dialog — never silent, never closed over.
      setErroRejeicao(erroDoServidor(err, "Não foi possível descartar. Tente novamente."));
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <ArrowLeftRight className="h-6 w-6 text-primary" />
          <div>
            <h1 className="flex items-center gap-2 text-2xl font-bold text-foreground">
              Permutas
              {isRefreshing && (
                <Loader2
                  className="h-4 w-4 animate-spin text-muted-foreground"
                  data-testid="permutas-refreshing"
                />
              )}
            </h1>
            {contagensProntas ? (
              <p className="text-sm text-muted-foreground" data-testid="permutas-contagens">
                {ativos.length} imóve{ativos.length === 1 ? "l" : "is"} aberto
                {ativos.length === 1 ? "" : "s"} a permuta · {matches.length} match
                {matches.length === 1 ? "" : "es"}
              </p>
            ) : contagensFalharam ? (
              <p className="text-sm text-muted-foreground">Contagens indisponíveis</p>
            ) : (
              <div className="mt-1" data-testid="permutas-contagens-carregando">
                <Skeleton width={220} height={14} label="Carregando contagens" />
              </div>
            )}
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            onClick={handleEmbeddings}
            disabled={embutir.isPending}
          >
            {embutir.isPending ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="mr-2 h-4 w-4" />
            )}
            Gerar embeddings
            {semVetores > 0 && (
              <Badge variant="secondary" className="ml-2">
                {semVetores}
              </Badge>
            )}
          </Button>
          <Button onClick={handleGerar} disabled={gerar.isPending}>
            {gerar.isPending ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="mr-2 h-4 w-4" />
            )}
            Gerar matches
          </Button>
        </div>
      </div>

      <MotivoRejeicaoDialog
        aberto={rejeitandoId !== null}
        onFechar={() => setRejeitandoId(null)}
        onConfirmar={handleConfirmarRejeicao}
        enviando={mover.isPending}
        erro={erroRejeicao}
      />

      {aviso && (
        <div className="flex gap-3 rounded-md border border-warning/40 bg-warning/10 p-3 text-sm">
          <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning-foreground" />
          <p>{aviso}</p>
        </div>
      )}

      <Tabs value={aba} onValueChange={(v) => setAba(v as "matches" | "imoveis" | "qualificar")}>
        <TabsList>
          <TabsTrigger value="matches">Matches</TabsTrigger>
          <TabsTrigger value="imoveis">Imóveis em permuta</TabsTrigger>
          <TabsTrigger value="qualificar">A qualificar</TabsTrigger>
        </TabsList>

        <TabsContent value="qualificar" className="mt-4">
          <QualificacaoFila />
        </TabsContent>

        <TabsContent value="imoveis" className="mt-4">
          <PermutaAtivosLista />
        </TabsContent>

        <TabsContent value="matches" className="mt-4 space-y-6">
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant={etapa === undefined ? "default" : "outline"}
              onClick={() => setEtapa(undefined)}
            >
              Todos
            </Button>
            {ETAPAS.map((e) => (
              <Button
                key={e}
                size="sm"
                variant={etapa === e ? "default" : "outline"}
                onClick={() => setEtapa(e)}
              >
                {ETAPA_LABELS[e]}
              </Button>
            ))}
          </div>

          {showSkeleton ? (
            <TableSkeleton rows={5} />
          ) : matchesQuery.isError ? (
            // An empty list and a failed request are DIFFERENT states. Conflating
            // them is how a 500 hides behind "nenhum match".
            <Card>
              <CardContent className="p-6 text-sm text-destructive">
                Não foi possível carregar os matches.{" "}
                {erroDoServidor(matchesQuery.error, "Tente recarregar a página.")}
              </CardContent>
            </Card>
          ) : matches.length === 0 ? (
            <Card>
              <CardContent className="space-y-2 p-6 text-sm text-muted-foreground">
                <p>Nenhum match {etapa ? `em “${ETAPA_LABELS[etapa]}”` : "ainda"}.</p>
                {!etapa && (
                  <p>
                    Gere os embeddings e rode o matching — o motor cruza cada imóvel
                    aberto a permuta com os demais e com as permutas registradas.
                  </p>
                )}
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-3">
              {matches.map((m) => (
                <LinhaDeMatch
                  key={m.id}
                  match={m}
                  movendo={mover.isPending}
                  onMover={(novaEtapa) => handleMover(m.id, novaEtapa)}
                />
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
