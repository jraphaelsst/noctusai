import { Link } from "react-router-dom";
import { useRegistros } from "../dados/useDiario";
import { Atualizando, Carregando, Falha, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { CartaoRegistro } from "../componentes/registro";
import { comoUsar, diario as t, inicio } from "../textos/pendentes";

export default function Diario() {
  useTituloDaPagina(t.pagina);
  const registros = useRegistros();
  const lista = registros.data;
  return (
    <div className="pilha leitura">
      <Titulo>{t.titulo}</Titulo>
      <Link to="/diario/novo" className="botao">{inicio.escrever}</Link>
      <Atualizando ativo={registros.isFetching && !!lista} />
      {!lista ? (
        registros.isError ? <Falha erro={registros.error} aoTentar={() => void registros.refetch()} tentando={registros.isFetching} /> : <Carregando />
      ) : lista.length === 0 ? (
        <div className="cartao pilha pilha--curta">
          <h2 className="lead">{t.vazio.titulo}</h2>
          <p>{t.vazio.texto}</p>
        </div>
      ) : (
        <ul className="lista">
          {lista.map((r) => <li key={r.id}><CartaoRegistro registro={r} /></li>)}
        </ul>
      )}
      <details className="cartao">
        <summary>{comoUsar.titulo}</summary>
        <div className="pilha">
          <p>{comoUsar.introducao}</p>
          <ol className="passos-ajuda">
            {comoUsar.itens.map((i) => <li key={i.titulo}><strong>{i.titulo}</strong> {i.texto}</li>)}
          </ol>
        </div>
      </details>
    </div>
  );
}
