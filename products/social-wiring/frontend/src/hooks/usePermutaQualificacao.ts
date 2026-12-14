/**
 * Qualificação de permutas — perguntar a cada proprietário o que aceita em troca (migration 416).
 *
 *   GET  /api/permuta-qualificacao/fila            quem ainda falta qualificar (mais matches destravados primeiro)
 *   GET  /api/permuta-qualificacao/ativos/{id}     a ficha do imóvel (gaveta): dono, tentativas, pode contatar?
 *   POST .../ativos/{id}/iniciar | nao-contatar    abre a qualificação | "não contatar" em um clique
 *   POST .../{qualificacaoId}/tentativas | respostas | concluir
 *
 * O operador é dado (humano hoje, agente depois) — nada aqui presume quem está perguntando.
 * Toda escrita coloca no cache o que já sabe (fila + ficha); o que o servidor deriva é revalidado em segundo plano.
 */
import { useQuery } from "@tanstack/react-query";
import { api } from "@noctusai/seed/infra";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";

// ─── Tipos ──────────────────────────────────────────────────────────────────

export type Resultado =
  | "qualificado"
  | "parcial"
  | "sem_resposta"
  | "nao_aceita_mais_permuta"
  | "nao_contatar";

export const RESULTADO_LABELS: Record<Resultado, string> = {
  qualificado: "Qualificado",
  parcial: "Parcial",
  sem_resposta: "Sem resposta",
  nao_aceita_mais_permuta: "Não aceita mais permuta",
  nao_contatar: "Não contatar",
};

export type OperadorTipo = "humano" | "agente";
export type Canal = "whatsapp" | "ligacao" | "email" | "outro";

export interface FilaItem {
  ativo_id: string;
  codigo: string | null;
  titulo: string | null;
  endereco: string | null;
  valor: number | null;
  proprietario_nome: string | null;
  proprietario_telefone: string | null;
  matches_potenciais: number;
  qualificacao_id: string | null;
  ultimo_resultado: Resultado | null;
  created_at: string | null;
}

export interface Qualificacao {
  id: string;
  operador_tipo: OperadorTipo;
  operador_nome: string;
  status: "aberta" | "concluida";
  resultado: Resultado | null;
  criterios: Criterios;
  created_at: string;
  concluida_at: string | null;
}

export type EventoNome =
  | "qualificacao_iniciada"
  | "tentativa_registrada"
  | "resposta_registrada"
  | "criterios_registrados"
  | "qualificacao_concluida";

export interface Evento {
  id: string;
  qualificacao_id: string;
  evento: EventoNome;
  payload: Record<string, unknown>;
  operador_tipo: OperadorTipo;
  operador_nome: string;
  quando: string;
}

export interface Criterios {
  tipos_aceitos?: string[] | null;
  regioes?: string[] | null;
  faixa_preco_min?: number | null;
  faixa_preco_max?: number | null;
  percentual_max?: number | null;
  aceita_completar_diferenca?: boolean | null;
  limite_complemento?: number | null;
  quartos_min?: number | null;
  vagas_min?: number | null;
  condominio?: string | null;
  aceita_na_planta?: boolean | null;
  outros_bens?: string | null;
}

export interface Ficha {
  ativo: FilaItem & {
    observacoes: string | null;
    regiao_preferida: string[] | null;
    faixa_preco_min: number | null;
    faixa_preco_max: number | null;
    percentual_max: number | null;
    aceita_completar_diferenca: boolean | null;
    limite_complemento: number | null;
    criterios_origem: Record<string, "corretor" | "ia">;
    criterios_a_qualificar: boolean;
  };
  interesses: { id: string; tipo: string; tipo_imovel: string | null }[];
  qualificacao_atual: Qualificacao | null;
  qualificacoes: Qualificacao[];
  eventos: Evento[];
  contato: { pode: boolean; motivo: string | null };
}

// ─── Chaves ─────────────────────────────────────────────────────────────────

const BASE = "/api/permuta-qualificacao";
const RAIZ = ["sw", "permuta-qualificacao"] as const;
const FILA_KEY = [...RAIZ, "fila"] as const;
const FICHA_KEY = (ativoId: string) => [...RAIZ, "ficha", ativoId] as const;
/** O registro de permutas lê observações e interesses que uma resposta muda. */
const PERMUTAS_KEY = ["sw", "permutas"] as const;

// ─── Consultas ──────────────────────────────────────────────────────────────

export function useFilaQualificacao() {
  return useQuery({
    queryKey: FILA_KEY,
    queryFn: async () => (await api.get<{ items: FilaItem[]; total: number }>(`${BASE}/fila`)).items ?? [],
    placeholderData: (prev) => prev,
  });
}

export function useFichaQualificacao(ativoId: string | null) {
  return useQuery({
    queryKey: FICHA_KEY(ativoId ?? ""),
    queryFn: () => api.get<Ficha>(`${BASE}/ativos/${ativoId}`),
    enabled: !!ativoId,
  });
}

// ─── Escritas ───────────────────────────────────────────────────────────────

const agora = () => new Date().toISOString();

function novoEvento(f: Ficha | undefined, id: string, evento: EventoNome, payload: Record<string, unknown>): Evento | null {
  const q = f?.qualificacao_atual;
  if (!f || !q) return null;
  return {
    id,
    qualificacao_id: q.id,
    evento,
    payload,
    operador_tipo: q.operador_tipo,
    operador_nome: q.operador_nome,
    quando: agora(),
  };
}

export function useIniciarQualificacao() {
  return useCacheWriteMutation<
    { qualificacao_id: string },
    { ativoId: string; operador_tipo?: OperadorTipo; operador_nome?: string }
  >({
    mutationFn: ({ ativoId, ...corpo }) =>
      api.post<{ qualificacao_id: string }>(`${BASE}/ativos/${ativoId}/iniciar`, corpo),
    targets: ({ ativoId, operador_tipo, operador_nome }) => [
      {
        queryKey: FILA_KEY,
        commit: (old: FilaItem[] | undefined, saved) =>
          listOps.patch(old, ativoId, { qualificacao_id: saved.qualificacao_id }, "ativo_id"),
      },
      {
        queryKey: FICHA_KEY(ativoId),
        // O nome do operador é o que o servidor resolve; a revalidação em segundo plano o confirma.
        commit: (old: Ficha | undefined, saved) =>
          old && {
            ...old,
            qualificacao_atual: {
              id: saved.qualificacao_id,
              operador_tipo: operador_tipo ?? "humano",
              operador_nome: operador_nome ?? "",
              status: "aberta",
              resultado: null,
              criterios: {},
              created_at: agora(),
              concluida_at: null,
            },
          },
      },
    ],
  });
}

export interface TentativaInput {
  ativoId: string;
  qualificacaoId: string;
  toque: number;
  canal: Canal;
  enviada_em?: string;
}

export function useRegistrarTentativa() {
  return useCacheWriteMutation<{ evento_id: string }, TentativaInput>({
    mutationFn: ({ qualificacaoId, ativoId: _a, ...corpo }) =>
      api.post<{ evento_id: string }>(`${BASE}/${qualificacaoId}/tentativas`, corpo),
    targets: ({ ativoId, toque, canal, enviada_em }) => [
      {
        queryKey: FICHA_KEY(ativoId),
        commit: (old: Ficha | undefined, saved) => {
          const ev = novoEvento(old, saved.evento_id, "tentativa_registrada", {
            toque,
            canal,
            enviada_em: enviada_em ?? agora(),
          });
          return old && ev ? { ...old, eventos: [...old.eventos, ev] } : old;
        },
      },
    ],
  });
}

export interface RespostaInput {
  ativoId: string;
  qualificacaoId: string;
  texto?: string;
  criterios?: Criterios;
}

export function useRegistrarResposta() {
  return useCacheWriteMutation<{ evento_id: string }, RespostaInput>({
    mutationFn: ({ qualificacaoId, ativoId: _a, ...corpo }) =>
      api.post<{ evento_id: string }>(`${BASE}/${qualificacaoId}/respostas`, corpo),
    targets: ({ ativoId, texto, criterios }) => [
      {
        queryKey: FICHA_KEY(ativoId),
        // As palavras do dono e os critérios viram eventos; a observação com prefixo datado é montada
        // pelo servidor — a revalidação em segundo plano traz o texto final.
        commit: (old: Ficha | undefined, saved) => {
          if (!old) return old;
          const eventos = [...old.eventos];
          const t = texto?.trim();
          if (t) {
            const e = novoEvento(old, `${saved.evento_id}:r`, "resposta_registrada", { texto: t });
            if (e) eventos.push(e);
          }
          if (criterios && Object.keys(criterios).length > 0) {
            const e = novoEvento(old, saved.evento_id, "criterios_registrados", criterios as Record<string, unknown>);
            if (e) eventos.push(e);
          }
          const q = old.qualificacao_atual;
          return {
            ...old,
            eventos,
            qualificacao_atual: q ? { ...q, criterios: { ...q.criterios, ...(criterios ?? {}) } } : q,
          };
        },
      },
    ],
    invalidate: [PERMUTAS_KEY],
  });
}

const SAI_DA_FILA: Resultado[] = ["qualificado", "nao_aceita_mais_permuta", "nao_contatar"];

export function useConcluirQualificacao() {
  return useCacheWriteMutation<
    { qualificacao_id: string; resultado: Resultado },
    { ativoId: string; qualificacaoId: string; resultado: Resultado; motivo?: string }
  >({
    mutationFn: ({ qualificacaoId, ativoId: _a, ...corpo }) =>
      api.post<{ qualificacao_id: string; resultado: Resultado }>(`${BASE}/${qualificacaoId}/concluir`, corpo),
    targets: ({ ativoId, resultado }) => [
      {
        queryKey: FILA_KEY,
        commit: (old: FilaItem[] | undefined) =>
          SAI_DA_FILA.includes(resultado)
            ? listOps.remove(old, ativoId, "ativo_id")
            : listOps.patch(old, ativoId, { qualificacao_id: null, ultimo_resultado: resultado }, "ativo_id"),
      },
      {
        queryKey: FICHA_KEY(ativoId),
        commit: (old: Ficha | undefined) =>
          old && {
            ...old,
            qualificacao_atual: null,
            qualificacoes: old.qualificacoes.map((q) =>
              q.id === old.qualificacao_atual?.id
                ? { ...q, status: "concluida" as const, resultado, concluida_at: agora() }
                : q,
            ),
            contato: resultado === "nao_contatar" ? { pode: false, motivo: "marcado como não contatar" } : old.contato,
          },
      },
    ],
    invalidate: [PERMUTAS_KEY],
  });
}

export function useNaoContatar() {
  return useCacheWriteMutation<
    { qualificacao_id: string; resultado: Resultado },
    { ativoId: string; motivo?: string }
  >({
    mutationFn: ({ ativoId, ...corpo }) =>
      api.post<{ qualificacao_id: string; resultado: Resultado }>(`${BASE}/ativos/${ativoId}/nao-contatar`, corpo),
    targets: ({ ativoId, motivo }) => [
      {
        // Sai da fila no mesmo instante: o servidor fecha a qualificação e marca o dono na mesma transação.
        queryKey: FILA_KEY,
        optimistic: (old: FilaItem[] | undefined) => listOps.remove(old, ativoId, "ativo_id"),
      },
      {
        queryKey: FICHA_KEY(ativoId),
        commit: (old: Ficha | undefined) =>
          old && {
            ...old,
            qualificacao_atual: null,
            contato: { pode: false, motivo: motivo?.trim() || "marcado como não contatar" },
          },
      },
    ],
    invalidate: [PERMUTAS_KEY],
  });
}
