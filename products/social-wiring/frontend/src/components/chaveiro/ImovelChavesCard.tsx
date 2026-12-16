/**
 * ImovelChavesCard — "Chaves" on the imóvel page: this imóvel's keys, where each is now and with whom; a key opens
 * its page in the chaveiro (withdraw / return / history). "Cadastrar" registers keys for THIS imóvel; "Etiquetas"
 * prints every label of the imóvel at once.
 *
 * Loading (lying-loading-state.md): `showSkeleton = isPending && !data`.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { KeyRound, Loader2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { NovaChaveDrawer } from "@/components/chaveiro/NovaChaveDrawer";
import { STATUS_COR, abrirPdf, desdeQuando, urlEtiquetas, useChaves } from "@/hooks/useChaveiro";

export function ImovelChavesCard({ codigo }: { codigo: string }) {
  const query = useChaves({ codigo_imovel: codigo.toUpperCase() });
  const [nova, setNova] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const chaves = query.data?.chaves ?? [];
  const ativas = chaves.filter((c) => c.status !== "baixada");

  return (
    <Card data-testid="chaves-card">
      <CardHeader className="flex flex-row items-center justify-between gap-2 pb-2">
        <CardTitle className="flex items-center gap-1.5 text-base">
          <KeyRound className="h-4 w-4" aria-hidden />
          Chaves{query.data ? ` (${ativas.length})` : ""}
          {query.isRefreshing && <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" aria-hidden />}
        </CardTitle>
        <div className="flex gap-1.5">
          {ativas.length > 0 && (
            <Button type="button" size="sm" variant="outline"
              onClick={() => { setErro(null); abrirPdf(urlEtiquetas({ codigo_imovel: codigo })).catch((e: Error) => setErro(e.message)); }}>
              Etiquetas
            </Button>
          )}
          <Button type="button" size="sm" variant="outline" onClick={() => setNova(true)}>Cadastrar</Button>
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {erro ? <p className="text-sm text-destructive">{erro}</p> : null}
        {query.showSkeleton ? (
          <div className="h-12 animate-pulse rounded-lg bg-muted" data-testid="chaves-loading" />
        ) : query.isError && !query.data ? (
          <p className="text-sm text-destructive" data-testid="chaves-erro">Não foi possível carregar as chaves.</p>
        ) : chaves.length === 0 ? (
          <p className="text-sm italic text-muted-foreground" data-testid="chaves-vazio">Nenhuma chave deste imóvel no chaveiro.</p>
        ) : (
          <ul className="divide-y rounded-lg border" data-testid="chaves-lista">
            {chaves.map((c) => (
              <li key={c.id}>
                <Link to={`/chaveiro/${c.referencia}`} className="flex items-center justify-between gap-2 px-3 py-2 text-sm hover:bg-muted">
                  <span>
                    <span className="font-semibold">{c.referencia}</span>{" "}
                    <span className="text-muted-foreground">{c.tipo_rotulo}{c.descricao ? ` · ${c.descricao}` : ""}</span>
                    {c.portador_atual ? (
                      <span className="block text-xs text-muted-foreground">
                        com {c.portador_atual.nome} desde {desdeQuando(c.portador_atual.desde)}
                      </span>
                    ) : null}
                  </span>
                  <Badge variant="outline" style={{ borderColor: STATUS_COR[c.status], color: STATUS_COR[c.status] }}>{c.status_rotulo}</Badge>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
      {nova ? <NovaChaveDrawer aberto codigoInicial={codigo.toUpperCase()} aoFechar={() => setNova(false)} /> : null}
    </Card>
  );
}
