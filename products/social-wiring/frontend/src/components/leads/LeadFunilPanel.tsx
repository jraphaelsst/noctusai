/**
 * LeadFunilPanel — inside the lead view: the PERSON the lead belongs to, the lead's intention (comprar / vender) and its stage,
 * with the two moves the team makes (advance / go back a stage, switch intention). Every move is one dated event on the server;
 * the panel lists them as the lead's history. A move refused because the lead changed meanwhile says so and shows the current one.
 */
import { Link } from "react-router-dom";
import { Loader2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useLeadFunil, useLeadFunilMutations, type LeadFunil } from "@/hooks/useLeadFunil";
import { toastServerError } from "@/lib/erroServidor";
import { formatDate } from "@/lib/utils";

const EVENTO_LABEL: Record<string, string> = {
  imported_initial_state: "Lead registrado",
  intencao_alterada: "Intenção alterada",
  estagio_corrigido: "Etapa corrigida",
};

export function LeadFunilPanel({ leadId }: { leadId: string }) {
  const query = useLeadFunil(leadId);
  if (query.isPending) {
    return (
      <p className="text-sm text-muted-foreground" data-testid="lead-funil-loading">
        Carregando etapa do lead…
      </p>
    );
  }
  if (query.isError || !query.data) {
    return (
      <p className="text-sm text-destructive" data-testid="lead-funil-erro">
        Não foi possível carregar a etapa deste lead.
      </p>
    );
  }
  return <LeadFunilConteudo funil={query.data} />;
}

function LeadFunilConteudo({ funil }: { funil: LeadFunil }) {
  const { mudarEstagio, mudarIntencao } = useLeadFunilMutations(funil.lead_id);
  const ocupado = mudarEstagio.isPending || mudarIntencao.isPending;
  const rotulo = (valor: string | null) => funil.estagios.find((e) => e.valor === valor)?.rotulo ?? valor ?? "";
  const outra = funil.intencoes.find((i) => i.valor !== funil.intencao);

  return (
    <section className="space-y-3 rounded-lg border p-3" data-testid="lead-funil">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="text-muted-foreground">Pessoa:</span>
        {funil.pessoa ? (
          <Link to={`/clientes/${funil.pessoa.id}`} className="font-medium text-primary hover:underline" data-testid="lead-funil-pessoa">
            {funil.pessoa.nome || "Sem nome"}
          </Link>
        ) : (
          <span className="italic text-muted-foreground" data-testid="lead-funil-sem-pessoa">
            ainda não vinculada
          </span>
        )}
        {ocupado && <Loader2 className="h-3.5 w-3.5 animate-spin text-muted-foreground" aria-hidden />}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="secondary" data-testid="lead-funil-intencao">
          {funil.intencoes.find((i) => i.valor === funil.intencao)?.rotulo ?? funil.intencao}
        </Badge>
        {outra && (
          <Button
            size="sm"
            variant="ghost"
            disabled={ocupado}
            data-testid="lead-funil-trocar-intencao"
            onClick={() =>
              mudarIntencao.mutate(
                { de: funil.funil, para: outra.valor },
                { onError: (err) => toastServerError(err, "Não foi possível trocar a intenção.") },
              )
            }
          >
            Mudar para {outra.rotulo.toLowerCase()}
          </Button>
        )}
      </div>

      <ol className="flex flex-wrap gap-1.5" data-testid="lead-funil-estagios">
        {funil.estagios.map((e) => {
          const atual = e.valor === funil.estagio;
          return (
            <li key={e.valor}>
              <Button
                size="sm"
                variant={atual ? "default" : "outline"}
                disabled={ocupado || atual}
                aria-current={atual ? "step" : undefined}
                data-testid={`lead-funil-estagio-${e.valor}`}
                onClick={() =>
                  mudarEstagio.mutate(
                    { de: funil.funil, para: e.valor },
                    { onError: (err) => toastServerError(err, "Não foi possível mudar a etapa.") },
                  )
                }
              >
                {e.rotulo}
              </Button>
            </li>
          );
        })}
      </ol>

      {funil.historico.length > 0 && (
        <ul className="space-y-1 text-xs text-muted-foreground" data-testid="lead-funil-historico">
          {[...funil.historico].reverse().map((h, i) => (
            <li key={`${h.em}-${i}`}>
              {formatDate(h.em, false)} · {EVENTO_LABEL[h.evento] ?? rotulo(h.estagio)}
              {h.de_estagio && h.evento !== "imported_initial_state" ? ` (antes: ${h.de_estagio})` : ""}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
