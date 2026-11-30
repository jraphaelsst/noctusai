/**
 * `<WhatsAppButton contact={{ tipo, id, nome, telefone }} />` -- the small WhatsApp icon next to a lead / cliente /
 * corretor (lists, detail modals, agenda guests). A click opens the floating chat window with that person (history +
 * composer, inside the platform). Without a phone it renders disabled and says why.
 *
 *   tipo      "lead" | "cliente" | "corretor"   -- decides the default frente (lead -> leads_followup, else central_demandas)
 *   id        the subject's own id (lead / cliente / corretor row id)
 *   nome      shown in the window header (optional)
 *   telefone  any spelling; the server canonicalizes to E.164 and refuses an invalid number (optional -> disabled)
 *   frente    the AREA the button lives in, when it is not the subject's default (e.g. "juridico" on a Processo de Venda)
 *
 * Needs `<WhatsAppChatDockProvider>` above it (mounted once around the SW layout). Clicks never bubble: safe inside a
 * clickable table row or card.
 */
import type { MouseEvent } from "react";
import { MessageCircle } from "lucide-react";
import { cn } from "@noctusai/lib";
import type { Frente, WhatsAppContato } from "./api";
import { useWhatsAppChatDock } from "./WhatsAppChatDock";

export interface WhatsAppButtonProps {
  contact: WhatsAppContato;
  frente?: Frente | null;
  size?: "sm" | "md";
  className?: string;
}

export function WhatsAppButton({ contact, frente, size = "sm", className }: WhatsAppButtonProps) {
  const dock = useWhatsAppChatDock();
  const semTelefone = !contact.telefone || !contact.telefone.replace(/\D/g, "");
  const nome = contact.nome || "contato";
  const titulo = semTelefone ? `Sem telefone cadastrado para ${nome}` : `Conversar com ${nome} no WhatsApp`;
  return (
    <button
      type="button"
      title={titulo}
      aria-label={titulo}
      disabled={semTelefone}
      data-testid="whatsapp-button"
      onClick={(e: MouseEvent) => {
        e.stopPropagation();
        e.preventDefault();
        dock.abrir(contact, frente);
      }}
      className={cn(
        "inline-flex flex-shrink-0 items-center justify-center rounded-full text-emerald-600 transition-colors",
        "hover:bg-emerald-50 disabled:cursor-not-allowed disabled:text-muted-foreground disabled:opacity-50",
        size === "sm" ? "h-6 w-6" : "h-8 w-8",
        className,
      )}
    >
      <MessageCircle className={size === "sm" ? "h-3.5 w-3.5" : "h-4 w-4"} />
    </button>
  );
}

export default WhatsAppButton;
