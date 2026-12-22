import { Component, Suspense, useLayoutEffect, type ErrorInfo, type ReactNode } from "react";
import { createBrowserRouter, Link, Outlet, RouterProvider, useLocation, useNavigationType, type RouteObject } from "react-router-dom";
import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import { ConfirmProvider } from "@noctusai/lib/components/confirm/ConfirmProvider";
import { lazyWithReload } from "@noctusai/lib/lazyWithReload";
import { AvisosProvider } from "./componentes/avisos";
import { Carregando, Seguranca, Titulo, useTituloDaPagina } from "./componentes/basicos";
import { Moldura, MolduraComAbas } from "./componentes/moldura";
import { Porta } from "./componentes/Porta";
import { DependenciasProvider, type Dependencias } from "./infra/dependencias";
import { SaidaProvider } from "./infra/saida";
import { SessaoProvider } from "./infra/sessao";
import { geral } from "./textos/pendentes";
import Convite from "./telas/Convite";
import Entrar from "./telas/Entrar";
import Inicio from "./telas/Inicio";

const RecuperarSenha = lazyWithReload(() => import("./telas/RecuperarSenha"));
const Termo = lazyWithReload(() => import("./telas/Termo"));
const Diario = lazyWithReload(() => import("./telas/Diario"));
const Registro = lazyWithReload(() => import("./telas/Registro"));
const EscreverNovo = lazyWithReload(() => import("./telas/Escrever").then((m) => ({ default: m.EscreverNovo })));
const EscreverExistente = lazyWithReload(() => import("./telas/Escrever").then((m) => ({ default: m.EscreverExistente })));
const Sessoes = lazyWithReload(() => import("./telas/Sessoes"));
const Remarcar = lazyWithReload(() => import("./telas/Remarcar"));
const Financeiro = lazyWithReload(() => import("./telas/Financeiro"));
const Perfil = lazyWithReload(() => import("./telas/Perfil"));

function NaoEncontrada() {
  useTituloDaPagina(geral.naoEncontrada.titulo);
  return (
    <Moldura>
      <div className="pilha">
        <Titulo>{geral.naoEncontrada.titulo}</Titulo>
        <p>{geral.naoEncontrada.texto}</p>
        <Link to="/" className="botao">{geral.voltarInicio}</Link>
      </div>
    </Moldura>
  );
}

export function TelaDeErro({ titulo, texto, botao = true }: { titulo: string; texto?: string; botao?: boolean }) {
  return (
    <main className="conteudo pilha">
      <h1 className="titulo">{titulo}</h1>
      {texto && <p>{texto}</p>}
      {botao && <button type="button" className="botao" onClick={() => window.location.reload()}>{geral.erroTela.botao}</button>}
      <Seguranca />
    </main>
  );
}

/** A screen that breaks must still show the urgency phones. Logs the kind of error, never its content. */
class Protecao extends Component<{ children: ReactNode }, { quebrou: boolean }> {
  state = { quebrou: false };
  static getDerivedStateFromError() {
    return { quebrou: true };
  }
  componentDidCatch(erro: Error, _info: ErrorInfo) {
    console.error("[tela]", erro.name);
  }
  render() {
    return this.state.quebrou ? <TelaDeErro titulo={geral.erroTela.titulo} texto={geral.erroTela.texto} /> : this.props.children;
  }
}

/** A new screen starts at its top; the browser's own "back" keeps the place she was reading. */
function Raiz() {
  const { pathname } = useLocation();
  const tipo = useNavigationType();
  useLayoutEffect(() => {
    if (tipo !== "POP") window.scrollTo(0, 0);
  }, [pathname, tipo]);
  return <Protecao><Outlet /></Protecao>;
}

/** For the lazy screens that bring their own frame. */
const ComEspera = ({ children }: { children: ReactNode }) => <Suspense fallback={<Moldura><Carregando /></Moldura>}>{children}</Suspense>;

/** `SaidaProvider` wraps the outlet, not the router, so a covered page keeps its text. */
const rotas: RouteObject[] = [
  {
    element: <Raiz />,
    errorElement: <TelaDeErro titulo={geral.erroTela.titulo} texto={geral.erroTela.texto} />,
    children: [
      { path: "/convite", element: <Convite /> },
      { path: "/entrar", element: <Entrar /> },
      { path: "/recuperar-senha", element: <ComEspera><RecuperarSenha /></ComEspera> },
      { element: <Porta exigeTermo={false} />, children: [{ path: "/termo", element: <ComEspera><Termo /></ComEspera> }] },
      {
        element: <Porta />,
        children: [
          {
            element: <MolduraComAbas />,
            children: [
              { path: "/", element: <Inicio /> },
              { path: "/diario", element: <Diario /> },
              { path: "/diario/:id", element: <Registro /> },
              { path: "/sessoes", element: <Sessoes /> },
              { path: "/remarcar/:sessionId", element: <Remarcar /> },
              { path: "/financeiro", element: <Financeiro /> },
              { path: "/perfil", element: <Perfil /> },
            ],
          },
          { path: "/diario/novo", element: <ComEspera><EscreverNovo /></ComEspera> },
          { path: "/diario/:id/escrever", element: <ComEspera><EscreverExistente /></ComEspera> },
        ],
      },
      { path: "*", element: <NaoEncontrada /> },
    ],
  },
];

export const criarRotas = () => createBrowserRouter(rotas);

export function App({ dependencias, consultas, rotas: roteador }: { dependencias: Dependencias; consultas: QueryClient; rotas: ReturnType<typeof criarRotas> }) {
  return (
    <DependenciasProvider valor={dependencias}>
      <QueryClientProvider client={consultas}>
        <SessaoProvider>
          <SaidaProvider>
            <ConfirmProvider>
              <AvisosProvider>
                <RouterProvider router={roteador} />
              </AvisosProvider>
            </ConfirmProvider>
          </SaidaProvider>
        </SessaoProvider>
      </QueryClientProvider>
    </DependenciasProvider>
  );
}
