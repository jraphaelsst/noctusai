import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useSaida } from "../infra/saida";
import { useSessao } from "../infra/sessao";
import { ehAtiva, useMe } from "../dados/useMe";
import Espera from "../telas/Espera";
import AcessoPausado from "../telas/AcessoPausado";
import SemConvite from "../telas/SemConvite";
import { Carregando, Falha } from "./basicos";
import { Moldura } from "./moldura";

/**
 * Decides which door she is at. The server is the authority on every request; this only picks the screen.
 */
export function Porta({ exigeTermo = true }: { exigeTermo?: boolean }) {
  const { fase } = useSessao();
  const { pathname } = useLocation();
  const { temTextoPendente } = useSaida();
  const me = useMe({ ativo: fase === "dentro" });

  if (fase === "carregando") return <Moldura><Carregando /></Moldura>;
  // Unsaved words on screen keep the page: leaving would erase them.
  if (temTextoPendente()) return <Outlet />;
  if (fase === "fora") return <Navigate to="/entrar" replace />;

  if (!me.data) {
    return (
      <Moldura sair>
        {me.isError ? <Falha erro={me.error} aoTentar={() => void me.refetch()} tentando={me.isFetching} /> : <Carregando />}
      </Moldura>
    );
  }
  if (me.data.status === "aguardando_confirmacao") return <Espera />;
  if (me.data.status === "sem_vinculo") return <SemConvite />;
  if (me.data.status === "suspensa") return <AcessoPausado />;
  if (exigeTermo && ehAtiva(me.data) && me.data.consent_pending && pathname !== "/termo") return <Navigate to="/termo" replace />;
  return <Outlet />;
}
