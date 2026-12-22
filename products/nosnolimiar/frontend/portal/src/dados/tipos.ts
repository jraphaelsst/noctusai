/** Shapes of `/api/portal`, typed from `projects/entre-sessoes/CONTRACT.md` §5, §11 and §13. */

/** While the clinic has not confirmed the account, `GET /me` answers `{ status }` and nothing else. */
export interface MeEmEspera {
  status: "aguardando_confirmacao";
}

export interface MeAtiva {
  status: "ativa";
  name: string;
  email: string;
  phone: string | null;
  birth_date: string | null;
  photo_url: string | null;
  consent_pending: boolean;
  /** She asked for the account to be closed and the clinic has not done it yet. */
  closure_requested_at: string | null;
  clinic_name: string;
}

/** Made here from the 403 codes `SEM_VINCULO` (never linked, rejected or erased) and `CONTA_SUSPENSA` (paused). */
export interface MeSemAcesso {
  status: "sem_vinculo" | "suspensa";
}

export type Me = MeEmEspera | MeSemAcesso | MeAtiva;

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
  /** Changes to a concluded entry that only she sees. The other fields stay as Mônica reads them. */
  pending: MudancasPendentes | null;
}

export type MudancasPendentes = Partial<
  Pick<Registro, "happened" | "mind" | "emotions" | "did" | "question_id" | "answer" | "awakened_ids" | "extra" | "bring">
>;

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
  /** Already includes `overdue_cents`. */
  open_cents: number;
  overdue_cents: number;
  entries: Lancamento[];
}
