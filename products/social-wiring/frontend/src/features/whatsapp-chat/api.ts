/**
 * Data layer of the floating WhatsApp chat window + the per-line inbox pages (`/api/whatsapp-chat`).
 *
 * History is NOT re-fetched here: the window reads the connection's existing messages cache
 * (`useWhatsAppChatMessages` / `messagesKey`) kept live by `useWhatsAppRealtime`. A send writes the stored message
 * into that same entry on success (noc-cache-writes: the write fills every entry it touches) and, on Julia's line,
 * flips the Julia state entry to `pausado` -- the realtime echo then dedupes by id.
 */
import { useQuery, type InfiniteData } from "@tanstack/react-query";
import { api } from "@noctusai/seed/infra";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { messagesKey, type ChatSummary, type Message } from "@/hooks/useWhatsAppChats";
import { juliaConversaEstadoKey, type EstadoConversa } from "@/hooks/useJuliaConversaEstado";

export type TipoContato = "lead" | "cliente" | "corretor";
export type Frente =
  | "leads_followup" | "agenda" | "central_demandas" | "publicacao_imoveis" | "manutencao_carteira" | "permutas"
  | "campanhas" | "redes_sociais" | "juridico" | "sistemas_controle";

/** The person a window talks to. `id` is the subject's own id (lead / cliente / corretor row). */
export interface WhatsAppContato {
  tipo: TipoContato;
  id: string;
  nome?: string | null;
  telefone?: string | null;
}

export type MotivoLinha =
  | "propria" | "sem_configuracao" | "inativa" | "sem_conexao" | "sessao_indisponivel" | "saude_nao_verificavel";

export interface LinhaResolvida {
  tipo: "propria" | "sdr";
  motivo: MotivoLinha;
  connection_id: string;
  rotulo: string;
  /** Julia answers on this line: a send here pauses her in the conversation. */
  julia: boolean;
}

export interface OptOutEstado {
  lead_ref: string | null;
  verificado: boolean;
  opt_out_ativo: boolean;
  opt_out_em: string | null;
  motivo: string | null;
  origem: string | null;
}

export interface Conversa {
  contato: { tipo: TipoContato; ref: string; nome: string | null; telefone: string; telefone_exibicao: string | null };
  frente: Frente;
  chat_id: string;
  connection_id: string;
  linha: LinhaResolvida;
  opt_out: OptOutEstado;
  julia: EstadoConversa | null;
}

export interface Envio {
  mensagem: Message;
  chat_id: string;
  connection_id: string;
  linha: LinhaResolvida;
  julia_pausada: boolean;
}

export interface LinhaConfig {
  id: string;
  user_id: string;
  container: string;
  session: string;
  connection_id: string | null;
  rotulo: string | null;
  frente: Frente | null;
  ativo: boolean;
  saude: "desconhecida" | "working" | "indisponivel";
  saude_status: string | null;
  saude_verificada_em: string | null;
}

export interface CaixaFallbackChat extends ChatSummary {
  contato_tipo: TipoContato;
  contato_ref: string;
}

export interface Caixa {
  frente: Frente;
  configurada: boolean;
  linhas: LinhaConfig[];
  fallback: { connection_id: string | null; rotulo: string | null; motivo: string | null; chats: CaixaFallbackChat[] } | null;
}

const BASE = "/api/whatsapp-chat";

/** Rótulos pt-BR do porquê a mensagem sai pela linha principal. */
export const MOTIVO_LINHA: Record<MotivoLinha, string> = {
  propria: "Sua linha",
  sem_configuracao: "Você ainda não tem uma linha própria",
  inativa: "Sua linha está desativada",
  sem_conexao: "Sua linha ainda não foi conectada",
  sessao_indisponivel: "Sua linha está desconectada no momento",
  saude_nao_verificavel: "Não foi possível verificar sua linha agora",
};

function contatoBody(c: WhatsAppContato) {
  return { tipo: c.tipo, ref: c.id, nome: c.nome ?? null, telefone: c.telefone ?? "" };
}

export const conversaKey = (c: Pick<WhatsAppContato, "tipo" | "id">, frente?: Frente | null) =>
  ["sw", "whatsapp-chat", "conversa", c.tipo, c.id, frente ?? null] as const;

export const caixaKey = (frente: Frente) => ["sw", "whatsapp-chat", "caixa", frente] as const;

/** Opens (resolves) the conversation with one person: the line, the stored chat, opt-out and Julia state. */
export function useConversa(contato: WhatsAppContato | null, frente?: Frente | null) {
  return useQuery({
    queryKey: contato ? conversaKey(contato, frente) : ["sw", "whatsapp-chat", "conversa", null],
    enabled: !!contato?.telefone,
    retry: false,
    // The resolved line carries a health probe; re-resolve when the window is reopened a minute later.
    staleTime: 60_000,
    queryFn: async () =>
      (await api.post<{ data: Conversa }>(`${BASE}/conversa`, { contato: contatoBody(contato!), frente: frente ?? null })).data,
  });
}

type Pages = InfiniteData<{ items: Message[]; next_before: string | null }>;

function comMensagem(old: Pages | undefined, m: Message): Pages | undefined {
  if (!old || old.pages.length === 0) return old;
  if (old.pages.some((pg) => pg.items.some((x) => x.id === m.id))) return old;
  const [newest, ...rest] = old.pages;
  return { ...old, pages: [{ ...newest, items: [m, ...newest.items] }, ...rest] };
}

/** Sends from the window. Commit: the stored message lands in the history entry; Julia flips to paused there. */
export function useEnviarWhatsApp(conversa: Conversa | null, contato: WhatsAppContato | null, frente?: Frente | null) {
  const conn = conversa?.connection_id ?? null;
  const chat = conversa?.chat_id ?? null;
  return useCacheWriteMutation<Envio, { texto: string }>({
    mutationFn: async ({ texto }) =>
      (await api.post<{ data: Envio }>(`${BASE}/enviar`, { contato: contatoBody(contato!), texto, frente: frente ?? null })).data,
    targets: [
      { queryKey: messagesKey(conn, chat), commit: (old, saved) => comMensagem(old as Pages | undefined, saved.mensagem) },
      {
        queryKey: juliaConversaEstadoKey(conn, chat),
        commit: (old, saved) =>
          saved.julia_pausada && old ? { ...(old as EstadoConversa), pausado: true, estado: "pausado" } : old,
      },
      {
        queryKey: contato ? conversaKey(contato, frente) : ["sw", "whatsapp-chat", "conversa", null],
        commit: (old, saved) => {
          const c = old as Conversa | undefined;
          if (!c) return c;
          return {
            ...c, linha: saved.linha,
            julia: saved.julia_pausada && c.julia ? { ...c.julia, pausado: true, estado: "pausado" } : c.julia,
          };
        },
      },
    ],
  });
}

/** An area's inbox (data-driven lines, or my SDR-fallback conversations from that area). */
export function useCaixa(frente: Frente) {
  return useQuery({
    queryKey: caixaKey(frente),
    retry: false,
    queryFn: async () => (await api.get<{ data: Caixa }>(`${BASE}/caixas/${frente}`)).data,
  });
}

/** `+5511988887777` from a stored chat id (`5511988887777@c.us`), for reopening a fallback conversation. */
export function telefoneDoChat(chatId: string): string {
  return `+${chatId.replace(/@.*$/, "")}`;
}
