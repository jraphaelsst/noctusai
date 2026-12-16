/**
 * Nav -> front (frente) tagging (one-agentic-ops ADR §A). ONE table maps every gated page key
 * (`status_pagina` key == nav `route`) to the front that owns it; `tagFrentes` stamps `frente` onto
 * the composed nav items so the seed layout's `filterNavByFronts` can hide them (modo `aplicar` only).
 * A page absent from the table carries no `frente` and is always visible (Dashboard, Meta ...).
 * Exact keys win over prefixes.
 */
import type { NavGroupWithRoute } from "@noctusai/lib";

const EXACT: Record<string, string> = {
  // leads_followup
  leads: "leads_followup", funil: "leads_followup", contatos: "leads_followup", clientes: "leads_followup",
  clientes_revisao: "leads_followup", julia_leads: "leads_followup", julia_reengajamento: "leads_followup",
  // agenda
  agendamentos: "agenda", julia_visitas: "agenda",
  // central_demandas
  monitor: "central_demandas", atendimento_blocos: "central_demandas", supervisao: "central_demandas",
  julia_painel: "central_demandas", julia_conversas: "central_demandas", julia_perguntas: "central_demandas",
  julia_equipe_whatsapp: "central_demandas", conversas_administrativo: "central_demandas",
  // publicacao_imoveis
  imoveis: "publicacao_imoveis", condominios: "publicacao_imoveis", julia_captacao: "publicacao_imoveis",
  chaveiro: "publicacao_imoveis", parceiros: "publicacao_imoveis",
  // manutencao_carteira
  julia_proprietarios: "manutencao_carteira",
  // permutas
  permutas: "permutas",
  // campanhas
  campanhas: "campanhas", portal_roi: "campanhas", julia_disparos: "campanhas", julia_envio: "campanhas",
  julia_modelos: "campanhas", julia_notificacoes: "campanhas",
  // redes_sociais
  youtube: "redes_sociais", simec: "redes_sociais", julia_avaliacoes: "redes_sociais", conversas_marketing: "redes_sociais",
  // juridico
  processos_venda: "juridico", guia_documentos: "juridico", certidoes: "juridico", matriculas: "juridico",
  agentes_financeiros: "juridico", testemunhas: "juridico", favorecidos: "juridico", financeiro: "juridico",
  julia_credito: "juridico", conversas_juridico: "juridico",
  // sistemas_controle
  configuracoes: "sistemas_controle", equipe: "sistemas_controle", imobiliarias: "sistemas_controle",
  custos: "sistemas_controle", marcas: "sistemas_controle", n8n: "sistemas_controle",
  julia_configuracoes: "sistemas_controle", julia_agente: "sistemas_controle", julia_conhecimento: "sistemas_controle",
  julia_protecao: "sistemas_controle", julia_opt_outs: "sistemas_controle", julia_equipes: "sistemas_controle",
  julia_relatorios: "sistemas_controle",
};

const PREFIX: Array<[string, string]> = [
  ["email_", "campanhas"],
  ["media-creation", "redes_sociais"],
  ["imobshotai", "publicacao_imoveis"],
  ["edicao-fotos", "publicacao_imoveis"],
];

export function frenteOfRoute(route: string): string | undefined {
  if (route in EXACT) return EXACT[route];
  return PREFIX.find(([p]) => route.startsWith(p))?.[1];
}

export function tagFrentes(groups: NavGroupWithRoute[]): NavGroupWithRoute[] {
  const walk = (g: NavGroupWithRoute): NavGroupWithRoute => ({
    ...g,
    items: g.items.map((i) => {
      const frente = frenteOfRoute(i.route);
      return frente ? { ...i, frente } : i;
    }),
    ...(g.groups ? { groups: g.groups.map(walk) } : {}),
  });
  return groups.map(walk);
}
