import { describe, expect, it } from "vitest";

import { comHorario, comHorarioMudado, comPaciente, itemDaAgenda, semHorario } from "../agenda";
import type { EventoDaAgenda } from "../portalAdmin";

const TZ = "America/Sao_Paulo";
const livre = (dia: string, over: Partial<EventoDaAgenda> = {}): EventoDaAgenda => ({
  key: `livre:f1:${dia}`, kind: "livre", starts_at: `${dia}T14:00:00-03:00`, duration_min: 50, recurring: true, client_id: null, client_name: null,
  session_id: null, schedule_id: null, slot_id: "f1", status: null, status_label: null, open_request_id: null, ...over,
});
const SEMANAS = [livre("2026-12-21"), livre("2026-12-28"), livre("2027-01-04")];
const dias = (l: EventoDaAgenda[] | undefined) => l!.map((e) => e.starts_at.slice(0, 10));

describe("itemDaAgenda", () => {
  it("places the instant in the clinic's zone, not the browser's nor UTC", () => {
    const it0 = itemDaAgenda(livre("x", { starts_at: "2026-12-29T01:30:00Z" }), TZ, () => "red")!;
    expect([it0.day, it0.start, it0.end]).toEqual(["2026-12-28", 22 * 60 + 30, 23 * 60 + 20]);
  });
  it("an open request is said in words; an unreadable instant is left out", () => {
    expect(itemDaAgenda(livre("2026-12-28", { kind: "sessao", status_label: "Agendada", open_request_id: "r1" }), TZ, () => "red")!.etiqueta).toBe("Agendada · pediu para remarcar");
    expect(itemDaAgenda(livre("x", { starts_at: "?" }), TZ, () => "red")).toBeNull();
  });
});

describe("cache writes on a range", () => {
  const h = { recurrence: "semanal" as const, date: "2026-12-14", start_time: "09:00", duration_min: 50 };
  it("a weekly hour lands on each week of the range, from its first day to its last", () => {
    expect(dias(comHorario([], ["2026-12-20", "2027-01-09"], h, { kind: "livre", slot_id: "f2" }, TZ))).toEqual(["2026-12-21", "2026-12-28", "2027-01-04"]);
    expect(dias(comHorario([], ["2026-12-20", "2027-01-09"], { ...h, ends_on: "2026-12-28" }, { kind: "livre", slot_id: "f2" }, TZ))).toEqual(["2026-12-21", "2026-12-28"]);
    expect(comHorario([], ["2026-12-20", "2027-01-09"], { ...h, recurrence: "unica" }, { kind: "livre", slot_id: "f2" }, TZ)).toEqual([]);
  });
  it("removing honours the scope", () => {
    expect(dias(semHorario(SEMANAS, "f1", "esta", "2026-12-28", TZ))).toEqual(["2026-12-21", "2027-01-04"]);
    expect(dias(semHorario(SEMANAS, "f1", "esta_e_seguintes", "2026-12-28", TZ))).toEqual(["2026-12-21"]);
    expect(semHorario(SEMANAS, "f1", "todas", "2026-12-28", TZ)).toEqual([]);
    expect(semHorario(SEMANAS, "outro", "todas", "2026-12-28", TZ)).toHaveLength(3);
  });
  it("changing moves only the days in scope; a one-off hour can change day", () => {
    const m = { start_time: "16:00", duration_min: 40, date: "2026-12-28", scope: "esta" as const };
    expect(comHorarioMudado(SEMANAS, "f1", m, true, TZ)!.map((e) => e.starts_at.slice(11, 16))).toEqual(["14:00", "16:00", "14:00"]);
    expect(dias(comHorarioMudado([livre("2026-12-21", { recurring: false })], "f1", m, false, TZ))).toEqual(["2026-12-28"]);
  });
  it("one date filled leaves the other weeks free; weekly fills from that date on", () => {
    const p = { client_id: "p1", client_name: "Bia", date: "2026-12-28" };
    expect(comPaciente(SEMANAS, "f1", { ...p, mode: "unica" }, { schedule_id: null, session_id: "s9" }, TZ)!.map((e) => e.kind)).toEqual(["livre", "sessao", "livre"]);
    expect(comPaciente(SEMANAS, "f1", { ...p, mode: "semanal" }, { schedule_id: "sc9", session_id: null }, TZ)!.map((e) => e.kind)).toEqual(["livre", "previsto", "previsto"]);
  });
  it("an entry that never loaded stays unloaded", () => {
    expect(comHorario(undefined, ["2026-12-20", "2026-12-26"], h, { kind: "livre" }, TZ)).toBeUndefined();
  });
});
