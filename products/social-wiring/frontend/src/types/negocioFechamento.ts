/**
 * Deal closing, sinal payment and distrato (migration negocio_fechamento) —
 * the shape `GET /api/clientes/{id}/negocio` and every write under it return
 * (`social_wiring.negocio_estado`). The state is DERIVED server-side from
 * immutable events; nothing here is computed on the screen, in particular the
 * distrato's money (`distrato_previa`).
 */
export type ParteDesistente = "comprador" | "vendedor";

export interface SinalConfirmacao {
  evento_id: string;
  /** Decimal (JSON number). */
  valor: number;
  pago_em: string | null;
  quem: string | null;
  quando: string;
  comprovante_documento_id: string | null;
}

export interface SinalParcelaEstado {
  parcela_id: string;
  valor: number;
  /** The standing confirmation; `null` = not paid (or its confirmation was reverted). */
  confirmacao: SinalConfirmacao | null;
}

export interface DistratoConsequencia {
  sinal_valor: number;
  sinal_retido: boolean;
  multa_valor: number;
}

export interface NegocioDistrato extends DistratoConsequencia {
  evento_id: string;
  distratado_em: string;
  quem: string | null;
  parte_desistente: ParteDesistente;
  motivo: string | null;
}

export interface NegocioEstado {
  atendimento_id: string;
  contrato_assinado: { contrato_id: string; assinado_em: string; evento_id: string } | null;
  sinais: SinalParcelaEstado[];
  sinais_total: number;
  sinais_confirmados: number;
  sinal_valor_confirmado: number;
  condicoes_atendidas: boolean;
  fechado: boolean;
  fechado_em: string | null;
  distrato: NegocioDistrato | null;
  distrato_previa: Record<ParteDesistente, DistratoConsequencia>;
}

export interface SinalConfirmacaoBody {
  parcela_id: string;
  /** Decimal string ("10000.00"); omitted = the parcela's value. */
  valor?: string | null;
  /** YYYY-MM-DD; omitted = today. */
  pago_em?: string | null;
  comprovante_documento_id?: string | null;
}

export interface DistratoBody {
  parte_desistente: ParteDesistente;
  motivo?: string | null;
}
