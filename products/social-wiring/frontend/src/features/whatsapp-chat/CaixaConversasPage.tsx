/**
 * "Conversas — <área>": the INBOX of an area's WhatsApp line(s). Data-driven: every `whatsapp_linhas` row whose
 * frente is this area is a tab here (a new row = a new inbox, no code). A configured line shows its conversation list
 * + the same chat window (`WhatsAppChatWindow`, the connection's stored history, live over its stream).
 *
 * Not configured yet: the page says so, explains that messages sent from this area go out on the main SDR line
 * (fallback), and lists the conversations I started from this area on that line -- each reopens in the floating window.
 */
import { useMemo, useState } from "react";
import { Inbox, Loader2, MessageCircle } from "lucide-react";
import { WhatsAppChatWindow } from "@/components/WhatsAppChatWindow";
import { telefoneDoChat, useCaixa, type Caixa, type Frente, type LinhaConfig } from "./api";
import { useWhatsAppChatDock } from "./WhatsAppChatDock";
import { mensagemDeErro } from "./WhatsAppChatFloatingWindow";

const SAUDE: Record<LinhaConfig["saude"], string> = {
  working: "Conectada",
  indisponivel: "Desconectada",
  desconhecida: "Ainda não verificada",
};

function rotuloDaLinha(l: LinhaConfig): string {
  return l.rotulo || `${l.container}/${l.session}`;
}

function Fallback({ caixa, frente, area }: { caixa: Caixa; frente: Frente; area: string }) {
  const dock = useWhatsAppChatDock();
  const fb = caixa.fallback;
  const pendentes = caixa.linhas.filter((l) => !l.ativo || !l.connection_id);
  return (
    <div className="space-y-4" data-testid="caixa-fallback">
      <div className="rounded-lg border border-dashed bg-muted/30 p-4 text-sm">
        <p className="font-medium">A linha de WhatsApp de {area} ainda não está configurada.</p>
        <p className="mt-1 text-muted-foreground">
          Enquanto isso, as mensagens enviadas a partir desta área saem pela linha principal (SDR)
          {fb?.rotulo ? <> — <strong>{fb.rotulo}</strong></> : null}. Abaixo estão as conversas que você iniciou daqui.
        </p>
        {pendentes.length > 0 && (
          <p className="mt-1 text-xs text-muted-foreground">
            Linha cadastrada aguardando ativação: {pendentes.map(rotuloDaLinha).join(", ")}.
          </p>
        )}
      </div>
      {!fb?.connection_id ? (
        <p role="alert" className="text-sm text-destructive">
          A organização ainda não tem uma linha principal de WhatsApp disponível.
        </p>
      ) : fb.chats.length === 0 ? (
        <div className="flex flex-col items-center gap-2 py-10 text-sm text-muted-foreground" data-testid="caixa-vazia">
          <Inbox className="h-8 w-8 opacity-40" />
          Nenhuma conversa enviada desta área ainda.
        </div>
      ) : (
        <ul className="divide-y rounded-lg border">
          {fb.chats.map((c) => (
            <li key={c.chat_id}>
              <button
                type="button"
                className="flex w-full items-center gap-3 px-3 py-2 text-left hover:bg-muted/50"
                onClick={() =>
                  dock.abrir(
                    { tipo: c.contato_tipo, id: c.contato_ref, nome: c.title?.includes("@") ? null : c.title, telefone: telefoneDoChat(c.chat_id) },
                    frente,
                  )
                }
              >
                <MessageCircle className="h-4 w-4 flex-shrink-0 text-emerald-600" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium">{c.title?.replace(/@.*$/, "") || telefoneDoChat(c.chat_id)}</span>
                  <span className="block truncate text-xs text-muted-foreground">{c.last_message_preview || "—"}</span>
                </span>
                {c.last_message_at && (
                  <span className="flex-shrink-0 text-[11px] text-muted-foreground">
                    {new Date(c.last_message_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}
                  </span>
                )}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export interface CaixaConversasPageProps {
  frente: Frente;
  /** the area's name in the title ("Jurídico", "Administrativo", "Marketing") */
  area: string;
}

export function CaixaConversasPage({ frente, area }: CaixaConversasPageProps) {
  const caixa = useCaixa(frente);
  const emUso = useMemo(() => (caixa.data?.linhas ?? []).filter((l) => l.ativo && l.connection_id), [caixa.data]);
  const [escolhida, setEscolhida] = useState<string | null>(null);
  const linha = emUso.find((l) => l.id === escolhida) ?? emUso[0] ?? null;

  return (
    <div className="flex h-full flex-col gap-4 p-6">
      <header>
        <h1 className="text-xl font-semibold">Conversas — {area}</h1>
        <p className="text-sm text-muted-foreground">As conversas de WhatsApp da linha de {area}.</p>
      </header>
      {caixa.isPending ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground" data-testid="caixa-carregando">
          <Loader2 className="h-4 w-4 animate-spin" /> Carregando conversas...
        </div>
      ) : caixa.isError || !caixa.data ? (
        <div role="alert" className="space-y-2 text-sm">
          <p>{mensagemDeErro(caixa.error, "Não foi possível carregar as conversas.")}</p>
          <button type="button" className="rounded border px-2 py-1 text-xs" onClick={() => void caixa.refetch()}>
            Tentar novamente
          </button>
        </div>
      ) : !linha ? (
        <Fallback caixa={caixa.data} frente={frente} area={area} />
      ) : (
        <div className="flex min-h-0 flex-1 flex-col gap-2">
          {emUso.length > 1 && (
            <div role="tablist" className="flex gap-2">
              {emUso.map((l) => (
                <button
                  key={l.id}
                  type="button"
                  role="tab"
                  aria-selected={l.id === linha.id}
                  className={`rounded-full border px-3 py-1 text-xs ${l.id === linha.id ? "bg-primary text-primary-foreground" : ""}`}
                  onClick={() => setEscolhida(l.id)}
                >
                  {rotuloDaLinha(l)}
                </button>
              ))}
            </div>
          )}
          <p className="text-xs text-muted-foreground" data-testid="caixa-linha">
            Linha: <strong>{rotuloDaLinha(linha)}</strong> · {SAUDE[linha.saude]}
            {linha.saude === "indisponivel" && <> — enquanto isso, os envios saem pela linha principal (SDR)</>}
          </p>
          <div className="flex min-h-[480px] flex-1 overflow-hidden rounded-lg border">
            <WhatsAppChatWindow key={linha.connection_id!} connectionId={linha.connection_id!} />
          </div>
        </div>
      )}
    </div>
  );
}

