/**
 * The lead's "ficha": the two small icons of "Detalhes" (the next date and a free next step, for THIS lead only), the captador a form may
 * suggest once a property is named, and the words the page shows for what the campaign already told. Its OWN seam and hooks file: the module's
 * shared `api.ts` / `hooks.ts` are not touched (contract `pre-venda-CONTRACT.md` sections 5 and 5b).
 */
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { leadKeys } from "./hooks";
import type { Captador, CasoLead } from "./types";

export interface ImovelFicha { conhecido: boolean; codigo: string | null; titulo: string | null; captador: Captador | null; sugerido?: string | null }

export interface FichaApi { imovel(codigo: string): Promise<ImovelFicha> }

export class HttpFichaApi implements FichaApi {
  imovel = async (codigo: string) => (await api.get<{ data: ImovelFicha }>(`/api/pre-venda/imoveis/${encodeURIComponent(codigo)}`)).data;
}

let current: FichaApi | null = null;
export const getFichaApi = (): FichaApi => (current ??= new HttpFichaApi());
/** Test seam: swap the adapter (a golden-backed one); `null` restores the real one. */
export const setFichaApi = (next: FichaApi | null): void => { current = next; };

/** A code is worth asking about only when it looks like one (the route accepts letters, digits, dot, dash, underscore). */
const CODIGO = /^[A-Za-z0-9._-]{3,40}$/;

/** The property a form just named, after a short pause in typing: its captador (nothing is asked of Vista). */
export function useImovelFicha(codigo: string) {
  const [pausado, setPausado] = useState("");
  useEffect(() => {
    const limpo = codigo.trim();
    const t = setTimeout(() => setPausado(CODIGO.test(limpo) ? limpo : ""), 350);
    return () => clearTimeout(t);
  }, [codigo]);
  return useQuery<ImovelFicha, Error>({
    queryKey: [...leadKeys.all, "imovel", pausado], queryFn: () => getFichaApi().imovel(pausado), enabled: !!pausado, staleTime: 5 * 60_000,
    meta: { suppressErrorToast: true }, refetchOnWindowFocus: false,
  });
}

/** The captador a screen may PRESELECT: only a real one (the main broker Vista named), never the org's stand-in. */
export const captadorSugerido = (c: Captador | null | undefined): Captador | null => (c && c.origem !== "padrao" ? c : null);

/** The two commands of the icons are never buttons or menu items: the page knows them by name. */
export const COMANDOS_DE_ICONE = new Set(["remarcar", "definir_passo"]);
export const podeIcone = (c: CasoLead, comando: "remarcar" | "definir_passo"): boolean => c.acoes.some((a) => a.comando === comando);

/** "Como o cliente chegou": the label the server sends, first letter up. */
export const comoChegou = (c: CasoLead): string | null => (c.origem.rotulo ? c.origem.rotulo.charAt(0).toUpperCase() + c.origem.rotulo.slice(1) : null);
