/**
 * ImovelDetalhes — one imóvel, full record.
 *
 * Route: /imoveis/:codigo. Reads the local mirror; a code that was never
 * synced 404s rather than silently falling back to a live Vista call, so the
 * page never disagrees with the catalog it was reached from.
 *
 * A MANUAL imóvel (S6, `fonte: "manual"`) is served by the same GET with the
 * same shape — including a registry-only código (picker "cadastrar novo"),
 * which comes back minimal (titulo null, listing fields empty). One layout,
 * neutral placeholders; "Editar" opens the manual modal (PATCH upgrades a
 * registry-only código to a full manual imóvel).
 *
 * CONTRACT § 5 — the 13-section display, in order, for a MIRRORED imóvel.
 * Everything past the header is a small presentational component under
 * `components/imovel/`, each deciding for itself whether it has ≥1 non-null
 * field to show.
 *
 * Rendering decisions that encode measured wire facts:
 *   · Counts use formatCount so a genuine 0 (terreno) reads "0", while
 *     unknown reads "—".
 *   · ALL corretores are listed; 13.1% of imóveis have 2-3.
 *   · Every boolean is Sim/Não, never true/false, and null hides the field
 *     entirely (formatBool) — not a "—" placeholder, per CONTRACT § 7.
 */
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Megaphone,
  Mail,
  Pencil,
  Star,
  Sparkles,
} from "lucide-react";

import { ApiError } from "@noctusai/lib";
import { QueryErrorState, RetryableError, SourceBadge } from "@noctusai/lib/components";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

import { ImovelContratoContainer } from "@/components/ImovelContratoContainer";
import ImovelAreasSection from "@/components/imovel/ImovelAreasSection";
import ImovelAvaliacaoSection from "@/components/imovel/ImovelAvaliacaoSection";
import ImovelCartorioCard from "@/components/imovel/ImovelCartorioCard";
import ImovelComodidadesSection from "@/components/imovel/ImovelComodidadesSection";
import ImovelComodosSection from "@/components/imovel/ImovelComodosSection";
import { ImovelConflitosCard } from "@/components/imovel/ImovelConflitosCard";
import ImovelCondicoesComerciaisSection from "@/components/imovel/ImovelCondicoesComerciaisSection";
import ImovelConstrucaoSection from "@/components/imovel/ImovelConstrucaoSection";
import ImovelDescricaoSection from "@/components/imovel/ImovelDescricaoSection";
import ImovelDocumentosCard from "@/components/imovel/ImovelDocumentosCard";
import { ImovelHistoricoCard } from "@/components/imovel/ImovelHistoricoCard";
import { ImovelNotasCard } from "@/components/imovel/ImovelNotasCard";
import { ImovelPostInstagramCard } from "@/components/imovel/ImovelPostInstagramCard";
import { ImovelVideoYoutubeCard } from "@/components/imovel/ImovelVideoYoutubeCard";
import { VistaSyncProvider } from "@/components/imovel/VistaSyncContext";
import { ImovelInteressadosCard } from "@/components/imovel/ImovelInteressadosCard";
import { ImovelProprietariosCard } from "@/components/imovel/ImovelProprietariosCard";
import { ImovelChavesCard } from "@/components/chaveiro/ImovelChavesCard";
import { ImovelSimilaresCard } from "@/components/imovel/ImovelSimilaresCard";
import ImovelDuplicadoBadge from "@/components/imovel/ImovelDuplicadoBadge";
import ImovelDuplicatasSection from "@/components/imovel/ImovelDuplicatasSection";
import ImovelVinculoBanner from "@/components/imovel/ImovelVinculoBanner";
import ImovelManualBadge from "@/components/imovel/ImovelManualBadge";
import NaoPublicadoBadge from "@/components/imovel/NaoPublicadoBadge";
import { EmNegociacaoBadge } from "@noctusai/lib/components";
import ImovelManualModal from "@/components/imovel/ImovelManualModal";
import ImovelReferenciasCard from "@/components/imovel/ImovelReferenciasCard";
import ImovelEnderecoCard from "@/components/imovel/ImovelEnderecoCard";
import ImovelLocalizacaoSection from "@/components/imovel/ImovelLocalizacaoSection";
import ImovelMetadadosSection from "@/components/imovel/ImovelMetadadosSection";
import ImovelMidiaSection from "@/components/imovel/ImovelMidiaSection";
import ImovelRegistroSection from "@/components/imovel/ImovelRegistroSection";
import ImovelValoresSection from "@/components/imovel/ImovelValoresSection";
import {
  useSolicitacaoDoImovel,
  useSolicitarCampanha,
} from "@/hooks/useCampanhas";
import {
  useEnderecoManualMutation,
  useImovelDados,
  useImovelDadosMutation,
  useImovelDocumentoMutations,
  useImovelDocumentos,
  useImovelExtracaoPollingInvalidation,
} from "@/hooks/useImovelDados";
import { useTeamMembers } from "@/hooks/useTeam";
import { useRolarAteHash } from "@/hooks/useRolarAteAlvo";
import { formatValor, useImovel } from "@/hooks/useImoveis";

export default function ImovelDetalhes() {
  const { codigo } = useParams<{ codigo: string }>();
  // A readiness "Resolver" lands here as `/imoveis/X#imovel-documentos` —
  // scroll to that card once the page has rendered it.
  useRolarAteHash();
  const query = useImovel(codigo ?? null);
  const solicitacao = useSolicitacaoDoImovel(codigo ?? null);
  const solicitar = useSolicitarCampanha(codigo ?? null);
  const [erroSolicitacao, setErroSolicitacao] = useState<string | null>(null);
  const [editando, setEditando] = useState(false);

  // Cartório data + documents (migration 075). Hooks are unconditional and
  // gated on `codigo` internally — an early `return` for the loading/error
  // branches below sits BETWEEN these and the render, so calling them
  // conditionally would break the rules-of-hooks ordering.
  const dadosQuery = useImovelDados(codigo ?? null);
  const documentosQuery = useImovelDocumentos(codigo ?? null);
  // Polls while any document's extraction is pending/processando (shares
  // `documentosQuery`'s own cache/fetch) and invalidates `dadosQuery` +
  // the imovel-contrato family the moment one reaches a terminal state —
  // see the hook's own docstring for the P1/883 bug this closes.
  useImovelExtracaoPollingInvalidation(codigo ?? null);
  const dadosMutation = useImovelDadosMutation(codigo ?? "");
  const enderecoManualMutation = useEnderecoManualMutation(codigo ?? "");
  const documentoMutations = useImovelDocumentoMutations(codigo ?? "");
  const teamQuery = useTeamMembers();

  const loading = query.isPending && !query.data;
  const imovel = query.data;

  if (loading) {
    return (
      <div className="space-y-6 p-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="aspect-[16/9] w-full rounded-lg" />
        <Skeleton className="h-40 w-full rounded-lg" />
      </div>
    );
  }

  const imovelAusente = query.isError || !imovel;

  if (imovelAusente) {
    // A 404 (or an empty answer) is "not synced yet" — a STABLE state the
    // query client never auto-retries. Anything else (5xx, network, timeout)
    // already went through the seed's automatic, paced attempts before
    // landing here. Both end on the seed `RetryableError`: the button re-runs
    // the same fetch, so a slow/flaky moment no longer needs a page reload.
    const naoEncontrado =
      !query.isError || (query.error instanceof ApiError && query.error.status === 404);
    return (
      <div className="p-6">
        <Card>
          <CardContent className="py-6">
            <RetryableError
              title={
                naoEncontrado
                  ? `Imóvel ${codigo} não encontrado.`
                  : `Não foi possível carregar o imóvel ${codigo}.`
              }
              description={
                naoEncontrado
                  ? "Ele pode não ter sido sincronizado ainda. Tente novamente ou volte ao catálogo e execute uma sincronização."
                  : undefined
              }
              error={query.error ?? undefined}
              attempts={query.isFetching ? undefined : query.failureCount}
              isRetrying={query.isFetching}
              onRetry={() => query.refetch()}
              actions={
                <Button asChild variant="outline" size="sm">
                  <Link to="/imoveis">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Voltar aos imóveis
                  </Link>
                </Button>
              }
              data-testid="imovel-erro"
            />
          </CardContent>
        </Card>
      </div>
    );
  }

  const endereco = [imovel.logradouro, imovel.numero, imovel.complemento]
    .filter(Boolean)
    .join(", ");
  const manual = imovel.fonte === "manual";
  const temDuplicatas = (imovel.duplicatas_pendentes?.length ?? 0) > 0;
  const jaSolicitado = Boolean(solicitacao.data?.id);
  const carregandoSolicitacao =
    solicitacao.isPending || solicitacao.isFetching;

  return (
    <VistaSyncProvider value={imovel.sincronizado_em ?? null}>
    <div className="space-y-6 p-6">
      <Button asChild variant="ghost" size="sm" className="-ml-2">
        <Link to="/imoveis">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Imóveis
        </Link>
      </Button>

      {imovel.vinculo && <ImovelVinculoBanner vinculo={imovel.vinculo} />}

      {/* ── § 5.1 Cabeçalho ── */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="secondary">{imovel.codigo}</Badge>
            {imovel.status && <Badge>{imovel.status}</Badge>}
            {imovel.categoria && <Badge variant="outline">{imovel.categoria}</Badge>}
            {imovel.exclusivo && <Badge variant="outline">Exclusivo</Badge>}
            {imovel.destaque_web && (
              <Badge variant="outline" className="gap-1">
                <Star className="h-3 w-3" />
                Destaque
              </Badge>
            )}
            {imovel.super_destaque_web && (
              <Badge variant="outline" className="gap-1">
                <Sparkles className="h-3 w-3" />
                Super destaque
              </Badge>
            )}
            {imovel.tour_360 && <Badge variant="outline">Tour 360°</Badge>}
            {manual && <ImovelManualBadge />}
            {imovel.exibir_no_site === false && <NaoPublicadoBadge />}
            {imovel.em_negociacao && <EmNegociacaoBadge />}
            {imovel.parceira_nome && <Badge variant="outline">Parceiro: {imovel.parceira_nome}</Badge>}
            {temDuplicatas && <ImovelDuplicadoBadge />}
            {manual ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setEditando(true)}
                data-testid="imovel-editar"
              >
                <Pencil className="mr-1.5 h-3.5 w-3.5" />
                Editar
              </Button>
            ) : (
              // Vista has no write route on this key (CONTRACT § 4): the header is
              // a mirror, so say so instead of offering an editor that opens nothing.
              <SourceBadge source="Vista" syncedAt={imovel.sincronizado_em} />
            )}
          </div>
          <h1 className="max-w-3xl text-2xl font-semibold tracking-tight">
            {imovel.titulo ?? (manual ? "Sem título" : (imovel.categoria ?? imovel.codigo))}
          </h1>
          {(endereco || imovel.bairro || imovel.cidade) && (
            <p className="flex items-center gap-1 text-sm text-muted-foreground">
              {[endereco, imovel.bairro, imovel.cidade, imovel.uf]
                .filter(Boolean)
                .join(" · ")}
            </p>
          )}
        </div>

        <div className="text-right">
          {imovel.valor_venda !== null && (
            <p className="text-2xl font-semibold">{formatValor(imovel.valor_venda)}</p>
          )}
          {imovel.valor_locacao !== null && (
            <p className="text-sm text-muted-foreground">
              {formatValor(imovel.valor_locacao)}/mês
            </p>
          )}
          {imovel.valor_venda === null && imovel.valor_locacao === null && (
            <p className="text-lg text-muted-foreground">Sob consulta</p>
          )}

          {/*
            Solicitar campanha — the signal, not a campaign. Pressing it
            says "this imóvel deserves paid traffic"; budget, channel and
            dates belong to whoever decides them.

            Disabled while the pending-state is still loading, so the page
            never offers an action that would immediately 409. Gated on
            `isPending || isFetching`, never `isLoading` — v5's isLoading
            is false during a background refetch, which would flash the
            button back to "solicitar" over a request that already exists.
          */}
          <div className="mt-4 flex flex-col items-end gap-1">
            <Button
              variant={jaSolicitado ? "secondary" : "default"}
              size="sm"
              disabled={jaSolicitado || carregandoSolicitacao || solicitar.isPending}
              onClick={() => {
                setErroSolicitacao(null);
                solicitar.mutate(undefined, {
                  onError: (err) =>
                    setErroSolicitacao(
                      err instanceof Error
                        ? err.message
                        : "Não foi possível registrar a solicitação.",
                    ),
                });
              }}
            >
              <Megaphone className="mr-2 h-4 w-4" />
              {jaSolicitado ? "Campanha solicitada" : "Solicitar campanha"}
            </Button>
            {erroSolicitacao && (
              <p className="max-w-xs text-right text-xs text-destructive">
                {erroSolicitacao}
              </p>
            )}
          </div>
        </div>
      </div>

      {codigo && temDuplicatas && (
        <ImovelDuplicatasSection codigo={codigo} temPendentes={temDuplicatas} />
      )}

      {/* ── Photo ── */}
      {imovel.foto_destaque && (
        <img
          src={imovel.foto_destaque}
          alt={imovel.titulo ?? imovel.codigo}
          className="aspect-[16/9] w-full rounded-lg object-cover"
        />
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* § 5.2 Descrição */}
          <ImovelDescricaoSection descricaoWeb={imovel.descricao_web} />

          {/* § 5.3 Valores e custos */}
          <ImovelValoresSection
            valorVenda={imovel.valor_venda}
            valorLocacao={imovel.valor_locacao}
            valorCondominio={imovel.valor_condominio}
            valorIptu={imovel.valor_iptu}
          />

          {/* § 5.4 Cômodos */}
          <ImovelComodosSection
            dormitorios={imovel.dormitorios}
            suites={imovel.suites}
            vagas={imovel.vagas}
            banheiroSocial={imovel.banheiro_social}
            closet={imovel.closet}
          />

          {/* § 5.5 Áreas */}
          <ImovelAreasSection
            areaTotal={imovel.area_total}
            areaPrivativa={imovel.area_privativa}
            areaConstruida={imovel.area_construida}
            areaTerreno={imovel.area_terreno}
            frente={imovel.frente}
            fundos={imovel.fundos}
          />

          {/* § 5.6 Construção e estado */}
          <ImovelConstrucaoSection
            anoConstrucao={imovel.ano_construcao}
            situacao={imovel.situacao}
            ocupacao={imovel.ocupacao}
            pavimentos={imovel.pavimentos}
            posicao={imovel.posicao}
            elevador={imovel.elevador}
            portaria={imovel.portaria}
          />

          {/* Migration 264 — characteristics the price evaluator needs. */}
          <ImovelAvaliacaoSection
            dados={dadosQuery.data}
            categoria={imovel.categoria}
            loading={dadosQuery.isPending && !dadosQuery.data}
            saving={dadosMutation.isPending}
            error={dadosMutation.error?.message ?? null}
            onSave={(patch) => dadosMutation.mutate(patch)}
            mirror={{ area_terreno: imovel.area_terreno, area_construida: imovel.area_construida }}
          />

          {/* § 5.7 Condições comerciais */}
          <ImovelCondicoesComerciaisSection
            aceitaPermuta={imovel.aceita_permuta}
            aceitaFinanciamento={imovel.aceita_financiamento}
            exclusivo={imovel.exclusivo}
            chave={imovel.chave}
            finalidades={imovel.finalidades}
            exibirNoSite={imovel.exibir_no_site}
            destaqueWeb={imovel.destaque_web}
            superDestaqueWeb={imovel.super_destaque_web}
          />

          {/* § 5.8 Comodidades */}
          <ImovelComodidadesSection
            caracteristicas={imovel.caracteristicas}
            orientacaoSolar={imovel.orientacao_solar}
          />

          {/* § 5.9 Mídia */}
          <ImovelMidiaSection
            fotoDestaque={imovel.foto_destaque}
            tour360={imovel.tour_360}
            videoDestaque={imovel.video_destaque}
          />

          {/* The horizontal YouTube video: ours + mirrored into Vista (VideoDestaque + Video relation). */}
          {codigo && <ImovelVideoYoutubeCard codigo={codigo} />}
        </div>

        {/* ── Sidebar ── */}
        <div className="space-y-6">
          {/* S6 — deal refs (processo + Drive), on every imóvel. */}
          {codigo && (
            <ImovelReferenciasCard codigo={codigo} referencias={imovel.referencias} />
          )}

          {/* § 5.10 Localização */}
          <ImovelLocalizacaoSection
            endereco={endereco}
            cep={imovel.cep}
            bairro={imovel.bairro}
            cidade={imovel.cidade}
            uf={imovel.uf}
            zona={imovel.zona}
            regiao={imovel.regiao}
            empreendimento={imovel.empreendimento}
            construtora={imovel.construtora}
            latitude={imovel.latitude}
            longitude={imovel.longitude}
          />

          {/* § 5.11 Corretores — existing block, unchanged. */}
          {imovel.corretores.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">
                  {imovel.corretores.length > 1 ? "Corretores" : "Corretor"}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {imovel.corretores.map((c, i) => (
                  <div key={c.codigo ?? i} className="space-y-1">
                    <p className="text-sm font-medium">{c.nome ?? "—"}</p>
                    {c.email && (
                      <a
                        href={`mailto:${c.email}`}
                        className="flex items-center gap-1 text-xs text-muted-foreground hover:underline"
                      >
                        <Mail className="h-3 w-3" />
                        {c.email}
                      </a>
                    )}
                    {c.fone && <p className="text-xs text-muted-foreground">{c.fone}</p>}
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* § 5.12 Registro, then the existing ImovelCartorioCard beneath
              it — the cartório-authored record stays a separate, real
              (non-placeholder) editor; only the Vista-sourced facts above
              it get the display-only Pencil. */}
          <ImovelRegistroSection
            matriculaVista={imovel.matricula_vista}
            inscricaoMunicipal={imovel.inscricao_municipal}
            codigoImobiliaria={imovel.codigo_imobiliaria}
            referencia={imovel.referencia}
          />

          {/* Migration 154 — readings that disagreed with a value already
              here, decided right above the card that holds the value. */}
          {codigo && <ImovelConflitosCard codigo={codigo} />}

          {/* What WE author about this property — never the Vista mirror.
              See migration 075 for why the two are separate. */}
          <ImovelCartorioCard
            dados={dadosQuery.data}
            membros={teamQuery.data ?? []}
            loading={dadosQuery.isPending && !dadosQuery.data}
            saving={dadosMutation.isPending}
            error={dadosMutation.error?.message ?? null}
            onSave={(patch) => dadosMutation.mutate(patch)}
            mirror={{ empreendimento: imovel.empreendimento }}
          />

          {/* Migration 159 — the manual address override, own card (see
              `ImovelEnderecoCard`'s header). */}
          <ImovelEnderecoCard
            dados={dadosQuery.data}
            loading={dadosQuery.isPending && !dadosQuery.data}
            saving={enderecoManualMutation.isPending}
            onSave={(patch) => enderecoManualMutation.mutate(patch)}
            mirror={{
              logradouro: imovel.logradouro,
              numero: imovel.numero,
              complemento: imovel.complemento,
              bairro: imovel.bairro,
              cidade: imovel.cidade,
              uf: imovel.uf,
              cep: imovel.cep,
            }}
          />

          <ImovelDocumentosCard
            codigo={codigo}
            documentos={documentosQuery.data ?? []}
            loading={documentosQuery.isPending && !documentosQuery.data}
            erroLista={
              documentosQuery.isError && !documentosQuery.data ? (
                <QueryErrorState
                  query={documentosQuery}
                  variant="inline"
                  title="Não foi possível carregar os documentos do imóvel."
                  data-testid="imovel-documentos-erro"
                />
              ) : undefined
            }
            uploading={documentoMutations.upload.isPending}
            removing={documentoMutations.remove.isPending}
            reextraindoId={
              documentoMutations.reextrair.isPending
                ? (typeof documentoMutations.reextrair.variables === "string"
                    ? documentoMutations.reextrair.variables
                    : (documentoMutations.reextrair.variables?.documentoId ?? null))
                : null
            }
            // An upload refusal is drawn by the card itself (seed upload-refusal
            // organ, with the file name) — not repeated here.
            error={
              documentoMutations.remove.error?.message ??
              documentoMutations.reextrair.error?.message ??
              null
            }
            onUpload={(file, tipoDocumento) =>
              documentoMutations.upload.mutateAsync({ file, tipoDocumento })
            }
            onRemove={(documentoId, motivo, docCodigo) =>
              documentoMutations.remove.mutate({ documentoId, motivo, codigo: docCodigo })
            }
            onReextrair={(documentoId, docCodigo) =>
              documentoMutations.reextrair.mutate({ documentoId, codigo: docCodigo })
            }
            onOpen={async (documentoId, docCodigo) => {
              const res = await documentoMutations.getUrl.mutateAsync({
                documentoId,
                codigo: docCodigo,
              });
              // `noopener` — a signed URL opened into a tab that keeps a
              // handle on this one is a needless cross-window reference.
              if (res?.url) window.open(res.url, "_blank", "noopener,noreferrer");
            }}
          />

          {/* What the CONTRACT needs from this imóvel's matrícula + its CND
              group (migrations 115/118). Its own container: these are
              readings OF a matrícula, served by the matrículas module, with a
              different lifecycle from the cartório row the cards above edit
              (confirming one act's details makes all three of them stale). */}
          {codigo && <ImovelContratoContainer codigo={codigo} />}

          {/* Relationship cards (atendimento-partes-imoveis D5): everyone who
              was ever interested, and alternatives by property profile. */}
          {codigo && <ImovelProprietariosCard codigo={codigo} />}
          {codigo && <ImovelChavesCard codigo={codigo} />}
          {codigo && <ImovelInteressadosCard codigo={codigo} />}
          {codigo && <ImovelSimilaresCard codigo={codigo} />}

          {/* Every change to this imóvel (Vista sync, approvals, sends to Vista, prices, notes). */}
          {codigo && <ImovelHistoricoCard codigo={codigo} />}

          {/* Our own notes — owned, full CRUD (migration 315). */}
          {codigo && <ImovelNotasCard codigo={codigo} />}
          {codigo && <ImovelPostInstagramCard codigo={codigo} />}

          {/* § 5.13 Metadados */}
          <ImovelMetadadosSection
            dataCadastro={imovel.data_cadastro}
            dataAtualizacao={imovel.data_atualizacao}
            diasDesdeAtualizacao={imovel.dias_desde_atualizacao}
            sincronizadoEm={imovel.sincronizado_em}
          />
        </div>
      </div>

      {manual && editando && (
        <ImovelManualModal
          open
          onOpenChange={setEditando}
          imovel={imovel}
                  />
      )}
    </div>
    </VistaSyncProvider>
  );
}
