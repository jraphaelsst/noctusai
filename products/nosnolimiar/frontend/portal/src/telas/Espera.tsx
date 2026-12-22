import { useMe } from "../dados/useMe";
import { Moldura } from "../componentes/moldura";
import { RecusaDe, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { espera } from "../textos/pendentes";
import flores from "../assets/imagens/arranjo.webp";

/** The clinic still has to confirm the account is hers. Shows nothing about her record: the server sends nothing. */
export default function Espera() {
  useTituloDaPagina(espera.pagina);
  const me = useMe({ vigiar: true });
  return (
    <Moldura sair>
      <div className="pilha centro">
        <img src={flores} alt="" width={520} height={395} className="figura" />
        <Titulo>{espera.titulo}</Titulo>
        <p>{espera.texto}</p>
        <p>{espera.oQueFazer}</p>
        <button type="button" className="botao" disabled={me.isFetching} onClick={() => void me.refetch()}>
          {me.isFetching ? espera.conferindo : espera.conferir}
        </button>
        <p role="status">{me.isFetching || me.isError ? "" : espera.ainda}</p>
        <RecusaDe erro={me.error} />
      </div>
    </Moldura>
  );
}
