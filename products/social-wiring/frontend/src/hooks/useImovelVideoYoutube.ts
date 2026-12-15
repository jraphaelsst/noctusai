/**
 * The imóvel's horizontal YouTube video — `/api/imoveis/{codigo}/video-youtube`
 * (`imovel_video_youtube_service`). Owned data that ALSO lives in Vista
 * (`VideoDestaque` + the `Video` relation): every write returns the Vista
 * outcome (`vista.status`), and the server's answer is written into the cache
 * (`useCacheWriteMutation` commit) — the card never shows a stale state.
 */
import { useQuery } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { api } from "@noctusai/seed/infra";

/** `pendente` = a video with no recorded Vista outcome yet (set before outcomes were recorded). */
export type VistaStatus = "enviado" | "falhou_transitorio" | "falhou_permanente" | "nao_aplicavel" | "pendente";

export interface VistaDesfecho {
  status: VistaStatus;
  detalhe: string | null;
  em?: string | null;
}

export interface ImovelVideoYoutube {
  codigo: string;
  youtube_video_id: string;
  youtube_url: string;
  origem: "julia" | "manual" | "vista";
  upload_job_id: string | null;
  definido_por: string | null;
  criado_em: string | null;
  atualizado_em: string | null;
  vista: VistaDesfecho | null;
}

export interface ResultadoReenvio {
  codigo: string;
  status: string;
  youtube_url: string | null;
  dry_run: boolean;
  vista: VistaDesfecho | null;
}

type Envelope<T> = { data: T };

export const VIDEO_YOUTUBE_KEY = (codigo: string) => ["imovel-video-youtube", codigo] as const;
const url = (codigo: string) => `/api/imoveis/${encodeURIComponent(codigo)}/video-youtube`;

export function useImovelVideoYoutube(codigo: string | null) {
  return useQuery({
    queryKey: VIDEO_YOUTUBE_KEY(codigo ?? "__none__"),
    queryFn: async () => (await api.get<Envelope<ImovelVideoYoutube | null>>(url(codigo as string)))?.data ?? null,
    enabled: !!codigo,
    placeholderData: (prev) => prev,
  });
}

export function useImovelVideoYoutubeMutations(codigo: string) {
  const key = VIDEO_YOUTUBE_KEY(codigo);

  const definir = useCacheWriteMutation<ImovelVideoYoutube, { youtube: string; motivo?: string }>({
    mutationFn: async (corpo) => (await api.put<Envelope<ImovelVideoYoutube>>(url(codigo), corpo)).data,
    targets: [{ queryKey: key, commit: (_old: ImovelVideoYoutube | null | undefined, salvo) => salvo }],
  });

  const reenviar = useCacheWriteMutation<ResultadoReenvio, void>({
    mutationFn: async () => (await api.post<Envelope<ResultadoReenvio>>(`${url(codigo)}/reenviar-vista`, {})).data,
    targets: [
      {
        queryKey: key,
        commit: (old: ImovelVideoYoutube | null | undefined, r) =>
          old && r.vista && r.youtube_url === old.youtube_url ? { ...old, vista: r.vista } : old,
      },
    ],
  });

  return { definir, reenviar };
}
