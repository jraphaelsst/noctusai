/**
 * `<HelpChatBubble/>` — the reusable "AI specialist" chat organ.
 *
 * A floating, always-available round button (bottom-right, safe-area
 * aware) that opens a chat panel where the signed-in user talks to an AI
 * specialist scoped to the HOST product's own knowledge — see the backend
 * counterpart `noctusai_lib.domain.help_chat` for the knowledge-only
 * contract and the streaming/error shape this component consumes.
 *
 * Layout: a ~400×600 anchored panel on `sm:` and up; a full-screen sheet
 * below `sm` (640px) — same breakpoint `useSheetLayout` already
 * standardizes for the card-hub organ, reused here rather than a second
 * ad-hoc media query.
 *
 * Auth: takes `getBaseUrl` / `getAuthToken` directly — the exact same two
 * callbacks `createApiClient` takes (`Pick<CreateApiClientOptions, ...>`)
 * — because streaming needs a raw `fetch` + `ReadableStream`, which the
 * generic `ApiClient.post()` (JSON in, JSON out) cannot express. Reusing
 * the same auth-token seam a product already wires for `createApiClient`
 * means a consumer passes the SAME two callbacks it already has, not a
 * new auth mechanism.
 *
 * State: an in-memory conversation, mirrored to `sessionStorage` (capped,
 * try/catch — private-mode/quota failures degrade to "no history persisted"
 * rather than crashing the bubble) so a reload during the same tab session
 * doesn't lose the thread. The server stores the conversation itself
 * (keyed by `conversaId`; see the backend organ README) — this mirror is
 * only the tab's own copy.
 *
 * Seams (all optional — a consumer that passes none gets exactly the
 * behaviour above; Bia v0 S3):
 *   - `transport`     — who talks to the network. Default = the `/api/ajuda`
 *                       transport; `createAgentFrameTransport` speaks the typed
 *                       SSE frames of an internal agent (text, tool status,
 *                       confirm card, errors).
 *   - `threads`       — `{mode:'server'}`: the SERVER owns the conversation. The
 *                       bubble opens empty, nothing is created by opening it,
 *                       the first message creates the thread, nothing is kept in
 *                       sessionStorage, and a "Ver conversas" link is offered.
 *   - `screenContext` — send the current screen (`tipo` + `id`, nothing else) as
 *                       `contexto_tela` and show the "Falando sobre" chip with
 *                       Soltar / Usar esta tela.
 *   - `egress`        — rules for what the reply may render (no images, no HTML,
 *                       only allowed links). On by default in server mode.
 * The message list and the composer live in `Transcript.tsx` / `Composer.tsx`
 * so the conversations page reuses the same parts.
 */
import * as React from "react";
import { LifeBuoy, MessageCircle, Plus, Star, X } from "lucide-react";

import { cn } from "../../utils";
import type { CreateApiClientOptions } from "../../api";
import { useSheetLayout } from "../card-hub/useSheetLayout";
import { telaParaCorpo, useScreenContext } from "../screen-context";
import { ChatComposer } from "./Composer";
import { sanitizarSaida } from "./egress";
import type { EgressPolicy } from "./egress";
import { ChatTranscript } from "./Transcript";
import type { TranscriptItem } from "./Transcript";
import { HelpChatTransportError, createDefaultTransport } from "./transport";
import type { AgentCard, CardDecisao, HelpChatTransport } from "./transport";

export interface HelpChatMessage {
  role: "user" | "assistant";
  content: string;
}

export type HelpChatThreads =
  | { mode: "session" }
  | {
      mode: "server";
      /** Where the full list of conversations lives, e.g. "/bia". */
      conversationsHref: string;
      /** Optional SPA navigation for the "Ver conversas" link (the href stays as the fallback). */
      onOpenConversations?: () => void;
    };

export interface HelpChatBubbleProps
  extends Pick<CreateApiClientOptions, "getBaseUrl" | "getAuthToken"> {
  /** Shown in the panel header, e.g. "Assistente IgIg". */
  title: string;
  /** POST endpoint, relative to `getBaseUrl()`. Matches the seed router's default. */
  endpoint?: string;
  /** Starter-question chips shown when the conversation is empty. */
  starters?: string[];
  /**
   * `sessionStorage` key for the persisted transcript. Defaults to
   * `"noctus-help-chat:" + title` — override when a product mounts more
   * than one bubble instance (unusual) to avoid the two sharing history.
   */
  storageKey?: string;
  /** Max messages kept in memory / sessionStorage / sent as history. */
  maxHistoryMessages?: number;
  /** POST endpoint for the end-of-attendance rating, relative to `getBaseUrl()`. */
  ratingEndpoint?: string;
  /** Minutes without a new user message (after >=1 answer) before the attendance closes and a rating is asked. */
  inactivityMinutes?: number;
  className?: string;
  /** Replaces the default `/api/ajuda` transport. */
  transport?: HelpChatTransport;
  /** Who owns the conversation. Default `{ mode: "session" }` (today's behaviour). */
  threads?: HelpChatThreads;
  /** Send the current screen as `contexto_tela` and show the "Falando sobre" chip. */
  screenContext?: boolean;
  /**
   * What an assistant reply may render. Default: on in server mode (images and HTML
   * removed, only internal links), off in session mode. `false` forces it off.
   */
  egress?: EgressPolicy | false;
  /** pt-BR text per error `code`, merged over the defaults and the transport's. */
  errorMessages?: Record<string, string>;
  /** Called for a relative link in a reply (SPA navigation). */
  onNavigateLink?: (href: string) => void;
  /**
   * Escalation seam ("Abrir chamado"). When set, the panel shows the action and calls it with the current conversation:
   * `conversaId` is the id the backend stores the transcript under (null until the first message went out, so a ticket never
   * links to a conversation that does not exist) and `messages` is the transcript on screen. The host opens the ticket form.
   * The action never calls AI, so it stays available when the assistant is down or the org has no credits.
   */
  onAbrirChamado?: (ctx: { conversaId: string | null; messages: HelpChatMessage[] }) => void;
}

type RatingMotivo = "concluido" | "inatividade";

interface StoredConversation {
  /** `null` only in server mode, before the first message created the thread. */
  conversaId: string | null;
  messages: HelpChatMessage[];
  /** Epoch ms of the last user message — drives the inactivity window across reloads. */
  lastActivity: number;
  /** Set once the attendance ended and a rating is waiting to be given or dismissed. */
  pendingMotivo: RatingMotivo | null;
}

const DEFAULT_ENDPOINT = "/api/ajuda/chat";
const DEFAULT_MAX_HISTORY = 20;
/** Sent (as a visible user turn) by the "Continuar resposta" button. */
const DEFAULT_RATING_ENDPOINT = "/api/ajuda/avaliacao";
const DEFAULT_INACTIVITY_MINUTES = 15;
const COMMENT_MAX = 1000;
/** Server-side end-of-attendance marker; the server strips it, we strip defensively too. */
const MARCADOR_ENCERRAMENTO = "[[ATENDIMENTO_CONCLUIDO]]";
const PEDIDO_CONTINUAR = "Continue a resposta de onde parou.";

//: Error codes the backend router can return — see
//: `noctusai_lib.domain.help_chat.service` for the canonical list.
const ERROR_MESSAGES: Record<string, string> = {
  ia_nao_configurada: "O assistente de IA ainda não foi configurado para este produto.",
  orcamento_ia_excedido: "O limite de uso de IA da organização foi atingido. Tente novamente mais tarde.",
  limite_de_mensagens: "Você enviou mensagens rápido demais. Aguarde um instante e tente novamente.",
  ia_indisponivel: "O assistente não respondeu. Tente novamente em instantes.",
};

function friendlyError(code: string | undefined, fallback: string, map: Record<string, string>): string {
  if (code && map[code]) return map[code];
  return fallback;
}

function newConversaId(): string {
  const c = typeof globalThis !== "undefined" ? (globalThis as any).crypto : undefined;
  if (c && typeof c.randomUUID === "function") return c.randomUUID();
  // uuid v4 fallback for non-secure contexts.
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (ch) => {
    const r = (Math.random() * 16) | 0;
    return (ch === "x" ? r : (r & 0x3) | 0x8).toString(16);
  });
}

/** Removes the end-of-attendance marker (and a still-streaming partial prefix of it). */
export function stripMarcador(content: string): string {
  let out = content.split(MARCADOR_ENCERRAMENTO).join("");
  for (let n = MARCADOR_ENCERRAMENTO.length - 1; n > 0; n--) {
    if (out.endsWith(MARCADOR_ENCERRAMENTO.slice(0, n))) {
      out = out.slice(0, out.length - n);
      break;
    }
  }
  return out.trimEnd();
}

function freshConversation(): StoredConversation {
  return { conversaId: newConversaId(), messages: [], lastActivity: Date.now(), pendingMotivo: null };
}

/** Server mode: the thread does not exist until the first message creates it. */
function freshServerConversation(): StoredConversation {
  return { conversaId: null, messages: [], lastActivity: Date.now(), pendingMotivo: null };
}

function isMessage(m: any): m is HelpChatMessage {
  return m && (m.role === "user" || m.role === "assistant") && typeof m.content === "string";
}

function loadConversation(storageKey: string): StoredConversation {
  try {
    const raw = sessionStorage.getItem(storageKey);
    if (!raw) return freshConversation();
    const parsed = JSON.parse(raw);
    // Legacy shape: a bare array of messages.
    if (Array.isArray(parsed)) return { ...freshConversation(), messages: parsed.filter(isMessage) };
    if (!parsed || typeof parsed !== "object") return freshConversation();
    return {
      conversaId: typeof parsed.conversaId === "string" && parsed.conversaId ? parsed.conversaId : newConversaId(),
      messages: Array.isArray(parsed.messages) ? parsed.messages.filter(isMessage) : [],
      lastActivity: typeof parsed.lastActivity === "number" ? parsed.lastActivity : Date.now(),
      pendingMotivo:
        parsed.pendingMotivo === "concluido" || parsed.pendingMotivo === "inatividade" ? parsed.pendingMotivo : null,
    };
  } catch {
    return freshConversation();
  }
}

function saveConversation(storageKey: string, conv: StoredConversation, cap: number): void {
  try {
    sessionStorage.setItem(storageKey, JSON.stringify({ ...conv, messages: conv.messages.slice(-cap) }));
  } catch {
    // Private mode / quota exceeded — degrade to "no history persisted",
    // never throw (this is a nice-to-have, not the feature's core contract).
  }
}

/** The user/assistant turns only (context markers are display-only), without any extra field. */
function toTurns(items: TranscriptItem[]): HelpChatMessage[] {
  const out: HelpChatMessage[] = [];
  for (const m of items) {
    if (m.role === "user" || m.role === "assistant") out.push({ role: m.role, content: m.content });
  }
  return out;
}

interface RatingCardProps {
  onSubmit: (nota: number, comentario: string) => Promise<void>;
  onDismiss: () => void;
}

function RatingCard({ onSubmit, onDismiss }: RatingCardProps) {
  const [nota, setNota] = React.useState(0);
  const [comentario, setComentario] = React.useState("");
  const [sending, setSending] = React.useState(false);
  const [sendError, setSendError] = React.useState<string | null>(null);

  const submit = async () => {
    if (!nota || sending) return;
    setSending(true);
    setSendError(null);
    try {
      await onSubmit(nota, comentario.trim());
    } catch (err: any) {
      setSendError(err?.message || "Não foi possível enviar a avaliação.");
      setSending(false);
    }
  };

  return (
    <div
      role="group"
      aria-labelledby="help-chat-rating-title"
      className="space-y-3 border-t border-border bg-background p-4"
    >
      <div>
        <h3 id="help-chat-rating-title" className="text-sm font-semibold">
          Atendimento encerrado
        </h3>
        <p className="mt-1 text-sm text-muted-foreground">Que nota você daria para este atendimento?</p>
      </div>
      <div className="flex items-center gap-1" role="group" aria-label="Nota do atendimento">
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            key={n}
            type="button"
            aria-pressed={nota === n}
            aria-label={`Nota ${n} de 5`}
            onClick={() => setNota(n)}
            className="flex h-10 w-10 items-center justify-center rounded-md text-muted-foreground hover:bg-accent focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
          >
            <Star className={cn("h-6 w-6", n <= nota && "fill-primary text-primary")} aria-hidden="true" />
          </button>
        ))}
      </div>
      <textarea
        value={comentario}
        onChange={(e) => setComentario(e.target.value)}
        maxLength={COMMENT_MAX}
        rows={2}
        aria-label="Comentário (opcional)"
        placeholder="Quer deixar um comentário? (opcional)"
        className="w-full resize-none rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
      />
      {sendError && (
        <div
          role="alert"
          className="flex items-center justify-between gap-2 rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive"
        >
          <span>{sendError}</span>
          <button type="button" onClick={() => void submit()} className="shrink-0 font-medium underline underline-offset-2">
            Tentar de novo
          </button>
        </div>
      )}
      <div className="flex items-center justify-end gap-2">
        <button
          type="button"
          onClick={onDismiss}
          disabled={sending}
          className="rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-accent-foreground disabled:opacity-50"
        >
          Agora não
        </button>
        <button
          type="button"
          onClick={() => void submit()}
          disabled={!nota || sending}
          className="rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
        >
          Enviar avaliação
        </button>
      </div>
    </div>
  );
}

export function HelpChatBubble({
  title,
  getBaseUrl,
  getAuthToken,
  endpoint = DEFAULT_ENDPOINT,
  starters,
  storageKey,
  maxHistoryMessages = DEFAULT_MAX_HISTORY,
  ratingEndpoint = DEFAULT_RATING_ENDPOINT,
  inactivityMinutes = DEFAULT_INACTIVITY_MINUTES,
  className,
  transport: transportProp,
  threads,
  screenContext = false,
  egress,
  errorMessages: errorMessagesProp,
  onNavigateLink,
  onAbrirChamado,
}: HelpChatBubbleProps) {
  const resolvedStorageKey = storageKey ?? `noctus-help-chat:${title}`;
  const isSheet = useSheetLayout();
  const serverThreads = threads?.mode === "server" ? threads : null;
  const serverMode = serverThreads !== null;

  const transport = transportProp ?? createDefaultTransport({ getBaseUrl, getAuthToken, endpoint, ratingEndpoint });
  // The latest transport, read by the async handlers (a host that rebuilds its
  // callbacks every render must not re-create `send`).
  const transportRef = React.useRef(transport);
  transportRef.current = transport;
  const errorMap = React.useMemo(
    () => ({ ...ERROR_MESSAGES, ...(transport.errorMessages ?? {}), ...(errorMessagesProp ?? {}) }),
    [transport.errorMessages, errorMessagesProp],
  );
  const errorMapRef = React.useRef(errorMap);
  errorMapRef.current = errorMap;

  const egressPolicy: EgressPolicy | null = egress === false ? null : egress ?? (serverMode ? {} : null);

  const [open, setOpen] = React.useState(false);
  const [initial] = React.useState<StoredConversation>(() =>
    serverMode ? freshServerConversation() : loadConversation(resolvedStorageKey),
  );
  const [messages, setMessages] = React.useState<TranscriptItem[]>(initial.messages);
  const [conversaId, setConversaId] = React.useState<string | null>(initial.conversaId);
  const [lastActivity, setLastActivity] = React.useState(initial.lastActivity);
  const [pendingMotivo, setPendingMotivo] = React.useState<RatingMotivo | null>(initial.pendingMotivo);
  const [thanks, setThanks] = React.useState(false);
  const [input, setInput] = React.useState("");
  const [streaming, setStreaming] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  // Server mode: a refusal before the stream restores the draft instead of leaving a dead turn.
  const [retryable, setRetryable] = React.useState(true);
  // The backend already continues a long answer for a few rounds on its own;
  // this is set only when it says the reply is STILL cut off (`truncated`
  // frame) — so the user is told, instead of reading half an answer as whole.
  const [truncated, setTruncated] = React.useState(false);
  const [configured, setConfigured] = React.useState(true);
  // Screen context: whether the next message carries the current screen.
  const [anexar, setAnexar] = React.useState(true);

  const tela = useScreenContext();
  const telaRef = React.useRef(tela);
  telaRef.current = tela;
  const anexarRef = React.useRef(anexar);
  anexarRef.current = anexar;

  // A let-go context comes back when another record opens (and only then).
  const processoVisto = React.useRef<string | null>(tela.tela.tipo === "processo" ? tela.tela.id : null);
  React.useEffect(() => {
    const atual = tela.tela.tipo === "processo" ? tela.tela.id : null;
    if (atual && atual !== processoVisto.current) setAnexar(true);
    processoVisto.current = atual;
  }, [tela.tela.tipo, tela.tela.id]);

  const messagesRef = React.useRef(messages);
  messagesRef.current = messages;
  const convRef = React.useRef({ conversaId, lastActivity, pendingMotivo });
  convRef.current = { conversaId, lastActivity, pendingMotivo };

  const listRef = React.useRef<HTMLDivElement>(null);
  const textareaRef = React.useRef<HTMLTextAreaElement>(null);
  const panelRef = React.useRef<HTMLDivElement>(null);
  const abortRef = React.useRef<AbortController | null>(null);

  // Auto-scroll to the newest content as it streams in.
  React.useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, streaming]);

  // Focus the composer on open; Esc closes (mirrors `Dialog`'s contract).
  React.useEffect(() => {
    if (!open) return;
    textareaRef.current?.focus();
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  const persist = React.useCallback(
    (next: TranscriptItem[], override: Partial<StoredConversation> = {}) => {
      // Server mode: the server holds the thread; the tab keeps nothing.
      if (serverMode) return;
      saveConversation(
        resolvedStorageKey,
        { ...convRef.current, messages: toTurns(next), ...override } as StoredConversation,
        maxHistoryMessages,
      );
    },
    [serverMode, resolvedStorageKey, maxHistoryMessages],
  );

  const startFreshConversation = React.useCallback(() => {
    const fresh = serverMode ? freshServerConversation() : freshConversation();
    setConversaId(fresh.conversaId);
    setLastActivity(fresh.lastActivity);
    setPendingMotivo(null);
    setMessages([]);
    messagesRef.current = [];
    convRef.current = { conversaId: fresh.conversaId, lastActivity: fresh.lastActivity, pendingMotivo: null };
    persist([], fresh);
  }, [persist, serverMode]);

  const markEnded = React.useCallback(
    (motivo: RatingMotivo) => {
      setPendingMotivo((cur) => cur ?? motivo);
      persist(messagesRef.current, { pendingMotivo: convRef.current.pendingMotivo ?? motivo });
    },
    [persist],
  );

  // Inactivity window: >=1 assistant answer and no new user message for N minutes.
  // Computed from the stored last-activity timestamp, so a reload (or a timer that
  // would have fired while the panel was closed) is not lost.
  const hasAnswer = messages.some((m) => m.role === "assistant" && m.content.trim() !== "");
  React.useEffect(() => {
    if (pendingMotivo || streaming || !hasAnswer) return;
    const remaining = lastActivity + inactivityMinutes * 60_000 - Date.now();
    if (remaining <= 0) {
      markEnded("inatividade");
      return;
    }
    const t = setTimeout(() => markEnded("inatividade"), remaining);
    return () => clearTimeout(t);
  }, [pendingMotivo, streaming, hasAnswer, lastActivity, inactivityMinutes, markEnded]);

  /** Update the assistant item being filled (always the last one). */
  const updateLast = React.useCallback((fn: (last: Extract<TranscriptItem, { role: "assistant" }>) => TranscriptItem) => {
    setMessages((prev) => {
      const last = prev[prev.length - 1];
      if (!last || last.role !== "assistant") return prev;
      const next = [...prev];
      next[next.length - 1] = fn(last);
      return next;
    });
  }, []);

  const send = React.useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || streaming) return;

      setError(null);
      setRetryable(true);
      setTruncated(false);
      setThanks(false);
      const now = Date.now();
      setLastActivity(now);
      convRef.current = { ...convRef.current, lastActivity: now };
      const history: TranscriptItem[] = [...messagesRef.current, { role: "user" as const, content: trimmed }];
      const withPlaceholder: TranscriptItem[] = [...history, { role: "assistant" as const, content: "" }];
      setMessages(withPlaceholder);
      setInput("");
      setStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;
      const map = () => errorMapRef.current;

      try {
        let sawError: { code?: string; message: string } | null = null;
        let sawTruncated = false;
        let sawEncerrado = false;

        const events = transportRef.current.send({
          texto: trimmed,
          history: toTurns(history).slice(-maxHistoryMessages),
          conversaId: convRef.current.conversaId,
          mensagemClienteId: newConversaId(),
          paginaAtual: typeof window !== "undefined" ? window.location.pathname : null,
          contextoTela: screenContext ? telaParaCorpo(telaRef.current, { anexar: anexarRef.current }) : null,
          signal: controller.signal,
        });

        for await (const ev of events) {
          switch (ev.type) {
            case "delta":
              updateLast((last) => ({ ...last, content: last.content + ev.text }));
              break;
            case "error":
              sawError = { code: ev.code, message: ev.message };
              break;
            case "truncated":
              sawTruncated = true;
              break;
            case "encerrado":
              sawEncerrado = true;
              break;
            case "conversa":
              setConversaId(ev.conversaId);
              convRef.current = { ...convRef.current, conversaId: ev.conversaId };
              break;
            case "contexto":
              // The server saw the screen change since the last message: say so in the thread.
              if (ev.marca && ev.rotulo) {
                setMessages((prev) => {
                  const at = Math.max(prev.length - 2, 0);
                  const next = [...prev];
                  next.splice(at, 0, { role: "marca", content: `Você foi para ${ev.rotulo}` });
                  return next;
                });
              }
              break;
            case "ferramenta":
              updateLast((last) => ({ ...last, ferramenta: { rotulo: ev.rotulo, estado: ev.estado } }));
              break;
            case "card":
              updateLast((last) =>
                last.cards?.some((c) => c.confirmacao_id === ev.card.confirmacao_id)
                  ? last
                  : { ...last, cards: [...(last.cards ?? []), ev.card] },
              );
              break;
            case "mensagem":
              updateLast((last) => ({ ...last, id: ev.mensagemId }));
              break;
            // `thinking` (the typing indicator already covers it), `titulo` (the
            // conversations page shows it) and `done` (the stream's end) need no handling.
            default:
              break;
          }
        }

        if (sawError) {
          setError(friendlyError(sawError.code, sawError.message, map()));
          if (sawError.code === "ia_nao_configurada") setConfigured(false);
          // Server mode: an error with nothing said leaves no empty bubble behind.
          if (serverMode) {
            setMessages((prev) => {
              const last = prev[prev.length - 1];
              const vazio = last?.role === "assistant" && last.content === "" && !last.cards?.length;
              return vazio ? prev.slice(0, -1) : prev;
            });
          }
        } else if (sawTruncated) {
          setTruncated(true);
        }
        persist(messagesRef.current);
        if (sawEncerrado && !sawError) markEnded("concluido");
      } catch (err: any) {
        if (err?.name === "AbortError") return;
        if (err instanceof HelpChatTransportError) {
          const code = err.code;
          setError(friendlyError(code, err.message, map()));
          if (code === "ia_nao_configurada") setConfigured(false);
          if (serverMode) {
            // Nothing reached the server: give the draft back instead of a dead turn.
            setMessages((prev) => prev.slice(0, -2));
            setInput((cur) => (cur ? cur : trimmed));
            setRetryable(false);
          } else {
            setMessages((prev) => {
              const next = prev.slice(0, -1); // drop the empty assistant placeholder
              persist(next);
              return next;
            });
          }
          return;
        }
        setError("Falha de conexão com o assistente. Verifique sua internet e tente novamente.");
      } finally {
        setStreaming(false);
        abortRef.current = null;
      }
    },
    [streaming, maxHistoryMessages, screenContext, serverMode, updateLast, persist, markEnded],
  );

  const handleNovaConversa = () => {
    abortRef.current?.abort();
    setError(null);
    setTruncated(false);
    setThanks(false);
    startFreshConversation();
  };

  const toggleOpen = () => {
    // Server mode: the bubble ALWAYS opens empty (the thread stays in "Conversas").
    if (!open && serverMode && !streaming && messagesRef.current.length > 0) handleNovaConversa();
    setOpen((o) => !o);
  };

  const submitRating = async (nota: number, comentario: string) => {
    const motivo = convRef.current.pendingMotivo;
    const id = convRef.current.conversaId;
    const avaliar = transportRef.current.avaliar;
    if (!avaliar || !id) throw new Error("Não foi possível enviar a avaliação.");
    await avaliar({ conversaId: id, nota, comentario, motivo });
    setThanks(true);
    startFreshConversation();
  };

  const dismissRating = () => {
    setThanks(false);
    startFreshConversation();
  };

  const retryLast = () => {
    const lastUser = [...messagesRef.current].reverse().find((m) => m.role === "user");
    if (lastUser) void send(lastUser.content);
  };

  const showStarters = messages.length === 0 && !!starters?.length;

  const transformContent = React.useCallback(
    (content: string, ctx: { emAndamento: boolean }) => {
      const limpo = stripMarcador(content);
      return egressPolicy ? sanitizarSaida(limpo, egressPolicy, { emAndamento: ctx.emAndamento }) : limpo;
    },
    // `egressPolicy` is rebuilt per render for the `{}` default; its content is what matters.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [JSON.stringify(egressPolicy)],
  );

  const decidirCard = transport.decidirCard
    ? (card: AgentCard, decisao: CardDecisao) => transportRef.current.decidirCard!(card, decisao)
    : undefined;

  const disclosure = serverThreads ? (
    <p className="px-3 pb-2 text-[11px] leading-tight text-muted-foreground">
      A conversa é salva quando você envia a primeira mensagem.{" "}
      <a
        href={serverThreads.conversationsHref}
        onClick={(e) => {
          if (serverThreads.onOpenConversations) {
            e.preventDefault();
            serverThreads.onOpenConversations();
          }
        }}
        className="font-medium text-foreground underline underline-offset-2"
      >
        Ver conversas
      </a>
    </p>
  ) : (
    <p className="px-3 pb-2 text-[11px] leading-tight text-muted-foreground">
      As conversas são registradas para melhorar o suporte.
    </p>
  );

  return (
    <>
      <button
        type="button"
        onClick={toggleOpen}
        aria-label={open ? `Fechar ${title}` : `Abrir ${title}`}
        aria-expanded={open}
        className={cn(
          "fixed z-40 flex h-12 w-12 items-center justify-center rounded-full",
          "bg-primary text-primary-foreground shadow-lg transition-transform hover:scale-105",
          "bottom-[calc(1rem+env(safe-area-inset-bottom))] right-[calc(1rem+env(safe-area-inset-right))]",
          className,
        )}
      >
        {open ? <X className="h-5 w-5" /> : <MessageCircle className="h-5 w-5" />}
      </button>

      {open && (
        <div
          ref={panelRef}
          role="dialog"
          aria-modal="true"
          aria-label={title}
          data-layout={isSheet ? "sheet" : "panel"}
          className={cn(
            "fixed z-50 flex flex-col overflow-hidden border-border bg-card text-card-foreground shadow-2xl",
            isSheet
              ? "inset-0"
              : cn(
                  "bottom-[calc(5rem+env(safe-area-inset-bottom))] right-[calc(1rem+env(safe-area-inset-right))]",
                  "h-[min(600px,calc(100vh-6rem))] w-[400px] max-w-[calc(100vw-2rem)] rounded-lg border",
                ),
          )}
        >
          <div className="flex items-center justify-between gap-2 border-b border-border px-4 py-3">
            <h2 className="truncate text-sm font-semibold">{title}</h2>
            <div className="flex items-center gap-1">
              {onAbrirChamado && (
                <button
                  type="button"
                  onClick={() => {
                    const transcript: HelpChatMessage[] = messagesRef.current.flatMap((m) =>
                      m.role === "user" || m.role === "assistant" ? [{ role: m.role, content: m.content }] : [],
                    );
                    onAbrirChamado({ conversaId: transcript.length ? convRef.current.conversaId : null, messages: transcript });
                  }}
                  className="flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-primary hover:bg-accent"
                  aria-label="Abrir chamado"
                >
                  <LifeBuoy className="h-3.5 w-3.5" />
                  Abrir chamado
                </button>
              )}
              <button
                type="button"
                onClick={handleNovaConversa}
                className="flex items-center gap-1 rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                aria-label="Nova conversa"
              >
                <Plus className="h-3.5 w-3.5" />
                Nova conversa
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Fechar"
                className="flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-accent-foreground"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          <ChatTranscript
            ref={listRef}
            items={messages}
            streaming={streaming}
            live={serverMode}
            transformContent={transformContent}
            onNavigate={onNavigateLink}
            onDecidirCard={decidirCard}
            errorMessages={errorMap}
            empty={
              !showStarters ? (
                <p className="text-sm text-muted-foreground">
                  Olá! Envie uma pergunta sobre o {title.replace(/^Assistente\s+/i, "")} e eu ajudo.
                </p>
              ) : null
            }
          >
            {thanks && (
              <p role="status" className="text-sm text-muted-foreground">
                Obrigado pela avaliação.
              </p>
            )}
            {showStarters && (
              <div className="flex flex-col gap-2">
                <p className="text-sm text-muted-foreground">
                  Olá! Envie uma pergunta ou escolha um exemplo:
                </p>
                {starters!.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => void send(s)}
                    className="rounded-md border border-border bg-background px-3 py-2 text-left text-sm hover:bg-accent"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
          </ChatTranscript>

          {truncated && !streaming && !error && (
            <div
              role="status"
              className="mx-4 mb-2 flex items-center justify-between gap-2 rounded-md border border-border bg-muted px-3 py-2 text-xs text-muted-foreground"
            >
              <span>A resposta ficou longa e foi interrompida.</span>
              <button
                type="button"
                onClick={() => void send(PEDIDO_CONTINUAR)}
                className="shrink-0 font-medium text-foreground underline underline-offset-2"
              >
                Continuar resposta
              </button>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="mx-4 mb-2 flex items-center justify-between gap-2 rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive"
            >
              <span>{error}</span>
              {retryable && (
                <button type="button" onClick={retryLast} className="shrink-0 font-medium underline underline-offset-2">
                  Tentar de novo
                </button>
              )}
            </div>
          )}

          {pendingMotivo ? (
            <RatingCard key={conversaId ?? "nova"} onSubmit={submitRating} onDismiss={dismissRating} />
          ) : (
            <>
              {screenContext && (
                <div className="mx-4 mb-1 flex items-center justify-between gap-2 rounded-md bg-muted px-3 py-1.5 text-xs">
                  <span aria-live="polite" className="min-w-0 truncate text-muted-foreground">
                    {anexar ? (
                      <>
                        Falando sobre: <span className="font-medium text-foreground">{tela.rotulo ?? "Esta página"}</span>
                      </>
                    ) : (
                      "Sem contexto"
                    )}
                  </span>
                  <button
                    type="button"
                    onClick={() => setAnexar((a) => !a)}
                    className="shrink-0 font-medium text-foreground underline underline-offset-2 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    {anexar ? "Soltar" : "Usar esta tela"}
                  </button>
                </div>
              )}
              <ChatComposer
                ref={textareaRef}
                value={input}
                onChange={setInput}
                onSubmit={() => void send(input)}
                disabled={!configured}
                sending={streaming}
                placeholder={configured ? "Digite sua pergunta..." : "Assistente indisponível no momento"}
                draftNotice={serverMode}
                footer={disclosure}
              />
            </>
          )}
        </div>
      )}
    </>
  );
}
