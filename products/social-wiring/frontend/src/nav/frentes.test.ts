import { describe, expect, it } from "vitest";
import { filterNavByFronts } from "@noctusai/lib";
import { frenteOfRoute, tagFrentes } from "./frentes";
import { NAV_GROUPS } from "./navGroups";

const flat = (gs: any[]): any[] => gs.flatMap((g) => [...g.items, ...flat(g.groups ?? [])]);

describe("SW nav frentes", () => {
  it("maps exact keys and prefixes; leaves unknown pages untagged", () => {
    expect(frenteOfRoute("permutas")).toBe("permutas");
    expect(frenteOfRoute("email_painel")).toBe("campanhas");
    expect(frenteOfRoute("media-creation-chat")).toBe("redes_sociais");
    expect(frenteOfRoute("dashboard")).toBeUndefined();
    expect(frenteOfRoute("meta")).toBeUndefined();
  });
  it("NAV_GROUPS carries the tags and the filter hides ungranted fronts in aplicar", () => {
    const items = flat(NAV_GROUPS);
    expect(items.find((i) => i.route === "permutas")?.frente).toBe("permutas");
    const me = { modo: "aplicar" as const, is_admin: false, frentes: [{ key: "permutas", label: "P", nivel: "read" as const }] };
    const left = flat(filterNavByFronts(NAV_GROUPS as any[], me));
    expect(left.some((i) => i.route === "permutas")).toBe(true);
    expect(left.some((i) => i.route === "leads")).toBe(false);
    expect(left.some((i) => i.route === "meta")).toBe(true);
    expect(flat(filterNavByFronts(NAV_GROUPS as any[], { ...me, modo: "observar" })).length).toBe(items.length);
  });
  it("tagFrentes is pure", () => {
    const g = [{ key: "k", label: "K", items: [{ name: "a", href: "/a", route: "leads" }] }];
    expect((tagFrentes(g)[0].items[0] as any).frente).toBe("leads_followup");
    expect((g[0].items[0] as any).frente).toBeUndefined();
  });
});
