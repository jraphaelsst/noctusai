/** Julia › Agente — persistent banner: hand-off / conclusion reports were generated but nobody with a WhatsApp received them.
 *  It stays until the report destination has a WhatsApp (the destination query is the one the "Relatórios e alertas" card saves
 *  into, so setting the number clears it at once). Shown to org admins only. */
import { AlertTriangle } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useRelatorioDestino, useRelatoriosSemDestino } from "@/hooks/useJuliaRelatorioLead";

function irParaRelatorios() {
  document.querySelector('[data-testid="relatorios-card"]')?.scrollIntoView({ behavior: "smooth", block: "center" });
}

export function RelatoriosSemDestinoBanner({ isAdmin }: { isAdmin: boolean }) {
  return isAdmin ? <BannerAdmin /> : null; // both endpoints are org-admin only: a member never fires them
}

function BannerAdmin() {
  const q = useRelatoriosSemDestino();
  const destino = useRelatorioDestino();
  if (!q.data || q.data.total === 0) return null;
  if (destino.data?.telefone_resolvido) return null;
  const n = q.data.total;
  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-lg border border-destructive/40 bg-destructive/10 p-4 text-sm"
      data-testid="relatorios-sem-destino-banner"
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
      <div className="flex-1 space-y-1">
        <p className="font-medium" data-testid="relatorios-sem-destino-total">
          {n === 1 ? "1 relatório da Julia não foi entregue" : `${n} relatórios da Julia não foram entregues`}
        </p>
        <p className="text-muted-foreground">
          Ninguém com WhatsApp cadastrado está definido para receber os relatórios e alertas dos leads. Defina quem recebe em
          &quot;Relatórios e alertas&quot; (a pessoa precisa ter o WhatsApp cadastrado no noc).
        </p>
      </div>
      <Button variant="outline" size="sm" onClick={irParaRelatorios} data-testid="relatorios-sem-destino-ir">
        Definir destino
      </Button>
    </div>
  );
}
