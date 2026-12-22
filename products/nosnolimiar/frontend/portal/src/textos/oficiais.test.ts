import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import * as oficiais from "./oficiais";
import * as pendentes from "./pendentes";

const FONTE = path.resolve(process.cwd(), "../../../projects/app/entre-sessoes/guia-diario-entre-sessoes/01-produto");
const plano = (texto: string) => texto.replace(/\[(\d+)\]\(tel:\d+\)/g, "$1").replace(/\*+/g, "").replace(/\s+/g, " ");
const documento = plano(["04-textos-oficiais.md", "03-telas-e-fluxos-de-uso.md"].map((f) => readFileSync(path.join(FONTE, f), "utf8")).join("\n"));

function textosDe(valor: unknown, chave = ""): string[] {
  if (typeof valor === "string") return chave === "id" ? [] : [valor];
  if (Array.isArray(valor)) return valor.flatMap((v) => textosDe(v));
  if (valor && typeof valor === "object") return Object.entries(valor).flatMap(([k, v]) => textosDe(v, k));
  return [];
}

describe("official texts", () => {
  it("every one is word for word in Mônica's document", () => {
    const { SEGURANCA, CREDITO, ...resto } = oficiais;
    const inteiros = [
      `${SEGURANCA.antes}192${SEGURANCA.meio}188${SEGURANCA.depois}`,
      `${CREDITO.antes}${CREDITO.livro}`,
      ...textosDe(resto),
    ];
    expect(inteiros.length).toBeGreaterThan(55);
    expect(inteiros.filter((t) => !documento.includes(plano(t)))).toEqual([]);
  });

  it("the ids sent to the server are the catalogue's, in its order", () => {
    const ids = [...oficiais.EMOCOES, ...oficiais.PERGUNTAS, ...oficiais.DESPERTOU, ...oficiais.LEVAR].map((x) => x.id);
    const posicoes = ids.map((id) => documento.indexOf(`| ${id} |`));
    expect(posicoes.every((p) => p >= 0)).toBe(true);
    expect([...posicoes].sort((a, b) => a - b)).toEqual(posicoes);
  });
});

describe("pending texts", () => {
  const textos = textosDe(pendentes);

  it("never promises that a text stays on the device or that she chooses what is sent", () => {
    const falsas = /só neste aparelho|fica(m)? só neste|só envia|decidir enviar|nada é enviado|apenas o que você|só o que você/i;
    expect([...textos, ...textosDe(oficiais)].filter((t) => falsas.test(t))).toEqual([]);
  });

  it("keeps the writing rules: no dash as a pause, no emoji, none of the avoided words", () => {
    expect(textos.filter((t) => /[—–]|\p{Extended_Pictographic}/u.test(t))).toEqual([]);
    expect(textos.filter((t) => /\b(paciente|cliente|usuári[ao]|terapia|consulta|diagnóstico|sintoma)\b/i.test(t))).toEqual([]);
    expect(textos.filter((t) => /^(continuar|saiba mais|clique aqui)$/i.test(t))).toEqual([]);
  });

  it("holds every sentence of the site: no screen writes its own", () => {
    const raiz = path.resolve(process.cwd(), "portal/src");
    const arquivos = ["telas", "componentes"].flatMap((d) => readdirSync(path.join(raiz, d)).map((f) => path.join(raiz, d, f)));
    const soltos = arquivos.flatMap((f) =>
      [...readFileSync(f, "utf8").matchAll(/>\s*([A-ZÀ-Ú][a-zà-ú]+(?: [^<>{}=;()]*)?)\s*</g)].map((m) => `${path.basename(f)}: ${m[1]}`),
    );
    expect(soltos).toEqual([]);
  });
});
