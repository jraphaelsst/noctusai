/**
 * "Lista | Kanban": which way the person likes to read the process lists. One choice for the whole module, remembered on THIS device
 * (so it survives changing tabs and opening a case), default "lista". It only changes how the same rows are drawn: no request depends on it.
 * The mechanism is the kit's `useStoredChoice`.
 */
import { useStoredChoice } from "@noctusai/lib/components";

export type Visao = "lista" | "kanban";
const VISOES = ["lista", "kanban"] as const;

export const useVisao = (): [Visao, (v: Visao) => void] => useStoredChoice<Visao>("processos.visao", VISOES);
