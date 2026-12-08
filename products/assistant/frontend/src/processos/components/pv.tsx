/** What is about processos in the approved look: the deadline words, the six-step bar of a sale, and the kit's avatar under this module's names. */
import type { ReactNode } from "react";
import { DeadlineText, SegmentedProgress, WorkAvatar, shortNames } from "@noctusai/lib/components";

import { fData, hojeIso } from "../format";
import { gradienteDaEtapa } from "../status";
import type { Progresso, PrazoSituacao } from "../types";

/** The person's disc (the kit's 30 px avatar). */
export const Av = ({ nome, ...rest }: { id?: string | null; nome: string; className?: string }) => <WorkAvatar name={nome} {...rest} />;
export const nomesCurtos = shortNames;

const dias = (a: string, b: string) => Math.round((Date.parse(`${a}T12:00:00Z`) - Date.parse(`${b}T12:00:00Z`)) / 86_400_000);

/** The words of a deadline: "Atrasado 2 dias" / "Vence hoje" / "Amanhã" / dd/mm / "Sem prazo". */
export function Prazo({ prazo, situacao, encerrado }: { prazo: string | null | undefined; situacao?: PrazoSituacao; encerrado?: boolean }): ReactNode {
  if (encerrado || !prazo) return <DeadlineText tone="none">Sem prazo</DeadlineText>;
  const hoje = hojeIso();
  const d = dias(prazo, hoje);
  if (situacao === "atrasado" || d < 0) { const n = Math.max(1, -d); return <DeadlineText tone="late">{`Atrasado ${n} ${n === 1 ? "dia" : "dias"}`}</DeadlineText>; }
  if (situacao === "vence_hoje" || d === 0) return <DeadlineText tone="today">Vence hoje</DeadlineText>;
  if (d === 1) return <DeadlineText tone="plain">Amanhã</DeadlineText>;
  return <DeadlineText tone="plain">{fData(prazo).slice(0, 5)}</DeadlineText>;
}

/** The six steps of a sale as a bar. A step that is done or running is on, in its step of the red-to-green ramp. Before the acceptance: six empty steps. */
export function BarraSeis({ progresso, concluida, className }: { progresso: Progresso | null; concluida?: boolean; className?: string }) {
  const etapas = progresso?.etapas.length ? progresso.etapas : Array.from({ length: 6 }, () => null);
  const feitas = progresso ? progresso.etapas.filter((e) => e.estado !== "nao_iniciada").length : 0;
  const prontas = concluida ? etapas.length : Math.max(0, feitas - (progresso?.etapas.some((e) => e.estado === "em_andamento") ? 1 : 0));
  return (
    <SegmentedProgress className={className} label={`${prontas} de ${etapas.length} etapas prontas`}
      segments={etapas.map((e, k) => ({ on: !!concluida || (e !== null && e.estado !== "nao_iniciada"), color: gradienteDaEtapa(k, !!concluida) }))} />
  );
}
