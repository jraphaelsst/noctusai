/**
 * Agenda + Tarefas (social-wiring) -- consumes the seed calendar organ (`@noctusai/lib/calendar`).
 *
 * The view / date / mode live in the URL (`?v=semana&d=2026-12-03&m=agenda`) so reload and back/forward restore
 * them. The REST client targets `/api/agenda/*` + `/api/tarefas/*` (backend slice). Each guest/contact row carries
 * a contact-action slot: the WhatsApp chat window ships in a sibling slice, so the slot renders a disabled
 * placeholder button until it lands (NOC-REMEDIATE[agenda-whatsapp-chat-slot] -- destination: the chat-window
 * slice wires `openChat(telefone)` here. — 2026-11-30).
 */
import { AgendaApp, createRestAgendaApi, type AgendaAppState, type AgendaMode, type AgendaView } from "@noctusai/lib/calendar";
import { useAuthStore } from "@noctusai/seed/infra";
import { MessageCircle } from "lucide-react";
import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";

import { api } from "@/lib/api";

const VIEWS: AgendaView[] = ["dia", "semana", "4dias", "mes", "programacao", "ano"];
const MODES: AgendaMode[] = ["agenda", "tarefas"];
const isYmd = (s: string | null): s is string => !!s && /^\d{4}-\d{2}-\d{2}$/.test(s);

export function WhatsAppSlot({ nome, email }: { nome?: string | null; email: string }) {
  return (
    <button
      type="button"
      disabled
      aria-label={`Conversar com ${nome || email} no WhatsApp (em breve)`}
      title="Conversa pelo WhatsApp — em breve"
      className="flex h-7 w-7 items-center justify-center rounded-full text-muted-foreground disabled:opacity-50"
    >
      <MessageCircle className="h-4 w-4" aria-hidden />
    </button>
  );
}

export default function Agenda() {
  const [params, setParams] = useSearchParams();
  const { user } = useAuthStore();
  const agendaApi = useMemo(() => createRestAgendaApi(api), []);
  const v = params.get("v") as AgendaView | null;
  const m = params.get("m") as AgendaMode | null;
  const d = params.get("d");
  const state: Partial<AgendaAppState> = {
    view: v && VIEWS.includes(v) ? v : undefined,
    mode: m && MODES.includes(m) ? m : undefined,
    date: isYmd(d) ? d : undefined,
  };
  const onStateChange = (s: AgendaAppState) => setParams({ v: s.view, d: s.date, m: s.mode });
  const organizer = user?.email ? { email: user.email, nome: null } : null;

  return (
    <div className="h-[calc(100vh-4rem)] min-h-[560px]" data-testid="sw-agenda-page">
      <AgendaApp
        api={agendaApi}
        state={state}
        onStateChange={onStateChange}
        organizer={organizer}
        renderContactAction={(g) => <WhatsAppSlot nome={g.nome} email={g.email} />}
      />
    </div>
  );
}
