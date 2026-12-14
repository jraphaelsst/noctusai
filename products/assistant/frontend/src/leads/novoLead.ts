/**
 * "Novo lead": adding a lead by hand (contract `pre-venda-CONTRACT.md` section 5a). Its OWN seam and hooks file: the module's shared
 * `api.ts` / `hooks.ts` are not touched. The sources come from the server (`GET /origens`), never from this file. The answer carries the
 * whole case, so the board shows the new lead at once (written into the case and into every cached list it belongs to); a person who
 * already has an open case comes back as a re-entry that points to the EXISTING case.
 */
import { useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { api } from "@/lib/api";
import { newKey } from "../processos/api";
import { useKeyFor, withSignals, type WithSignals } from "../processos/hooks";
import { leadKeys } from "./hooks";
import { acoesDaLinha } from "./linhas";
import type { CasoLead, EuLead, ItemLead, ListaLeads, ParamsLista } from "./types";

export interface OrigemLead { slug: string; label: string; categoria: string | null; /** Portals and Meta: shown first. */ destaque: boolean }
export interface NovoLeadCorpo {
  nome: string; telefone: string; origem: string; imovel_codigo?: string; corretor_id?: string;
  /** When the lead REALLY arrived (instant with offset), only for a lead typed in late; omitted = now. */
  chegou_em?: string;
}
export interface ResultadoNovoLead {
  caso_id: string;
  lead_id: string;
  cliente_id: string;
  /** The person already had an open case: no second one was opened; `caso_id` is the EXISTING case. */
  reentrada: boolean;
  situacao: string;
  origem: { slug: string; label: string };
  caso: CasoLead;
}

export interface NovoLeadApi {
  origens(): Promise<OrigemLead[]>;
  criar(corpo: NovoLeadCorpo, key: string): Promise<ResultadoNovoLead>;
}

const BASE = "/api/pre-venda";
export class HttpNovoLeadApi implements NovoLeadApi {
  origens = async () => (await api.get<{ data: OrigemLead[] }>(`${BASE}/origens`)).data;
  criar = async (corpo: NovoLeadCorpo, key: string) =>
    (await api.post<{ data: ResultadoNovoLead }>(`${BASE}/leads`, corpo, { headers: { "Idempotency-Key": key } })).data;
}

let current: NovoLeadApi | null = null;
export const getNovoLeadApi = (): NovoLeadApi => (current ??= new HttpNovoLeadApi());
/** Test seam: swap the adapter; `null` restores the real one. */
export const setNovoLeadApi = (next: NovoLeadApi | null): void => { current = next; };

export const origensKey = () => [...leadKeys.all, "origens"] as const;

/** Who may add a lead by hand (UX only; the server decides): the owner and the two working roles. */
export const podeCriarLead = (eu: EuLead | undefined): boolean => !!eu && eu.ativo && eu.papeis.some((p) => p === "dono" || p === "coordenacao" || p === "gerencia");

export function useOrigensLead(enabled = true): WithSignals<OrigemLead[]> {
  return withSignals<OrigemLead[]>(useQuery<OrigemLead[], Error>({
    queryKey: origensKey(), queryFn: () => getNovoLeadApi().origens(), enabled, staleTime: 10 * 60_000, meta: { suppressErrorToast: true }, refetchOnWindowFocus: false,
  }));
}

/** The row of a list for a case body (the same fields the server puts on a list item). */
export const itemDoCaso = (c: CasoLead): ItemLead => ({
  id: c.id, cliente: { nome: c.cliente.nome }, imovel: c.imovel, situacao: c.situacao, rotulo: c.rotulo, tarefa: c.tarefa, corretor: c.corretor, volta_em: c.volta_em,
  atrasado_dias: c.atrasado_dias, visitas: c.visitas, entrou_em: c.entrou_em, encerramento: c.encerramento, acoes: acoesDaLinha(c),
});

const ehParams = (k: QueryKey): ParamsLista | null => (k.length >= 3 && k[1] === "list" && typeof k[2] === "object" && k[2] ? (k[2] as ParamsLista) : null);
/** `novo` is a task of the coordination (and of the owner and the admin): who sees it in "Minhas tarefas". */
const PAPEIS_DA_COORDENACAO = new Set(["dono", "admin", "coordenacao"]);

/**
 * Writes the answer where the screen reads it: the case, and every cached list (the row where it belongs: the "todos" board, and "Minhas
 * tarefas" for whoever picks the broker; the counts everywhere). A re-entry only refreshes the row that already exists. The settle
 * refetch converges the order and the rest; the screen is already right.
 */
export function useCriarLead() {
  const qc = useQueryClient();
  const keyFor = useKeyFor();
  const mutation = useCacheWriteMutation<ResultadoNovoLead, { corpo: NovoLeadCorpo; key: string }>({
    mutationFn: ({ corpo, key }) => getNovoLeadApi().criar(corpo, key),
    targets: [{
      queryKey: leadKeys.lists(), match: "prefix",
      commit: (old: ListaLeads | undefined, r, _v, _c, key) => {
        const p = key ? ehParams(key) : null;
        if (!old || !p) return old;
        const item = itemDoCaso(r.caso);
        if (old.itens.some((i) => i.id === item.id)) return { ...old, itens: listOps.update(old.itens, item.id, (row) => ({ ...row, ...item })) };
        if (r.reentrada) return old;
        const eu = qc.getQueryData<EuLead>(leadKeys.eu());
        const tarefa = item.tarefa !== null && !!eu?.papeis.some((x) => PAPEIS_DA_COORDENACAO.has(x));
        const abas = { ...old.contagens.abas, todos: old.contagens.abas.todos + 1, tarefas: old.contagens.abas.tarefas + (tarefa ? 1 : 0) };
        const situacoes = { ...old.contagens.situacoes, [item.situacao]: (old.contagens.situacoes[item.situacao] ?? 0) + 1 };
        const cabe = (p.aba === "todos" || (p.aba === "tarefas" && tarefa)) && !p.q.trim() && (!p.situacao || p.situacao === item.situacao) && (!p.corretor || p.corretor === item.corretor?.id);
        return { ...old, itens: cabe ? [item, ...old.itens] : old.itens, contagens: { abas, situacoes } };
      },
    }],
    invalidate: [leadKeys.numeros()],
    onSuccess: (r) => { qc.setQueryData(leadKeys.caso(r.caso_id), r.caso); },
  });
  return {
    isPending: mutation.isPending,
    /** One key per distinct body: a second tap on the same form replays the first answer, a changed form is a new lead. */
    enviar: (corpo: NovoLeadCorpo, opts: { onSuccess?: (r: ResultadoNovoLead) => void; onError?: (e: unknown) => void } = {}) =>
      mutation.mutate({ corpo, key: keyFor(corpo) ?? newKey() }, { onSuccess: opts.onSuccess, onError: opts.onError }),
  };
}
