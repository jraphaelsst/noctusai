import { writeFileSync } from "node:fs";
import { world } from "./world";

// The test-only BUSINESS clock of social-wiring (app/relogio.py): a file with seconds added to the real clock, read by the app on every
// call. It moves due dates / overdue / the lead's due-day rollover (processos + pre_venda + the intake), never a token or a session.
// ONE stack-wide value: a test that moves it puts it back in `finally` (`voltarAoRelogioReal`).
const arquivo = () => {
  const f = world.sw_env.SW_TEST_CLOCK_OFFSET_FILE;
  if (!f) throw new Error("this world has no SW_TEST_CLOCK_OFFSET_FILE: the stack was not seeded with the test clock");
  return f;
};

export function irPara(instante: Date): void { writeFileSync(arquivo(), String(Math.round((instante.getTime() - Date.now()) / 1000))); }
export function voltarAoRelogioReal(): void { writeFileSync(arquivo(), "0"); }

/** An instant given as a Sao Paulo wall time (Brazil has no daylight saving since 2019: UTC-3 all year). */
export const emSP = (dia: string, hms = "12:00:00"): Date => new Date(`${dia}T${hms}-03:00`);

/** `dia` (YYYY-MM-DD) plus `n` days. */
export const maisDias = (dia: string, n: number): string => new Date(Date.parse(`${dia}T12:00:00Z`) + n * 86_400_000).toISOString().slice(0, 10);
