/**
 * Upload progress — pure helpers for the bar the Upload page and the Vídeos Prontos card show
 * (owner 2026-12-01: "track the progress in the UI easily, visually ... how long until finished").
 *
 * The server persists stage / percent / ETA / queue position / `progress_at` on `upload_jobs` (migration 383,
 * `upload_progress.ProgressTracker`); these helpers only turn them into pt-BR words. A job whose `progress_at` is
 * old is STUCK and says so ("sem progresso há X min") — never an eternal spinner.
 */
export type UploadStage =
  | "na_fila"
  | "baixando"
  | "classificando"
  | "enviando"
  | "finalizando"
  | "publicado"
  | "falhou";

export const STAGE_LABELS: Record<UploadStage, string> = {
  na_fila: "Na fila",
  baixando: "Baixando do Drive",
  classificando: "Classificando o formato",
  enviando: "Enviando ao YouTube",
  finalizando: "Finalizando no YouTube",
  publicado: "Publicado",
  falhou: "Falhou",
};

/** The fields of an `upload_jobs` row the progress view reads. */
export interface UploadProgressFields {
  status: string;
  stage?: UploadStage | null;
  progress_percent?: number | null;
  eta_seconds?: number | null;
  queue_position?: number | null;
  progress_at?: string | null;
  updated_at?: string | null;
}

const TERMINAL_STATUS = new Set(["published", "notified", "failed"]);

/** Past this long without a sign of life an active job is shown as stuck (the server beats at least every 60 s). */
export const STUCK_AFTER_MS = 5 * 60 * 1000;

export function isUploadActive(job: UploadProgressFields): boolean {
  if (TERMINAL_STATUS.has(job.status)) return false;
  return job.stage !== "publicado" && job.stage !== "falhou";
}

export function stageOf(job: UploadProgressFields): UploadStage {
  if (job.stage) return job.stage;
  if (job.status === "failed") return "falhou";
  if (job.status === "published" || job.status === "notified") return "publicado";
  return "na_fila";
}

/** "~12 min restantes" / "menos de 1 min" / null when unknown. */
export function formatEta(seconds: number | null | undefined): string | null {
  if (seconds == null || !Number.isFinite(seconds) || seconds < 0) return null;
  if (seconds < 60) return "menos de 1 min restante";
  const min = Math.round(seconds / 60);
  if (min < 60) return `~${min} min restantes`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  return m ? `~${h} h ${m} min restantes` : `~${h} h restantes`;
}

/** Whole minutes since the last sign of life when the job is stuck, else null. */
export function stuckMinutes(job: UploadProgressFields, now: number = Date.now()): number | null {
  if (!isUploadActive(job)) return null;
  const last = job.progress_at ?? job.updated_at;
  if (!last) return null;
  const t = Date.parse(last);
  if (Number.isNaN(t)) return null;
  const idle = now - t;
  return idle >= STUCK_AFTER_MS ? Math.floor(idle / 60000) : null;
}
