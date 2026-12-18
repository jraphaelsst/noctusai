/**
 * The goldens' clock. The SW suite (`test_rev6_goldens.py`) walks its sales at a FIXED `CLOCK` and writes it beside the goldens
 * (`__goldens__/relogio.txt`, checked against `CLOCK` by that suite), so dates inside a golden are relative to it: the proposal is valid
 * until CLOCK + 10 days. A screen rendered from a golden must therefore live on that same day, never on the real calendar -- else every
 * "a date that already passed" rule turns a golden into a refusal once the real day passes it (2026-12-18: "Registrar proposta" never
 * appeared because the golden validity, 2026-12-17, had become the past).
 *
 * Only `Date` is faked: the async waits (`waitFor`, `findBy*`, user-event) keep real timers.
 */
import { afterEach, beforeEach, vi } from "vitest";

import relogioIso from "../__goldens__/relogio.txt?raw";

export const RELOGIO_DOS_GOLDENS: Date = (() => {
  const d = new Date(relogioIso.trim());
  if (Number.isNaN(d.getTime())) throw new Error(`relogio dos goldens ilegivel: ${JSON.stringify(relogioIso)}`);
  return d;
})();

/** Pins "now" to the goldens' clock for every test of the calling file. Registered by `goldens.ts` on import. */
export function usarRelogioDosGoldens(): void {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(RELOGIO_DOS_GOLDENS);
  });
  afterEach(() => {
    vi.useRealTimers();
  });
}
