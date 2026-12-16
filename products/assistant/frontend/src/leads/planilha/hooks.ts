/**
 * Data hooks of the leads table, its reports and the owner's settings. Reads carry the two loading signals (`showSkeleton` / `isRefreshing`,
 * never `isLoading`); every write puts the SERVER's answer into each cache entry it touches (a saved line into every cached page it belongs
 * to; a canal into the admin list AND the options of every form), then the counts settle in the background.
 */
import { useQuery, type QueryKey, type UseQueryOptions } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { withSignals, type WithSignals } from "@/processos/hooks";
import { leadKeys } from "../hooks";
import { getPlanilhaApi } from "./api";
import { aplicarNaPagina } from "./linhas";
import type {
  Cadastro, ConfigRelatorios, ConfiguracaoRelatorios, CorpoLinha, Formato, ItemCadastro, LinhaLead, ListaCadastro, ListaRelatorios, Opcao, Opcoes,
  PaginaTabela, ParamsTabela, PedidoRelatorio, Relatorio,
} from "./types";

export const planilhaKeys = {
  all: [...leadKeys.all, "planilha"] as const,
  tabelas: () => [...planilhaKeys.all, "tabela"] as const,
  tabela: (p: ParamsTabela) => [...planilhaKeys.tabelas(), p] as const,
  opcoes: () => [...planilhaKeys.all, "opcoes"] as const,
  relatorios: () => [...planilhaKeys.all, "relatorios"] as const,
  listaRelatorios: (limite: number) => [...planilhaKeys.relatorios(), limite] as const,
  relatorio: (id: string) => [...planilhaKeys.all, "relatorio", id] as const,
  configuracao: () => [...planilhaKeys.all, "configuracao"] as const,
  cadastro: (qual: Cadastro) => [...planilhaKeys.all, "cadastro", qual] as const,
};

const QUIET = { meta: { suppressErrorToast: true }, refetchOnWindowFocus: false } as const;
function useRead<T>(queryKey: QueryKey, queryFn: () => Promise<T>, o: { enabled?: boolean; staleTime?: number; keepPrevious?: boolean } = {}): WithSignals<T> {
  const options: UseQueryOptions<T, Error> = {
    queryKey, queryFn, enabled: o.enabled, staleTime: o.staleTime ?? 30_000, ...QUIET,
    ...(o.keepPrevious ? { placeholderData: ((prev: T | undefined) => prev) as UseQueryOptions<T, Error>["placeholderData"] } : {}),
  };
  return withSignals<T>(useQuery<T, Error>(options));
}

export const useTabela = (p: ParamsTabela, enabled = true) => useRead<PaginaTabela>(planilhaKeys.tabela(p), () => getPlanilhaApi().tabela(p), { enabled, staleTime: 15_000, keepPrevious: true });
export const useOpcoes = () => useRead<Opcoes>(planilhaKeys.opcoes(), () => getPlanilhaApi().opcoes(), { staleTime: 5 * 60_000 });
export const useRelatorios = (limite: number) => useRead<ListaRelatorios>(planilhaKeys.listaRelatorios(limite), () => getPlanilhaApi().relatorios(limite), { keepPrevious: true });
/** A report never changes once made; only its delivery history grows. */
export const useRelatorio = (id: string, enabled = true) => useRead<Relatorio>(planilhaKeys.relatorio(id), () => getPlanilhaApi().relatorio(id), { enabled });
export const useConfiguracaoRelatorios = () => useRead<ConfiguracaoRelatorios>(planilhaKeys.configuracao(), () => getPlanilhaApi().configuracao());
export const useCadastro = (qual: Cadastro) => useRead<ListaCadastro>(planilhaKeys.cadastro(qual), () => getPlanilhaApi().cadastro(qual));

/** Adds a line (no `id`) or changes one: the answer goes into every cached page it belongs to; the board of cases settles behind. */
export function useSalvarLinha() {
  return useCacheWriteMutation<LinhaLead, { id?: string; corpo: CorpoLinha }>({
    mutationFn: ({ id, corpo }) => (id ? getPlanilhaApi().editar(id, corpo) : getPlanilhaApi().criar(corpo)),
    targets: [{
      queryKey: planilhaKeys.tabelas(), match: "prefix",
      commit: (old: PaginaTabela | undefined, r: LinhaLead, _v: unknown, _c: unknown, key?: QueryKey) => aplicarNaPagina(old, key?.[3] as ParamsTabela | undefined, r),
    }],
    invalidate: [leadKeys.lists(), leadKeys.numeros()],
  });
}

/** "Gerar personalizado": the new report opens from the answer itself and heads the cached lists. */
export function useGerarRelatorio() {
  return useCacheWriteMutation<Relatorio, PedidoRelatorio>({
    mutationFn: (pedido) => getPlanilhaApi().gerar(pedido),
    targets: [{
      queryKey: planilhaKeys.relatorios(), match: "prefix",
      commit: (old: ListaRelatorios | undefined, r: Relatorio) => {
        if (!old || old.data.some((x) => x.id === r.id)) return old;
        const { payload: _p, eventos: _e, ...item } = r;
        return { ...old, data: [item, ...old.data], total: old.total + 1 };
      },
    }],
  });
}

/** The file of a report, as it came (the caller saves it). Nothing on the server changes, so there is no cache to write. */
export const baixarRelatorio = (id: string, formato: Formato): Promise<Blob> => getPlanilhaApi().exportar(id, formato);

export function useSalvarConfiguracaoRelatorios() {
  return useCacheWriteMutation<ConfiguracaoRelatorios, Partial<ConfigRelatorios>>({
    mutationFn: (mudancas) => getPlanilhaApi().salvarConfiguracao(mudancas),
    targets: [{ queryKey: planilhaKeys.configuracao(), commit: (_old: ConfiguracaoRelatorios | undefined, r: ConfiguracaoRelatorios) => r }],
  });
}


const trocar = <T extends { id: string }>(lista: T[], item: T): T[] => (lista.some((x) => x.id === item.id) ? lista.map((x) => (x.id === item.id ? item : x)) : [...lista, item]);

export type AcaoCadastro =
  | { acao: "criar"; nome: string }
  | { acao: "editar"; id: string; mudancas: { nome?: string; ativo?: boolean } }
  | { acao: "apelido"; texto: string; itemId: string }
  | { acao: "tirar_apelido"; apelidoId: string };

/** One write of the canais / atendentes list. The answer is the whole item: it goes into the list and into the options every form and filter reads; the leads a spelling linked change the table. */
export function useCadastroAcao(qual: Cadastro) {
  return useCacheWriteMutation<{ item: ItemCadastro; leads?: number }, AcaoCadastro>({
    mutationFn: async (v) => {
      const a = getPlanilhaApi();
      if (v.acao === "apelido") return a.criarApelido(qual, v.texto, v.itemId);
      if (v.acao === "tirar_apelido") return { item: await a.tirarApelido(qual, v.apelidoId) };
      return { item: v.acao === "criar" ? await a.criarItem(qual, v.nome) : await a.editarItem(qual, v.id, v.mudancas) };
    },
    targets: [
      {
        queryKey: planilhaKeys.cadastro(qual),
        commit: (old: ListaCadastro | undefined, r: { item: ItemCadastro }, v: AcaoCadastro) => old && {
          data: trocar(old.data, r.item),
          nao_reconhecidos: v.acao === "apelido" ? old.nao_reconhecidos.filter((x) => x.texto !== v.texto) : old.nao_reconhecidos,
        },
      },
      {
        queryKey: planilhaKeys.opcoes(),
        commit: (old: Opcoes | undefined, r: { item: ItemCadastro }) => {
          const opcao: Opcao = { id: r.item.id, label: r.item.nome, ativo: r.item.ativo };
          return old && { ...old, [qual]: trocar(old[qual], opcao) };
        },
      },
    ],
    invalidate: (v) => (v.acao === "criar" ? [] : [planilhaKeys.tabelas()]),
  });
}
