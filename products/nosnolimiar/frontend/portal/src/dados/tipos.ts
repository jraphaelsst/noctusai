/** Shapes of `/api/portal`, typed from `projects/entre-sessoes/CONTRACT.md` §5 and §11. */

export type SituacaoConta = "aguardando_confirmacao" | "ativa" | "suspensa";

/** While the clinic has not confirmed the account, `GET /me` answers `{ status }` and nothing else. */
export interface MeEmEspera {
  status: "aguardando_confirmacao";
}

export interface MeAtiva {
  status: "ativa" | "suspensa";
  name: string;
  email: string;
  phone: string | null;
  birth_date: string | null;
  photo_url: string | null;
  consent_pending: boolean;
  clinic_name: string;
}

/** Made here, never sent by the server: the account is signed in but the clinic has no open link to it (403 `SEM_VINCULO`). */
export interface MeSemVinculo {
  status: "sem_vinculo";
}

export type Me = MeEmEspera | MeSemVinculo | MeAtiva;

export interface MeInput {
  name?: string;
  phone?: string | null;
  birth_date?: string | null;
}

export interface Termo {
  version: string;
  title: string;
  body_md: string;
  accepted_at: string | null;
}

export interface Sessao {
  id: string;
  starts_at: string;
  duration_min: number;
  status: string;
  status_label: string;
  open_request_id: string | null;
  entries_count: number;
}

export interface Sessoes {
  next: Sessao | null;
  past: Sessao[];
}

export interface Horario {
  starts_at: string;
  duration_min: number;
}

export type SituacaoPedido = "aguardando_clinica" | "aguardando_paciente" | "confirmada" | "recusada" | "cancelada";

export interface Pedido {
  id: string;
  session_id: string;
  session_starts_at: string;
  status: SituacaoPedido;
  requested_starts_at: string | null;
  preference_text: string | null;
  proposed_starts_at: string | null;
  reply_text: string | null;
  created_at: string;
  updated_at: string;
}

/** One of the offered hours, or the free-text preference. Never both (contract §5). */
export type PreferenciaHorario = { starts_at: string } | { preference_text: string };

export type Levar = "sim" | "talvez" | "nao";

export interface Registro {
  id: string;
  status: "rascunho" | "concluida";
  session_id: string | null;
  happened: string | null;
  mind: string | null;
  emotions: string[];
  did: string | null;
  question_id: string | null;
  question_text: string | null;
  answer: string | null;
  awakened_ids: string[];
  extra: string | null;
  bring: Levar | null;
  created_at: string;
  updated_at: string;
  concluded_at: string | null;
  edited_at: string | null;
}

export interface RegistroInput {
  happened?: string;
  mind?: string;
  emotions?: string[];
  did?: string;
  question_id?: string;
  answer?: string;
  awakened_ids?: string[];
  extra?: string;
  bring?: Levar;
}

export interface Lancamento {
  session_starts_at: string | null;
  amount_cents: number;
  settled_cents: number;
  due_date: string | null;
  status: string;
  overdue: boolean;
}

export interface Financeiro {
  paid_cents: number;
  open_cents: number;
  overdue_cents: number;
  entries: Lancamento[];
}
