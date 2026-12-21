/**
 * Pure helpers for one certidão cell of a party — chip label/color,
 * automation eligibility, and the per-party status summary line. Kept out of
 * the components so they are unit-testable without rendering.
 */
import type {
  CampoEstruturado,
  CertidaoDivergencia,
  CertidaoParte,
  CertidaoParteCelula,
} from "@/types/certidoesPartes";

import { formatarDocumentoArmazenado } from "../documentoBr";

export type ChipTom = "ok" | "alerta" | "erro" | "pendente" | "processando" | "na";

/** Color classes per tone — text always travels WITH the color. Same palette as
 *  the rest of the card's status chips. */
export const CHIP_ESTILO: Record<ChipTom, string> = {
  ok: "bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200",
  alerta: "bg-red-100 text-red-900 dark:bg-red-950 dark:text-red-200",
  erro: "bg-red-100 text-red-900 dark:bg-red-950 dark:text-red-200",
  pendente: "bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200",
  processando: "bg-sky-100 text-sky-900 dark:bg-sky-950 dark:text-sky-200",
  na: "bg-muted text-muted-foreground",
};

export interface ChipInfo {
  rotulo: string;
  tom: ChipTom;
}

/** Pendente / Processando / Negativa / Positiva / Erro / N/A (+ "Não emitida"). */
export function chipDaCelula(c: CertidaoParteCelula): ChipInfo {
  if (c.status === "na") return { rotulo: "N/A", tom: "na" };
  // Owner 2026-10-21: optional for this deal (CRF/FGTS, antigos proprietários)
  // and nothing on file — not a pendência. A result on file never reads "Opcional".
  if (c.opcional && c.status === "pendente" && !c.resultado && !c.status_processamento) {
    return { rotulo: "Opcional", tom: "na" };
  }
  // Asked at the court; the PDF takes hours or days — not a read in flight.
  if (c.pedido) return { rotulo: "Aguardando TJSP", tom: "pendente" };
  if (c.status_processamento === "processando" || c.status_processamento === "na_fila") {
    return { rotulo: "Processando", tom: "processando" };
  }
  if (c.status_processamento === "erro") return { rotulo: "Erro", tom: "erro" };
  switch (c.resultado) {
    case "negativa":
      return { rotulo: "Negativa", tom: "ok" };
    case "negativa_com_homonimos":
      return { rotulo: "Negativa c/ homônimos", tom: "ok" };
    case "positiva":
      return { rotulo: "Positiva", tom: "alerta" };
    case "positiva_com_efeito_de_negativa":
      return { rotulo: "Positiva c/ efeito de negativa", tom: "ok" };
    case "nao_emitida":
      return { rotulo: "Não emitida", tom: "alerta" };
    default:
      break;
  }
  if (c.status === "nao_constam") return { rotulo: "Negativa", tom: "ok" };
  if (c.status === "constam") return { rotulo: "Positiva", tom: "alerta" };
  return { rotulo: "Pendente", tom: "pendente" };
}

/** Tipos the backend NEVER auto-requests (contract §1.2 `TIPO_NAO_AUTOMATICO`). */
export function tipoAutomatico(tipo: string | null | undefined): boolean {
  if (!tipo) return false; // custom rows
  return tipo !== "tjsp_eproc" && tipo !== "serasa" && tipo !== "fgts_regularidade";
}

/** `2026-11-30` → `30/11/2026` (no timezone shift — the date is already a calendar day). */
export function dataBr(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${y}`;
}

export function avisoVencida(c: CertidaoParteCelula): string | null {
  if (!c.stale_para_contrato) return null;
  // The Receita PCEN 2ª via is judged by its printed validity, not by age.
  if (c.pcen) return `Validade impressa venceu em ${dataBr(c.pcen.validade_ate)} — vencida para contrato`;
  if (c.idade_dias == null) return null;
  return `Emitida há ${c.idade_dias} dias — vencida para contrato`;
}

/** Why a 2ª via reads older than "today": it carries the original emission date. */
export function notaSegundaVia(c: CertidaoParteCelula): string | null {
  if (c.pcen && !c.pcen.vencida) {
    return `2ª via — data de emissão original; válida até ${dataBr(c.pcen.validade_ate)}`;
  }
  return c.segunda_via ? "2ª via — data de emissão original" : null;
}

/** Where "Tenho dúvida" can actually reach someone: the org's configured
 *  WhatsApp, else its e-mail, else `null` (the UI then says so — never a dead
 *  button). */
export function linkDeSuporte(
  suporte: { email: string | null; whatsapp: string | null } | null,
  mensagem: string,
): { href: string; rotulo: string } | null {
  const fone = (suporte?.whatsapp ?? "").replace(/\D/g, "");
  if (fone) return { href: `https://wa.me/${fone}?text=${encodeURIComponent(mensagem)}`, rotulo: "Abrir WhatsApp" };
  if (suporte?.email) {
    return {
      href: `mailto:${suporte.email}?subject=${encodeURIComponent("Dúvida sobre certidão da Receita")}&body=${encodeURIComponent(mensagem)}`,
      rotulo: "Enviar e-mail",
    };
  }
  return null;
}

/** Cells of the party being read right now (no value yet + keeping the previous one). */
export function lendoDaParte(p: CertidaoParte): number {
  return (p.totais.processando ?? 0) + (p.totais.relendo ?? 0);
}

/** How many of the party's cells there are to read (the progress denominator). */
export function totalDaParte(p: CertidaoParte): number {
  const { nao_constam, constam, pendente, processando } = p.totais;
  return nao_constam + constam + pendente + (processando ?? 0);
}

/** "9/13 ok · relendo 2/13 · 2 pendentes · 1 com erro · 1 vencida p/ contrato" — zero parts are dropped.
 *  A cell being read is NEVER a pendente: it is counted as "relendo". */
export function resumoDaParte(p: CertidaoParte): string {
  const { nao_constam, constam, pendente, vencidas, opcionais, erros } = p.totais;
  const total = totalDaParte(p);
  const lendo = lendoDaParte(p);
  const partes = [`${nao_constam}/${total} ok`];
  if (lendo) partes.push(`relendo ${lendo}/${total}`);
  if (constam) partes.push(`${constam} com apontamento`);
  if (pendente) partes.push(`${pendente} ${pendente === 1 ? "pendente" : "pendentes"}`);
  if (erros) partes.push(`${erros} com erro`);
  if (opcionais) partes.push(`${opcionais} ${opcionais === 1 ? "opcional" : "opcionais"}`);
  if (vencidas) partes.push(`${vencidas} ${vencidas === 1 ? "vencida" : "vencidas"} p/ contrato`);
  return partes.join(" · ");
}

/** Emission progress while anything of the party is being produced: `feitas` of `total`. */
export function progressoDaParte(p: CertidaoParte): { feitas: number; total: number } | null {
  const lendo = lendoDaParte(p);
  if (lendo <= 0) return null;
  const total = totalDaParte(p);
  return { feitas: Math.max(total - lendo, 0), total };
}

const EM_VOO = new Set(["processando", "na_fila"]);

/** An automatic emission running right now — the only thing "Cancelar" applies to
 *  (a manual cell's `processando` is the read of the operator's own upload). */
export function podeCancelarEmissao(c: CertidaoParteCelula): boolean {
  return !!c.resultado_id && !!c.emissao_automatica && !!c.status_processamento && EM_VOO.has(c.status_processamento);
}

/** A finished automatic emission that can be thrown away so the previous evidence wins again. */
export function podeDescartarEmissao(c: CertidaoParteCelula): boolean {
  return !!c.resultado_id && !!c.emissao_automatica && !podeCancelarEmissao(c);
}

/** A FAILED automatic cell — what "Reemitir com erro" retries in place. A cell
 *  waiting on a credential (`pendencia`) is a pendência, not a failure. */
export function podeReemitirComErro(c: CertidaoParteCelula): boolean {
  if (c.pendencia) return false;
  // A failed re-emission hidden behind older valid evidence counts too (F100).
  if (c.ultima_tentativa?.status === "erro") return true;
  return !!c.resultado_id && !!c.emissao_automatica && c.status_processamento === "erro";
}

/** Valid in date, or being emitted now: "emitir todas" does NOT buy it again. */
export function jaVigenteOuEmEmissao(c: CertidaoParteCelula | undefined): boolean {
  if (!c || c.status === "na") return false;
  if (c.pedido) return true;
  if (c.status_processamento && EM_VOO.has(c.status_processamento)) return true;
  return c.status_processamento === "sucesso" && !c.stale_para_contrato;
}

/** The cell holds values a human typed/confirmed — "Voltar à leitura automática" applies. */
export function podeVoltarAoAutomatico(c: CertidaoParteCelula): boolean {
  return !!c.resultado_id && c.status !== "na" && (c.origem === "manual" || c.confirmado) && !relendoCelula(c);
}

/** The party's document in its canonical punctuated form (the ONE identifier
 *  seam — `@noctusai/lib/identificador`, owner rule 2026-10-01); a value that
 *  does not fit its type is shown as stored. */
export function formatarDocumento(doc: string | null): string {
  if (!doc) return "sem documento";
  return formatarDocumentoArmazenado(doc);
}

/** The cell has a stored PDF "Reler" can re-extract (upload or live receipt).
 *  `pode_reler` is absent on an older payload — the manual-upload flag is the
 *  narrower answer it replaced. */
export function podeReler(c: CertidaoParteCelula): boolean {
  return !!c.resultado_id && (c.pode_reler ?? c.arquivo_manual);
}

/** A read of this cell's PDF is running (a manual upload's extraction, or a
 *  live receipt's re-read, which keeps its `sucesso` status). */
export function relendoCelula(c: CertidaoParteCelula): boolean {
  return c.status_processamento === "processando" || !!c.releitura?.em_andamento;
}

const ROTULO_CAMPO: Record<CampoEstruturado, string> = {
  numero: "Número",
  emitida_em: "Emissão",
  validade_ate: "Validade",
  resultado: "Resultado",
};

const ROTULO_RESULTADO: Record<string, string> = {
  negativa: "Negativa",
  negativa_com_homonimos: "Negativa (homônimos)",
  positiva: "Positiva",
  positiva_com_efeito_de_negativa: "Positiva c/ efeito de negativa",
  nao_emitida: "Não emitida",
};

function valorBr(campo: CampoEstruturado, valor: string | null): string {
  if (!valor) return "vazio";
  if (campo === "emitida_em" || campo === "validade_ate") return dataBr(valor);
  if (campo === "resultado") return ROTULO_RESULTADO[valor] ?? valor;
  return valor;
}

/** "Número: lido 0123456789 (atual: vazio)" — one line per divergence. */
export function linhaDivergencia(d: CertidaoDivergencia): string {
  return `${ROTULO_CAMPO[d.campo] ?? d.campo}: lido ${valorBr(d.campo, d.valor_lido)} (atual: ${valorBr(d.campo, d.valor_atual)})`;
}
