/**
 * Julia › Configurações › "Vídeos Prontos (YouTube)" — the org's on/off switch + group + privacy.
 *
 *   GET /api/julia/videos-prontos/config   org member: {configurado, config|null, conexoes, grupos, grupo_sugerido, privacidades}
 *   PUT /api/julia/videos-prontos/config   org admin:  {connection_id, chat_id, privacy_status, ativo} → the same shape
 *
 * The PUT answers the whole GET shape, so the mutation WRITES it into the cache (optimistic first, the server's answer
 * on success, rollback on error) — never invalidate-only. Loading reads `isPending` / `data`, never `isLoading`.
 */
import { useQuery } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { api } from "@/lib/api";

export type PrivacidadeVideo = "public" | "unlisted" | "private";

export interface VideosProntosConfigRow {
  ativo: boolean;
  connection_id: string;
  chat_id: string;
  privacy_status: PrivacidadeVideo;
  updated_at: string | null;
}

export interface VideosProntosGrupo {
  connection_id: string;
  chat_id: string;
  title: string;
}

export interface VideosProntosConfig {
  configurado: boolean;
  config: VideosProntosConfigRow | null;
  conexoes: { id: string; label: string }[];
  grupos: VideosProntosGrupo[];
  grupo_sugerido: { connection_id: string; chat_id: string } | null;
  privacidades: PrivacidadeVideo[];
}

export interface VideosProntosConfigIn {
  connection_id: string;
  chat_id: string;
  privacy_status: PrivacidadeVideo;
  ativo: boolean;
}

export const juliaVideosProntosKeys = {
  all: ["sw", "julia", "videos-prontos"] as const,
  config: () => [...juliaVideosProntosKeys.all, "config"] as const,
};

const URL = "/api/julia/videos-prontos/config";

export function useVideosProntosConfig() {
  return useQuery({
    queryKey: juliaVideosProntosKeys.config(),
    queryFn: async () => (await api.get<{ data: VideosProntosConfig }>(URL)).data,
  });
}

export function useSalvarVideosProntosConfig() {
  return useCacheWriteMutation<VideosProntosConfig, VideosProntosConfigIn>({
    mutationFn: async (body) => (await api.put<{ data: VideosProntosConfig }>(URL, body)).data,
    targets: [
      {
        queryKey: juliaVideosProntosKeys.config(),
        // Exactly what the user sent; `updated_at` is the server's (commit).
        optimistic: (old: VideosProntosConfig | undefined, body) =>
          old && { ...old, configurado: true, config: { ...body, updated_at: old.config?.updated_at ?? null } },
        commit: (_old: VideosProntosConfig | undefined, result) => result,
      },
    ],
  });
}
