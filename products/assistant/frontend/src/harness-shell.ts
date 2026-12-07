// TEMPORARY (never committed): the REAL app shell (createProductApp + layout) fed only by goldens, through a stubbed network edge.
const q = new URLSearchParams(location.search);
const papel = q.get("papel") === "corretor" ? "corretor" : "dono";
const ficha = q.get("ficha") ?? "ficha_recebida";
const status = q.get("status") ?? "status_recebida";
const mods = import.meta.glob("./processos/__goldens__/*.json", { eager: true, import: "default" }) as Record<string, any>;
const G = (n: string) => mods[`./processos/__goldens__/${n}.json`];
const b64 = (o: unknown) => btoa(JSON.stringify(o)).replace(/=+$/, "").replace(/\+/g, "-").replace(/\//g, "_");
const exp = Math.floor(Date.now() / 1000) + 86400 * 30;
const jwt = `${b64({ alg: "HS256", typ: "JWT" })}.${b64({ sub: "00000000-0000-4000-8000-000000000001", email: "gilson@exemplo.com", role: "authenticated", aal: "aal1", exp })}.x`;
const user = { id: "00000000-0000-4000-8000-000000000001", aud: "authenticated", role: "authenticated", email: "gilson@exemplo.com", app_metadata: {}, user_metadata: { name: "Gilson" }, created_at: "2026-01-01T00:00:00Z" };
localStorage.setItem("sb-localhost-auth-token", JSON.stringify({ access_token: jwt, refresh_token: "x", expires_at: exp, expires_in: 86400 * 30, token_type: "bearer", user }));
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
const real = window.fetch.bind(window);
window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
  const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url, location.href);
  const p = url.pathname.replace(/\/$/, "");
  if (p.startsWith("/api/processos")) {
    const r = p.slice("/api/processos".length);
    const m = (init?.method ?? "GET").toUpperCase();
    if (m !== "GET") return json(G("cmd_proposta_aceita").response.body);
    if (r === "/eu") return json(G(papel === "corretor" ? "eu_corretor" : "eu").response.body);
    if (r === "/catalogo") return json(G(papel === "corretor" ? "catalogo_corretor" : "catalogo").response.body);
    if (r === "") return json(G(papel === "corretor" ? "lista_corretor" : "lista_staff").response.body);
    if (r === "/imoveis") return json(G("imoveis").response.body);
    if (r === "/equipe") return json(G("equipe").response.body);
    if (/\/status$/.test(r)) return json(G(status).response.body);
    for (const k of ["historico", "comentarios", "documentos", "participantes", "minuta", "financeiro"]) if (r.endsWith(`/${k}`)) return json(G(k).response.body);
    if (/^\/[0-9a-f-]{36}$/.test(r)) return json(G(ficha).response.body);
    return json({ data: [] });
  }
  if (url.hostname === "localhost" && url.port === "9999") return json(p.startsWith("/rest/") ? [] : {});
  if (p.startsWith("/api/")) return json(p.includes("access") ? { orgs: [], selection: null } : {});
  return real(input, init);
};
const id = G(ficha).response.body.data.processo_id;
const tela = q.get("tela") ?? "caso";
history.replaceState({}, "", tela === "lista" ? "/processos" : tela === "novo" ? "/processos/novo" : `/processos/${id}`);
await import("./main");

// ---- automated check (temporary): contrast >= 4.5 and font >= 16px for every visible text node, targets >= 48px
setTimeout(() => {
  const cv = document.createElement("canvas"); cv.width = cv.height = 1;
  const cx = cv.getContext("2d", { willReadFrequently: true })!;
  const rgba = (c: string): [number, number, number, number] => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = "#000"; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0]!, d[1]!, d[2]!, d[3]! / 255]; };
  const lum = ([r, g, b]: number[]) => { const f = (v: number) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r!) + 0.7152 * f(g!) + 0.0722 * f(b!); };
  const bgOf = (el: Element): number[] => { let e: Element | null = el; while (e) { const c = rgba(getComputedStyle(e).backgroundColor); if (c[3] > 0.9) return c; e = e.parentElement; } return [255, 255, 255]; };
  const bad: string[] = []; const pequeno: string[] = []; const alvo: string[] = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    const t = (n.textContent ?? "").trim(); const el = n.parentElement;
    if (!t || !el || el.closest("script,style,noscript")) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el); if (cs.visibility === "hidden" || cs.display === "none") continue;
    const fg = rgba(cs.color); const bg = bgOf(el);
    const mix = [0, 1, 2].map((i) => fg[i]! * fg[3] + bg[i]! * (1 - fg[3]));
    const [l1, l2] = [lum(mix), lum(bg)].sort((a, b) => b - a) as [number, number];
    const ratio = (l1 + 0.05) / (l2 + 0.05);
    const px = parseFloat(cs.fontSize);
    if (ratio < 4.5) bad.push(`${ratio.toFixed(2)} ${t.slice(0, 40)}`);
    if (px < 16) pequeno.push(`${px}px ${t.slice(0, 40)}`);
  }
  document.querySelectorAll("button,a[href],input:not([type=hidden]):not(.sr-only),select,textarea,summary").forEach((el) => {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) return;
    if (r.height < 47.5) alvo.push(`${Math.round(r.height)}px ${(el.textContent || el.getAttribute("aria-label") || el.tagName).trim().slice(0, 40)}`);
  });
  const out = document.createElement("pre"); out.id = "relatorio";
  out.textContent = JSON.stringify({ contraste_abaixo_de_4_5: bad, fonte_abaixo_de_16: pequeno, alvo_abaixo_de_48: alvo }, null, 1);
  document.body.appendChild(out);
}, 9000);
