import { useState } from "react";

import { FunilConversao } from "./FunilConversao";
import { ValorAssistente } from "./ValorAssistente";

/** Painel › the Valor card and the conversion funnel, sharing ONE period selector (the card's). */
export function ValorEFunil() {
  const [dias, setDias] = useState<number>(30);
  return (
    <div className="space-y-6">
      <ValorAssistente dias={dias} onDias={setDias} />
      <FunilConversao dias={dias} />
    </div>
  );
}
