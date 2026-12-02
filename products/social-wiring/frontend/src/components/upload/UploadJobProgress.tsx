/**
 * UploadJobProgress — one upload's bar: stage, percent, "~X min restantes", "Posição N na fila", and a warning
 * "Sem progresso há X min" when the server stopped reporting (never an eternal spinner). Shared by the Upload page
 * (Histórico recente + the in-flight card) and the Vídeos Prontos card. Seed `Progress` organ; pt-BR; fits a phone.
 */
import { Progress } from "@noctusai/lib/design-system";

import {
  STAGE_LABELS,
  formatEta,
  isUploadActive,
  stageOf,
  stuckMinutes,
  type UploadProgressFields,
} from "@/lib/uploadProgress";

export function UploadJobProgress({ job, now }: { job: UploadProgressFields; now?: number }) {
  const stage = stageOf(job);
  const active = isUploadActive(job);
  const pct = Math.max(0, Math.min(100, job.progress_percent ?? 0));
  const stuck = stuckMinutes(job, now);
  const eta = active && stage !== "na_fila" ? formatEta(job.eta_seconds) : null;
  const fila = active && stage === "na_fila" && job.queue_position ? job.queue_position : null;

  return (
    <div className="w-full space-y-1" data-testid="upload-progress">
      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="truncate font-medium" data-testid="upload-progress-stage">
          {STAGE_LABELS[stage]}
          {fila ? <span className="font-normal text-muted-foreground"> · Posição {fila} na fila</span> : null}
        </span>
        <span className="shrink-0 tabular-nums text-muted-foreground">{pct}%</span>
      </div>
      <Progress
        value={pct}
        aria-label={`Progresso do envio: ${pct}%`}
        indicatorClassName={
          stage === "falhou" ? "bg-destructive" : stuck != null ? "bg-warning" : stage === "publicado" ? "bg-success" : undefined
        }
      />
      {stuck != null ? (
        <p role="status" className="text-xs text-warning" data-testid="upload-progress-stuck">
          Sem progresso há {stuck} min
        </p>
      ) : eta ? (
        <p className="text-xs text-muted-foreground" data-testid="upload-progress-eta">{eta}</p>
      ) : null}
    </div>
  );
}
