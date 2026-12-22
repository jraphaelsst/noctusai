import { cleanup, render } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";
import "@testing-library/jest-dom/vitest";
import { App, criarRotas } from "../App";
import { criarApi } from "../infra/api";
import { criarConsultas } from "../infra/consultas";
import type { Dependencias } from "../infra/dependencias";
import { capturarConvite, capturarRetorno } from "../infra/enderecoInicial";
import { SESSAO_PERDIDA } from "../infra/saida";
import { CHAVE_SESSAO, criarSupabase } from "../infra/supabase";
import { criarServidorFalso, sessaoAuth, SUPABASE, type ServidorFalso } from "./servidorFalso";

export let servidor: ServidorFalso;

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  servidor = criarServidorFalso();
  vi.stubGlobal("fetch", async (entrada: RequestInfo | URL, init?: RequestInit) => {
    const corpo = typeof init?.body === "string" ? JSON.parse(init.body) : (init?.body ?? null);
    const resposta = servidor.responder((init?.method ?? "GET").toUpperCase(), String(new URL(String(entrada), window.location.origin)), corpo);
    if (resposta === "rede") throw new TypeError("Failed to fetch");
    return new Response(resposta.corpo === undefined ? null : JSON.stringify(resposta.corpo), {
      status: resposta.status,
      headers: { "Content-Type": "application/json" },
    });
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

/** Opens the real app at an address, exactly as `main.tsx` does, with only the network and page navigation replaced. */
export function abrir(endereco: string, opcoes: { dentro?: boolean; google?: boolean } = {}) {
  window.history.replaceState(null, "", endereco);
  if (opcoes.dentro !== false) localStorage.setItem(CHAVE_SESSAO, JSON.stringify(sessaoAuth()));
  capturarConvite();
  const retorno = capturarRetorno();
  const supabase = criarSupabase(SUPABASE, "chave-publica");
  const navegador = { substituir: vi.fn<(url: string) => void>(), ir: vi.fn<(url: string) => void>() };
  const consultas = criarConsultas({ retentativaMs: 0 });
  const dependencias: Dependencias = {
    config: { supabaseUrl: SUPABASE, supabaseChave: "chave-publica", google: opcoes.google ?? false, minutosSemUso: 15 },
    supabase,
    api: criarApi(supabase, () => window.dispatchEvent(new Event(SESSAO_PERDIDA)), 0),
    navegador,
    retorno,
  };
  const tela = render(<App dependencias={dependencias} consultas={consultas} rotas={criarRotas()} />);
  return { ...tela, navegador, consultas, supabase };
}

const conteudo = (onde: Storage) => Array.from({ length: onde.length }, (_, i) => `${onde.key(i)}=${onde.getItem(onde.key(i)!)}`).join("\n");
/** Everything the browser keeps on this device, as one string. */
export const guardadoNoAparelho = () => `${conteudo(localStorage)}\n${conteudo(sessionStorage)}`;
export const guardadoParaSempre = () => conteudo(localStorage);
