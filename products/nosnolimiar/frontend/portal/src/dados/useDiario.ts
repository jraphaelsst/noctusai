import { useQuery, useQueryClient } from "@tanstack/react-query";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { useApi } from "../infra/dependencias";
import { sessoesChaves } from "./useSessoes";
import type { Registro, RegistroInput } from "./tipos";

export const diarioChaves = {
  all: ["portal", "diario"] as const,
  lista: () => [...diarioChaves.all, "lista"] as const,
  detalhes: () => [...diarioChaves.all, "detalhe"] as const,
  detalhe: (id: string) => [...diarioChaves.detalhes(), id] as const,
};

export function useRegistros() {
  const api = useApi();
  return useQuery({ queryKey: diarioChaves.lista(), queryFn: () => api.get<Registro[]>("/diary") });
}

export function useRegistro(id: string, ativo = true) {
  const api = useApi();
  const consultas = useQueryClient();
  return useQuery({
    queryKey: diarioChaves.detalhe(id),
    queryFn: () => api.get<Registro>(`/diary/${encodeURIComponent(id)}`),
    enabled: ativo,
    placeholderData: () => consultas.getQueryData<Registro[]>(diarioChaves.lista())?.find((r) => r.id === id),
  });
}

const naLista = { queryKey: diarioChaves.lista(), commit: (lista: Registro[] | undefined, r: Registro) => listOps.replace(lista, r.id, r, "prepend") };
const noDetalhe = (id: string) => ({ queryKey: diarioChaves.detalhe(id), commit: (_antes: unknown, r: Registro) => r });

/** `id: null` creates the draft; afterwards every save patches it. On a concluded entry the server keeps it private. */
export function useGuardarRegistro() {
  const api = useApi();
  const consultas = useQueryClient();
  return useCacheWriteMutation<Registro, { id: string | null; campos: RegistroInput }>({
    mutationFn: ({ id, campos }) =>
      id ? api.patch<Registro>(`/diary/${encodeURIComponent(id)}`, campos) : api.post<Registro>("/diary", campos),
    targets: ({ id }) => (id ? [naLista, noDetalhe(id)] : [naLista]),
    onSuccess: (registro, { id }) => {
      if (!id) consultas.setQueryData(diarioChaves.detalhe(registro.id), registro);
    },
  });
}

/** Lets Mônica read it: a draft becomes an entry, or the private changes of an entry become its text. */
export function useConcluirRegistro() {
  const api = useApi();
  return useCacheWriteMutation<Registro, string>({
    mutationFn: (id) => api.post<Registro>(`/diary/${encodeURIComponent(id)}/conclude`),
    targets: (id) => [naLista, noDetalhe(id)],
    invalidate: [sessoesChaves.all],
  });
}

/** Drops the private changes of a concluded entry; what Mônica reads stays as it was. */
export function useDescartarMudancas() {
  const api = useApi();
  return useCacheWriteMutation<Registro, string>({
    mutationFn: (id) => api.apagar<Registro>(`/diary/${encodeURIComponent(id)}/pending`),
    targets: (id) => [naLista, noDetalhe(id)],
  });
}

export function useApagarRegistro() {
  const api = useApi();
  const consultas = useQueryClient();
  return useCacheWriteMutation<void, string>({
    mutationFn: (id) => api.apagar<void>(`/diary/${encodeURIComponent(id)}`),
    // Removed when the server confirms, not before: a delete that failed must not look done.
    targets: [{ queryKey: diarioChaves.lista(), commit: (lista: Registro[] | undefined, _r, id) => listOps.remove(lista, id) }],
    invalidate: [sessoesChaves.all],
    onSuccess: (_r, id) => consultas.removeQueries({ queryKey: diarioChaves.detalhe(id) }),
  });
}
