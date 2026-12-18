/**
 * The mechanism behind every golden test's "today": importing `goldens.ts` pins Date to the SW suite's CLOCK (relogio.txt), so a golden's
 * relative date (the proposal validity, CLOCK + 10 days) is never in the past, whatever the real calendar says.
 */
import { describe, expect, it } from "vitest";

import { hojeIso } from "../format";
import { golden } from "./goldens";
import { RELOGIO_DOS_GOLDENS } from "./relogio";

describe("the goldens' clock", () => {
  it("a file that imports the goldens lives on the goldens' day, not the real one", () => {
    expect(Date.now()).toBe(RELOGIO_DOS_GOLDENS.getTime());
  });

  it("the golden proposal's validity is still ahead of today", () => {
    const validade = (golden("cmd_proposta_registrada").request.body as { validade: string }).validade;
    expect(validade >= hojeIso()).toBe(true);
  });
});
