/** The goldens of the leads table and reports are COPIES of the backend's: a contract change on the server fails here instead of leaving the screens tested against an old shape. */
import { readdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const aqui = dirname(fileURLToPath(import.meta.url));
const copia = resolve(aqui, "../__goldens__");
const origem = resolve(aqui, "../../../../../../social-wiring/projects/leads-relatorios-goldens");

describe("leads-relatorios goldens are not stale", () => {
  it("every source golden is copied, unchanged, and nothing extra is kept", () => {
    const deOrigem = readdirSync(origem).filter((f) => f.endsWith(".json")).sort();
    expect(deOrigem.length).toBeGreaterThan(20);
    expect(readdirSync(copia).filter((f) => f.endsWith(".json")).sort()).toEqual(deOrigem);
    for (const f of deOrigem) expect(readFileSync(resolve(copia, f), "utf8"), f).toBe(readFileSync(resolve(origem, f), "utf8"));
  });
});
