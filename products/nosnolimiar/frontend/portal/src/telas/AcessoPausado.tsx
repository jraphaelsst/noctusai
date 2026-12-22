import { useMe } from "../dados/useMe";
import { Moldura } from "../componentes/moldura";
import { FalarComMonica, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { acessoPausado as t, espera } from "../textos/pendentes";

/** The clinic paused this account (403 `CONTA_SUSPENSA`). */
export default function AcessoPausado() {
  useTituloDaPagina(t.pagina);
  const me = useMe({ vigiar: true });
  return (
    <Moldura sair>
      <div className="pilha">
        <Titulo>{t.titulo}</Titulo>
        <p>{t.texto}</p>
        <p>{t.oQueFazer}</p>
        <FalarComMonica />
        <button type="button" className="botao botao--texto" disabled={me.isFetching} onClick={() => void me.refetch()}>
          {me.isFetching ? espera.conferindo : espera.conferir}
        </button>
      </div>
    </Moldura>
  );
}
