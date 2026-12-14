/** A moment that already happened, typed as a day + hour of the org's calendar (America/Sao_Paulo): conversion, refusals, the visit's default. */
import { describe, expect, it } from "vitest";
import { erroDoMomento, instanteDe, minimoDe, maisDias, momentoDe } from "../datas";
import { momentoDaVisita } from "../components/Gavetas";

const AGORA = new Date("2026-12-14T15:00:00Z");          // 12:00 in Sao Paulo

describe("day + hour <-> instant", () => {
  it("writes the instant with the org's offset and reads it back", () => {
    expect(instanteDe({ dia: "2026-12-02", hora: "15:00" })).toBe("2026-12-02T15:00:00-03:00");
    expect(momentoDe("2026-12-02T18:00:00Z")).toEqual({ dia: "2026-12-02", hora: "15:00" });
    expect(momentoDe("2026-12-03T02:30:00Z")).toEqual({ dia: "2026-12-02", hora: "23:30" });       // still the 2nd in Sao Paulo
  });
  it("is null when incomplete or invalid", () => {
    expect(instanteDe({ dia: "2026-12-02", hora: "" })).toBeNull();
    expect(instanteDe({ dia: "", hora: "10:00" })).toBeNull();
    expect(instanteDe({ dia: "2026-12-02", hora: "25:00" })).toBeNull();
  });
});

describe("a moment that already happened", () => {
  it("past is fine; the future and more than a year back are refused", () => {
    expect(erroDoMomento({ dia: "2026-12-02", hora: "15:00" }, AGORA)).toBeNull();
    expect(erroDoMomento({ dia: "2026-12-14", hora: "12:01" }, AGORA)).toBeNull();             // a device clock a minute ahead counts as now
    expect(erroDoMomento({ dia: "2026-12-14", hora: "13:00" }, AGORA)).toMatch(/futuro/);
    expect(erroDoMomento({ dia: "2025-11-30", hora: "10:00" }, AGORA)).toMatch(/mais de um ano/);
    expect(erroDoMomento({ dia: "2026-12-02", hora: "" }, AGORA)).toBe("Diga a hora.");
  });
});

describe("'A visita aconteceu': its default moment", () => {
  it("the booked day and hour once they have passed", () => {
    expect(momentoDaVisita({ visita_em: "2026-12-02", visita_hora: "15:00" }, AGORA)).toEqual({ dia: "2026-12-02", hora: "15:00" });
  });
  it("now when the visit was booked for later today or a later day", () => {
    expect(momentoDaVisita({ visita_em: "2026-12-14", visita_hora: "18:00" }, AGORA)).toEqual({ dia: "2026-12-14", hora: "12:00" });
    expect(momentoDaVisita({ visita_em: "2026-12-20", visita_hora: null }, AGORA)).toEqual({ dia: "2026-12-14", hora: "12:00" });
  });
  it("a past booked day with no hour: the day is kept and the hour is asked, never guessed", () => {
    expect(momentoDaVisita({ visita_em: "2026-12-02", visita_hora: null }, AGORA)).toEqual({ dia: "2026-12-02", hora: "" });
  });
});

describe("'Visita marcada' accepts a past day", () => {
  it("goes back a year; the other questions still start today or tomorrow", () => {
    expect(minimoDe("passado")).toBe(maisDias(-365));
    expect(minimoDe("hoje")).toBe(maisDias(0));
    expect(minimoDe("amanha")).toBe(maisDias(1));
  });
});
