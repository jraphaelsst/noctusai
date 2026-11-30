/**
 * One floating chat window with one person: header (name, line, close / minimize), the opt-out and line notices, the
 * Julia state with "Retomar Julia", and the seed `ChatThreadPanel` (history + composer) over the connection's
 * existing message cache. Every state is explicit: resolving / no phone / refused / error / empty history.
 */
import { useEffect, useMemo } from "react";
import { Loader2, Minus, Pause, Play, ShieldOff, X } from "lucide-react";
import { ApiError } from "@noctusai/lib";
import { ChatThreadPanel, type ChatWindowAdapter } from "@noctusai/lib/design-system";
import { useMarkChatRead, useSetChatAgentePausado, useWhatsAppChatMessages } from "@/hooks/useWhatsAppChats";
import { useJuliaConversaEstado } from "@/hooks/useJuliaConversaEstado";
import {
  MOTIVO_LINHA, useConversa, useEnviarWhatsApp, type Conversa, type Frente, type WhatsAppContato,
} from "./api";

/** pt-BR message of an API failure (the server's own message when it sent one). */
export function mensagemDeErro(err: unknown, padrao: string): string {
  if (err instanceof ApiError) {
    const body = err.body as { error?: { message?: unknown } } | undefined;
    if (typeof body?.error?.message === "string") return body.error.message;
    if (err.status === 403) return "Você não tem permissão para isso.";
    if (err.status === 429) return "Muitos envios seguidos. Aguarde um instante.";
  }
  return padrao;
}

function useMessagesAdapter(conn: string | null, chat: string | null) {
  const q = useWhatsAppChatMessages(conn, chat);
  return {
    data: (q.data ?? []).map((m) => ({
      id: m.id, direction: m.direction, body: m.body || (m.structured_payload ? "[mídia]" : ""), created_at: m.created_at,
    })),
    isLoading: q.isPending,
    isError: q.isError,
  };
}

function useLoadMoreAdapter(conn: string | null, chat: string | null) {
  const q = useWhatsAppChatMessages(conn, chat);
  return { hasMore: !!q.hasNextPage, isLoadingMore: q.isFetchingNextPage, loadMore: () => void q.fetchNextPage() };
}

function JuliaFaixa({ conversa }: { conversa: Conversa }) {
  const ativa = conversa.linha.julia;
  const estado = useJuliaConversaEstado(conversa.connection_id, conversa.chat_id, ativa);
  const retomar = useSetChatAgentePausado(conversa.connection_id);
  if (!ativa) return null;
  const pausada = estado.data?.pausado ?? conversa.julia?.pausado ?? false;
  if (!pausada) {
    return (
      <p className="border-b bg-muted/40 px-3 py-1.5 text-xs text-muted-foreground" data-testid="wa-julia-ativa">
        Julia atende esta conversa. Ao enviar, ela é pausada para este contato.
      </p>
    );
  }
  return (
    <div className="flex items-center gap-2 border-b bg-amber-50 px-3 py-1.5 text-xs text-amber-900" data-testid="wa-julia-pausada">
      <Pause className="h-3.5 w-3.5 flex-shrink-0" />
      <span className="flex-1">Julia pausada nesta conversa.</span>
      <button
        type="button"
        className="inline-flex items-center gap-1 rounded border border-amber-300 px-2 py-0.5 font-medium hover:bg-amber-100 disabled:opacity-60"
        disabled={retomar.isPending}
        onClick={() => retomar.mutate({ chatId: conversa.chat_id, pausado: false })}
      >
        {retomar.isPending ? <Loader2 className="h-3 w-3 animate-spin" /> : <Play className="h-3 w-3" />}
        Retomar Julia
      </button>
      {retomar.isError && (
        <span role="alert" className="text-destructive">
          {mensagemDeErro(retomar.error, "Não foi possível retomar a Julia.")}
        </span>
      )}
    </div>
  );
}

function Corpo({ contato, frente, onConexao }: {
  contato: WhatsAppContato; frente?: Frente | null; onConexao?: (connectionId: string | null) => void;
}) {
  const conversa = useConversa(contato, frente);
  const c = conversa.data ?? null;
  const connId = c?.connection_id ?? null;
  useEffect(() => { onConexao?.(connId); }, [connId, onConexao]);
  const enviar = useEnviarWhatsApp(c, contato, frente);
  const markRead = useMarkChatRead(c?.connection_id ?? null);

  const adapter = useMemo<Omit<ChatWindowAdapter, "useThreads" | "useRenameThread">>(
    () => ({
      useMessages: useMessagesAdapter,
      useLoadMore: useLoadMoreAdapter,
      useReadState: () => ({ markRead: (chatId: string) => markRead.mutate({ chatId }) }),
      useSend: () => ({
        isPending: enviar.isPending,
        mutateAsync: async ({ text }: { text: string }) => {
          try {
            return await enviar.mutateAsync({ texto: text });
          } catch (err) {
            throw new Error(mensagemDeErro(err, "Não foi possível enviar. Tente novamente."));
          }
        },
      }),
    }),
    [enviar, markRead],
  );

  if (!contato.telefone) {
    return <p className="p-4 text-sm text-muted-foreground">Este contato não tem telefone cadastrado.</p>;
  }
  if (conversa.isPending) {
    return (
      <div className="flex flex-1 items-center justify-center gap-2 p-4 text-sm text-muted-foreground" data-testid="wa-carregando">
        <Loader2 className="h-4 w-4 animate-spin" /> Abrindo conversa...
      </div>
    );
  }
  if (conversa.isError || !c) {
    return (
      <div role="alert" className="flex flex-1 flex-col items-center justify-center gap-2 p-4 text-center text-sm">
        <p>{mensagemDeErro(conversa.error, "Não foi possível abrir a conversa.")}</p>
        <button type="button" className="rounded border px-2 py-1 text-xs" onClick={() => void conversa.refetch()}>
          Tentar novamente
        </button>
      </div>
    );
  }
  return (
    <>
      <p className="border-b px-3 py-1 text-[11px] text-muted-foreground" data-testid="wa-linha">
        Enviando por: <strong>{c.linha.rotulo}</strong>
        {c.linha.tipo === "sdr" && <> · linha principal ({MOTIVO_LINHA[c.linha.motivo]})</>}
      </p>
      {c.opt_out.opt_out_ativo ? (
        <div role="alert" className="flex gap-2 border-b bg-red-50 px-3 py-2 text-xs text-red-900" data-testid="wa-opt-out">
          <ShieldOff className="h-4 w-4 flex-shrink-0" />
          <span>
            Este contato pediu para não receber mensagens (opt-out)
            {c.opt_out.opt_out_em && <> em {new Date(c.opt_out.opt_out_em).toLocaleDateString("pt-BR")}</>}
            {c.opt_out.motivo && <> — motivo: {c.opt_out.motivo}</>}. O envio está bloqueado.
          </span>
        </div>
      ) : !c.opt_out.verificado ? (
        <p className="border-b px-3 py-1 text-[11px] text-muted-foreground">
          Não foi possível confirmar o consentimento agora; o envio segue permitido.
        </p>
      ) : null}
      <JuliaFaixa conversa={c} />
      <div className="flex min-h-0 flex-1 flex-col">
        <ChatThreadPanel
          key={`${c.connection_id}:${c.chat_id}`}
          scopeId={c.connection_id}
          thread={{ id: c.chat_id, title: c.contato.nome || c.contato.telefone_exibicao || c.contato.telefone }}
          adapter={
            c.opt_out.opt_out_ativo
              ? { ...adapter, useSend: () => ({ isPending: false, mutateAsync: async () => {
                  throw new Error("Envio bloqueado: o contato está em opt-out.");
                } }) }
              : adapter
          }
        />
      </div>
    </>
  );
}

export interface WhatsAppChatFloatingWindowProps {
  contato: WhatsAppContato;
  frente?: Frente | null;
  minimizada: boolean;
  onMinimizar: () => void;
  onFechar: () => void;
  /** Reports the connection the conversation resolved to (the dock mounts ONE realtime stream per connection). */
  onConexao?: (connectionId: string | null) => void;
}

export function WhatsAppChatFloatingWindow({
  contato, frente, minimizada, onMinimizar, onFechar, onConexao,
}: WhatsAppChatFloatingWindowProps) {
  const titulo = contato.nome || contato.telefone || "Contato";
  return (
    <section
      aria-label={`Conversa de WhatsApp com ${titulo}`}
      className="pointer-events-auto flex w-80 flex-col overflow-hidden rounded-t-lg border bg-background shadow-xl"
      style={{ height: minimizada ? undefined : 460 }}
      data-testid="wa-janela"
    >
      <header className="flex items-center gap-2 bg-emerald-600 px-3 py-2 text-white">
        <button type="button" className="min-w-0 flex-1 truncate text-left text-sm font-semibold" onClick={onMinimizar}>
          {titulo}
        </button>
        <button type="button" aria-label={minimizada ? "Expandir" : "Minimizar"} onClick={onMinimizar} className="rounded p-0.5 hover:bg-white/20">
          <Minus className="h-4 w-4" />
        </button>
        <button type="button" aria-label="Fechar conversa" onClick={onFechar} className="rounded p-0.5 hover:bg-white/20">
          <X className="h-4 w-4" />
        </button>
      </header>
      {!minimizada && <Corpo contato={contato} frente={frente} onConexao={onConexao} />}
    </section>
  );
}
