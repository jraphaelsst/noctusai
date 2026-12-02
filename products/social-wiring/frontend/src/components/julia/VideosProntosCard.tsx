/**
 * Julia › Configurações — "Vídeos Prontos (YouTube)": the org's on/off switch, the WhatsApp group Julia reads and the
 * privacy of the uploads (`useJuliaVideosProntos`; owner 2026-11-28 "add the switch").
 *
 * Every control saves at once (no hidden draft). Before the first save the picker PRESELECTS the group named like
 * "Vídeos Prontos" and says so ("ainda não salvo"); turning the switch on saves that group. A refusal (403 / 422) is
 * shown under the card and toasted — never silent. Writes are org admin (server-enforced; `useIsOrgAdmin` is UX only).
 */
import { useState } from "react";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";

import { Youtube } from "@noctusai/lib/brand-icons";

import { Badge, Card, ErrorState, Select, Switch, useIsOrgAdmin } from "@noctusai/lib/design-system";

import { UploadJobProgress } from "@/components/upload/UploadJobProgress";

import { mensagemErroJulia } from "@/hooks/useJuliaAgente";
import {
  useSalvarVideosProntosConfig,
  useVideosProntosConfig,
  useVideosProntosUltima,
  type StatusSubmissao,
  type UltimaSubmissao,
  type PrivacidadeVideo,
  type VideosProntosConfig,
  type VideosProntosConfigIn,
} from "@/hooks/useJuliaVideosProntos";

const ROTULO_PRIVACIDADE: Record<PrivacidadeVideo, string> = {
  public: "Público",
  unlisted: "Não listado",
  private: "Privado",
};

const sep = "|";
const valorGrupo = (connectionId: string, chatId: string) => `${connectionId}${sep}${chatId}`;

/** The group the card shows: the saved one, else the suggestion, else the first group. */
function grupoAtual(d: VideosProntosConfig): { connection_id: string; chat_id: string } | null {
  if (d.config) return { connection_id: d.config.connection_id, chat_id: d.config.chat_id };
  return d.grupo_sugerido ?? (d.grupos[0] ? { connection_id: d.grupos[0].connection_id, chat_id: d.grupos[0].chat_id } : null);
}

function Corpo({ dados, isAdmin }: { dados: VideosProntosConfig; isAdmin: boolean }) {
  const salvar = useSalvarVideosProntosConfig();
  const [erro, setErro] = useState<string | null>(null);
  const [escolhaLocal, setEscolhaLocal] = useState<string | null>(null);
  const [privacidadeLocal, setPrivacidadeLocal] = useState<PrivacidadeVideo | null>(null);

  const salvo = dados.config;
  const grupoBase = grupoAtual(dados);
  const valorSelecionado = escolhaLocal ?? (grupoBase ? valorGrupo(grupoBase.connection_id, grupoBase.chat_id) : "");
  const privacidade: PrivacidadeVideo = privacidadeLocal ?? salvo?.privacy_status ?? "public";
  const ativo = salvo?.ativo ?? false;
  const variasLinhas = dados.conexoes.length > 1;
  const rotuloLinha = (id: string) => dados.conexoes.find((c) => c.id === id)?.label ?? "";
  const desabilitado = !isAdmin || salvar.isPending;

  function enviar(parcial: Partial<VideosProntosConfigIn>, sucesso: string) {
    const [connection_id, chat_id] = valorSelecionado.split(sep);
    const body: VideosProntosConfigIn = { connection_id, chat_id, privacy_status: privacidade, ativo, ...parcial };
    if (!body.connection_id || !body.chat_id) {
      setErro("Escolha o grupo do WhatsApp antes.");
      return;
    }
    setErro(null);
    salvar.mutate(body, {
      onSuccess: () => {
        setEscolhaLocal(null);
        setPrivacidadeLocal(null);
        toast.success(sucesso);
      },
      onError: (e) => {
        const msg = mensagemErroJulia(e, "Não foi possível salvar a configuração dos Vídeos Prontos.");
        setErro(msg);
        toast.error(msg);
        // A saved config rolls back to the server's values (the cache write is undone); never show the refused choice.
        if (salvo) {
          setEscolhaLocal(null);
          setPrivacidadeLocal(null);
        }
      },
    });
  }

  function trocarGrupo(valor: string) {
    setEscolhaLocal(valor);
    // Not configured yet: the choice waits for the switch (shown as "ainda não salvo"). Configured: save at once.
    if (salvo) {
      const [connection_id, chat_id] = valor.split(sep);
      enviar({ connection_id, chat_id }, "Grupo dos Vídeos Prontos atualizado");
    }
  }

  function trocarPrivacidade(valor: PrivacidadeVideo) {
    setPrivacidadeLocal(valor);
    if (salvo) enviar({ privacy_status: valor }, "Privacidade atualizada");
  }

  const semGrupos = dados.grupos.length === 0;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <label htmlFor="vp-ativo" className="text-sm font-medium">
          Julia publica os vídeos do grupo no YouTube
          <span className={`ml-2 text-xs ${ativo ? "text-success" : "text-muted-foreground"}`} data-testid="vp-estado">
            {ativo ? "Ativo" : "Desativado"}
          </span>
        </label>
        <div className="flex items-center gap-2">
          {salvar.isPending && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" aria-label="Salvando" />}
          <Switch
            id="vp-ativo"
            checked={ativo}
            disabled={desabilitado || (semGrupos && !ativo)}
            onCheckedChange={(v) => enviar({ ativo: v }, v ? "Vídeos Prontos ativado" : "Vídeos Prontos desativado")}
          />
        </div>
      </div>

      {semGrupos ? (
        <p className="text-sm text-muted-foreground" data-testid="vp-sem-grupos">
          Nenhum grupo do WhatsApp encontrado nas linhas desta empresa. Coloque a linha da Julia no grupo "Vídeos
          Prontos" e envie uma mensagem nele; o grupo aparece aqui.
        </p>
      ) : (
        <div className="space-y-1">
          <label htmlFor="vp-grupo" className="text-sm font-medium">Grupo do WhatsApp</label>
          <Select
            id="vp-grupo"
            data-testid="vp-grupo"
            value={valorSelecionado}
            disabled={desabilitado}
            onChange={(e) => trocarGrupo(e.target.value)}
          >
            {dados.grupos.map((g) => (
              <option key={valorGrupo(g.connection_id, g.chat_id)} value={valorGrupo(g.connection_id, g.chat_id)}>
                {variasLinhas ? `${g.title} (${rotuloLinha(g.connection_id)})` : g.title}
              </option>
            ))}
          </Select>
          {!salvo && (
            <p className="text-xs text-muted-foreground" data-testid="vp-nao-salvo">
              Ainda não salvo: ligue a chave para ativar com este grupo e esta privacidade.
            </p>
          )}
        </div>
      )}

      <div className="space-y-1">
        <label htmlFor="vp-privacidade" className="text-sm font-medium">Privacidade dos vídeos no YouTube</label>
        <Select
          id="vp-privacidade"
          data-testid="vp-privacidade"
          value={privacidade}
          disabled={desabilitado}
          onChange={(e) => trocarPrivacidade(e.target.value as PrivacidadeVideo)}
        >
          {dados.privacidades.map((p) => (
            <option key={p} value={p}>{ROTULO_PRIVACIDADE[p] ?? p}</option>
          ))}
        </Select>
      </div>

      {erro && (
        <p role="alert" className="text-sm text-destructive" data-testid="vp-erro">{erro}</p>
      )}
      {!isAdmin && (
        <p className="text-xs text-muted-foreground">Somente owner ou admin da organização pode alterar.</p>
      )}
    </div>
  );
}

const ROTULO_SUBMISSAO: Record<StatusSubmissao, string> = {
  aguardando: "Aguardando",
  incompleto: "Incompleto",
  processando: "Enviando",
  concluido: "Concluído",
  parcial: "Parcial",
  falhou: "Falhou",
  no_videos_found: "Pasta sem vídeos",
  ja_publicado: "Já publicado",
};

function varianteSubmissao(s: StatusSubmissao): "default" | "destructive" | "muted" | "outline" {
  if (s === "falhou" || s === "parcial" || s === "incompleto") return "destructive";
  if (s === "concluido" || s === "ja_publicado") return "default";
  return "muted";
}

function UltimoEnvio({ ultima }: { ultima: UltimaSubmissao }) {
  const { submissao, videos } = ultima;
  return (
    <div className="space-y-3 border-t pt-4" data-testid="vp-ultimo-envio">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-medium">
          Último envio{submissao.codigo ? ` · ${submissao.codigo}` : ""}
        </span>
        <Badge variant={varianteSubmissao(submissao.status)} data-testid="vp-ultimo-status">
          {ROTULO_SUBMISSAO[submissao.status] ?? submissao.status}
        </Badge>
      </div>
      {submissao.erro && <p className="text-xs text-destructive">{submissao.erro}</p>}
      {videos.length === 0 ? (
        submissao.status === "processando" || submissao.status === "aguardando" ? (
          <p className="text-xs text-muted-foreground">Lendo a pasta do Drive...</p>
        ) : null
      ) : (
        <ul className="space-y-3">
          {videos.map((v) => (
            <li key={v.id} className="space-y-1" data-testid="vp-video">
              <p className="truncate text-xs text-muted-foreground">
                {v.file_name ?? v.title ?? "vídeo"}
                {v.target_format === "shorts" ? " · Shorts" : ""}
              </p>
              <UploadJobProgress job={v} />
              {v.status === "failed" && v.error_message && (
                <p className="text-xs text-destructive">{v.error_message}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function UltimoEnvioSecao() {
  const ultima = useVideosProntosUltima();
  if (ultima.isPending) return null; // the config above already shows the card is loading
  if (ultima.isError) {
    return <ErrorState message="Não foi possível carregar o último envio. Recarregue a página." />;
  }
  return ultima.data ? <UltimoEnvio ultima={ultima.data} /> : null;
}

export function VideosProntosCard() {
  const isAdmin = useIsOrgAdmin();
  const { data, isPending, isError } = useVideosProntosConfig();
  return (
    <Card className="max-w-2xl space-y-3 p-6" data-testid="videos-prontos-card">
      <div className="space-y-1">
        <h3 className="flex items-center gap-2 text-base font-semibold">
          <Youtube className="h-4 w-4" /> Vídeos Prontos (YouTube)
        </h3>
        <p className="text-sm text-muted-foreground">
          A Julia lê, no grupo, o código do imóvel e o link da pasta do Drive e sobe todos os vídeos da pasta no YouTube.
          Os avisos de sucesso vão para o dono; o grupo só recebe mensagem quando há algum problema.
        </p>
      </div>
      {isPending ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground" data-testid="vp-carregando">
          <Loader2 className="h-4 w-4 animate-spin" /> Carregando configuração...
        </div>
      ) : isError || !data ? (
        <ErrorState message="Não foi possível carregar a configuração dos Vídeos Prontos. Recarregue a página." />
      ) : (
        <>
          <Corpo dados={data} isAdmin={isAdmin} />
          <UltimoEnvioSecao />
        </>
      )}
    </Card>
  );
}
