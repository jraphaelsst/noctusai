/**
 * The staff side of the patients' app: wire types, query keys, official diary labels and what each refusal means in
 * plain words. Contract: `products/nosnolimiar/projects/entre-sessoes/CONTRACT.md` §7, §11 (wins), §12 and §14.
 */
import { apiErrorCode, apiErrorStatus, describeFailure } from "@noctusai/lib";

export const BASE = "/api/portal-admin";

// ---- types ------------------------------------------------------------------------------------------

export type EstadoDoAcesso = "sem_acesso" | "convidada" | "aguardando_confirmacao" | "ativa" | "suspensa";

export interface Acesso {
  state: EstadoDoAcesso;
  invite_expires_at: string | null;
  linked_at: string | null;
  email: string | null;
  last_seen_at: string | null;
  /** Who used the invite, while the clinic has not confirmed the account. */
  claimed_email?: string | null;
  claimed_at?: string | null;
  /** She asked for the account to be closed; open until someone erases her data. */
  closure_requested_at?: string | null;
}

/** The link exists only in this answer: it is never stored nor put in the query cache. */
export interface Convite {
  url: string;
  expires_at: string;
}

export interface Anotacao {
  id: string;
  session_id: string | null;
  happened: string | null;
  mind: string | null;
  emotions: string[];
  did: string | null;
  question_text: string | null;
  answer: string | null;
  awakened_ids: string[];
  extra: string | null;
  bring: string | null;
  created_at: string;
  concluded_at: string | null;
  edited_at: string | null;
}

export interface Diario {
  entries: Anotacao[];
  changes: { kind: "editada" | "apagada"; entry_id: string; occurred_at: string }[];
}

export type EstadoDoPedido = "aguardando_clinica" | "aguardando_paciente" | "confirmada" | "recusada" | "cancelada";

export interface Pedido {
  id: string;
  session_id: string;
  session_starts_at: string;
  status: EstadoDoPedido;
  requested_starts_at: string | null;
  preference_text: string | null;
  proposed_starts_at: string | null;
  reply_text: string | null;
  created_at: string;
  updated_at: string;
  client_id: string;
  client_name: string;
}

export interface EventoDaAgenda {
  key: string;
  kind: "sessao" | "previsto" | "livre";
  starts_at: string;
  duration_min: number;
  recurring: boolean;
  client_id: string | null;
  client_name: string | null;
  session_id: string | null;
  schedule_id: string | null;
  slot_id: string | null;
  status: string | null;
  status_label: string | null;
  open_request_id: string | null;
}

export type Repeticao = "semanal" | "unica";
export type Alcance = "esta" | "esta_e_seguintes" | "todas";

/** Someone allowed to read the patients' entries. */
export interface Leitora {
  user_id: string;
  granted_at: string;
}

// ---- keys -------------------------------------------------------------------------------------------

export const portalKeys = {
  all: ["portal-admin"] as const,
  acesso: (clientId: string) => ["portal-admin", "acesso", clientId] as const,
  diario: (clientId: string) => ["portal-admin", "diario", clientId] as const,
  pedidos: ["portal-admin", "pedidos"] as const,
  leitoras: ["portal-admin", "leitoras"] as const,
  /** Every cached calendar range. */
  agendas: ["portal-admin", "agenda"] as const,
  agenda: (from: string, to: string) => ["portal-admin", "agenda", from, to] as const,
};

/** Who may read: GET the list, PUT / DELETE one person (both answer the list). */
export const LEITORAS = `${BASE}/clinicians`;
/** Erases what she wrote, the photo and the access (§11 S11). */
export const rotaDeApagar = (clientId: string) => `${BASE}/clients/${clientId}/portal-data`;

export const PEDIDOS_PATH = "/pacientes/remarcacoes";
export const LEITURA_PATH = "/configuracoes/leitura";

// ---- refusals in plain words ------------------------------------------------------------------------

export const TEM_DADOS_NO_PORTAL =
  "Esta paciente ainda tem conta, anotações ou foto no Entre Sessões. Use primeiro “Apagar anotações e acesso” na aba “Acesso da paciente”.";

const POR_CODIGO: Record<string, string> = {
  HORARIO_OCUPADO: "Esse horário já está ocupado. Escolha outro.",
  HORARIO_INDISPONIVEL: "Esse horário já está ocupado. Escolha outro.",
  ESTADO_INVALIDO: "Isto mudou enquanto você olhava. Atualizamos a tela: confira como está agora.",
  CONTA_JA_VINCULADA: "Esta paciente já tem uma conta ligada ao cadastro. Atualizamos a tela.",
  LIMITE_PILOTO:
    "O período de teste aceita até 3 pacientes com acesso. Para liberar mais, o termo de consentimento precisa ser aprovado por um advogado.",
  TEM_DADOS_NO_PORTAL,
  SOMENTE_TERAPEUTA: "Só quem foi autorizada pode ler as anotações das pacientes.",
};

export const codigoDe = (err: unknown): string | null => apiErrorCode(err)?.toUpperCase() ?? null;

/** What happened and what to do: known refusals by code, then by status; never the server's raw text. */
export function textoDaFalha(err: unknown, fallback = "Não foi possível salvar. Tente de novo."): string {
  const conhecido = POR_CODIGO[codigoDe(err) ?? ""];
  if (conhecido) return conhecido;
  const status = apiErrorStatus(err);
  if (status === 403) return "Você não tem permissão para fazer isto. Peça a quem administra a conta.";
  if (status === 404) return "Isto não existe mais. Atualize a página.";
  if (status === 409) return POR_CODIGO.ESTADO_INVALIDO;
  if (status === 422) return "Algum dado não foi aceito. Confira as datas e os horários.";
  return status === null || status >= 500 ? `${fallback} ${describeFailure(err)}` : fallback;
}

/** On the access tab a 403 is about who administers the clinic (contract §14: support cannot open the door), not about reading. */
export const textoDaFalhaDeAcesso = (err: unknown, fallback?: string): string =>
  apiErrorStatus(err) === 403 ? "Só quem administra esta clínica pode mudar o acesso da paciente. O suporte não pode fazer isto." : textoDaFalha(err, fallback);

// ---- official diary labels (guia `04-textos-oficiais.md`, verbatim) -----------------------------------

export const EMOCOES: Record<string, string> = {
  ansiedade: "Ansiedade", tristeza: "Tristeza", medo: "Medo", vergonha: "Vergonha", culpa: "Culpa", raiva: "Raiva",
  frustracao: "Frustração", solidao: "Solidão", alegria: "Alegria", paz: "Paz", amor: "Amor", carinho: "Carinho",
  gratidao: "Gratidão", alivio: "Alívio", orgulho: "Orgulho", "nao-sei": "Não sei nomear",
};
export const DESPERTOU: Record<string, string> = {
  d1: "Lembrei de uma situação que vivi.",
  d2: "Percebi algo que ainda não tinha pensado.",
  d3: "Fiquei curiosa para entender melhor isso.",
  d4: "Senti vontade de escrever mais.",
  d5: "Não soube muito bem o que responder.",
  d6: "Foi bom dedicar um momento a mim.",
};
export const LEVAR: Record<string, string> = { sim: "Sim", talvez: "Talvez", nao: "Por enquanto, não" };
/** An id this version does not know is shown as it is, never dropped. */
export const rotulo = (de: Record<string, string>, id: string): string => de[id] ?? id;
