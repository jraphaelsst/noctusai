/** The tab keys of the Leads module: each is a static route (see App.tsx), so a lead id can never be mistaken for a tab. */
export const ABAS_LEADS = ["tarefas", "todos", "painel", "encerrados", "planilha", "relatorios"] as const;
export type AbaLeads = (typeof ABAS_LEADS)[number];
