/** The upload bar: stage label, percent, "~X min restantes", queue position, and a WARNING when stuck. */
import { describe, it, expect, afterEach, vi } from "vitest";
import { render, screen, cleanup } from "@testing-library/react";

vi.mock("@noctusai/seed/infra", () => ({ api: { get: vi.fn(), post: vi.fn() }, supabase: { auth: {} } }));

import { UploadJobProgress } from "./UploadJobProgress";
import { formatEta, stuckMinutes } from "@/lib/uploadProgress";
import { historyHasActive, type UploadJob } from "@/hooks/useUpload";

afterEach(cleanup);

const NOW = Date.parse("2026-12-02T12:00:00Z");
const ago = (min: number) => new Date(NOW - min * 60000).toISOString();

describe("UploadJobProgress", () => {
  it("an upload in flight shows stage, percent and the ETA", () => {
    render(<UploadJobProgress now={NOW} job={{ status: "uploading", stage: "enviando", progress_percent: 47,
                                               eta_seconds: 754, progress_at: ago(0) }} />);
    expect(screen.getByTestId("upload-progress-stage").textContent).toBe("Enviando ao YouTube");
    expect(screen.getByText("47%")).toBeTruthy();
    expect(screen.getByTestId("upload-progress-eta").textContent).toBe("~13 min restantes");
  });

  it("a queued upload shows its position", () => {
    render(<UploadJobProgress now={NOW} job={{ status: "queued", stage: "na_fila", queue_position: 3,
                                               progress_at: ago(1) }} />);
    expect(screen.getByTestId("upload-progress-stage").textContent).toBe("Na fila · Posição 3 na fila");
  });

  it("a stuck upload says so in a warning instead of spinning forever", () => {
    render(<UploadJobProgress now={NOW} job={{ status: "uploading", stage: "enviando", progress_percent: 60,
                                               eta_seconds: 100, progress_at: ago(12) }} />);
    expect(screen.getByTestId("upload-progress-stuck").textContent).toBe("Sem progresso há 12 min");
    expect(screen.queryByTestId("upload-progress-eta")).toBeNull();
  });

  it("a finished upload is never 'stuck'", () => {
    expect(stuckMinutes({ status: "published", stage: "publicado", progress_at: ago(600) }, NOW)).toBeNull();
    render(<UploadJobProgress now={NOW} job={{ status: "failed", stage: "falhou", progress_percent: 40,
                                               progress_at: ago(600) }} />);
    expect(screen.getByTestId("upload-progress-stage").textContent).toBe("Falhou");
    expect(screen.queryByTestId("upload-progress-stuck")).toBeNull();
  });
});

describe("formatEta", () => {
  it.each([
    [null, null],
    [30, "menos de 1 min restante"],
    [600, "~10 min restantes"],
    [3600, "~1 h restantes"],
    [5400, "~1 h 30 min restantes"],
  ])("%s s -> %s", (s, out) => {
    expect(formatEta(s as number | null)).toBe(out);
  });
});

describe("history polling predicate", () => {
  const job = (over: Partial<UploadJob>) => ({ status: "published", stage: "publicado", ...over }) as UploadJob;
  it("polls only while something is in flight", () => {
    expect(historyHasActive(undefined)).toBe(false);
    expect(historyHasActive([job({}), job({ status: "failed", stage: "falhou" })])).toBe(false);
    expect(historyHasActive([job({}), job({ status: "uploading", stage: "enviando" })])).toBe(true);
  });
});
