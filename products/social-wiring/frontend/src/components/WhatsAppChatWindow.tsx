/**
 * WhatsAppChatWindow — embeddable WhatsApp chat surface scoped to ONE connection.
 *
 * Drop-in for any context that already has a connectionId (the MarcaModal
 * Chat tab, a future inline panel, etc.). It does NOT contain a connection
 * picker — that's the caller's responsibility.
 *
 * Thin WhatsApp adapter over the seed `<ChatWindow>` organ
 * (`@noctusai/lib/design-system`) — all 2-pane rendering (thread list /
 * thread panel / composer / skeletons / empty / error) lives there now.
 * This file's only job is normalizing the WAHA-shaped DTOs (`ChatSummary`,
 * `Message` from `useWhatsAppChats`) into ChatWindow's generic
 * `ChatThread` / `ChatMessage` shape, plus wiring send + the auto-reply
 * toggle. Public props/behaviour are unchanged from the pre-extraction
 * version (connectionId / className).
 *
 * Data layer (realtime v2): reads are pure Postgres behind keyset pagination
 * and updates arrive over ONE SSE stream per connection. `useWhatsAppRealtime`
 * is mounted HERE, once, because this component owns the connection scope —
 * mounting it deeper (per thread) would open a server-side stream reader per
 * open conversation for identical data.
 */
import { createContext, useContext, useMemo } from "react";
import {
  useWhatsAppChats,
  useWhatsAppChatMessages,
  useSendWhatsAppMessage,
  useMarkChatRead,
  useWhatsAppRealtime,
} from "@/hooks/useWhatsAppChats";
import { ChatWindow, type ChatThread, type ChatWindowAdapter } from "@noctusai/lib/design-system";
import { JuliaThreadHeader } from "@/components/julia/JuliaThreadHeader";
import { useJuliaRoteamento } from "@/hooks/useJuliaRoteamento";
import { comDivisores, useJuliaAtendimentos } from "@/hooks/useJuliaAtendimentos";

// ─── Helpers ─────────────────────────────────────────────────────────────────

/**
 * Resolve the display title for a chat.
 * The backend sets `title` = resolved contact name when available, otherwise
 * the raw JID ("5511999998888@c.us"). Strip the JID suffix only when the title
 * still looks like a JID — a real name must never be truncated at an "@".
 */
function displayContact(title: string | null | undefined, chatId: string): string {
  // Defensive: the backend guarantees a non-null title, but one malformed row
  // must never take down the entire conversation list. Fall back through the
  // JID to something renderable rather than throwing inside a .map().
  const raw = title ?? chatId ?? "";
  if (raw.includes("@")) return raw.replace(/@.*$/, "");
  return raw;
}

// ─── WhatsApp adapter ─────────────────────────────────────────────────────────

/**
 * Optional thread-list override (Julia Conversas v2): the Julia page feeds the
 * organ the server-filtered `/api/julia/conversas` rows (tabs / filters / tags)
 * instead of the raw WAHA chat list. Delivered through context so the adapter
 * bag stays identity-stable and the hook order below never changes.
 */
export interface ThreadsFeed {
  data: ChatThread[];
  isLoading: boolean;
  isError: boolean;
}
export const ThreadsFeedContext = createContext<ThreadsFeed | null>(null);

function useWhatsAppThreadsAdapter(connectionId: string | null) {
  const feed = useContext(ThreadsFeedContext);
  // With a feed the WAHA list is not read (null id ⇒ the query is disabled).
  const { data: chats, isPending, isError } = useWhatsAppChats(feed ? null : connectionId);
  if (feed) return feed;
  return {
    data: (chats ?? []).map((chat) => ({
      id: chat.chat_id,
      title: displayContact(chat.title, chat.chat_id),
      lastMessagePreview: chat.last_message_preview,
      lastMessageAt: chat.last_message_at,
      lastDirection: chat.last_direction,
      unreadCount: chat.unread_count,
      // Opaque to the organ; read back by `JuliaThreadHeader` (header slot).
      meta: { agente_pausado: chat.agente_pausado === true },
    })),
    // `isPending` alone, NOT `isPending || isFetching` — deliberately the
    // opposite of the usual isLoading advice here. ChatWindow's
    // `ChatAsyncResult` (seed/lib/frontend/src/design-system/chat/ChatWindow.tsx)
    // exposes exactly ONE boolean and swaps its whole thread list on it, so
    // this adapter is the only place that can pre-resolve "first load vs.
    // background refetch". `isPending` already means "no data has ever
    // landed for this query key" in TanStack v5 (this hook sets no
    // `placeholderData`), so it stays false through every background
    // refetch/poll once the first page has landed — the conversation list
    // never unmounts back to a skeleton on a realtime update or after a
    // send. (KB § PATTERNS/frontend/lying-loading-state.md)
    isLoading: isPending,
    isError,
  };
}

function useWhatsAppMessagesAdapter(connectionId: string | null, chatId: string | null) {
  const { data: messages, isPending, isError } =
    useWhatsAppChatMessages(connectionId, chatId);
  // Julia's services: a divider where each starts. Only on a line that feeds Julia (same gate as the header chip);
  // an unreadable / empty answer draws nothing -- the list is never held back by it.
  const { data: rot } = useJuliaRoteamento();
  const juliaLigada = rot?.linhas.find((c) => c.connection_id === connectionId)?.alimenta === true;
  const { data: atendimentos } = useJuliaAtendimentos(connectionId, chatId, (messages ?? []).length, juliaLigada);
  return {
    data: comDivisores(
      (messages ?? []).map((m) => ({
        id: m.id,
        direction: m.direction,
        body: m.body || (m.structured_payload ? "[mídia]" : ""),
        created_at: m.created_at,
      })),
      atendimentos,
    ),
    // Same reasoning as useWhatsAppThreadsAdapter above — `isPending` alone.
    // This matters MORE here than for the thread list: unmounting the
    // message panel on every background poll/send also destroys scroll
    // position, so a chat that stayed rendered but silently updated is
    // strictly better than one that flickers to a skeleton and jumps.
    isLoading: isPending,
    isError,
  };
}

function useWhatsAppLoadMoreAdapter(connectionId: string | null, chatId: string | null) {
  const { hasNextPage, isFetchingNextPage, fetchNextPage } =
    useWhatsAppChatMessages(connectionId, chatId);
  return {
    hasMore: !!hasNextPage,
    isLoadingMore: isFetchingNextPage,
    loadMore: () => { void fetchNextPage(); },
  };
}

/**
 * ⚠️ markRead reaches the user's REAL phone: the backend fires WAHA `sendSeen`
 * in the background, so opening a chat here marks it read on the device too.
 * That is intended and user-approved. The organ calls this exactly once per
 * opened thread — never on hover or prefetch.
 */
function useWhatsAppReadStateAdapter(connectionId: string | null) {
  const markRead = useMarkChatRead(connectionId);
  return {
    markRead: (chatId: string) => markRead.mutate({ chatId }),
  };
}

function useWhatsAppSendAdapter(connectionId: string | null, chatId: string | null) {
  const sendMutation = useSendWhatsAppMessage(connectionId, chatId);
  return {
    mutateAsync: ({ text }: { text: string }) => sendMutation.mutateAsync({ text }),
    isPending: sendMutation.isPending,
  };
}

function buildWhatsAppAdapter(): ChatWindowAdapter {
  return {
    useThreads: useWhatsAppThreadsAdapter,
    useMessages: useWhatsAppMessagesAdapter,
    useSend: useWhatsAppSendAdapter,
    useLoadMore: useWhatsAppLoadMoreAdapter,
    useReadState: useWhatsAppReadStateAdapter,
    ThreadHeaderExtra: JuliaThreadHeader,
  };
}

// ─── Main component ───────────────────────────────────────────────────────────

interface WhatsAppChatWindowProps {
  /** WAHA connection ID to show chats for. */
  connectionId: string;
  className?: string;
  /** Controlled selection, passed straight to the organ. */
  selectedThreadId?: string | null;
  onSelectThread?: (threadId: string | null) => void;
}

export function WhatsAppChatWindow({
  connectionId,
  className,
  selectedThreadId,
  onSelectThread,
}: WhatsAppChatWindowProps) {
  // ONE stream per connection, owned here. Every hook in useWhatsAppChats reads
  // the caches this maintains; nothing below needs to know a transport exists.
  useWhatsAppRealtime(connectionId);

  // Rebuilding the adapter each render would give ChatWindow a new object
  // identity every time, which is exactly the kind of churn that makes hook
  // identity in an adapter bag fragile.
  const adapter = useMemo(
    () => buildWhatsAppAdapter(),
    [],
  );

  return (
    <ChatWindow
      scopeId={connectionId}
      adapter={adapter}
      emptyThreadsLabel="Nenhuma conversa nesta conexão."
      className={className}
      selectedThreadId={selectedThreadId}
      onSelectThread={onSelectThread}
    />
  );
}

export default WhatsAppChatWindow;
