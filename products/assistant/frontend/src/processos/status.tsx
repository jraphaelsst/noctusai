/**
 * The ONE map from the server's `status.codigo` to how it looks: a hue (`cor`) and the word. The hue tints the pill (dark text on a
 * light tint: AA in both themes), the edge of a Kanban column, the stage bar and the dashboard bars, so a colour means one thing
 * everywhere; the WORD is always printed next to it. Everything before the acceptance is a neutral slate, a sale goes from red to
 * green as it advances (documentos ... concluída), and an ending that was not a sale is a soft grey.
 */
import type { CSSProperties, ReactNode } from "react";

import type { Fase, ProcessoItem } from "./types";

export interface StatusInfo {
  rotulo: string;
  /** The hue (hex) of the pill, the bar and the column edge. */
  cor: string;
}

const NEUTRO = "#64748b";
const PERDIDA = "#8b93a1";
/** The red-to-green ramp: the further a sale goes, the greener it is. */
export const RAMPA = ["#d93636", "#e8652a", "#eda01f", "#c9b51f", "#84b02e", "#3f9d45", "#16874b"] as const;

export const STATUS: Record<string, StatusInfo> = {
  nova: { rotulo: "Nova", cor: NEUTRO },
  em_avaliacao: { rotulo: "Em avaliação", cor: NEUTRO },
  devolvida: { rotulo: "Devolvida", cor: NEUTRO },
  em_negociacao: { rotulo: "Em negociação", cor: NEUTRO },
  expirada: { rotulo: "Expirada", cor: PERDIDA },
  documentos: { rotulo: "Documentos", cor: RAMPA[0] },
  contrato: { rotulo: "Contrato", cor: RAMPA[1] },
  sinal: { rotulo: "Sinal", cor: RAMPA[2] },
  financiamento: { rotulo: "Financiamento", cor: RAMPA[3] },
  escritura: { rotulo: "Escritura", cor: RAMPA[3] },
  registro: { rotulo: "Registro", cor: RAMPA[4] },
  encerramento: { rotulo: "Encerramento", cor: RAMPA[5] },
  concluida: { rotulo: "Concluída", cor: RAMPA[6] },
  recusada: { rotulo: "Recusada", cor: PERDIDA },
  desistida: { rotulo: "Desistida", cor: PERDIDA },
  preterida: { rotulo: "Preterida", cor: PERDIDA },
  cancelada: { rotulo: "Cancelada", cor: PERDIDA },
};

/** The statuses that are no longer running (the list draws them last, under "Encerrados"). */
export const ENCERRADOS = new Set(["concluida", "recusada", "desistida", "preterida", "cancelada"]);

export const ORDEM_STATUS = Object.keys(STATUS);

/** The stages that make up a running sale, in order (the six tracks of the stage bar are drawn from the server's `progresso`). */
export const ETAPAS_VENDA = ["documentos", "contrato", "sinal", "financiamento", "escritura", "registro", "encerramento"] as const;

export const infoDe = (codigo: string | null | undefined, rotulo?: string): StatusInfo =>
  STATUS[codigo ?? ""] ?? { rotulo: rotulo ?? "—", cor: NEUTRO };

/** The colour of the k-th segment of a progress bar: a step of the ramp melting into the next one. A concluded sale is green all the way. */
export const gradienteDaEtapa = (k: number, concluida: boolean): string =>
  concluida ? RAMPA[6] : `linear-gradient(90deg, ${RAMPA[Math.min(k, 6)]}, ${RAMPA[Math.min(k + 1, 6)]})`;

/** The status of a list row or a case: the server's `status` when it sends one, else derived from what every server sends. */
export function codigoDe(x: { status?: { codigo: string } | null; fase?: Fase | null; estado?: string | null; trilha?: string | null }): string {
  if (x.status?.codigo) return x.status.codigo;
  if (x.fase === "proposta") return x.estado && STATUS[x.estado] ? x.estado : x.estado === "recebida" ? "nova" : x.estado === "contraproposta" || x.estado === "em_negociacao" ? "em_negociacao" : "em_avaliacao";
  if (x.fase === "encerrado") return "concluida";
  if (x.fase === "cancelado") return x.estado && STATUS[x.estado] ? x.estado : "cancelada";
  return x.trilha && STATUS[x.trilha] ? x.trilha : "nova";
}
export function codigoDoItem(item: ProcessoItem): string {
  if (item.visao === "completa") return codigoDe({ status: (item as { status?: { codigo: string } }).status, fase: item.fase, trilha: item.etapa_principal?.trilha });
  return codigoDe({ status: (item as { status?: { codigo: string } }).status });
}

/** The pill: the hue tinted into the surface, a dot and the word. `grande` is the stage heading of a list. */
export function StatusPill({ codigo, rotulo, grande }: { codigo: string; rotulo?: string; grande?: boolean }): ReactNode {
  const s = infoDe(codigo, rotulo);
  return (
    <span data-status={codigo} className={`pv-pill${grande ? " pv-pill-g" : ""}`} style={{ "--c": s.cor } as CSSProperties}>
      {rotulo ?? s.rotulo}
    </span>
  );
}
