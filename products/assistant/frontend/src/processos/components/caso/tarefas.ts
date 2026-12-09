/**
 * The short task list of each stage ("Etapas" and the checklist of "Documentos" read it, so the two never disagree) and where a case is
 * in it. A stage has two or three plain tasks; the server's track status (`regua[].subetapa.codigo`) says how many are done. This is the
 * ONE place that turns a status into done / now / later. A status that is an alternative or a failure (credit refused, tax overdue, contract
 * sent back, a certificate with a finding) never ticks a task: it counts only what is certainly done before it.
 */

export type EstadoTarefa = "feita" | "agora" | "depois";
export interface TarefaVista { rotulo: string; estado: EstadoTarefa }

/** The tasks of a stage, in order. `escritura` is the cash sale's stage (where a financed sale has `financiamento`). Stage names and order are the
 * kanban's and never change; what changed (rev10) is what happens INSIDE them: the certidoes belong to the contract, the parties answer "De acordo",
 * the financing opens with the credit approved and the ITBI comes after the bank signature, and after the registry the papers are picked up. */
export const TAREFAS: Record<string, string[]> = {
  documentos: ["Receber os documentos do comprador, do vendedor e do imóvel", "Conferir o que chegou"],
  contrato: ["Emitir as certidões", "Enviar o contrato para aprovação", "Aprovar o contrato", "As partes ficarem de acordo", "Assinar o contrato", "Enviar o certificado de assinatura"],
  sinal: ["Receber o pagamento do sinal"],
  financiamento: ["Contrato do banco aprovado", "Assinar o contrato do banco", "Pagar o ITBI"],
  escritura: ["Reunir os documentos da escritura", "Assinar a escritura", "Receber a escritura e avisar os compradores"],
  registro: ["Levar ao cartório", "Registro ficar pronto", "Retirar no cartório", "Avisar os compradores"],
  encerramento: ["Pagar o vendedor", "Chaves entregues", "Notas fiscais emitidas"],
};

/** How many tasks are certainly done at each status. Statuses that fail or branch away hold at what was done before them. A status of the old order
 * (a sale opened before rev10) maps to the same place. */
export const FEITAS_POR_STATUS: Record<string, Record<string, number>> = {
  documentos: { a_solicitar: 0, solicitados: 0, recebidos_parcialmente: 0, completos: 1, documentos_conferidos: 2, certidoes_emitidas: 2, certidao_positiva_em_analise: 1, aprovado_pelo_juridico: 2 },
  contrato: {
    certidoes_a_emitir: 0, certidoes_do_contrato_emitidas: 0, certidao_positiva_do_contrato_em_analise: 0, em_redacao: 1, aguardando_aprovacao: 1, devolvido_para_ajuste: 1,
    aprovado: 3, em_revisao_pelas_partes: 3, de_acordo_das_partes: 4, aguardando_assinatura: 4, assinado: 5, certificado_enviado: 6,
  },
  sinal: { aguardando_pagamento: 0, pago: 1 },
  financiamento: {
    credito_aprovado: 0, documentacao_do_comprador: 0, simulacao: 0, analise_de_credito: 0, credito_reprovado: 0, avaliacao_vistoria_agendada: 0,
    avaliacao_laudo_emitido: 0, analise_juridica: 0, contrato_banco_em_confeccao: 0, contrato_banco_enviado_ao_banco: 0, contrato_banco_em_analise: 0,
    contrato_banco_aprovado: 1, assinatura_banco_agendada: 1, contrato_banco_assinado: 2, itbi_guia_emitida: 2, itbi_aguardando_pagamento: 2, itbi_vencido: 2, itbi_pago: 3, assinado: 3,
  },
  escritura: {
    documentos_da_escritura: 0, minuta_com_escrevente: 1, itbi_guia_emitida: 1, itbi_aguardando_pagamento: 1, itbi_vencido: 1, itbi_pago: 1, data_agendada: 1, escritura_assinada: 2,
    escritura_devolvida: 2, compradores_avisados_da_escritura: 3,
  },
  registro: {
    registro_a_protocolar: 0, registro_protocolado: 1, registro_em_exigencia: 1, registro_emolumentos_pagos: 1, registro_concluido: 2, registro_retirado: 3,
    compradores_avisados_do_registro: 4, registro_com_o_banco: 4,
  },
  encerramento: {
    pagamento_aguardando_liberacao: 0, contrato_devolvido_ao_banco: 0, vendedor_pago: 1, chaves_agendadas: 1, chaves_entregues: 2, nota_fiscal_a_emitir: 2, nota_fiscal_emitida: 2, encerramento_concluido: 3,
  },
};

/** The tasks of a stage with their state: a finished stage has them all done, one not started none; in progress, the first `feitas` are done and the next is the one now. */
export function tarefasDaEtapa(trilha: string, estado: "concluida" | "em_andamento" | "nao_iniciada", subetapa: string | null | undefined): TarefaVista[] {
  const lista = TAREFAS[trilha] ?? [];
  const feitas = estado === "concluida" ? lista.length : estado === "nao_iniciada" ? 0 : Math.min(FEITAS_POR_STATUS[trilha]?.[subetapa ?? ""] ?? 0, lista.length);
  return lista.map((rotulo, k) => ({ rotulo, estado: k < feitas ? "feita" : estado === "em_andamento" && k === feitas ? "agora" : "depois" }));
}
