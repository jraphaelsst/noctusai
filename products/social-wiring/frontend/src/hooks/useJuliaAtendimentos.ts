/**
 * The numbered services (atendimentos) of one lead conversation -- Conversas draws a divider where each starts.
 *
 *   GET /api/whatsapp/connections/{c}/chats/{chat}/atendimentos
 *     -> {data: {thread_id, atendimentos: [{numero, inicio, fim, abertura, motivo_fim, estado_fim}], retido_por,
 *               fonte: "agents" | "indisponivel" | "nenhuma"}}
 *
 * Server state, shown as the server states it: the services come from agents (derived from its participant events);
 * when agents cannot be read (`indisponivel`) or never served the chat (`nenhuma`) NO divider is drawn -- the screen
 * never invents a boundary. The divider is an annotation of the message list, not a gate on it.
 */
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export interface Atendimento {
  numero: number;
  inicio: string;
  fim: string | null;
  abertura: string;
  motivo_fim: string | null;
  estado_fim: string | null;
}

export interface AtendimentosConversa {
  thread_id: string | null;
  atendimentos: Atendimento[];
  retido_por: string;
  fonte: "agents" | "indisponivel" | "nenhuma";
}

export const juliaAtendimentosKey = (connectionId: string | null, chatId: string | null, mensagens = 0) =>
  ["sw", "julia", "atendimentos", connectionId, chatId, mensagens] as const;

/** `mensagens` (how many messages the thread shows) is part of the key: a lead message that opens a new service
 *  changes it, so the dividers refetch with the message list instead of lagging behind it. */
export function useJuliaAtendimentos(
  connectionId: string | null, chatId: string | null, mensagens: number, enabled: boolean,
) {
  return useQuery({
    queryKey: juliaAtendimentosKey(connectionId, chatId, mensagens),
    enabled: enabled && !!connectionId && !!chatId,
    retry: false,
    staleTime: 15_000,
    // Keep the dividers on screen while the next count refetches (never flash them away and back) -- of the SAME
    // conversation only: another conversation's services are never shown here.
    placeholderData: (previous, previousQuery) =>
      previousQuery?.queryKey[3] === connectionId && previousQuery?.queryKey[4] === chatId ? previous : undefined,
    queryFn: async () =>
      (
        await api.get<{ data: AtendimentosConversa }>(
          `/api/whatsapp/connections/${encodeURIComponent(connectionId as string)}/chats/${encodeURIComponent(chatId as string)}/atendimentos`,
        )
      ).data,
  });
}

/** Human wording of how a service ended (the recorded code, never free text). */
export const ROTULO_FIM: Record<string, string> = {
  qualificacao_concluida: "a Julia concluiu a qualificação e passou para a equipe",
  pedido_humano: "o lead pediu uma pessoa",
  atendente_assumiu: "uma pessoa da equipe assumiu a conversa",
  inatividade: "encerrado por inatividade",
  dreno_inativo: "encerrado por inatividade",
};

function dataCurta(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" });
}

function detalheDoFim(a: Atendimento): string {
  const quando = a.fim ? dataCurta(a.fim) : "";
  const motivo = a.motivo_fim ? (ROTULO_FIM[a.motivo_fim] ?? "encerrado") : "encerrado";
  return `Atendimento ${a.numero} terminou${quando ? ` em ${quando}` : ""}: ${motivo}.`;
}

interface MensagemComData {
  created_at: string;
}

/**
 * Put a divider on the first message of every service from the second on ("Atendimento 2 · 07/12/2026" + how the
 * previous one ended). A conversation with a single service has no boundary to show: it renders exactly as before.
 * A service that has no message yet draws nothing (a divider hangs on a message, never floats).
 */
export function comDivisores<M extends MensagemComData>(
  mensagens: M[], dados: AtendimentosConversa | undefined,
): Array<M & { divider?: { label: string; detail?: string } }> {
  if (!dados || dados.fonte !== "agents" || dados.atendimentos.length < 2) return mensagens;
  const servicos = [...dados.atendimentos].sort((a, b) => a.numero - b.numero);
  const out = mensagens.map((m) => ({ ...m })) as Array<M & { divider?: { label: string; detail?: string } }>;
  servicos.forEach((s, i) => {
    const inicio = new Date(s.inicio).getTime();
    if (i === 0 || Number.isNaN(inicio)) return;
    const alvo = out.find((m) => new Date(m.created_at).getTime() >= inicio);
    if (!alvo || alvo.divider) return;
    alvo.divider = { label: `Atendimento ${s.numero} · ${dataCurta(s.inicio)}`, detail: detalheDoFim(servicos[i - 1]) };
  });
  return out;
}
