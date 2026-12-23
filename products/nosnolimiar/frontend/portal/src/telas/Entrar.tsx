import { useEffect } from "react";
import { Link, Navigate, useSearchParams } from "react-router-dom";
import { useSessao } from "../infra/sessao";
import { BotaoGoogle } from "../componentes/BotaoGoogle";
import { useAvisar } from "../componentes/avisos";
import { useGoogleDisponivel } from "../dados/useAcesso";
import { Carregando, Recusa, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { FormularioEntrar } from "../componentes/FormularioEntrar";
import { Moldura } from "../componentes/moldura";
import { acesso } from "../textos/pendentes";
import { ABERTURA_TITULO } from "../textos/oficiais";
import capa from "../assets/imagens/w23.webp";

const t = acesso.entrar;

export default function Entrar() {
  useTituloDaPagina(t.pagina);
  const { fase, problema, saiuPorTempo } = useSessao();
  const google = useGoogleDisponivel();
  const [busca] = useSearchParams();
  const reautenticar = busca.get("motivo") === "reautenticar";
  const avisar = useAvisar();
  // She may arrive right after "Senha nova salva.": here it contradicts the screen and covers its only button.
  useEffect(() => {
    if (reautenticar) avisar(null);
  }, [reautenticar, avisar]);
  const saiu = busca.get("saiu");
  if (fase === "carregando") return <Moldura><Carregando /></Moldura>;
  if (fase === "dentro" && !reautenticar) return <Navigate to="/" replace />;

  const nota =
    saiuPorTempo || saiu === "tempo" ? t.saiuPorTempo : saiu === "todos" ? t.saiuDeTodos : saiu === "pedido" ? t.saiu : null;
  return (
    <Moldura>
      <div className="abertura">
        <img src={capa} alt="" width={440} height={782} className="abertura__capa" />
        <div className="pilha">
          {reautenticar ? (
            <>
              <Titulo focar>{t.reautenticar.titulo}</Titulo>
              <p>{t.reautenticar.texto}</p>
              {google && <p>{t.reautenticar.comGoogle}</p>}
              <Link to="/recuperar-senha" className="botao">{t.reautenticar.criarSenha}</Link>
              <BotaoGoogle voltarPara="/entrar" />
            </>
          ) : (
            <>
              <p className="lead">{ABERTURA_TITULO}</p>
              <Titulo>{t.titulo}</Titulo>
              {nota && <p className="nota" role="status">{nota}</p>}
              {problema && (
                <Recusa>
                  {problema === "google" ? acesso.googleCancelado : problema === "link-vencido" ? acesso.linkVencido : acesso.outroNavegador}
                </Recusa>
              )}
              <BotaoGoogle voltarPara="/entrar" />
              <FormularioEntrar />
              <p>{t.primeiraVez}</p>
            </>
          )}
        </div>
      </div>
    </Moldura>
  );
}
