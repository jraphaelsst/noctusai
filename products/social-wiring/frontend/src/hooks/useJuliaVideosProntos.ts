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
import { jobPolling } from "@noctusai/lib";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { api } from "@/lib/api";
import { isUploadActive, type UploadProgressFields } from "@/lib/uploadProgress";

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
  ultima: () => [...juliaVideosProntosKeys.all, "ultima"] as const,
};

export type StatusSubmissao =
  | "aguardando"
  | "incompleto"
  | "processando"
  | "concluido"
  | "parcial"
  | "falhou"
  | "no_videos_found"
  | "ja_publicado";

export interface SubmissaoVideosProntos {
  id: string;
  codigo: string | null;
  status: StatusSubmissao;
  erro: string | null;
  tentativas_retry: number;
  created_at: string;
  updated_at: string;
}

export interface VideoDoLote extends UploadProgressFields {
  id: string;
  file_name: string | null;
  title?: string | null;
  target_format?: "youtube" | "shorts" | "unknown" | null;
  youtube_video_id?: string | null;
  error_message?: string | null;
}

export interface UltimaSubmissao {
  submissao: SubmissaoVideosProntos;
  videos: VideoDoLote[];
}

/** The latest submission is "in flight" while it waits / runs or any of its videos still moves. */
export function ultimaEmAndamento(d: UltimaSubmissao | null | undefined): boolean {
  if (!d) return false;
  if (d.submissao.status === "aguardando" || d.submissao.status === "processando") return true;
  return d.videos.some(isUploadActive);
}

export const ULTIMA_POLL_MS = 5000;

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

/** GET /api/julia/videos-prontos/ultima — the latest submission + per-video progress; polls only while active. */
export function useVideosProntosUltima() {
  return useQuery({
    queryKey: juliaVideosProntosKeys.ultima(),
    queryFn: async () => (await api.get<{ data: UltimaSubmissao | null }>("/api/julia/videos-prontos/ultima")).data,
    // poll-budget: 5s while the latest submission is aguardando/processando or a video moves (seed jobPolling:
    // 15s after 2 min, stops + says so at 30 min; hidden tab pauses); 1 call/tick; idle=0
    ...jobPolling(ultimaEmAndamento, ULTIMA_POLL_MS),
  });
}
