/**
 * PessoaHistoricoCard — the person page's "Histórico": every lead of the person (intention + current stage + date), their
 * atendimentos, and every negociação with the person's ROLE in it (comprador / vendedor — decided per sale). A negociação row
 * opens the full sale in the Assistant (cross-product URL from `productUrl`, never a hardcoded host).
 */
import type { ReactNode } from "react";
import { productUrl } from "@noctusai/lib";

import { Link } from "react-router-dom";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useVinculosDaPessoa } from "@/hooks/useEmpresaSocios";
import { usePessoaHistorico } from "@/hooks/usePessoaHistorico";
import { formatDate } from "@/lib/utils";

const PAPEL: Record<string, string> = { comprador: "Comprador", vendedor: "Vendedor", conjuge: "Cônjuge", procurador: "Procurador",
  representante_legal: "Representante legal", anuente: "Anuente", interveniente: "Interveniente" };
const PAPEL_NA_EMPRESA: Record<string, string> = { socio: "Sócio", administrador: "Administrador", representante_legal: "Representante legal" };
const INTENCAO: Record<string, string> = { comprar: "Comprar", vender: "Vender" };

export function processoHref(processoId: string): string {
  return productUrl("assistant", `/processos/${encodeURIComponent(processoId)}`);
}

export function PessoaHistoricoCard({ clienteId }: { clienteId: string }) {
  const query = usePessoaHistorico(clienteId);
  const vinculos = useVinculosDaPessoa(clienteId);
  // the spouse recorded IN EACH SALE (a person may be married to X in one sale and to Y in another)
  const conjugeDaVenda = new Map((vinculos.data?.conjuges_por_venda ?? []).map((c) => [c.processo_id, c]));
  return (
    <Card data-testid="pessoa-historico">
      <CardHeader>
        <CardTitle className="text-base">Histórico</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        {query.isPending ? (
          <p className="text-muted-foreground" data-testid="pessoa-historico-loading">
            Carregando histórico…
          </p>
        ) : query.isError || !query.data ? (
          <p className="text-destructive" data-testid="pessoa-historico-erro">
            Não foi possível carregar o histórico desta pessoa.
          </p>
        ) : (
          <>
            <Bloco titulo="Leads" vazio="Nenhum lead." testId="pessoa-historico-leads" n={query.data.leads.length}>
              {query.data.leads.map((l) => (
                <li key={l.lead_id} className="flex flex-wrap items-center gap-2 px-3 py-2">
                  <Badge variant="secondary">{INTENCAO[l.intencao] ?? l.intencao}</Badge>
                  <Badge variant="outline">{l.rotulo_estagio}</Badge>
                  {l.origem && <span className="text-muted-foreground">{l.origem}</span>}
                  {l.imovel_codigo && <span className="text-xs">{l.imovel_codigo}</span>}
                  {l.data && <span className="ml-auto text-xs text-muted-foreground">{formatDate(l.data, false)}</span>}
                </li>
              ))}
            </Bloco>
            <Bloco titulo="Atendimentos" vazio="Nenhum atendimento." testId="pessoa-historico-atendimentos" n={query.data.atendimentos.length}>
              {query.data.atendimentos.map((a) => (
                <li key={`${a.atendimento_id}-${a.lado ?? ""}`} className="flex flex-wrap items-center gap-2 px-3 py-2">
                  <span className="font-medium">{a.titulo ?? "Atendimento"}</span>
                  {a.etapa && <Badge variant="outline">{a.etapa}</Badge>}
                  {a.imovel_codigo && <span className="text-xs">{a.imovel_codigo}</span>}
                </li>
              ))}
            </Bloco>
            <Bloco titulo="Negociações" vazio="Nenhuma negociação." testId="pessoa-historico-negociacoes" n={query.data.negociacoes.length}>
              {query.data.negociacoes.map((n) => (
                <li key={n.processo_id}>
                  <a
                    href={processoHref(n.processo_id)}
                    className="flex flex-wrap items-center gap-2 px-3 py-2 hover:bg-muted/50"
                    data-testid={`pessoa-historico-negociacao-${n.processo_id}`}
                  >
                    {n.papeis.map((p) => (
                      <Badge key={p} variant="secondary">
                        {PAPEL[p] ?? p}
                      </Badge>
                    ))}
                    {n.imovel_codigo && <span className="font-medium">{n.imovel_codigo}</span>}
                    {n.etapa && <Badge variant="outline">{n.etapa}</Badge>}
                    {conjugeDaVenda.get(n.processo_id)?.conjuge_nome && (
                      <span className="text-xs" data-testid={`pessoa-historico-conjuge-${n.processo_id}`}>
                        cônjuge nesta venda: {conjugeDaVenda.get(n.processo_id)!.conjuge_nome}
                      </span>
                    )}
                    {n.data && <span className="ml-auto text-xs text-muted-foreground">{formatDate(n.data, false)}</span>}
                  </a>
                </li>
              ))}
            </Bloco>
            <Bloco titulo="Empresas" vazio="Nenhuma empresa." testId="pessoa-historico-empresas" n={vinculos.data?.empresas.length ?? 0}>
              {(vinculos.data?.empresas ?? []).map((e) => (
                <li key={e.empresa_id}>
                  <Link to={`/empresas/${encodeURIComponent(e.empresa_id)}`} className="flex flex-wrap items-center gap-2 px-3 py-2 hover:bg-muted/50">
                    <span className="font-medium">{e.razao_social ?? "Empresa sem nome"}</span>
                    {e.papeis.map((p) => <Badge key={p} variant="secondary">{PAPEL_NA_EMPRESA[p] ?? p}</Badge>)}
                    {e.participacao_pct != null && <span className="text-xs">{e.participacao_pct}%</span>}
                  </Link>
                </li>
              ))}
            </Bloco>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function Bloco({ titulo, vazio, testId, n, children }: { titulo: string; vazio: string; testId: string; n: number; children: ReactNode }) {
  return (
    <div>
      <h3 className="mb-2 font-semibold">{titulo}</h3>
      {n === 0 ? (
        <p className="italic text-muted-foreground" data-testid={`${testId}-vazio`}>
          {vazio}
        </p>
      ) : (
        <ul className="divide-y rounded-lg border" data-testid={testId}>
          {children}
        </ul>
      )}
    </div>
  );
}
