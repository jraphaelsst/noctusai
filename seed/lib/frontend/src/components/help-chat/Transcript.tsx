/**
 * `<ChatTranscript/>` — the scrolling message list of the help chat, pulled out
 * of `HelpChatBubble` so the conversations page (Bia v0 S4) renders history with
 * the very same bubbles. Pure refactor of the bubble's list: same markup, same
 * classes; the extras (live region, cards, tool status, context markers) are
 * opt-in and absent for every current consumer.
 *
 * Items:
 *   - `user`      — plain text, right aligned;
 *   - `assistant` — markdown (through `transformContent`, where the host applies
 *                    its egress rules), optional tool status while it works,
 *                    optional server-drawn confirm cards under the bubble;
 *   - `marca`     — a quiet centered line ("Você foi para Processo 1234").
 */
import * as React from "react";

import { cn } from "../../utils";
import { MarkdownRenderer } from "../markdown";
import { ConfirmCard } from "./ConfirmCard";
import type { AgentCard, CardDecisao, CardResultado } from "./transport";

export interface ToolStatus {
  rotulo: string;
  estado: "iniciada" | "concluida" | "falhou";
}

export type TranscriptItem =
  | { role: "user"; content: string; id?: string }
  | {
      role: "assistant";
      content: string;
      id?: string;
      cards?: AgentCard[];
      ferramenta?: ToolStatus | null;
    }
  | { role: "marca"; content: string };

export interface ChatTranscriptProps {
  items: TranscriptItem[];
  /** A reply is streaming into the LAST item. */
  streaming: boolean;
  /** Rendered when `items` is empty. */
  empty?: React.ReactNode;
  /**
   * Final text of an assistant item before markdown: strip markers, apply egress.
   * `emAndamento` is true for the item still receiving deltas.
   */
  transformContent?: (content: string, ctx: { emAndamento: boolean }) => string;
  onNavigate?: (href: string) => void;
  /** Approve / refuse a confirm card; absent = cards are read-only. */
  onDecidirCard?: (card: AgentCard, decisao: CardDecisao) => Promise<CardResultado>;
  errorMessages?: Record<string, string>;
  /** Announce new content to assistive tech (a polite log). Off for legacy consumers. */
  live?: boolean;
  /** Rendered after the items (thanks line, starters, …). */
  children?: React.ReactNode;
  className?: string;
}

export function TypingIndicator() {
  return (
    <div className="flex items-center gap-1 px-1 py-2" aria-label="Assistente digitando" role="status">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground"
          style={{ animationDelay: `${i * 120}ms` }}
        />
      ))}
    </div>
  );
}

function ToolLine({ ferramenta }: { ferramenta: ToolStatus }) {
  return (
    <p role="status" className="px-1 py-2 text-xs text-muted-foreground">
      {ferramenta.rotulo}
      {ferramenta.estado === "falhou" ? " — não deu certo" : ""}
    </p>
  );
}

export const ChatTranscript = React.forwardRef<HTMLDivElement, ChatTranscriptProps>(function ChatTranscript(
  { items, streaming, empty, transformContent, onNavigate, onDecidirCard, errorMessages, live = false, children, className },
  ref,
) {
  const liveProps = live ? ({ role: "log", "aria-live": "polite", "aria-label": "Conversa" } as const) : {};

  return (
    <div ref={ref} className={cn("flex-1 space-y-3 overflow-y-auto px-4 py-3", className)} {...liveProps}>
      {items.length === 0 && empty}
      {items.map((m, i) => {
        if (m.role === "marca") {
          return (
            <p key={i} className="text-center text-xs text-muted-foreground">
              {m.content}
            </p>
          );
        }
        const ultimo = i === items.length - 1;
        const texto =
          m.role === "assistant"
            ? transformContent
              ? transformContent(m.content, { emAndamento: streaming && ultimo })
              : m.content
            : m.content;
        return (
          <React.Fragment key={i}>
            <div className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")}>
              <div
                className={cn(
                  "max-w-[85%] rounded-lg px-3 py-2 text-sm",
                  m.role === "user" ? "bg-primary text-primary-foreground" : "bg-muted text-foreground",
                )}
              >
                {m.role === "assistant" ? (
                  texto ? (
                    <MarkdownRenderer content={texto} onNavigate={onNavigate} className="[&_p]:mt-0 [&_p]:text-sm" />
                  ) : streaming && ultimo ? (
                    m.ferramenta ? <ToolLine ferramenta={m.ferramenta} /> : <TypingIndicator />
                  ) : null
                ) : (
                  <span className="whitespace-pre-wrap">{m.content}</span>
                )}
              </div>
            </div>
            {m.role === "assistant" &&
              m.cards?.map((card) => (
                <div key={card.confirmacao_id} className="flex justify-start">
                  <ConfirmCard card={card} onDecidir={onDecidirCard} errorMessages={errorMessages} />
                </div>
              ))}
          </React.Fragment>
        );
      })}
      {children}
    </div>
  );
});
