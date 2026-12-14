/** The wire seam of the leads table + reports. Screens call the hooks, hooks call THIS, tests swap it (`setPlanilhaApi`). */
import { api } from "@/lib/api";
import type {
  Cadastro, ConfigRelatorios, ConfiguracaoRelatorios, CorpoLinha, Formato, ItemCadastro, LinhaLead, ListaCadastro, ListaRelatorios, Opcoes, PaginaTabela,
  ParamsTabela, PedidoRelatorio, Relatorio,
} from "./types";

export const TAMANHO_PAGINA = 50;

export interface PlanilhaApi {
  tabela(p: ParamsTabela): Promise<PaginaTabela>;
  opcoes(): Promise<Opcoes>;
  criar(corpo: CorpoLinha): Promise<LinhaLead>;
  editar(id: string, corpo: CorpoLinha): Promise<LinhaLead>;
  relatorios(limite: number): Promise<ListaRelatorios>;
  relatorio(id: string): Promise<Relatorio>;
  gerar(pedido: PedidoRelatorio): Promise<Relatorio>;
  exportar(id: string, formato: Formato): Promise<Blob>;
  configuracao(): Promise<ConfiguracaoRelatorios>;
  salvarConfiguracao(mudancas: Partial<ConfigRelatorios>): Promise<ConfiguracaoRelatorios>;
  cadastro(qual: Cadastro): Promise<ListaCadastro>;
  criarItem(qual: Cadastro, nome: string): Promise<ItemCadastro>;
  editarItem(qual: Cadastro, id: string, mudancas: { nome?: string; ativo?: boolean }): Promise<ItemCadastro>;
  criarApelido(qual: Cadastro, texto: string, itemId: string): Promise<{ item: ItemCadastro; leads: number }>;
  tirarApelido(qual: Cadastro, apelidoId: string): Promise<ItemCadastro>;
}

const BASE = "/api/leads";

/** The query of the table: the period keys of the chosen view, then only the filters that are on. */
export function consultaDaTabela(p: ParamsTabela): string {
  const q = new URLSearchParams({ visao: p.visao });
  if (p.visao === "livre") { q.set("de", p.de); q.set("ate", p.ate); } else q.set("ref", p.ref);
  const filtros: [string, string][] = [["origem_id", p.canal], ["atendente_id", p.atendente], ["corretor_id", p.corretor], ["transacao", p.transacao],
    ["temperatura", p.temperatura], ["imovel", p.imovel.trim()], ["q", p.q.trim()]];
  for (const [k, v] of filtros) if (v) q.set(k, v);
  q.set("page", String(p.page));
  q.set("page_size", String(TAMANHO_PAGINA));
  return q.toString();
}

type Env<T> = { data: T };
export class HttpPlanilhaApi implements PlanilhaApi {
  // the collection keeps its slash: the BFF registers `/api/leads/{path}` and an empty path is the table
  tabela = (p: ParamsTabela) => api.get<PaginaTabela>(`${BASE}/?${consultaDaTabela(p)}`);
  opcoes = async () => (await api.get<Env<Opcoes>>(`${BASE}/opcoes`)).data;
  criar = async (corpo: CorpoLinha) => (await api.post<Env<LinhaLead>>(`${BASE}/`, corpo)).data;
  editar = async (id: string, corpo: CorpoLinha) => (await api.patch<Env<LinhaLead>>(`${BASE}/${id}`, corpo)).data;
  relatorios = (limite: number) => api.get<ListaRelatorios>(`${BASE}/relatorios?limit=${limite}`);
  relatorio = async (id: string) => (await api.get<Env<Relatorio>>(`${BASE}/relatorios/${id}`)).data;
  gerar = async (pedido: PedidoRelatorio) => (await api.post<Env<Relatorio>>(`${BASE}/relatorios`, pedido)).data;
  exportar = (id: string, formato: Formato) => api.download(`${BASE}/relatorios/${id}/exportar?formato=${formato}`);
  configuracao = () => api.get<ConfiguracaoRelatorios>(`${BASE}/relatorios/configuracao`);
  salvarConfiguracao = (mudancas: Partial<ConfigRelatorios>) => api.put<ConfiguracaoRelatorios>(`${BASE}/relatorios/configuracao`, mudancas);
  cadastro = (qual: Cadastro) => api.get<ListaCadastro>(`${BASE}/${qual}`);
  criarItem = async (qual: Cadastro, nome: string) => (await api.post<Env<ItemCadastro>>(`${BASE}/${qual}`, { nome })).data;
  editarItem = async (qual: Cadastro, id: string, mudancas: { nome?: string; ativo?: boolean }) => (await api.patch<Env<ItemCadastro>>(`${BASE}/${qual}/${id}`, mudancas)).data;
  criarApelido = async (qual: Cadastro, texto: string, itemId: string) => {
    const r = await api.post<Env<ItemCadastro> & { leads_ligados: number }>(`${BASE}/${qual}/apelidos`, { texto, item_id: itemId });
    return { item: r.data, leads: r.leads_ligados };
  };
  tirarApelido = async (qual: Cadastro, apelidoId: string) => (await api.delete<Env<ItemCadastro>>(`${BASE}/${qual}/apelidos/${apelidoId}`)).data;
}

let current: PlanilhaApi | null = null;
export const getPlanilhaApi = (): PlanilhaApi => (current ??= new HttpPlanilhaApi());
/** Test seam: swap the adapter; `null` restores the real one. */
export const setPlanilhaApi = (next: PlanilhaApi | null): void => { current = next; };
