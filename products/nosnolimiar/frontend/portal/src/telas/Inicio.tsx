import { Link } from "react-router-dom";
import { useMeAtiva } from "../dados/useMe";
import { useRegistros } from "../dados/useDiario";
import { estaAberto, usePedidos } from "../dados/useRemarcacao";
import { useSessoes } from "../dados/useSessoes";
import { diaLongo, hora, maiuscula, primeiroNome } from "../infra/formatos";
import { Atualizando, Carregando, Falha, useTituloDaPagina } from "../componentes/basicos";
import { CartaoPedido } from "../componentes/CartaoPedido";
import { inicio as t, sessoes as ts } from "../textos/pendentes";
import { SAUDACAO } from "../textos/oficiais";
import colagem from "../assets/imagens/c25.webp";

export default function Inicio() {
  useTituloDaPagina(t.pagina);
  const me = useMeAtiva();
  const sessoes = useSessoes();
  const pedidos = usePedidos();
  const registros = useRegistros();
  const proxima = sessoes.data?.next ?? null;
  const abertos = pedidos.data?.filter(estaAberto) ?? [];
  const rascunho = registros.data?.find((r) => r.status === "rascunho");

  return (
    <div className="grade inicio">
      {/* Writing comes first: its button is on screen without scrolling at 360x640. The picture closes the page on a phone. */}
      <div className="inicio__saudacao">
        <h1 className="titulo titulo--saudacao">
          {SAUDACAO.antes}{primeiroNome(me?.name ?? "")},<br />{SAUDACAO.depois}
        </h1>
      </div>
      <Atualizando ativo={sessoes.isFetching && !!sessoes.data} />

      <section className="pilha" aria-labelledby="escrever">
        <h2 id="escrever" className="titulo-secao">{rascunho ? t.continuarTitulo : t.escreverTitulo}</h2>
        {rascunho && <Link to={`/diario/${rascunho.id}/escrever`} className="botao">{t.continuar}</Link>}
        <Link to="/diario/novo" className={rascunho ? "botao botao--contorno" : "botao"}>{t.escrever}</Link>
        {registros.isError && !registros.data && <Falha erro={registros.error} aoTentar={() => void registros.refetch()} tentando={registros.isFetching} />}
      </section>

      <section className="pilha" aria-labelledby="proxima">
        <h2 id="proxima" className="titulo-secao">{t.proxima}</h2>
        {!sessoes.data ? (
          sessoes.isError ? <Falha erro={sessoes.error} aoTentar={() => void sessoes.refetch()} tentando={sessoes.isFetching} /> : <Carregando linhas={2} />
        ) : proxima ? (
          <div className="cartao pilha pilha--curta">
            <p className="lead">{maiuscula(diaLongo(proxima.starts_at))}</p>
            <p>{hora(proxima.starts_at)} · {ts.minutos(proxima.duration_min)}</p>
            {!proxima.open_request_id && (
              <Link to={`/remarcar/${proxima.id}`} className="botao botao--contorno botao--menor">{t.remarcar}</Link>
            )}
          </div>
        ) : (
          <p className="cartao">{t.semProxima}</p>
        )}
        {pedidos.isError && !pedidos.data && <Falha erro={pedidos.error} aoTentar={() => void pedidos.refetch()} tentando={pedidos.isFetching} />}
        {abertos.map((p) => <CartaoPedido key={p.id} pedido={p} comLink />)}
      </section>
      <img src={colagem} alt="" width={560} height={373} className="inicio__figura" />
    </div>
  );
}
