/**
 * The goldens the Leads screens are tested with are COPIES of the backend's (`products/social-wiring/projects/pre-venda-goldens`).
 * When that source exists in this checkout, every copy must be byte-identical and no source file may be missing here: a contract
 * change on the server then fails this test instead of leaving the screens tested against an old shape. (On a checkout without the
 * source folder -- the contract lives on its own branch until it lands -- the test says so and passes nothing silently: it is skipped.)
 */
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const aqui = dirname(fileURLToPath(import.meta.url));
const copia = resolve(aqui, "../../leads/__goldens__");
const origem = resolve(aqui, "../../../../../social-wiring/projects/pre-venda-goldens");

describe.skipIf(!existsSync(origem))("leads goldens are not stale", () => {
  it("every source golden is copied, unchanged, and nothing extra is kept", () => {
    const deOrigem = readdirSync(origem).filter((f) => f.endsWith(".json")).sort();
    const daCopia = readdirSync(copia).filter((f) => f.endsWith(".json")).sort();
    expect(daCopia).toEqual(deOrigem);
    for (const f of deOrigem) expect(readFileSync(resolve(copia, f), "utf8"), f).toBe(readFileSync(resolve(origem, f), "utf8"));
  });
});
