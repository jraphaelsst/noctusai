/**
 * QualificacaoFila — a aba "A qualificar" da página Permutas.
 *
 * Imóveis que dizem "aceita permuta" mas não trazem nenhum interesse, os que destravam mais matches primeiro. Cada linha abre a gaveta
 * de qualificação. Quatro estados: carregando (esqueleto), erro (a falha não se confunde com "fila vazia"), vazia e com itens; atualizar
 * em segundo plano nunca desmonta a lista que já existe. → KB § PATTERNS/frontend/lying-loading-state.md
 */
import { useState } from "react";
import { Loader2 } from "lucide-react";

import { RESULTADO_LABELS, useFilaQualificacao } from "@/hooks/usePermutaQualificacao";
import { QualificacaoGaveta } from "@/components/permutas/QualificacaoGaveta";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@noctusai/lib/design-system";

const brl = (v: number | null) =>
  v == null ? "—" : v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });

function erroDoServidor(err: unknown, fallback: string): string {
  const msg = (err as { message?: string } | null)?.message;
  return msg && msg.trim() ? msg : fallback;
}

export function QualificacaoFila() {
  const fila = useFilaQualificacao();
  const [abertoId, setAbertoId] = useState<string | null>(null);

  const itens = fila.data ?? [];
  const mostrandoEsqueleto = fila.isPending && !fila.data;
  const atualizando = fila.isFetching && !!fila.data;

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        {fila.data ? (
          <span data-testid="qualificacao-contagem">
            {itens.length} imóve{itens.length === 1 ? "l" : "is"} a qualificar
          </span>
        ) : null}
        {atualizando && <Loader2 className="h-4 w-4 animate-spin" data-testid="qualificacao-atualizando" />}
      </div>

      {mostrandoEsqueleto ? (
        <TableSkeleton rows={6} />
      ) : fila.isError && !fila.data ? (
        <Card>
          <CardContent className="p-6 text-sm text-destructive">
            Não foi possível carregar a fila. {erroDoServidor(fila.error, "Tente recarregar a página.")}
          </CardContent>
        </Card>
      ) : itens.length === 0 ? (
        <Card>
          <CardContent className="p-6 text-sm text-muted-foreground">
            Nenhum imóvel a qualificar. Todos já têm interesse registrado ou foram marcados como “não contatar”.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-2">
          {itens.map((i) => (
            <Card key={i.ativo_id}>
              <CardContent className="flex flex-wrap items-center gap-3 p-3">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold">{i.codigo ?? "Sem código"}</span>
                    {i.qualificacao_id && <Badge variant="secondary">Em andamento</Badge>}
                    {!i.qualificacao_id && i.ultimo_resultado && (
                      <Badge variant="outline">{RESULTADO_LABELS[i.ultimo_resultado]}</Badge>
                    )}
                  </div>
                  <p className="truncate text-sm text-muted-foreground">
                    {i.endereco ?? "Endereço não informado"} · {brl(i.valor)}
                  </p>
                  <p className="truncate text-sm">
                    {i.proprietario_nome ?? "Proprietário sem nome"}
                    {i.proprietario_telefone ? ` · ${i.proprietario_telefone}` : ""}
                  </p>
                </div>
                <Badge variant="secondary" title="Matches que este imóvel destravaria">
                  {i.matches_potenciais} match{i.matches_potenciais === 1 ? "" : "es"}
                </Badge>
                <Button size="sm" onClick={() => setAbertoId(i.ativo_id)}>
                  Qualificar
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <QualificacaoGaveta ativoId={abertoId} onFechar={() => setAbertoId(null)} />
    </div>
  );
}
