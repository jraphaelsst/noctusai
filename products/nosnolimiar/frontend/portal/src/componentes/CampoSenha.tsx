import { useState } from "react";
import { Campo } from "./basicos";
import { acesso } from "../textos/pendentes";

interface Props {
  rotulo: string;
  registro: object;
  erro?: string;
  ajuda?: string;
  nova?: boolean;
}

export function CampoSenha({ rotulo, registro, erro, ajuda, nova = false }: Props) {
  const [visivel, setVisivel] = useState(false);
  return (
    <div className="campo-senha">
      <Campo
        rotulo={rotulo}
        ajuda={ajuda}
        erro={erro}
        registro={registro}
        type={visivel ? "text" : "password"}
        autoComplete={nova ? "new-password" : "current-password"}
        autoCapitalize="none"
        spellCheck={false}
      />
      <button type="button" className="campo-senha__ver" onClick={() => setVisivel((v) => !v)}>
        {visivel ? acesso.campos.esconder : acesso.campos.mostrar}
      </button>
    </div>
  );
}
