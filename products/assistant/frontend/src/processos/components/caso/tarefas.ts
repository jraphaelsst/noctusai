/**
 * The short task list of each stage ("Etapas" and the checklist of "Documentos" read it, so the two never disagree) and where a case is
 * in it. A stage has two or three plain tasks; the server's track status (`regua[].subetapa.codigo`) says how many are done. This is the
 * ONE place that turns a status into done / now / later. A status that is an alternative or a failure (credit refused, tax overdue, contract
 * sent back, a certificate with a finding) never ticks a task: it counts only what is certainly done before it.
 */

export type EstadoTarefa = "feita" | "agora" | "depois";
export interface TarefaVista { rotulo: string; estado: EstadoTarefa }

/** The tasks of a stage, in order. `escritura` is the cash sale's stage (where a financed sale has `financiamento`). */
export const TAREFAS: Record<string, string[]> = {
  documentos: ["Receber os documentos do comprador", "Receber as certidões do imóvel"],
  contrato: ["Enviar o contrato para aprovação", "Aprovar o contrato", "Assinar o contrato"],
  sinal: ["Receber o pagamento do sinal"],
  financiamento: ["Banco aprovar o crédito", "Assinar o contrato do banco"],
  escritura: ["Reunir os documentos da escritura", "Assinar a escritura"],
  registro: ["Levar ao cartório", "Registro ficar pronto"],
  encerramento: ["Corretor entregar as chaves", "Emitir a nota fiscal"],
};

/** How many tasks are certainly done at each status. Statuses that fail or branch away hold at what was done before them. */
export const FEITAS_POR_STATUS: Record<string, Record<string, number>> = {
  documentos: { a_solicitar: 0, solicitados: 0, recebidos_parcialmente: 0, completos: 1, certidoes_emitidas: 2, certidao_positiva_em_analise: 1, aprovado_pelo_juridico: 2 },
  contrato: { em_redacao: 0, aguardando_aprovacao: 1, devolvido_para_ajuste: 0, aprovado: 2, em_revisao_pelas_partes: 2, aguardando_assinatura: 2, assinado: 3 },
  sinal: { aguardando_pagamento: 0, pago: 1 },
  financiamento: {
    documentacao_do_comprador: 0, simulacao: 0, analise_de_credito: 0, credito_aprovado: 1, credito_reprovado: 0, avaliacao_vistoria_agendada: 1,
    avaliacao_laudo_emitido: 1, analise_juridica: 1, contrato_banco_em_confeccao: 1, contrato_banco_enviado_ao_banco: 1, contrato_banco_em_analise: 1,
    contrato_banco_aprovado: 1, itbi_guia_emitida: 1, itbi_aguardando_pagamento: 1, itbi_vencido: 1, itbi_pago: 1, assinatura_banco_agendada: 1, assinado: 2,
  },
  escritura: {
    documentos_da_escritura: 0, minuta_com_escrevente: 1, itbi_guia_emitida: 1, itbi_aguardando_pagamento: 1, itbi_vencido: 1, itbi_pago: 1, data_agendada: 1, escritura_assinada: 2,
  },
  registro: { registro_a_protocolar: 0, registro_protocolado: 1, registro_em_exigencia: 1, registro_emolumentos_pagos: 1, registro_concluido: 2 },
  encerramento: { pagamento_aguardando_liberacao: 0, vendedor_pago: 0, chaves_agendadas: 0, chaves_entregues: 1, nota_fiscal_a_emitir: 1, nota_fiscal_emitida: 2 },
};

/** The tasks of a stage with their state: a finished stage has them all done, one not started none; in progress, the first `feitas` are done and the next is the one now. */
export function tarefasDaEtapa(trilha: string, estado: "concluida" | "em_andamento" | "nao_iniciada", subetapa: string | null | undefined): TarefaVista[] {
  const lista = TAREFAS[trilha] ?? [];
  const feitas = estado === "concluida" ? lista.length : estado === "nao_iniciada" ? 0 : Math.min(FEITAS_POR_STATUS[trilha]?.[subetapa ?? ""] ?? 0, lista.length);
  return lista.map((rotulo, k) => ({ rotulo, estado: k < feitas ? "feita" : estado === "em_andamento" && k === feitas ? "agora" : "depois" }));
}
