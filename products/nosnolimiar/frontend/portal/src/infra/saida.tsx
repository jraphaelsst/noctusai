import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { flushSync } from "react-dom";
import { useQueryClient } from "@tanstack/react-query";
import { useDependencias } from "./dependencias";
import { useSessao } from "./sessao";
import { atividade } from "./atividade";
import { apagarSessaoLocal } from "./supabase";
import { convite } from "./enderecoInicial";
import { saida as textos } from "../textos/pendentes";

/** A page that says nothing about where she was. */
export const SITE_NEUTRO = "https://www.google.com.br/";
/** The quick exit hides the page at once and waits at most this long for the last words to be stored. */
const ESPERA_SAIDA_RAPIDA_MS = 1500;
const CONFERIR_A_CADA_MS = 15_000;

export type MotivoSaida = "pedido" | "tempo" | "todos";
interface Escritor {
  /** Is there text the server does not have yet? */
  pendente(): boolean;
  guardar(): Promise<void>;
}
/** Fired by the API client when the server says this session is over. */
export const SESSAO_PERDIDA = "es:sessao-perdida";
type Fase = "nenhuma" | "saindo" | "falhou" | "rapida";

interface Saida {
  sair(motivo?: MotivoSaida): Promise<void>;
  saidaRapida(): Promise<void>;
  /** The screen that holds typed text registers how to store it. Nothing signs out before this resolves. */
  registrarEscritor(escritor: Escritor): () => void;
  temTextoPendente(): boolean;
  /** True once leaving was decided: the "unsaved text" guard of the browser must not hold the page. */
  emSaida(): boolean;
}

const Contexto = createContext<Saida | null>(null);

export function SaidaProvider({ children }: { children: ReactNode }) {
  const { api, supabase, navegador, config } = useDependencias();
  const consultas = useQueryClient();
  const { fase: faseSessao } = useSessao();
  const [fase, setFase] = useState<Fase>("nenhuma");
  const motivoAtual = useRef<MotivoSaida>("pedido");
  const escritores = useRef(new Set<Escritor>());
  const saindo = useRef(false);
  const coberto = useRef(false);
  coberto.current = fase === "falhou";

  const encerrar = useCallback(
    async (motivo: MotivoSaida) => {
      if (motivo === "todos") {
        // Before anything local: if the server does not answer, she must know the other devices are still open.
        const { error } = await supabase.auth.signOut({ scope: "global" });
        if (error) throw error;
      } else {
        await api.post("/logout").catch((erro: unknown) => {
          console.warn("[saida] o servidor não confirmou a saída", erro instanceof Error ? erro.name : "erro");
        });
        const { error } = await supabase.auth.signOut({ scope: "local" });
        if (error) console.warn("[saida] o servidor de acesso não confirmou a saída", error.name);
      }
      apagarSessaoLocal();
      atividade.esquecer();
      convite.esquecer();
      consultas.clear();
      navegador.substituir(`/entrar?saiu=${motivo}`);
    },
    [api, supabase, consultas, navegador],
  );

  const sair = useCallback(
    async (motivo: MotivoSaida = "pedido") => {
      if (saindo.current) return;
      saindo.current = true;
      motivoAtual.current = motivo;
      setFase("saindo");
      try {
        await Promise.all([...escritores.current].filter((e) => e.pendente()).map((e) => e.guardar()));
      } catch {
        // The text exists only on this page: keep it, hide it, and let her decide.
        saindo.current = false;
        setFase("falhou");
        return;
      }
      try {
        await encerrar(motivo);
      } catch (erro) {
        saindo.current = false;
        setFase("nenhuma");
        throw erro;
      }
    },
    [encerrar],
  );

  const saidaRapida = useCallback(async () => {
    flushSync(() => setFase("rapida"));
    document.title = " ";
    saindo.current = true;
    const cabecalho = await Promise.race([
      supabase.auth.getSession().then(({ data }) => data.session?.access_token),
      new Promise<undefined>((ok) => setTimeout(ok, 300)),
    ]);
    const guardando = Promise.allSettled([...escritores.current].filter((e) => e.pendente()).map((e) => e.guardar()));
    await Promise.race([guardando, new Promise((ok) => setTimeout(ok, ESPERA_SAIDA_RAPIDA_MS))]);
    // `keepalive` lets this leave after the page is gone.
    fetch("/api/portal/logout", {
      method: "POST",
      keepalive: true,
      headers: { "Content-Type": "application/json", ...(cabecalho ? { Authorization: `Bearer ${cabecalho}` } : {}) },
      body: "{}",
    }).catch(() => console.warn("[saida] o servidor não confirmou a saída rápida"));
    apagarSessaoLocal();
    atividade.esquecer();
    convite.esquecer();
    consultas.clear();
    navegador.substituir(SITE_NEUTRO);
  }, [supabase, consultas, navegador]);

  const registrarEscritor = useCallback((escritor: Escritor) => {
    escritores.current.add(escritor);
    return () => void escritores.current.delete(escritor);
  }, []);
  const temTextoPendente = useCallback(() => [...escritores.current].some((e) => e.pendente()), []);

  useEffect(() => {
    const perdeu = () => {
      // The words on screen exist nowhere else: stay, and let the failed save explain what to do.
      if (temTextoPendente()) return;
      apagarSessaoLocal();
      consultas.clear();
      navegador.substituir("/entrar");
    };
    window.addEventListener(SESSAO_PERDIDA, perdeu);
    return () => window.removeEventListener(SESSAO_PERDIDA, perdeu);
  }, [temTextoPendente, consultas, navegador]);

  // Idle sign-out, checked on a timer AND when the page comes back (a phone freezes timers in the background).
  useEffect(() => {
    if (faseSessao !== "dentro") return;
    const conferir = () => {
      if (coberto.current) return false; // she is choosing what to do with text that could not be stored
      if (atividade.expirou(config.minutosSemUso)) {
        void sair("tempo");
        return true;
      }
      return false;
    };
    let ultimoRegistro = 0;
    const usou = () => {
      const agora = Date.now();
      if (agora - ultimoRegistro < 5_000 || saindo.current || coberto.current) return;
      if (conferir()) return; // the first touch after a long pause must not renew an expired visit
      ultimoRegistro = agora;
      atividade.registrar(agora);
    };
    const voltou = (evento: Event) => {
      if (document.visibilityState === "visible") conferir();
      if (evento.type === "pageshow" && (evento as PageTransitionEvent).persisted) window.location.reload();
    };
    const usos = ["pointerdown", "keydown", "input", "scroll"] as const;
    usos.forEach((nome) => window.addEventListener(nome, usou, { passive: true, capture: true }));
    document.addEventListener("visibilitychange", voltou);
    window.addEventListener("pageshow", voltou);
    window.addEventListener("focus", voltou);
    const relogio = setInterval(conferir, CONFERIR_A_CADA_MS);
    return () => {
      usos.forEach((nome) => window.removeEventListener(nome, usou, { capture: true }));
      document.removeEventListener("visibilitychange", voltou);
      window.removeEventListener("pageshow", voltou);
      window.removeEventListener("focus", voltou);
      clearInterval(relogio);
    };
  }, [faseSessao, config.minutosSemUso, sair]);

  const emSaida = useCallback(() => saindo.current, []);
  const valor = useMemo(
    () => ({ sair, saidaRapida, registrarEscritor, temTextoPendente, emSaida }),
    [sair, saidaRapida, registrarEscritor, temTextoPendente, emSaida],
  );
  return (
    <Contexto.Provider value={valor}>
      {/* Hidden, not unmounted: the text she typed lives in this tree until it is stored. */}
      <div hidden={fase !== "nenhuma"}>{children}</div>
      {fase === "rapida" && <div className="cobertura cobertura--branca" />}
      {fase === "saindo" && (
        <div className="cobertura" role="status">
          <p className="titulo-secao">{textos.saindo}</p>
        </div>
      )}
      {fase === "falhou" && (
        <TextoNaoGuardado
          aoTentar={() => void sair(motivoAtual.current)}
          aoDescartar={() => {
            escritores.current.clear();
            void sair(motivoAtual.current);
          }}
        />
      )}
    </Contexto.Provider>
  );
}

function TextoNaoGuardado({ aoTentar, aoDescartar }: { aoTentar: () => void; aoDescartar: () => void }) {
  const botao = useRef<HTMLButtonElement>(null);
  useEffect(() => botao.current?.focus(), []);
  return (
    <div className="cobertura" role="alertdialog" aria-modal="true" aria-labelledby="nao-guardado" aria-describedby="nao-guardado-texto">
      <div className="cobertura__caixa">
        <h1 id="nao-guardado" className="titulo-secao">{textos.falhou.titulo}</h1>
        <p id="nao-guardado-texto">{textos.falhou.texto}</p>
        <button ref={botao} type="button" className="botao" onClick={aoTentar}>{textos.falhou.tentar}</button>
        <button type="button" className="botao botao--texto" onClick={aoDescartar}>{textos.falhou.descartar}</button>
      </div>
    </div>
  );
}

export function useSaida(): Saida {
  const valor = useContext(Contexto);
  if (!valor) throw new Error("useSaida fora de SaidaProvider");
  return valor;
}
