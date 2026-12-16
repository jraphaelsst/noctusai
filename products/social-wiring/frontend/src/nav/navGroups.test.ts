/**
 * Sidebar nav on the seed module manifests (W3-S1): canonical group order,
 * every pre-W3-S1 nav URL still present and in exactly ONE group, every nav
 * URL still routed in App.tsx, Julia + the derived ungated fallback.
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, it, expect } from "vitest";
import { MODULE_GROUP_ORDER, MODULE_GROUP_LABELS } from "@noctusai/lib/design-system";

import { NAV_FALLBACK, NAV_GROUPS, STANDALONE_ITEMS } from "./navGroups";
import { JULIA_LABEL, JULIA_PAGES } from "./julia";

type AnyGroup = { key: string; label: string; items: any[]; groups?: AnyGroup[] };

function allItems(groups: AnyGroup[]): any[] {
  return groups.flatMap((g) => [...g.items, ...allItems(g.groups ?? [])]);
}
const allGroups = (gs: AnyGroup[]): AnyGroup[] => gs.flatMap((g) => [g, ...allGroups(g.groups ?? [])]);
const byKey = (groups: AnyGroup[], key: string) => allGroups(groups).find((g) => g.key === key);

/** The ImobShotAI pages added 2026-11-14 (D2); the only hrefs allowed beyond the frozen snapshot below. */
const IMOBSHOTAI_HREFS = ["/imobshotai", "/imobshotai/fotos/novo", "/imobshotai/video/novo"];
/** The per-line WhatsApp inboxes (sw-whatsapp-chat-janela): new pages, one per team line's area. */
const CONVERSAS_HREFS = ["/conversas/juridico", "/conversas/administrativo", "/conversas/marketing"];
/** Agenda + Tarefas (one-agentic-ops, 2026-11-30): new page, status_pagina key `agenda`. */
const AGENDA_HREFS = ["/agenda"];
/** Chaveiro (sw-chaveiro, 2026-12-16): key custody + its partner corretores, new pages, status_pagina keys `chaveiro` / `parceiros`. */
const CHAVEIRO_HREFS = ["/chaveiro", "/parceiros"];

/** Every href the sidebar listed before W3-S1 (frozen snapshot: deep links never move). */
const PRE_EXISTING_HREFS = [
  "/",
  "/agendamentos",
  "/agentes-financeiros",
  "/atendimento-blocos",
  "/campanhas",
  "/certidoes",
  "/clientes",
  "/clientes/revisao",
  "/condominios",
  "/guia-documentos",
  "/configuracoes",
  "/contatos",
  "/custos",
  "/edicao-fotos",
  "/edicao-fotos/configuracoes",
  "/edicao-fotos/curadores",
  "/edicao-fotos/guias",
  "/edicao-fotos/modelos",
  "/edicao-fotos/novo",
  "/edicao-fotos/painel",
  "/edicao-fotos/processamento",
  "/edicao-fotos/referencias",
  "/edicao-fotos/regras",
  "/email-marketing/campanhas",
  "/email-marketing/configuracao",
  "/email-marketing/listas",
  "/email-marketing/membros",
  "/email-marketing/templates",
  "/email",
  "/email/automacoes",
  "/email/campanhas",
  "/email/contatos",
  "/email/dominios",
  "/email/listas",
  "/email/templates",
  "/equipe",
  "/favorecidos",
  "/financeiro",
  "/funil",
  "/imobiliarias",
  "/imoveis",
  "/julia/agente",
  "/julia/avaliacoes",
  "/julia/captacao",
  "/julia/configuracoes",
  "/julia/conhecimento",
  "/julia/conversas",
  "/julia/credito",
  "/julia/disparos",
  "/julia/envio",
  "/julia/equipe-whatsapp",
  "/julia/equipes",
  "/julia/leads",
  "/julia/modelos",
  "/julia/notificacoes",
  "/julia/opt-outs",
  "/julia/painel",
  "/julia/perguntas",
  "/julia/proprietarios",
  "/julia/protecao",
  "/julia/reengajamento",
  "/julia/relatorios",
  "/julia/visitas",
  "/leads",
  "/marcas",
  "/matriculas",
  "/media-creation/biblioteca",
  "/media-creation/branding",
  "/media-creation/carrosseis",
  "/media-creation/cerebro",
  "/media-creation/cerebro/extracoes",
  "/media-creation/chat",
  "/media-creation/dashboard",
  "/media-creation/esteira",
  "/media-creation/minha-biblioteca",
  "/media-creation/perfil",
  "/media-creation/pesquisa",
  "/media-creation/pesquisa/extrair",
  "/media-creation/treinamentos",
  "/meta",
  "/monitor",
  "/n8n",
  "/permutas",
  "/portal-roi",
  "/processos-venda",
  "/simec",
  "/supervisao",
  "/testemunhas",
  "/youtube",
];

const topGroupOf = (href: string) =>
  (NAV_GROUPS as AnyGroup[]).filter((g) => allItems([g]).some((i) => i.href === href)).map((g) => g.key);

describe.each([
  ["NAV_GROUPS", NAV_GROUPS as AnyGroup[]],
  ["NAV_FALLBACK", NAV_FALLBACK as AnyGroup[]],
])("%s", (_name, groups) => {
  it("top-level groups follow MODULE_GROUP_ORDER, labelled by MODULE_GROUP_LABELS", () => {
    const keys = groups.map((g) => g.key);
    const ranks = keys.map((k) => MODULE_GROUP_ORDER.indexOf(k as never));
    expect(ranks.every((r) => r >= 0)).toBe(true);
    expect([...ranks].sort((a, b) => a - b)).toEqual(ranks);
    expect(keys).toEqual(["crm", "redes-sociais", "erp", "corestudio", "emissoes", "integracoes", "configuracoes"]);
    for (const g of groups) expect(g.label).toBe(MODULE_GROUP_LABELS[g.key as keyof typeof MODULE_GROUP_LABELS]);
  });

  it("every pre-existing nav URL is still present, in exactly one group (Dashboard stands alone)", () => {
    for (const href of PRE_EXISTING_HREFS) {
      if (href === "/") continue;
      const hits = allItems(groups).filter((i) => i.href === href);
      expect(hits, href).toHaveLength(1);
    }
    expect(STANDALONE_ITEMS.map((i) => [i.name, i.href])).toEqual([["Dashboard", "/"]]);
    expect(allItems(groups).some((i) => i.href === "/")).toBe(false);
  });

  it("no orphan pages: nothing in the nav that was not already a SW page", () => {
    const hrefs = allItems(groups).map((i) => i.href);
    expect(new Set(hrefs).size).toBe(hrefs.length);
    expect(hrefs.filter((h) => !PRE_EXISTING_HREFS.includes(h) && !IMOBSHOTAI_HREFS.includes(h) && !CONVERSAS_HREFS.includes(h) && !AGENDA_HREFS.includes(h) && !CHAVEIRO_HREFS.includes(h))).toEqual([]);
  });

  it("Conexões is gone; its pages sit in Integrações / Redes Sociais / Atendimento", () => {
    expect(byKey(groups, "conexoes")).toBeUndefined();
    expect(byKey(groups, "integracoes")!.items.map((i) => i.href)).toEqual(["/marcas", "/n8n"]);
    expect(byKey(groups, "redes-sociais")!.items.map((i) => i.href)).toEqual(["/meta", "/youtube", "/simec", "/conversas/marketing"]);
  });

  it("Roteiros is ONE CoreStudio link; every headline/roteiro page is a tab of it, not a nav item", () => {
    const cs = byKey(groups, "corestudio")!;
    expect(cs.items.map((i) => [i.name, i.href])).toContainEqual(["Roteiros", "/media-creation/chat"]);
    expect(allGroups(groups).some((g) => g.key === "media-creation-headlines")).toBe(false);
    const hrefs = allItems(groups).map((i) => i.href);
    for (const gone of ["/media-creation/headlines-roteiros", "/media-creation/roteiros", "/media-creation/headlines/gerar"]) {
      expect(hrefs).not.toContain(gone);
    }
  });

  it("ImobShotAI sits inside CoreStudio before Pesquisa and absorbs Edição de Imagem (Operação/Configuração); cms module is gone", () => {
    expect(byKey(groups, "cms")).toBeUndefined();
    expect(byKey(groups, "edicao-fotos")).toBeUndefined();
    const cs = byKey(groups, "corestudio")!;
    expect(cs.groups!.slice(0, 2).map((g) => g.label)).toEqual(["ImobShotAI", "Pesquisa"]);
    const imob = cs.groups![0];
    expect(imob.items.map((i) => [i.name, i.href])).toEqual([
      ["Imóveis", "/imobshotai"],
      ["Nova edição de fotos", "/imobshotai/fotos/novo"],
      ["Vídeo", "/imobshotai/video/novo"],
    ]);
    expect(imob.groups!.map((g) => g.label)).toEqual(["Operação", "Configuração"]);
    const edicao = allItems(imob.groups! as AnyGroup[]);
    expect(edicao.every((i) => i.href.startsWith("/edicao-fotos"))).toBe(true);
    expect(edicao).toHaveLength(10);
    expect(topGroupOf("/edicao-fotos/novo")).toEqual(["corestudio"]);
    expect(topGroupOf("/imobshotai")).toEqual(["corestudio"]);
  });

  it("nothing links to the retired /whatsapp-chat route", () => {
    expect(allItems(groups).some((i) => i.href === "/whatsapp-chat")).toBe(false);
  });

  it("Julia lives under CRM with its pages unchanged", () => {
    expect(topGroupOf("/julia/painel")).toEqual(["crm"]);
    const julia = allGroups(groups).find((g) => g.label === JULIA_LABEL)!;
    expect(julia.items.map((i) => [i.name, i.href])).toEqual(Object.values(JULIA_PAGES).map((p) => [p.name, p.href]));
  });

  it("E-mail (CRM) carries Mailchimp as a sub-group", () => {
    const email = allGroups(groups).find((g) => g.label === "E-mail")!;
    expect(email.items.map((i) => i.href)).toEqual([
      "/email", "/email/campanhas", "/email/contatos", "/email/listas", "/email/templates", "/email/automacoes", "/email/dominios",
    ]);
    expect(email.groups!.map((g) => g.label)).toEqual(["Mailchimp"]);
    expect(email.groups![0].items.every((i) => i.href.startsWith("/email-marketing/"))).toBe(true);
  });
});

describe("route keys (status_pagina gating)", () => {
  it("every gated item keeps a route key; the fallback has none", () => {
    expect(allItems(NAV_GROUPS as AnyGroup[]).every((i) => typeof i.route === "string" && i.route.length > 0)).toBe(true);
    expect(allItems(NAV_FALLBACK as AnyGroup[]).some((i) => "route" in i)).toBe(false);
  });

  it("every Julia item is gated by its own julia_* key", () => {
    const routes = Object.values(JULIA_PAGES).map((p) => p.route);
    const julia = allGroups(NAV_GROUPS as AnyGroup[]).find((g) => g.label === JULIA_LABEL)!;
    expect(julia.items.map((i) => i.route)).toEqual(routes);
    expect(routes.every((r) => r.startsWith("julia_"))).toBe(true);
  });

  it("the fallback is NAV_GROUPS minus route keys (derived, same hrefs in the same order)", () => {
    expect(allItems(NAV_FALLBACK as AnyGroup[]).map((i) => i.href)).toEqual(allItems(NAV_GROUPS as AnyGroup[]).map((i) => i.href));
  });

  it("module pages gate on the same status_pagina keys as before (route per href)", () => {
    const route = (href: string) => allItems(NAV_GROUPS as AnyGroup[]).find((i) => i.href === href)?.route;
    expect(route("/funil")).toBe("funil");
    expect(route("/clientes/revisao")).toBe("clientes_revisao");
    expect(route("/email/dominios")).toBe("email_dominios_noc");
    expect(route("/email-marketing/configuracao")).toBe("email_config");
    expect(route("/simec")).toBe("simec");
    expect(route("/edicao-fotos/novo")).toBe("edicao-fotos-novo-lote");
    // ImobShotAI (status_pagina rows added by the BE migration); the card page is not a nav item
    expect(route("/imobshotai")).toBe("imobshotai");
    expect(route("/imobshotai/fotos/novo")).toBe("imobshotai-fotos-novo");
    expect(route("/imobshotai/video/novo")).toBe("imobshotai-video-novo");
    expect(route("/imobshotai/imoveis/:cardId")).toBeUndefined();
  });
});

describe("deep links", () => {
  const app = readFileSync(resolve(__dirname, "../App.tsx"), "utf8");
  const declared = new Set<string>();
  for (const m of app.matchAll(/path:\s*"([^"]+)"/g)) declared.add(m[1]);
  for (const m of app.matchAll(/path:\s*JULIA_PAGES\.(\w+)\.href/g)) declared.add((JULIA_PAGES as any)[m[1]].href);

  it("every pre-existing nav URL (and Dashboard) is still a declared route in App.tsx", () => {
    for (const href of PRE_EXISTING_HREFS) {
      // A splat route (`X/*`) also serves the bare `X` (react-router v6), so it keeps the deep link alive. Derived for
      // every href, never a hand-kept list: that list missed `/configuracoes` when Settings moved to sub-routes.
      expect(declared.has(href) || declared.has(`${href}/*`), href).toBe(true);
    }
  });
});
