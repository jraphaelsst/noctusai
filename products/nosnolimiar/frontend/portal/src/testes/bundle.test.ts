// @vitest-environment node
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { build } from "vite";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

const RAIZ = process.cwd();
let saida: string;
let arquivos: Array<{ nome: string; texto: string }>;
let imagens: string[];

beforeAll(async () => {
  saida = mkdtempSync(path.join(tmpdir(), "portal-"));
  await build({ configFile: path.join(RAIZ, "vite.portal.config.ts"), mode: "production", logLevel: "error", build: { outDir: saida, emptyOutDir: true } });
  const todos = (readdirSync(saida, { recursive: true }) as string[]).filter((f) => /\.\w+$/.test(f));
  imagens = todos.filter((f) => /\.(webp|png)$/.test(f));
  arquivos = todos.filter((f) => /\.(js|css|html|webmanifest)$/.test(f)).map((nome) => ({ nome, texto: readFileSync(path.join(saida, nome), "utf8") }));
}, 120_000);
afterAll(() => rmSync(saida, { recursive: true, force: true }));

/** Read from the staff app itself, so a new staff screen is covered without touching this test. */
function enderecosDaEquipe(): string[] {
  const app = readFileSync(path.join(RAIZ, "src/App.tsx"), "utf8");
  const rotas = [...app.matchAll(/(?:href|path): "(\/[a-z][^"*]*?)(?:\/\*)?"/g)].map((m) => m[1]!);
  const nomesIguais = new Set(["/financeiro"]); // both sites have a page with this name; the staff API below is what tells them apart
  return [...new Set(rotas)].filter((r) => !nomesIguais.has(r));
}

describe("dist-portal", () => {
  it("carries no address of the staff site", () => {
    const enderecos = enderecosDaEquipe();
    expect(enderecos).toEqual(expect.arrayContaining(["/leads", "/pacientes", "/conversas", "/contexto", "/equipe", "/configuracoes"]));
    const proibidos = [...enderecos, "/api/portal-admin", "/api/clients", "/api/leads", "/api/finance", "/api/whatsapp", "/api/contexto", "/api/team"];
    const achados = arquivos.flatMap(({ nome, texto }) =>
      proibidos.filter((p) => new RegExp(`["'\`]${p}(?=["'\`/?])`).test(texto)).map((p) => `${nome}: ${p}`),
    );
    expect(achados).toEqual([]);
  });

  it("calls only the patient API", () => {
    const js = arquivos.filter((a) => a.nome.endsWith(".js")).map((a) => a.texto).join("\n");
    expect(js).toContain("/api/portal");
    const apis = [...js.matchAll(/["'`](\/api\/[\w/-]+)/g)].map((m) => m[1]!).filter((a) => !a.startsWith("/api/portal"));
    // Not calls of this site: the seed client's MFA dialog, and a path inside Supabase's own realtime library.
    expect(apis.filter((a) => !a.startsWith("/api/auth/mfa/") && a !== "/api/broadcast")).toEqual([]);
  });

  it("can run under the enforced CSP: nothing inline, nothing from elsewhere, no style injected by a library", () => {
    const html = arquivos.find((a) => a.nome === "index.html")!.texto;
    expect(html).not.toMatch(/<style|\sstyle=|\son\w+=/);
    expect([...html.matchAll(/<script(?![^>]*\ssrc="\/assets\/)[^>]*>/g)]).toEqual([]);
    expect([...html.matchAll(/(?:src|href)="(?!\/)[^"]*"/g)]).toEqual([]);
    const css = arquivos.filter((a) => a.nome.endsWith(".css")).map((a) => a.texto).join("\n");
    expect([...css.matchAll(/url\((?!["']?\/assets\/)[^)]*\)|@import/g)].map((m) => m[0])).toEqual([]);
    expect(arquivos.filter((a) => a.nome.endsWith(".js") && a.texto.includes("data-sonner")).map((a) => a.nome)).toEqual([]);
  });

  it("is an installable site with its own name, every icon present, and no service worker", () => {
    const manifesto = JSON.parse(arquivos.find((a) => a.nome === "manifest.webmanifest")!.texto);
    expect(manifesto).toMatchObject({ name: "Entre Sessões", short_name: "Entre Sessões", display: "standalone" });
    for (const icone of manifesto.icons) expect(existsSync(path.join(saida, icone.src))).toBe(true);
    expect(imagens).toEqual(expect.arrayContaining(["icone-180.png", "icone-32.png"]));
    expect(arquivos.some((a) => /serviceWorker\.register/.test(a.texto))).toBe(false);
  });
});
