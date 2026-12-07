/**
 * "Conversas de teste" (owner 2026-12-05): for every allow-listed test number (evaluators + contatos permitidos), where its conversation
 * stands in each org — participant state, why, since when, last message, and what that means in plain language — with the two actions a tester
 * needs: "Retomar" (the agent answers again) and "Reiniciar teste" (the next message opens a fresh conversation; nothing is deleted).
 * Platform admin only (the server enforces it and re-checks that the number is on the allow-list). The state on screen is the last server answer.
 */
import { useState } from "react";
import { toast } from "sonner";
import { Badge, Button } from "@noctusai/lib/design-system";
import type { ConversaTeste, EstadoParticipante } from "@/api/studio/types-julia";
import { StudioError, StudioLoading } from "@/components/studio/StudioStates";
import { useAcaoConversaTeste, useConversasTeste } from "@/hooks/studio/useControle";
import { errorMessage } from "@/lib/errors";

const FUSO = "America/Sao_Paulo";

/** `05/12/2026 14:32` in São Paulo time; an unparsable / missing value reads as an em dash, never as "Invalid Date". */
export function dataHora(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short", timeZone: FUSO }).format(d).replace(",", "");
}

const ROTULO: Record<EstadoParticipante, string> = {
  ativo: "Ativa",
  pausado: "Pausada",
  concluido: "Concluída",
  transferido: "Transferida",
  encerrado: "Encerrada",
};

function Linha({ c, ocupado, onAcao }: { c: ConversaTeste; ocupado: boolean; onAcao: (acao: "retomar" | "reiniciar", c: ConversaTeste) => void }) {
  const chave = `${c.numero}-${c.thread_id ?? "sem"}`;
  const parada = c.estado !== null && c.estado !== "ativo";
  return (
    <li className="space-y-1 rounded-md border border-border p-3 text-sm" data-testid={`conversa-teste-${chave}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">{c.nome ?? "Contato de teste"}</span>
        <span className="tabular-nums text-muted-foreground">{c.numero}</span>
        {c.org_nome && <span className="text-xs text-muted-foreground">· {c.org_nome}</span>}
        <Badge variant={c.estado === "ativo" ? "default" : parada ? "outline" : "muted"} data-testid={`conversa-teste-estado-${chave}`}>
          {c.estado ? ROTULO[c.estado] : "Sem conversa"}
        </Badge>
      </div>
      <p className={parada ? "text-amber-800" : "text-muted-foreground"} data-testid={`conversa-teste-significado-${chave}`}>{c.significado}</p>
      {c.thread_id && (
        <p className="text-xs text-muted-foreground">
          {c.motivo_rotulo && <>Motivo: {c.motivo_rotulo} · </>}
          neste estado desde {dataHora(c.desde)}
          {c.pausado_ate && <> · pausa até {dataHora(c.pausado_ate)}</>} · última mensagem {dataHora(c.ultima_mensagem_em)}
        </p>
      )}
      {c.thread_id && (
        <div className="flex flex-wrap gap-2 pt-1">
          {c.pode_retomar && (
            <Button size="sm" variant="outline" disabled={ocupado} onClick={() => onAcao("retomar", c)} data-testid={`conversa-teste-retomar-${chave}`}>
              Retomar
            </Button>
          )}
          {c.pode_reiniciar && (
            <Button size="sm" variant="outline" disabled={ocupado} onClick={() => onAcao("reiniciar", c)} data-testid={`conversa-teste-reiniciar-${chave}`}>
              Reiniciar teste
            </Button>
          )}
        </div>
      )}
    </li>
  );
}

export function ConversasDeTesteSection({ agentKey }: { agentKey: string }) {
  const q = useConversasTeste(agentKey, true);
  const retomar = useAcaoConversaTeste(agentKey, "retomar");
  const reiniciar = useAcaoConversaTeste(agentKey, "reiniciar");
  const [erro, setErro] = useState<string | null>(null);

  if (q.showSkeleton) return <StudioLoading rows={2} testId="conversas-teste-skeleton" />;
  if (q.isError && !q.data) return <StudioError error={q.error} onRetry={q.refetch} />;
  const d = q.data;
  if (!d || d.numeros.length === 0) return null; // no allow-listed number: nothing is being tested

  async function agir(acao: "retomar" | "reiniciar", c: ConversaTeste) {
    if (!c.thread_id) return;
    setErro(null);
    try {
      await (acao === "retomar" ? retomar : reiniciar).mutateAsync({ thread_id: c.thread_id });
      toast.success(acao === "retomar" ? "Conversa retomada: o agente volta a responder." : "Teste reiniciado: a próxima mensagem abre uma conversa nova.");
    } catch (err) {
      setErro(errorMessage(err));
    }
  }

  const r = d.resumo;
  return (
    <div className="space-y-2" data-testid="conversas-teste">
      <h3 className="text-sm font-semibold">Conversas de teste</h3>
      <p className="text-xs text-muted-foreground" data-testid="conversas-teste-resumo">
        {r.abertas} aberta(s) · {r.pausadas} pausada(s) · {r.concluidas} concluída(s)/transferida(s) · {r.encerradas} encerrada(s)
        {q.isRefreshing && " · atualizando…"}
      </p>
      <ul className="space-y-2">
        {d.conversas.map((c) => (
          <Linha key={`${c.numero}-${c.thread_id ?? "sem"}`} c={c} ocupado={retomar.isPending || reiniciar.isPending} onAcao={agir} />
        ))}
      </ul>
      {erro && <p className="text-sm text-destructive" role="alert" data-testid="conversas-teste-erro">{erro}</p>}
    </div>
  );
}
