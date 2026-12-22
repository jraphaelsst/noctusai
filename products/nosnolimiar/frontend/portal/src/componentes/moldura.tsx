import { Suspense, type ReactNode } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { BookOpenText, CalendarDays, House, LogOut, UserRound, Wallet } from "lucide-react";
import { useSaida } from "../infra/saida";
import { abas, EMPRESA, geral } from "../textos/pendentes";
import { CREDITO } from "../textos/oficiais";
import faixa from "../assets/imagens/grod.webp";
import { AvatarDoTopo } from "./Avatar";
import { Carregando, Marca, Seguranca } from "./basicos";

const ABAS = [
  { para: "/", nome: abas.inicio, Icone: House, exata: true },
  { para: "/diario", nome: abas.diario, Icone: BookOpenText, exata: false },
  { para: "/sessoes", nome: abas.sessoes, Icone: CalendarDays, exata: false },
  { para: "/financeiro", nome: abas.financeiro, Icone: Wallet, exata: false },
  { para: "/perfil", nome: abas.perfil, Icone: UserRound, exata: false },
] as const;

function Navegacao() {
  return (
    <nav className="abas" aria-label={geral.menu}>
      {ABAS.map(({ para, nome, Icone, exata }) => (
        <NavLink key={para} to={para} end={exata} className="abas__item">
          <Icone aria-hidden="true" />
          <span>{nome}</span>
        </NavLink>
      ))}
    </nav>
  );
}

export function BotaoSair() {
  const { sair } = useSaida();
  return (
    <button type="button" className="botao botao--texto botao--menor" onClick={() => void sair()}>
      <LogOut aria-hidden="true" />
      {geral.sair}
    </button>
  );
}

export function Rodape() {
  return (
    <footer className="rodape">
      <img src={faixa} alt="" width={480} height={152} loading="lazy" className="rodape__faixa" />
      <p className="credito">
        {CREDITO.antes}
        <em>{CREDITO.livro}</em>
      </p>
      <Seguranca />
      <p className="empresa">{EMPRESA}</p>
    </footer>
  );
}

interface MolduraProps {
  children: ReactNode;
  /** The five tabs. Off before the door opens and while she writes (the keyboard needs the room). */
  navegacao?: boolean;
  /** "Sair" is on every screen that has a session. */
  sair?: boolean;
  acoes?: ReactNode;
  /** The writer: tight header, so its two ways out and the name fit in one row on a phone. */
  escrita?: boolean;
}

export function Moldura({ children, navegacao = false, sair = false, acoes, escrita = false }: MolduraProps) {
  return (
    <div className={navegacao ? "moldura moldura--abas" : escrita ? "moldura moldura--escrita" : "moldura"}>
      <a
        href="#conteudo"
        className="pular"
        onClick={(evento) => {
          // Focus only: a new address (`#conteudo`) would look like a navigation to the router.
          evento.preventDefault();
          document.getElementById("conteudo")?.focus();
        }}
      >
        {geral.pularParaConteudo}
      </a>
      <header className="topo">
        <div className="topo__dentro">
          {navegacao ? <Link to="/" className="topo__marca"><Marca /></Link> : <Marca />}
          {navegacao && <Navegacao />}
          <div className="topo__acoes">
            {acoes}
            {(navegacao || escrita) && <AvatarDoTopo />}
            {sair && <BotaoSair />}
          </div>
        </div>
      </header>
      <main id="conteudo" className="conteudo" tabIndex={-1}>
        <Suspense fallback={<Carregando />}>{children}</Suspense>
      </main>
      <Rodape />
    </div>
  );
}

export const MolduraComAbas = () => (
  <Moldura navegacao sair>
    <Outlet />
  </Moldura>
);
