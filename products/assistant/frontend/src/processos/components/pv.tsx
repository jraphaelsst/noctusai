/** Small shared pieces of the approved look: the person's disc, a short name, the deadline words, the six-step bar. */
import type { CSSProperties, ReactNode } from "react";

import { fData, hojeIso } from "../format";
import { gradienteDaEtapa } from "../status";
import type { Progresso, PrazoSituacao } from "../types";

const PALETA = ["#2251d1", "#0f766e", "#566176", "#7c3aed", "#b45309", "#be185d"];
/** A person keeps one colour on every screen: derived from the user id, never from a name. */
export const corDe = (id: string | null | undefined): string => {
  if (!id) return "#64748b";
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return PALETA[h % PALETA.length]!;
};

export const inicial = (nome: string): string => (nome.trim()[0] ?? "?").toUpperCase();
export const primeiroNome = (nome: string): string => nome.trim().split(/\s+/)[0] ?? nome;

/** First name; when two people in the same list share it, add the initial of the last name ("Ana S."). */
export function nomesCurtos(pessoas: { id: string; nome: string }[]): (id: string | null | undefined, nome: string) => string {
  const porPrimeiro = new Map<string, Set<string>>();
  for (const p of pessoas) { const k = primeiroNome(p.nome).toLowerCase(); porPrimeiro.set(k, (porPrimeiro.get(k) ?? new Set()).add(p.id)); }
  return (id, nome) => {
    const [primeiro, ...resto] = nome.trim().split(/\s+/);
    const ambiguo = (porPrimeiro.get((primeiro ?? "").toLowerCase())?.size ?? 0) > 1;
    return ambiguo && resto.length ? `${primeiro} ${resto[resto.length - 1]![0]!.toUpperCase()}.` : (primeiro ?? nome);
  };
}

export function Av({ id, nome, className }: { id?: string | null; nome: string; className?: string }) {
  return <span aria-hidden="true" className={`pv-av ${className ?? ""}`} style={{ background: corDe(id) }}>{inicial(nome)}</span>;
}

const dias = (a: string, b: string) => Math.round((Date.parse(`${a}T12:00:00Z`) - Date.parse(`${b}T12:00:00Z`)) / 86_400_000);

/** The words of a deadline: "Atrasado 2 dias" / "Vence hoje" / "Amanhã" / dd/mm / "Sem prazo". */
export function Prazo({ prazo, situacao, encerrado }: { prazo: string | null | undefined; situacao?: PrazoSituacao; encerrado?: boolean }): ReactNode {
  if (encerrado || !prazo) return <span className="text-sm text-muted-foreground">Sem prazo</span>;
  const hoje = hojeIso();
  const d = dias(prazo, hoje);
  if (situacao === "atrasado" || d < 0) { const n = Math.max(1, -d); return <span className="pv-atrasado">{`Atrasado ${n} ${n === 1 ? "dia" : "dias"}`}</span>; }
  if (situacao === "vence_hoje" || d === 0) return <span className="pv-hoje">Vence hoje</span>;
  if (d === 1) return <span>Amanhã</span>;
  return <span>{fData(prazo).slice(0, 5)}</span>;
}

/** The six steps of a sale as a bar. A step that is done or running is on, in its step of the red-to-green ramp. Before the acceptance: six empty steps. */
export function BarraSeis({ progresso, concluida, className }: { progresso: Progresso | null; concluida?: boolean; className?: string }) {
  const etapas = progresso?.etapas.length ? progresso.etapas : Array.from({ length: 6 }, () => null);
  const feitas = progresso ? progresso.etapas.filter((e) => e.estado !== "nao_iniciada").length : 0;
  return (
    <span role="img" aria-label={`${concluida ? etapas.length : Math.max(0, feitas - (progresso?.etapas.some((e) => e.estado === "em_andamento") ? 1 : 0))} de ${etapas.length} etapas prontas`} className={`pv-mini ${className ?? ""}`}>
      {etapas.map((e, k) => {
        const on = concluida || (e !== null && e.estado !== "nao_iniciada");
        return <i key={k} className={on ? "on" : ""} style={{ "--c": gradienteDaEtapa(k, !!concluida) } as CSSProperties} />;
      })}
    </span>
  );
}
