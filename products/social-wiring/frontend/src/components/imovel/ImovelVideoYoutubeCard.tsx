/**
 * ImovelVideoYoutubeCard — the imóvel's HORIZONTAL YouTube video (never a
 * Short), owned by us and mirrored into Vista (`VideoDestaque` + the `Video`
 * relation, with the old link noted in Vista's internal observations).
 *
 * Shows the current link, where it came from, when it was set and whether it
 * reached Vista (enviado / falhou with Vista's reason / pendente). Edit (PUT)
 * and "Reenviar ao Vista" go through `useCacheWriteMutation`: the card shows
 * the server's answer the moment it lands; a refusal is drawn under the
 * action that caused it; a typed link says it is unsaved.
 */
import { type ReactNode, useState } from "react";
import { ExternalLink, Loader2, Pencil, RefreshCw, Video } from "lucide-react";

import { QueryErrorState, UnsavedChangesNotice, useUnsavedChanges } from "@noctusai/lib/components";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  type ImovelVideoYoutube,
  type VistaDesfecho,
  useImovelVideoYoutube,
  useImovelVideoYoutubeMutations,
} from "@/hooks/useImovelVideoYoutube";

const ORIGEM: Record<ImovelVideoYoutube["origem"], string> = {
  julia: "Publicado pela Julia",
  manual: "Definido manualmente",
  vista: "Importado do Vista",
};

const VISTA: Record<VistaDesfecho["status"], { rotulo: string; tom: "default" | "secondary" | "destructive" | "outline" }> = {
  enviado: { rotulo: "Enviado ao Vista", tom: "default" },
  falhou_transitorio: { rotulo: "Vista indisponível — nova tentativa agendada", tom: "secondary" },
  falhou_permanente: { rotulo: "Não chegou ao Vista", tom: "destructive" },
  nao_aplicavel: { rotulo: "Vista não se aplica", tom: "outline" },
  pendente: { rotulo: "Envio ao Vista pendente", tom: "secondary" },
};

function dataHora(iso: string | null | undefined): string {
  return iso ? new Date(iso).toLocaleString("pt-BR") : "";
}

function FormularioVideo({
  codigo,
  atual,
  onFim,
}: {
  codigo: string;
  atual: string;
  onFim: () => void;
}) {
  const { definir } = useImovelVideoYoutubeMutations(codigo);
  const [link, setLink] = useState(atual);
  const [motivo, setMotivo] = useState("");
  const { dirty } = useUnsavedChanges({ link, motivo }, { link: atual, motivo: "" });

  return (
    <form
      className="space-y-2"
      data-testid="imovel-video-form"
      onSubmit={(e) => {
        e.preventDefault();
        if (!link.trim()) return;
        definir.mutate(
          { youtube: link.trim(), ...(motivo.trim() ? { motivo: motivo.trim() } : {}) },
          { onSuccess: onFim },
        );
      }}
    >
      <Input
        value={link}
        onChange={(e) => setLink(e.target.value)}
        maxLength={500}
        placeholder="https://www.youtube.com/watch?v=…"
        aria-label="Link do vídeo do YouTube"
        disabled={definir.isPending}
        data-testid="imovel-video-link"
      />
      <Input
        value={motivo}
        onChange={(e) => setMotivo(e.target.value)}
        maxLength={300}
        placeholder="Motivo (vai para o histórico e para as observações do Vista)"
        aria-label="Motivo da alteração"
        disabled={definir.isPending}
        data-testid="imovel-video-motivo"
      />
      <p className="text-xs text-muted-foreground">
        Só o vídeo horizontal do imóvel. Links de Shorts são recusados.
      </p>
      {definir.error && (
        <p className="text-sm text-destructive" role="alert" data-testid="imovel-video-erro">
          {definir.error.message}
        </p>
      )}
      <UnsavedChangesNotice dirty={dirty} data-testid="imovel-video-nao-salvo" />
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={definir.isPending || !link.trim()} data-testid="imovel-video-salvar">
          {definir.isPending && <Loader2 className="mr-1 h-3.5 w-3.5 animate-spin" />}
          Salvar
        </Button>
        <Button
          type="button"
          size="sm"
          variant="ghost"
          disabled={definir.isPending}
          onClick={() => {
            definir.reset();
            onFim();
          }}
        >
          Cancelar
        </Button>
      </div>
    </form>
  );
}

function EstadoVista({ codigo, video }: { codigo: string; video: ImovelVideoYoutube }) {
  const { reenviar } = useImovelVideoYoutubeMutations(codigo);
  const vista = video.vista ?? { status: "pendente" as const, detalhe: null };
  const meta = VISTA[vista.status];
  const podeReenviar = vista.status !== "enviado" && vista.status !== "nao_aplicavel";

  return (
    <div className="space-y-2" data-testid="imovel-video-vista">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={meta.tom} data-testid="imovel-video-vista-status" data-status={vista.status}>
          {meta.rotulo}
        </Badge>
        {vista.em && <span className="text-xs text-muted-foreground">{dataHora(vista.em)}</span>}
      </div>
      {vista.detalhe && (
        <p
          className={vista.status === "falhou_permanente" ? "text-sm text-destructive" : "text-sm text-muted-foreground"}
          data-testid="imovel-video-vista-detalhe"
        >
          {vista.detalhe}
        </p>
      )}
      {podeReenviar && (
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={reenviar.isPending}
          onClick={() => reenviar.mutate()}
          data-testid="imovel-video-reenviar"
        >
          {reenviar.isPending ? (
            <Loader2 className="mr-1 h-3.5 w-3.5 animate-spin" />
          ) : (
            <RefreshCw className="mr-1 h-3.5 w-3.5" />
          )}
          Reenviar ao Vista
        </Button>
      )}
      {reenviar.error && (
        <p className="text-sm text-destructive" role="alert" data-testid="imovel-video-reenviar-erro">
          {reenviar.error.message}
        </p>
      )}
    </div>
  );
}

export function ImovelVideoYoutubeCard({ codigo }: { codigo: string }) {
  const query = useImovelVideoYoutube(codigo);
  const [editando, setEditando] = useState(false);
  const video = query.data ?? null;

  let corpo: ReactNode;
  if (query.isPending && query.data === undefined) {
    corpo = (
      <div data-testid="imovel-video-skeleton">
        <Skeleton className="h-10 w-full" />
      </div>
    );
  } else if (query.isError && query.data === undefined) {
    corpo = (
      <QueryErrorState
        query={query}
        variant="inline"
        title="Não foi possível carregar o vídeo do imóvel."
        data-testid="imovel-video-erro-carga"
      />
    );
  } else if (editando) {
    corpo = <FormularioVideo codigo={codigo} atual={video?.youtube_url ?? ""} onFim={() => setEditando(false)} />;
  } else if (!video) {
    corpo = (
      <div className="space-y-2">
        <p className="text-sm text-muted-foreground" data-testid="imovel-video-vazio">
          Nenhum vídeo horizontal definido para este imóvel.
        </p>
        <Button type="button" size="sm" variant="outline" onClick={() => setEditando(true)} data-testid="imovel-video-definir">
          Definir vídeo
        </Button>
      </div>
    );
  } else {
    corpo = (
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0 space-y-1">
            <a
              href={video.youtube_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 break-all text-sm font-medium text-primary hover:underline"
              data-testid="imovel-video-link-atual"
            >
              {video.youtube_url}
              <ExternalLink className="h-3.5 w-3.5 shrink-0" />
            </a>
            <p className="text-xs text-muted-foreground" data-testid="imovel-video-origem">
              {[ORIGEM[video.origem], dataHora(video.atualizado_em ?? video.criado_em)].filter(Boolean).join(" · ")}
            </p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            aria-label="Editar vídeo"
            onClick={() => setEditando(true)}
            data-testid="imovel-video-editar"
          >
            <Pencil className="h-3.5 w-3.5" />
          </Button>
        </div>
        <EstadoVista codigo={codigo} video={video} />
      </div>
    );
  }

  return (
    <Card data-testid="imovel-video-youtube">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <Video className="h-4 w-4" />
          Vídeo do YouTube
        </CardTitle>
      </CardHeader>
      <CardContent>{corpo}</CardContent>
    </Card>
  );
}
