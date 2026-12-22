import { useMe } from "../dados/useMe";
import { Moldura } from "../componentes/moldura";
import { FalarComMonica, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { useSessao } from "../infra/sessao";
import { acesso, espera, semConvite } from "../textos/pendentes";

export default function SemConvite() {
  useTituloDaPagina(acesso.convite.pagina);
  const { email } = useSessao();
  // She may finish in the other tab where the invite is open: ask again when she looks at this one.
  const me = useMe({ vigiar: true });
  return (
    <Moldura sair>
      <div className="pilha">
        <Titulo>{semConvite.titulo}</Titulo>
        {email && <p className="quebra"><strong>{email}</strong></p>}
        <p>{semConvite.texto}</p>
        <button type="button" className="botao" disabled={me.isFetching} onClick={() => void me.refetch()}>
          {me.isFetching ? espera.conferindo : espera.conferir}
        </button>
        <FalarComMonica />
      </div>
    </Moldura>
  );
}
