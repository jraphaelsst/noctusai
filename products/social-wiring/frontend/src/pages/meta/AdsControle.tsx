/**
 * AdsControle — "Controle" subtab: the director's spreadsheet of campaigns
 * and the imóveis they carry.
 *
 * Two independent, SERVER-SIDE status filters (default Campanha: Ativo +
 * Anúncio: Ativo) fix the owner bug where "Ativa" still listed paused ads:
 * the campaign filter alone never looked at the ad's own status. A search
 * box, a period (7/30 dias…) and two views of the same data:
 *   - "Por imóvel"  — rows = imóvel × campanha (which properties are on air);
 *   - "Por campanha" — budget, spend, leads, what changed, linked imóveis.
 * "Baixar planilha" downloads the very same rows (xlsx, CSV fallback) —
 * `GET /api/meta/ads/controle/planilha`, the one backend generator
 * (`controle_campanhas.montar_controle`).
 *
 * Imóvel ↔ anúncio comes ONLY from the links registered in Leads ›
 * Campanhas; an unlinked campaign is reported in `lacunas`, never guessed.
 * The campaign drill-down (conjuntos/anúncios, detail modal) stays in the
 * "Campanhas" subtab.
 */
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import {
  AlertTriangle,
  ChevronDown,
  ChevronRight,
  Download,
  ExternalLink,
  Loader2,
  Search,
} from "lucide-react";

import { QueryErrorState } from "@noctusai/lib/components";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { formatCents } from "@/lib/formatCurrency";
import { formatNumber } from "@/lib/formatNumber";
import {
  ADS_STATUS_ROTULO,
  useAdsControle,
  useBaixarPlanilhaControle,
  type AdsControleCampanha,
  type AdsControleImovel,
  type AdsStatusFiltro,
  type AdsStatusGrupo,
} from "@/hooks/useMetaAds";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { DateRangeSelect, useDateRange, type RangePreset } from "./adsShared";

const FILTROS: AdsStatusFiltro[] = [
  "ativo",
  "pausado",
  "em_analise",
  "com_problema",
  "encerrado",
  "todos",
];
const PERIODOS: RangePreset[] = ["7d", "30d", "this_month", "last_month"];

const STATUS_CLS: Record<AdsStatusGrupo, string> = {
  ativo: "bg-success/15 text-success border-success/30",
  pausado: "bg-warning/15 text-warning-foreground border-warning/30",
  em_analise: "bg-info/15 text-info border-info/30",
  com_problema: "bg-destructive/15 text-destructive border-destructive/30",
  encerrado: "bg-muted text-muted-foreground",
  outro: "bg-muted text-muted-foreground",
};

function StatusBadge({ status }: { status: AdsStatusGrupo }) {
  return (
    <Badge variant="outline" className={STATUS_CLS[status]}>
      {ADS_STATUS_ROTULO[status]}
    </Badge>
  );
}

function StatusSelect({
  label,
  value,
  onChange,
  testId,
}: {
  label: string;
  value: AdsStatusFiltro;
  onChange: (v: AdsStatusFiltro) => void;
  testId: string;
}) {
  return (
    <label className="flex items-center gap-2 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <Select value={value} onValueChange={(v) => onChange(v as AdsStatusFiltro)}>
        <SelectTrigger className="w-[150px]" data-testid={testId} aria-label={label}>
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {FILTROS.map((f) => (
            <SelectItem key={f} value={f}>
              {ADS_STATUS_ROTULO[f]}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </label>
  );
}

function dataBr(iso: string | null | undefined): string {
  if (!iso) return "—";
  const [y, m, d] = iso.slice(0, 10).split("-");
  return d && m && y ? `${d}/${m}/${y}` : iso;
}

function dataHoraBr(iso: string | null | undefined): string {
  if (!iso) return "—";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

function orcamento(c: AdsControleCampanha): string {
  const partes: string[] = [];
  if (c.orcamento_diario_cents) {
    partes.push(
      `${formatCents(c.orcamento_diario_cents)}/dia${
        c.orcamento_fonte === "conjuntos" ? " (conjuntos)" : ""
      }`,
    );
  }
  if (c.orcamento_total_cents) partes.push(`${formatCents(c.orcamento_total_cents)} total`);
  return partes.join(" · ") || "—";
}

// ─── Por imóvel ─────────────────────────────────────────────────────────────

function TabelaImoveis({ linhas }: { linhas: AdsControleImovel[] }) {
  if (!linhas.length) {
    return (
      <p className="px-4 py-8 text-center text-sm text-muted-foreground" data-testid="controle-imoveis-vazio">
        Nenhum imóvel em campanha com estes filtros.
      </p>
    );
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm" data-testid="controle-imoveis">
        <thead>
          <tr className="border-b text-xs uppercase tracking-wide text-muted-foreground">
            <th className="py-2 pl-4 pr-3 font-medium">Imóvel</th>
            <th className="px-3 py-2 font-medium">Campanha</th>
            <th className="px-3 py-2 font-medium">Status campanha</th>
            <th className="px-3 py-2 font-medium">Status anúncio</th>
            <th className="px-3 py-2 font-medium">Anúncios</th>
            <th className="px-3 py-2 font-medium" title="Primeiro dia com gasto da campanha (o Meta não informa a data de início do anúncio na sincronização).">
              Início (1º gasto)
            </th>
            <th className="px-3 py-2 pr-4 font-medium" />
          </tr>
        </thead>
        <tbody>
          {linhas.map((l) => (
            <tr key={`${l.codigo}:${l.campanha_id}`} className="border-b last:border-0 hover:bg-muted/40">
              <td className="py-2 pl-4 pr-3">
                <div className="font-medium">{l.codigo}</div>
                <div className="text-xs text-muted-foreground">{l.titulo}</div>
              </td>
              <td className="px-3 py-2">{l.campanha_nome}</td>
              <td className="px-3 py-2"><StatusBadge status={l.status_campanha} /></td>
              <td className="px-3 py-2"><StatusBadge status={l.status_anuncio} /></td>
              <td className="px-3 py-2 tabular-nums">
                {l.anuncios_total ? `${l.anuncios_no_filtro} de ${l.anuncios_total}` : "—"}
              </td>
              <td className="px-3 py-2 tabular-nums">{dataBr(l.primeiro_gasto)}</td>
              <td className="px-3 py-2 pr-4 text-right">
                <Link
                  to={`/imoveis/${encodeURIComponent(l.codigo)}`}
                  className="inline-flex items-center gap-1 text-xs text-primary underline-offset-2 hover:underline"
                >
                  Abrir <ExternalLink className="h-3 w-3" />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ─── Por campanha ───────────────────────────────────────────────────────────

function LinhaCampanha({ c }: { c: AdsControleCampanha }) {
  const [aberta, setAberta] = useState(false);
  const ultima = c.alteracoes[0];
  return (
    <>
      <tr className="border-b hover:bg-muted/40">
        <td className="py-2 pl-4 pr-3 font-medium">{c.nome}</td>
        <td className="px-3 py-2"><StatusBadge status={c.status} /></td>
        <td className="px-3 py-2 whitespace-nowrap">{orcamento(c)}</td>
        <td className="px-3 py-2 tabular-nums">{formatCents(c.gasto_cents)}</td>
        <td className="px-3 py-2 tabular-nums">{formatNumber(c.leads)}</td>
        <td className="px-3 py-2 tabular-nums">
          {c.custo_por_lead_cents != null ? formatCents(c.custo_por_lead_cents) : "—"}
        </td>
        <td className="px-3 py-2 tabular-nums">{`${c.anuncios_no_filtro} de ${c.anuncios_total}`}</td>
        <td className="px-3 py-2">
          {c.imoveis.length ? (
            c.imoveis.join(", ")
          ) : (
            <span className="text-xs text-warning-foreground">sem vínculo</span>
          )}
        </td>
        <td className="px-3 py-2 pr-4">
          {ultima ? (
            <button
              type="button"
              className="flex items-start gap-1 text-left text-xs focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
              onClick={() => setAberta((a) => !a)}
              aria-expanded={aberta}
            >
              {aberta ? <ChevronDown className="mt-0.5 h-3 w-3 shrink-0" /> : <ChevronRight className="mt-0.5 h-3 w-3 shrink-0" />}
              <span>
                {dataHoraBr(ultima.quando)} · {ultima.o_que}
                {c.alteracoes.length > 1 && (
                  <span className="text-muted-foreground"> (+{c.alteracoes.length - 1})</span>
                )}
              </span>
            </button>
          ) : (
            <span className="text-xs text-muted-foreground">Nenhuma no período</span>
          )}
        </td>
      </tr>
      {aberta && (
        <tr className="border-b bg-muted/30">
          <td colSpan={9} className="px-4 py-2">
            <ul className="space-y-1 text-xs">
              {c.alteracoes.map((a, i) => (
                <li key={`${a.quando}:${i}`}>
                  <span className="tabular-nums">{dataHoraBr(a.quando)}</span> · {a.o_que}
                  {(a.de || a.para) && `: ${a.de ?? "—"} → ${a.para ?? "—"}`}
                  {a.quem && <span className="text-muted-foreground"> · {a.quem}</span>}
                </li>
              ))}
            </ul>
          </td>
        </tr>
      )}
    </>
  );
}

function TabelaCampanhas({ linhas }: { linhas: AdsControleCampanha[] }) {
  if (!linhas.length) {
    return (
      <p className="px-4 py-8 text-center text-sm text-muted-foreground">
        Nenhuma campanha com estes filtros.
      </p>
    );
  }
  const gasto = linhas.reduce((s, c) => s + c.gasto_cents, 0);
  const leads = linhas.reduce((s, c) => s + c.leads, 0);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm" data-testid="controle-campanhas">
        <thead>
          <tr className="border-b text-xs uppercase tracking-wide text-muted-foreground">
            <th className="py-2 pl-4 pr-3 font-medium">Campanha</th>
            <th className="px-3 py-2 font-medium">Status</th>
            <th className="px-3 py-2 font-medium">Orçamento</th>
            <th className="px-3 py-2 font-medium">Gasto</th>
            <th className="px-3 py-2 font-medium">Leads</th>
            <th className="px-3 py-2 font-medium">Custo/lead</th>
            <th className="px-3 py-2 font-medium">Anúncios</th>
            <th className="px-3 py-2 font-medium">Imóveis</th>
            <th className="px-3 py-2 pr-4 font-medium">Última alteração</th>
          </tr>
        </thead>
        <tbody>
          {linhas.map((c) => <LinhaCampanha key={c.object_id} c={c} />)}
          <tr className="font-medium">
            <td className="py-2 pl-4 pr-3">Total</td>
            <td />
            <td />
            <td className="px-3 py-2 tabular-nums">{formatCents(gasto)}</td>
            <td className="px-3 py-2 tabular-nums">{formatNumber(leads)}</td>
            <td className="px-3 py-2 tabular-nums">{leads ? formatCents(Math.round(gasto / leads)) : "—"}</td>
            <td colSpan={3} />
          </tr>
        </tbody>
      </table>
    </div>
  );
}

// ─── Page ───────────────────────────────────────────────────────────────────

export default function AdsControle() {
  const { preset, setPreset, range } = useDateRange("30d");
  const [statusCampanha, setStatusCampanha] = useState<AdsStatusFiltro>("ativo");
  const [statusAnuncio, setStatusAnuncio] = useState<AdsStatusFiltro>("ativo");
  const [busca, setBusca] = useState("");
  const [visao, setVisao] = useState<"imovel" | "campanha">("imovel");
  const buscaAplicada = useDebouncedValue(busca, 300);

  const filtros = useMemo(
    () => ({
      since: range.since,
      until: range.until,
      statusCampanha,
      statusAnuncio,
      busca: buscaAplicada.trim() || undefined,
    }),
    [range, statusCampanha, statusAnuncio, buscaAplicada],
  );
  const q = useAdsControle(filtros);
  const baixar = useBaixarPlanilhaControle();
  const dados = q.data;
  const atualizando = q.isFetching && !!dados;

  function onBaixar(formato: "xlsx" | "csv") {
    baixar.mutate(
      { ...filtros, formato },
      { onError: (e) => toast.error(e.message || "Não foi possível gerar a planilha.") },
    );
  }

  return (
    <div className="space-y-4" data-testid="ads-controle">
      <div className="flex flex-wrap items-center gap-3">
        <StatusSelect label="Campanha" value={statusCampanha} onChange={setStatusCampanha} testId="filtro-status-campanha" />
        <StatusSelect label="Anúncio" value={statusAnuncio} onChange={setStatusAnuncio} testId="filtro-status-anuncio" />
        <DateRangeSelect preset={preset} onChange={setPreset} presets={PERIODOS} />
        <div className="relative min-w-[200px] flex-1">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Buscar imóvel ou campanha"
            className="pl-8"
            aria-label="Buscar imóvel ou campanha"
          />
        </div>
        <div className="flex items-center gap-2">
          <Button onClick={() => onBaixar("xlsx")} disabled={baixar.isPending} data-testid="baixar-planilha">
            {baixar.isPending ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Download className="mr-1 h-4 w-4" />}
            Baixar planilha
          </Button>
          <Button variant="ghost" size="sm" onClick={() => onBaixar("csv")} disabled={baixar.isPending}>
            CSV
          </Button>
        </div>
      </div>

      {dados?.lacunas.map((l) => (
        <div
          key={l}
          className="flex items-start gap-2 rounded-md border border-warning/30 bg-warning/10 px-3 py-2 text-sm"
          role="status"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-warning-foreground" />
          <span>
            {l}{" "}
            {l.includes("Campanhas") && (
              <Link to="/campanhas" className="text-primary underline-offset-2 hover:underline">
                Abrir Campanhas
              </Link>
            )}
          </span>
        </div>
      ))}

      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
          <CardTitle className="flex items-center gap-2 text-base">
            {visao === "imovel"
              ? `Imóveis em campanha${dados ? ` (${dados.imoveis.length})` : ""}`
              : `Campanhas${dados ? ` (${dados.campanhas.length})` : ""}`}
            {atualizando && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" aria-label="Atualizando" />}
          </CardTitle>
          <div className="flex items-center gap-3">
            {dados?.sincronizado_em && (
              <span className="text-xs text-muted-foreground">
                Dados do Meta de {dataHoraBr(dados.sincronizado_em)}
              </span>
            )}
            <div className="inline-flex rounded-md border p-0.5" role="group" aria-label="Ver por">
              {(["imovel", "campanha"] as const).map((v) => (
                <Button
                  key={v}
                  size="sm"
                  variant={visao === v ? "secondary" : "ghost"}
                  aria-pressed={visao === v}
                  onClick={() => setVisao(v)}
                >
                  {v === "imovel" ? "Por imóvel" : "Por campanha"}
                </Button>
              ))}
            </div>
          </div>
        </CardHeader>
        <CardContent className="px-0">
          {q.isPending && !dados ? (
            <div className="space-y-2 px-4">
              {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-10 w-full" />)}
            </div>
          ) : q.isError && !dados ? (
            <div className="px-4"><QueryErrorState query={q} /></div>
          ) : dados ? (
            visao === "imovel" ? (
              <TabelaImoveis linhas={dados.imoveis} />
            ) : (
              <TabelaCampanhas linhas={dados.campanhas} />
            )
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}
