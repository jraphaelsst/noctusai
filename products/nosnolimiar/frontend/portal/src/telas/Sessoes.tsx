import { Link } from "react-router-dom";
import { useRegistros } from "../dados/useDiario";
import { usePedidos } from "../dados/useRemarcacao";
import { useSessoes } from "../dados/useSessoes";
import type { Sessao } from "../dados/tipos";
import { diaLongo, hora, maiuscula } from "../infra/formatos";
import { Atualizando, Carregando, Falha, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { CartaoPedido } from "../componentes/CartaoPedido";
import { CartaoRegistro } from "../componentes/registro";
import { inicio, remarcar, sessoes as t } from "../textos/pendentes";

function RegistrosDaSessao({ sessao }: { sessao: Sessao }) {
  const registros = useRegistros();
  const dela = registros.data?.filter((r) => r.session_id === sessao.id && r.status === "concluida") ?? [];
  if (!registros.data) {
    return registros.isError ? <Falha erro={registros.error} aoTentar={() => void registros.refetch()} tentando={registros.isFetching} /> : <Carregando linhas={1} />;
  }
  return dela.length ? <ul className="lista">{dela.map((r) => <li key={r.id}><CartaoRegistro registro={r} /></li>)}</ul> : <p>{t.semRegistros}</p>;
}

function LinhaDaSessao({ sessao: s }: { sessao: Sessao }) {
  return (
    <>
      <p className="lead">{maiuscula(diaLongo(s.starts_at))}</p>
      <p>{hora(s.starts_at)} · {t.minutos(s.duration_min)}</p>
      <p className="etiquetas"><span className="etiqueta">{s.status_label}</span></p>
    </>
  );
}

export default function Sessoes() {
  useTituloDaPagina(t.pagina);
  const sessoes = useSessoes();
  const pedidos = usePedidos();
  const dado = sessoes.data;
  return (
    <div className="pilha leitura">
      <Titulo>{t.titulo}</Titulo>
      <Atualizando ativo={sessoes.isFetching && !!dado} />
      {!dado ? (
        sessoes.isError ? <Falha erro={sessoes.error} aoTentar={() => void sessoes.refetch()} tentando={sessoes.isFetching} /> : <Carregando linhas={4} />
      ) : (
        <>
          <h2 className="titulo-secao">{t.proxima}</h2>
          {dado.next ? (
            <div className="cartao pilha pilha--curta">
              <LinhaDaSessao sessao={dado.next} />
              <Link to={`/remarcar/${dado.next.id}`} className="botao botao--contorno botao--menor">
                {dado.next.open_request_id ? remarcar.verPedido : inicio.remarcar}
              </Link>
            </div>
          ) : (
            <p className="cartao">{inicio.semProxima}</p>
          )}
          <h2 className="titulo-secao">{t.passadas}</h2>
          {dado.past.length === 0 ? (
            <p className="cartao">{t.semPassadas}</p>
          ) : (
            <ul className="lista">
              {dado.past.map((s) => (
                <li key={s.id} className="cartao pilha pilha--curta">
                  <LinhaDaSessao sessao={s} />
                  {s.entries_count > 0 && (
                    <details>
                      <summary>{t.registros(s.entries_count)}</summary>
                      <RegistrosDaSessao sessao={s} />
                    </details>
                  )}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
      {pedidos.data && pedidos.data.length > 0 && (
        <>
          <h2 className="titulo-secao">{remarcar.ultimos}</h2>
          <ul className="lista">{pedidos.data.slice(0, 5).map((p) => <li key={p.id}><CartaoPedido pedido={p} /></li>)}</ul>
        </>
      )}
      {pedidos.isError && !pedidos.data && <Falha erro={pedidos.error} aoTentar={() => void pedidos.refetch()} tentando={pedidos.isFetching} />}
    </div>
  );
}
