/** One label for "who is this person to Julia": name plus the WhatsApp they set in noc, so an admin can tell the numbers apart. */
import { formatarTelefone } from "@/hooks/useJuliaEquipeWhatsapp";

export interface CandidatoDestino {
  id: string;
  nome: string | null;
  /** E.164 from noc, or null when the person has no WhatsApp registered. */
  telefone: string | null;
  org_role?: string;
}

export function rotuloCandidato(c: Pick<CandidatoDestino, "nome" | "telefone">, fallbackNome = "Sem nome"): string {
  const nome = c.nome?.trim() || fallbackNome;
  return c.telefone ? `${nome} — ${formatarTelefone(c.telefone.replace(/\D/g, ""))}` : `${nome} — sem WhatsApp no noc`;
}
