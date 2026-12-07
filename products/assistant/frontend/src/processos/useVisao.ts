/**
 * "Lista | Kanban": which way the person likes to read the process lists. One choice for the whole module, remembered on THIS device
 * (so it survives changing tabs and opening a case), default "lista". It only changes how the same rows are drawn: no request depends on it.
 */
import { useCallback, useSyncExternalStore } from "react";

export type Visao = "lista" | "kanban";
const CHAVE = "processos.visao";
const ouvintes = new Set<() => void>();

function ler(): Visao {
  try { return window.localStorage.getItem(CHAVE) === "kanban" ? "kanban" : "lista"; } catch { return "lista"; }
}

export function useVisao(): [Visao, (v: Visao) => void] {
  const visao = useSyncExternalStore((cb) => { ouvintes.add(cb); return () => { ouvintes.delete(cb); }; }, ler, () => "lista" as Visao);
  const mudar = useCallback((v: Visao) => {
    try { window.localStorage.setItem(CHAVE, v); } catch { /* a browser without storage keeps the choice for this page only */ }
    ouvintes.forEach((f) => f());
  }, []);
  return [visao, mudar];
}
