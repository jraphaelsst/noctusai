/** An imóvel the agency has but does not show on its public site (`exibir_no_site === false`). `null` = Vista never said: no badge. */
import { EyeOff } from "lucide-react";

import { Badge } from "@/components/ui/badge";

export default function NaoPublicadoBadge() {
  return (
    <Badge variant="outline" className="gap-1 text-[10px]" data-testid="imovel-nao-publicado-badge">
      <EyeOff className="h-3 w-3" />
      Não publicado no site
    </Badge>
  );
}
