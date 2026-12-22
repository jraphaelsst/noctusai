import { useEntrarComGoogle, useGoogleDisponivel } from "../dados/useAcesso";
import { acesso } from "../textos/pendentes";
import { Recusa } from "./basicos";

/** Renders nothing while Google is off for this site. */
export function BotaoGoogle({ voltarPara, antes }: { voltarPara: "/convite" | "/entrar"; antes?: () => void }) {
  const disponivel = useGoogleDisponivel();
  const entrar = useEntrarComGoogle(voltarPara);
  if (!disponivel) return null;
  return (
    <div className="pilha">
      <button
        type="button"
        className="botao botao--contorno"
        disabled={entrar.isPending}
        onClick={() => {
          antes?.();
          entrar.mutate();
        }}
      >
        {acesso.google}
      </button>
      {entrar.isError && <Recusa>{acesso.googleCancelado}</Recusa>}
      <p className="ou"><span>{acesso.ou}</span></p>
    </div>
  );
}
