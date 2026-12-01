/**
 * The chat DOCK: the app-wide host of the floating WhatsApp windows (mounted once, around the product layout).
 * `useWhatsAppChatDock().abrir(contato, frente?)` opens (or focuses) the window for that person; up to
 * `MAX_JANELAS` stay open side by side (the oldest closes), each minimizable. One realtime stream per CONNECTION
 * in use is mounted here -- never one per window -- so every open window and every cache stays live.
 */
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { useWhatsAppRealtime } from "@/hooks/useWhatsAppChats";
import type { Frente, WhatsAppContato } from "./api";
import { WhatsAppChatFloatingWindow } from "./WhatsAppChatFloatingWindow";

export const MAX_JANELAS = 3;

interface Janela {
  chave: string;
  contato: WhatsAppContato;
  frente: Frente | null;
  minimizada: boolean;
  /** the connection the window resolved to (reported by the window once its conversation opens) */
  connectionId: string | null;
}

export interface WhatsAppChatDockApi {
  abrir: (contato: WhatsAppContato, frente?: Frente | null) => void;
  fechar: (contato: Pick<WhatsAppContato, "tipo" | "id">) => void;
}

const DockContext = createContext<WhatsAppChatDockApi | null>(null);

/** The dock API. Outside a `WhatsAppChatDockProvider` it throws: a button with nowhere to open is a wiring bug. */
export function useWhatsAppChatDock(): WhatsAppChatDockApi {
  const ctx = useContext(DockContext);
  if (!ctx) throw new Error("useWhatsAppChatDock: monte <WhatsAppChatDockProvider> em volta do layout do produto");
  return ctx;
}

const chaveDe = (c: Pick<WhatsAppContato, "tipo" | "id">) => `${c.tipo}:${c.id}`;

function RealtimeDaConexao({ connectionId }: { connectionId: string }) {
  useWhatsAppRealtime(connectionId);
  return null;
}

/** One SSE stream per distinct connection the open windows resolved to. */
function Streams({ janelas }: { janelas: Janela[] }) {
  const conns = new Set(janelas.map((j) => j.connectionId).filter((c): c is string => !!c));
  return (
    <>
      {[...conns].map((id) => <RealtimeDaConexao key={id} connectionId={id} />)}
    </>
  );
}

export function WhatsAppChatDockProvider({ children }: { children: ReactNode }) {
  const [janelas, setJanelas] = useState<Janela[]>([]);

  const abrir = useCallback((contato: WhatsAppContato, frente?: Frente | null) => {
    const chave = chaveDe(contato);
    setJanelas((atual) => {
      const resto = atual.filter((j) => j.chave !== chave);
      const antes = atual.find((j) => j.chave === chave);
      const nova: Janela = { chave, contato, frente: frente ?? null, minimizada: false, connectionId: antes?.connectionId ?? null };
      return [...resto, nova].slice(-MAX_JANELAS);
    });
  }, []);
  const fechar = useCallback((c: Pick<WhatsAppContato, "tipo" | "id">) => {
    const chave = chaveDe(c);
    setJanelas((atual) => atual.filter((j) => j.chave !== chave));
  }, []);
  const alternar = useCallback((chave: string) => {
    setJanelas((atual) => atual.map((j) => (j.chave === chave ? { ...j, minimizada: !j.minimizada } : j)));
  }, []);

  const conexao = useCallback((chave: string, connectionId: string | null) => {
    setJanelas((atual) =>
      atual.some((j) => j.chave === chave && j.connectionId !== connectionId)
        ? atual.map((j) => (j.chave === chave ? { ...j, connectionId } : j))
        : atual,
    );
  }, []);

  const api = useMemo(() => ({ abrir, fechar }), [abrir, fechar]);

  return (
    <DockContext.Provider value={api}>
      {children}
      {janelas.length > 0 && (
        <div className="pointer-events-none fixed bottom-0 right-4 z-50 flex items-end gap-3" data-testid="wa-dock">
          <Streams janelas={janelas} />
          {janelas.map((j) => (
            <WhatsAppChatFloatingWindow
              key={j.chave}
              contato={j.contato}
              frente={j.frente}
              minimizada={j.minimizada}
              onMinimizar={() => alternar(j.chave)}
              onFechar={() => fechar(j.contato)}
              onConexao={(id) => conexao(j.chave, id)}
            />
          ))}
        </div>
      )}
    </DockContext.Provider>
  );
}
