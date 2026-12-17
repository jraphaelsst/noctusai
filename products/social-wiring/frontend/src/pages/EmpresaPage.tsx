/**
 * EmpresaPage — the EMPRESA box (owner decisions 2026-12-16): the company's own cadastro, its people (sócio, administrador, representante
 * legal; share and dates; every change in the history below), its own documents (contrato social, alterações, certidões, cartão CNPJ) and
 * the sales it takes part in (each opens the sale in the Assistant). People are linked to a company from the person's page.
 */
import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { processoHref } from "@/components/pessoa/PessoaHistoricoCard";
import { useEmpresaDocumentos } from "@/hooks/useEmpresas";
import { useDesvincularSocio, useEmpresa, useNegociacoesDaEmpresa, useSociosDaEmpresa } from "@/hooks/useEmpresaSocios";
import { formatDate } from "@/lib/utils";

export const PAPEL_NA_EMPRESA: Record<string, string> = { socio: "Sócio", administrador: "Administrador", representante_legal: "Representante legal" };
const PAPEL_NA_VENDA: Record<string, string> = { comprador: "Compradora", vendedor: "Vendedora", anuente: "Anuente", interveniente: "Interveniente" };
const EVENTO: Record<string, string> = { socio_vinculado: "entrou", socio_alterado: "teve o vínculo alterado", socio_desvinculado: "saiu" };
const DOCUMENTO: Record<string, string> = { cartao_cnpj: "Cartão CNPJ", contrato_social: "Contrato social", alteracao_contratual: "Alteração contratual",
  certidao_empresa: "Certidão da empresa", procuracao_empresa: "Procuração", ata_eleicao_administrador: "Ata de eleição do administrador" };

function Secao({ titulo, testId, q, vazio, n, children }: { titulo: string; testId: string; q: { isPending: boolean; isError: boolean }; vazio: string; n: number; children: ReactNode }) {
  return (
    <Card data-testid={testId}>
      <CardHeader><CardTitle className="text-base">{titulo}</CardTitle></CardHeader>
      <CardContent className="text-sm">
        {q.isPending ? <p className="text-muted-foreground">Carregando…</p>
          : q.isError ? <p className="text-destructive">Não foi possível carregar.</p>
          : n === 0 ? <p className="italic text-muted-foreground">{vazio}</p>
          : <ul className="divide-y rounded-lg border">{children}</ul>}
      </CardContent>
    </Card>
  );
}

export default function EmpresaPage() {
  const { empresaId } = useParams<{ empresaId: string }>();
  const empresa = useEmpresa(empresaId);
  const socios = useSociosDaEmpresa(empresaId);
  const docs = useEmpresaDocumentos(empresaId ?? null);
  const vendas = useNegociacoesDaEmpresa(empresaId);
  const desvincular = useDesvincularSocio(empresaId ?? "");
  const e = empresa.data;
  return (
    <div className="space-y-4" data-testid="empresa-page">
      <Card>
        <CardHeader><CardTitle>{e?.razao_social ?? e?.nome_fantasia ?? (empresa.isError ? "Empresa não encontrada" : "Empresa")}</CardTitle></CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          {e ? [e.cnpj ? `CNPJ ${e.cnpj}` : null, e.nome_fantasia, e.situacao_cadastral].filter(Boolean).join(" · ") : null}
        </CardContent>
      </Card>
      <Secao titulo="Sócios e representantes" testId="empresa-socios" q={socios} vazio="Ninguém ligado a esta empresa." n={socios.data?.items.length ?? 0}>
        {socios.data?.items.map((s) => (
          <li key={s.cliente_id} className="flex flex-wrap items-center gap-2 px-3 py-2">
            <Link to={`/clientes/${encodeURIComponent(s.cliente_id)}`} className="font-medium hover:underline">{s.nome ?? "Pessoa sem nome"}</Link>
            {s.papeis.map((p) => <Badge key={p} variant="secondary">{PAPEL_NA_EMPRESA[p] ?? p}</Badge>)}
            {s.participacao_pct != null && <span>{s.participacao_pct}%</span>}
            {s.desde && <span className="text-xs text-muted-foreground">desde {formatDate(s.desde, false)}</span>}
            <Button type="button" variant="outline" size="sm" className="ml-auto" disabled={desvincular.isPending}
              aria-label={`Encerrar o vínculo de ${s.nome ?? "esta pessoa"}`}
              onClick={() => desvincular.mutate(s.cliente_id, { onError: () => toast.error("Não foi possível encerrar o vínculo.") })}>Encerrar vínculo</Button>
          </li>
        ))}
      </Secao>
      {socios.data?.eventos.length ? (
        <Secao titulo="Histórico dos sócios" testId="empresa-eventos" q={socios} vazio="" n={socios.data.eventos.length}>
          {socios.data.eventos.map((ev, i) => (
            <li key={i} className="flex flex-wrap gap-2 px-3 py-2">
              <span>{ev.nome ?? "Pessoa"} {EVENTO[ev.evento] ?? ev.evento}</span>
              <span className="ml-auto text-xs text-muted-foreground">{[ev.por, formatDate(ev.quando, true)].filter(Boolean).join(" · ")}</span>
            </li>
          ))}
        </Secao>
      ) : null}
      <Secao titulo="Documentos da empresa" testId="empresa-documentos" q={docs} vazio="Nenhum documento." n={docs.data?.items.length ?? 0}>
        {docs.data?.items.map((d) => (
          <li key={d.id} className="flex flex-wrap gap-2 px-3 py-2">
            <span className="font-medium">{DOCUMENTO[d.tipo_documento] ?? d.tipo_documento}</span>
            {d.created_at && <span className="ml-auto text-xs text-muted-foreground">{formatDate(d.created_at, false)}</span>}
          </li>
        ))}
      </Secao>
      <Secao titulo="Negociações" testId="empresa-negociacoes" q={vendas} vazio="Nenhuma negociação." n={vendas.data?.items.length ?? 0}>
        {vendas.data?.items.map((v) => (
          <li key={`${v.processo_id}:${v.papel}`}>
            <a href={processoHref(v.processo_id)} className="flex flex-wrap items-center gap-2 px-3 py-2 hover:bg-muted/50">
              <Badge variant="secondary">{PAPEL_NA_VENDA[v.papel] ?? v.papel}</Badge>
              {v.imovel_codigo && <span className="font-medium">{v.imovel_codigo}</span>}
              {v.terminal ? <Badge variant="outline">Encerrada</Badge> : null}
            </a>
          </li>
        ))}
      </Secao>
    </div>
  );
}
