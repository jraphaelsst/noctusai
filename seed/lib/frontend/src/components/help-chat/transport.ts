/**
 * The transport seam of `<HelpChatBubble/>` (Bia v0, S3).
 *
 * The bubble no longer talks to the network itself: it hands a `send` request
 * to a `HelpChatTransport` and renders a stream of `HelpChatEvent`s. Two
 * transports ship here:
 *
 *   - `createDefaultTransport` — today's `/api/ajuda` behaviour, byte for byte
 *     (what every current consumer gets when it passes no `transport`);
 *   - `createAgentFrameTransport` — the typed SSE frame vocabulary of
 *     `projects/bia-v0/CONTRACT.md` §2 (conversa / contexto / pensando /
 *     ferramenta / delta / card / mensagem / titulo / done / erro), plus the
 *     card decision and rating calls of §3.
 *
 * A product plugs in its own by implementing the interface — the bubble never
 * learns a URL.
 */
import { extractErrorMessage } from "../../api";
import type { CreateApiClientOptions } from "../../api";
import { readSseStream } from "../../realtime/readSseStream";
import type { CorpoContextoTela } from "../screen-context";
import { readTypedSseStream } from "./frameStream";

export interface HelpChatTurnMessage {
  role: "user" | "assistant";
  content: string;
}

/** What the bubble hands the transport for one user turn. */
export interface HelpChatSendRequest {
  texto: string;
  /** The capped history INCLUDING this user turn (session-mode backends want it all). */
  history: HelpChatTurnMessage[];
  /** `null` until the server created the conversation (server mode, first turn). */
  conversaId: string | null;
  /** Browser-generated idempotency id of THIS message. */
  mensagemClienteId: string;
  paginaAtual: string | null;
  /** `{tela:{tipo,id}, anexar_tela}` — only when the bubble's `screenContext` is on. */
  contextoTela: CorpoContextoTela | null;
  signal: AbortSignal;
}

/** The server's confirm card (CONTRACT §6.2) — rendered as received, never edited. */
export interface AgentCard {
  confirmacao_id: string;
  acao: string;
  titulo: string;
  processo?: { id: string; rotulo: string } | null;
  texto_integral: string;
  visibilidade?: string;
  campos?: { rotulo: string; valor: string; origem?: string }[];
  payload_sha256: string;
  expira_em: string;
}

export type CardDecisao = "aprovar" | "recusar" | "reexecutar";

export interface CardResultado {
  estado: "gravada" | "recusada" | "falhou";
  /** Fixed server text, e.g. "Anotado no Processo 1234." */
  mensagem?: string;
}

export type HelpChatEvent =
  | { type: "delta"; text: string }
  | { type: "error"; code?: string; message: string; recuperavel?: boolean }
  | { type: "truncated" }
  | { type: "encerrado" }
  | { type: "thinking" }
  | { type: "conversa"; conversaId: string; nova: boolean; turnId?: string; mensagemUsuarioId?: string }
  | { type: "contexto"; estado: string; rotulo: string | null; marca: boolean }
  | { type: "ferramenta"; chamadaId: string; rotulo: string; estado: "iniciada" | "concluida" | "falhou" }
  | { type: "card"; card: AgentCard }
  | { type: "mensagem"; mensagemId: string; desfecho?: string }
  | { type: "titulo"; conversaId: string; titulo: string }
  | { type: "done" };

/** A refusal BEFORE the stream opened (an HTTP status + `{detail, code}`). */
export class HelpChatTransportError extends Error {
  readonly status: number;
  readonly code?: string;
  constructor(message: string, opts: { status: number; code?: string }) {
    super(message);
    this.name = "HelpChatTransportError";
    this.status = opts.status;
    this.code = opts.code;
  }
}

export interface HelpChatTransport {
  /** Open one turn. Throw `HelpChatTransportError` for a refusal before the stream. */
  send(req: HelpChatSendRequest): AsyncIterable<HelpChatEvent>;
  /** Approve / refuse / re-run a confirm card. Throw `HelpChatTransportError` on refusal. */
  decidirCard?(card: AgentCard, decisao: CardDecisao): Promise<CardResultado>;
  /** End-of-attendance rating. Throw to surface "could not send". */
  avaliar?(req: {
    conversaId: string;
    nota: number;
    comentario: string;
    motivo: "concluido" | "inatividade" | null;
  }): Promise<void>;
  /** pt-BR texts per error `code`, merged over the bubble's defaults. */
  errorMessages?: Record<string, string>;
}

type AuthOptions = Pick<CreateApiClientOptions, "getBaseUrl" | "getAuthToken">;

async function authHeaders(getAuthToken: AuthOptions["getAuthToken"]): Promise<Record<string, string>> {
  const token = await getAuthToken();
  return {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function refusal(res: Response): Promise<HelpChatTransportError> {
  const data = await res.json().catch(() => null);
  return new HelpChatTransportError(extractErrorMessage(data, res.status), {
    status: res.status,
    code: (data?.code as string | undefined) ?? undefined,
  });
}

// ---------------------------------------------------------------------------
// Default transport: the existing /api/ajuda shape.
// ---------------------------------------------------------------------------

export interface DefaultTransportOptions extends AuthOptions {
  endpoint: string;
  ratingEndpoint: string;
}

export function createDefaultTransport(opts: DefaultTransportOptions): HelpChatTransport {
  const { getBaseUrl, getAuthToken, endpoint, ratingEndpoint } = opts;
  return {
    async *send(req) {
      const headers = await authHeaders(getAuthToken);
      const res = await fetch(`${getBaseUrl()}${endpoint}`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          conversa_id: req.conversaId,
          messages: req.history,
          pagina_atual: req.paginaAtual,
          ...(req.contextoTela ? { contexto_tela: req.contextoTela } : {}),
        }),
        signal: req.signal,
      });
      if (!res.ok) throw await refusal(res);

      for await (const payload of readSseStream<any>(res, { signal: req.signal })) {
        if (typeof payload?.delta === "string") yield { type: "delta", text: payload.delta };
        else if (payload?.error) {
          yield { type: "error", code: payload.error.code, message: payload.error.message };
        } else if (payload?.truncated === true) yield { type: "truncated" };
        else if (payload?.encerrado === true) yield { type: "encerrado" };
        // `payload.done` needs no handling — the stream's own end is the signal.
      }
    },
    async avaliar({ conversaId, nota, comentario, motivo }) {
      const headers = await authHeaders(getAuthToken);
      let res: Response;
      try {
        res = await fetch(`${getBaseUrl()}${ratingEndpoint}`, {
          method: "POST",
          headers,
          body: JSON.stringify({
            conversa_id: conversaId,
            nota,
            ...(comentario ? { comentario } : {}),
            motivo,
          }),
        });
      } catch {
        throw new Error("Falha de conexão. Verifique sua internet e tente novamente.");
      }
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(extractErrorMessage(data, res.status));
      }
    },
  };
}

// ---------------------------------------------------------------------------
// Typed-frame transport (CONTRACT §2/§3).
// ---------------------------------------------------------------------------

/** pt-BR texts for the codes of CONTRACT §10 that a person can act on. */
export const AGENT_ERROR_MESSAGES: Record<string, string> = {
  sessao_invalida: "Entre de novo para continuar.",
  bia_nao_habilitada: "A Bia não está liberada para você.",
  bia_desligada: "A Bia está desligada.",
  conversa_nao_encontrada: "Não encontrei essa conversa.",
  confirmacao_nao_encontrada: "Não encontrei esse pedido de confirmação.",
  turno_em_andamento: "Já estou respondendo nessa conversa.",
  conversa_arquivada: "Desarquive a conversa para continuar.",
  mensagem_duplicada: "Essa mensagem já foi enviada. Atualize a conversa para ver a resposta.",
  confirmacao_expirada: "Esse pedido venceu. Peça de novo.",
  confirmacao_ja_decidida: "Esse pedido já foi respondido.",
  hash_divergente: "O pedido mudou. Peça de novo.",
  mensagem_longa: "Mensagem longa demais.",
  sem_permissao_escrita: "Você não tem permissão para anotar nesse processo.",
  limite_ritmo: "Calma, estou alcançando você.",
  limite_mensal_bia: "A Bia atingiu o limite do mês.",
  agente_indisponivel: "A Bia está fora do ar. Tente já.",
  agente_tempo_esgotado: "A Bia demorou demais.",
  orcamento_nao_verificavel: "A Bia está desligada.",
  saida_bloqueada: "Não consegui concluir essa resposta. Tente de novo.",
};

export interface AgentFrameTransportOptions extends AuthOptions {
  /** Where the BFF lives, e.g. "/api/bia". */
  basePath: string;
}

export function createAgentFrameTransport(opts: AgentFrameTransportOptions): HelpChatTransport {
  const { getBaseUrl, getAuthToken } = opts;
  const base = opts.basePath.replace(/\/+$/, "");
  const url = (path: string) => `${getBaseUrl()}${base}${path}`;

  return {
    errorMessages: AGENT_ERROR_MESSAGES,
    async *send(req) {
      const headers = await authHeaders(getAuthToken);
      const path = req.conversaId
        ? `/conversas/${encodeURIComponent(req.conversaId)}/mensagens`
        : "/conversas/nova/mensagens";
      const res = await fetch(url(path), {
        method: "POST",
        headers: { ...headers, Accept: "text/event-stream" },
        body: JSON.stringify({
          texto: req.texto,
          mensagem_cliente_id: req.mensagemClienteId,
          ...(req.contextoTela ? { tela: req.contextoTela.tela, anexar_tela: req.contextoTela.anexar_tela } : {}),
        }),
        signal: req.signal,
      });
      if (!res.ok) throw await refusal(res);

      for await (const { event, data } of readTypedSseStream(res, { signal: req.signal })) {
        const d = (data ?? {}) as Record<string, any>;
        switch (event) {
          case "conversa":
            yield {
              type: "conversa",
              conversaId: String(d.conversa_id),
              nova: d.nova === true,
              turnId: d.turn_id,
              mensagemUsuarioId: d.mensagem_usuario_id,
            };
            break;
          case "contexto":
            yield { type: "contexto", estado: String(d.estado), rotulo: d.rotulo ?? null, marca: d.marca === true };
            break;
          case "pensando":
            yield { type: "thinking" };
            break;
          case "ferramenta":
            yield { type: "ferramenta", chamadaId: String(d.chamada_id), rotulo: String(d.rotulo), estado: d.estado };
            break;
          case "delta":
            if (typeof d.texto === "string") yield { type: "delta", text: d.texto };
            break;
          case "card":
            yield { type: "card", card: d as AgentCard };
            break;
          case "mensagem":
            yield { type: "mensagem", mensagemId: String(d.mensagem_id), desfecho: d.desfecho };
            break;
          case "titulo":
            yield { type: "titulo", conversaId: String(d.conversa_id), titulo: String(d.titulo) };
            break;
          case "done":
            yield { type: "done" };
            break;
          case "erro":
            yield {
              type: "error",
              code: d.code,
              message: typeof d.detail === "string" ? d.detail : "Algo deu errado.",
              recuperavel: d.recuperavel === true,
            };
            break;
          // `proposta` is agents->BFF only; any other name is ignored, never fatal.
          default:
            break;
        }
      }
    },

    async decidirCard(card, decisao) {
      const headers = await authHeaders(getAuthToken);
      const id = encodeURIComponent(card.confirmacao_id);
      const path = decisao === "reexecutar" ? `/confirmacoes/${id}/reexecutar` : `/confirmacoes/${id}/decisao`;
      // The hash goes back exactly as the server sent it: the card is never edited client-side.
      const body =
        decisao === "reexecutar"
          ? { payload_sha256: card.payload_sha256 }
          : { decisao, payload_sha256: card.payload_sha256 };
      let res: Response;
      try {
        res = await fetch(url(path), { method: "POST", headers, body: JSON.stringify(body) });
      } catch {
        throw new HelpChatTransportError("Falha de conexão. Verifique sua internet e tente novamente.", {
          status: 0,
          code: "sem_conexao",
        });
      }
      if (!res.ok) throw await refusal(res);
      const data = (await res.json().catch(() => null)) as Record<string, any> | null;
      const estado = data?.estado;
      if (estado !== "gravada" && estado !== "recusada" && estado !== "falhou") {
        throw new HelpChatTransportError("Não consegui confirmar o resultado. Atualize a conversa.", {
          status: res.status,
          code: "resposta_invalida",
        });
      }
      return { estado, mensagem: typeof data?.mensagem === "string" ? data.mensagem : undefined };
    },

    async avaliar({ conversaId, nota, comentario, motivo }) {
      const headers = await authHeaders(getAuthToken);
      let res: Response;
      try {
        res = await fetch(url(`/conversas/${encodeURIComponent(conversaId)}/avaliacao`), {
          method: "POST",
          headers,
          body: JSON.stringify({ nota, comentario: comentario || null, motivo }),
        });
      } catch {
        throw new Error("Falha de conexão. Verifique sua internet e tente novamente.");
      }
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(extractErrorMessage(data, res.status));
      }
    },
  };
}
