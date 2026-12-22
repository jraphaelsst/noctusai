import { createContext, useContext, type ReactNode } from "react";
import type { SupabaseClient } from "@supabase/supabase-js";
import type { PortalApi } from "./api";
import type { Retorno } from "./enderecoInicial";

export interface Config {
  supabaseUrl: string;
  supabaseChave: string;
  /** Build flag. The button also needs the provider to be on at the auth server. */
  google: boolean;
  minutosSemUso: number;
}

/** Full-page navigation, passed in so a test can observe it. */
export interface Navegador {
  substituir(url: string): void;
  ir(url: string): void;
}

export interface Dependencias {
  config: Config;
  supabase: SupabaseClient;
  api: PortalApi;
  navegador: Navegador;
  retorno: Retorno;
}

const Contexto = createContext<Dependencias | null>(null);

export function DependenciasProvider({ valor, children }: { valor: Dependencias; children: ReactNode }) {
  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>;
}

export function useDependencias(): Dependencias {
  const valor = useContext(Contexto);
  if (!valor) throw new Error("useDependencias fora de DependenciasProvider");
  return valor;
}

export const useApi = () => useDependencias().api;
