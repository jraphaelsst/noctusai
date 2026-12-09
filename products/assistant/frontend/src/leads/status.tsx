/**
 * What a lead's situation looks like: its word (the server's `rotulo` wins), its hue and where it sits on the four-step progress
 * (Novo, Com o corretor, Visita, Proposta). The hue tints the pill and the board column edge; the WORD is always printed next to it.
 * sem_resposta / conversando / conferir belong to "Com o corretor" but keep their own pill label and colour.
 */
import type { ReactNode } from "react";
import { DeadlineText, SegmentedProgress, StagePill } from "@noctusai/lib/components";

import { hojeIso } from "../processos/format";
import type { Situacao } from "./types";

export interface InfoSituacao { rotulo: string; cor: string; passo: 0 | 1 | 2 | 3 | null }

const NEUTRO = "#64748b";
export const SITUACOES: Record<Situacao, InfoSituacao> = {
  novo: { rotulo: "Novo", cor: NEUTRO, passo: 0 },
  com_corretor: { rotulo: "Com o corretor", cor: "#4f6fd0", passo: 1 },
  conversando: { rotulo: "Conversando", cor: "#2f86a8", passo: 1 },
  sem_resposta: { rotulo: "Sem resposta", cor: "#e8652a", passo: 1 },
  conferir: { rotulo: "Conferir", cor: "#b8860b", passo: 1 },
  visita_marcada: { rotulo: "Visita marcada", cor: "#eda01f", passo: 2 },
  visitou: { rotulo: "Já visitou", cor: "#84b02e", passo: 2 },
  credito: { rotulo: "Aprovação de crédito", cor: "#7a5bd1", passo: 2 },
  proposta: { rotulo: "Proposta", cor: "#16874b", passo: 3 },
  encerrado: { rotulo: "Encerrado", cor: "#8b93a1", passo: null },
};
/** The situations in funnel order (the board's columns, the list's groups). */
export const ORDEM_SITUACOES = Object.keys(SITUACOES) as Situacao[];
export const ENCERRADA = (s: Situacao): boolean => s === "encerrado";

/** The four steps of the progress bar and the colour of each. */
export const PASSOS = [["Novo", "#64748b"], ["Com o corretor", "#4f6fd0"], ["Visita", "#eda01f"], ["Proposta", "#16874b"]] as const;

export const infoDe = (s: string | null | undefined): InfoSituacao => SITUACOES[s as Situacao] ?? { rotulo: "—", cor: NEUTRO, passo: null };

export function PilulaSituacao({ situacao, rotulo, grande }: { situacao: Situacao; rotulo?: string; grande?: boolean }): ReactNode {
  const s = infoDe(situacao);
  return <StagePill data-status={situacao} color={s.cor} label={rotulo ?? s.rotulo} large={grande} />;
}

/** The thin four-step bar of a row: every step up to the lead's is on. A closed lead has none on. */
export function BarraQuatro({ situacao, className }: { situacao: Situacao; className?: string }) {
  const passo = infoDe(situacao).passo;
  return (
    <SegmentedProgress className={className} label={passo === null ? "Encerrado" : `Etapa ${passo + 1} de 4: ${PASSOS[passo]![0]}`}
      segments={PASSOS.map(([, cor], k) => ({ on: passo !== null && k <= passo, color: cor }))} />
  );
}

const dias = (a: string, b: string) => Math.round((Date.parse(`${a}T12:00:00Z`) - Date.parse(`${b}T12:00:00Z`)) / 86_400_000);
const ddmm = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;

/** The words of the due day: "Atrasado 2 dias" (red) / "Hoje" / "Amanhã" / dd/mm; nothing when there is none. */
export function PrazoLead({ voltaEm, atrasadoDias, encerrado }: { voltaEm: string | null; atrasadoDias: number; encerrado?: boolean }): ReactNode {
  if (encerrado || !voltaEm) return <DeadlineText tone="none">—</DeadlineText>;
  if (atrasadoDias > 0) return <DeadlineText tone="late">{`Atrasado ${atrasadoDias} ${atrasadoDias === 1 ? "dia" : "dias"}`}</DeadlineText>;
  const d = dias(voltaEm, hojeIso());
  if (d <= 0) return <DeadlineText tone="today">Hoje</DeadlineText>;
  if (d === 1) return <DeadlineText tone="plain">Amanhã</DeadlineText>;
  return <DeadlineText tone="plain">{ddmm(voltaEm)}</DeadlineText>;
}

/** "dd/mm" of an ISO day, or "hoje" / "amanhã" for the next two days (a sentence about when the lead comes back). */
export function quando(iso: string): string {
  const d = dias(iso, hojeIso());
  return d === 0 ? "hoje" : d === 1 ? "amanhã" : ddmm(iso);
}
