import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useDependencias } from "./dependencias";
import { atividade } from "./atividade";
import { recuperacao } from "./enderecoInicial";
import { abertaPorLink, apagarSessaoLocal } from "./supabase";

export type ProblemaRetorno = "link-vencido" | "outro-navegador" | "google";

export interface Sessao {
  fase: "carregando" | "fora" | "dentro";
  email: string | null;
  /** An e-mail link opened this session, not a password nor Google: the invite asks for the password first. */
  porLink: boolean;
  /** She came back from a password-recovery link and may set a new one. */
  recuperando: boolean;
  /** The round trip through Google or an e-mail link failed, and why. */
  problema: ProblemaRetorno | null;
  /** Signed out at start because the last use was too long ago. */
  saiuPorTempo: boolean;
}

const INICIAL: Sessao = { fase: "carregando", email: null, porLink: false, recuperando: false, problema: null, saiuPorTempo: false };
const Contexto = createContext<Sessao>(INICIAL);

function problemaDe(erro: string): ProblemaRetorno {
  return /otp|expired|link/i.test(erro) ? "link-vencido" : "google";
}

export function SessaoProvider({ children }: { children: ReactNode }) {
  const { supabase, retorno, config } = useDependencias();
  const [sessao, setSessao] = useState<Sessao>(INICIAL);
  const iniciou = useRef(false);

  useEffect(() => {
    const { data } = supabase.auth.onAuthStateChange((evento, atual) => {
      if (evento === "INITIAL_SESSION") return; // the start below decides
      setSessao((antes) =>
        antes.fase === "carregando" ? antes : { ...antes, fase: atual ? "dentro" : "fora", email: atual?.user.email ?? null, porLink: Boolean(atual) && abertaPorLink(atual!.access_token) },
      );
    });
    return () => data.subscription.unsubscribe();
  }, [supabase]);

  useEffect(() => {
    if (iniciou.current) return;
    iniciou.current = true;
    void (async () => {
      let problema: ProblemaRetorno | null = retorno.erro ? problemaDe(retorno.erro) : null;
      let recuperando = false;
      if (retorno.codigo) {
        const { data, error } = await supabase.auth.exchangeCodeForSession(retorno.codigo);
        if (error) problema = "outro-navegador";
        else {
          atividade.registrar();
          recuperando = (data as { redirectType?: string | null }).redirectType === "recovery" || window.location.pathname === "/recuperar-senha";
          if (recuperando) recuperacao.comecar();
          else recuperacao.terminar();
        }
      } else recuperando = recuperacao.emCurso();
      const { data } = await supabase.auth.getSession();
      let atual = data.session;
      const saiuPorTempo = Boolean(atual) && atividade.expirou(config.minutosSemUso);
      if (saiuPorTempo) {
        // Ends it on the server too; if that cannot be reached, this device still forgets it.
        const { error } = await supabase.auth.signOut({ scope: "local" });
        if (error) console.warn("[sessao] o servidor não confirmou a saída", error.name);
        apagarSessaoLocal();
        atual = null;
      }
      if (atual) atividade.registrar();
      else {
        atividade.esquecer();
        recuperacao.terminar();
        recuperando = false;
      }
      setSessao({ fase: atual ? "dentro" : "fora", email: atual?.user.email ?? null, porLink: Boolean(atual) && abertaPorLink(atual!.access_token), recuperando, problema, saiuPorTempo });
    })().catch((erro: unknown) => {
      console.error("[sessao] falha ao iniciar", erro instanceof Error ? erro.name : "erro");
      setSessao({ ...INICIAL, fase: "fora" });
    });
  }, [supabase, retorno, config.minutosSemUso]);

  const valor = useMemo(() => sessao, [sessao]);
  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>;
}

export const useSessao = () => useContext(Contexto);
