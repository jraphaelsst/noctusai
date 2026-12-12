/**
 * Screen-context organ (Bia v0, S2): the app knows which screen the person is
 * on, and says it as a typed `{tipo, id}` — never a URL, never a label.
 *
 * - `ScreenContextProvider` derives a DEFAULT from the pathname (the product
 *   may pass `resolveTela`; otherwise `{tipo:'pagina', id:null}`), plus a
 *   LOCAL display label from the nav (never sent anywhere).
 * - A page declares something more specific with `useDeclareScreenContext`
 *   (a processo detail page: `{tipo:'processo', id}`).
 * - D-12: a declaration belongs to the pathname it was made on. Navigating
 *   returns the context to the new screen automatically: the old page's
 *   declaration is dropped on unmount and is never read for another pathname.
 * - `telaParaCorpo` builds the wire shape; only `tipo` + `id` (+ the `anexar`
 *   decision) leave the browser. The server derives the label.
 *
 * No IO here, so no Fake/Real pair is needed: the server-state rules do not
 * apply to a value derived from the router.
 *
 * Contract: `projects/bia-v0/CONTRACT.md` §3.1; server half
 * `noctusai_lib.domain.help_chat.contexto_tela`.
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { useInRouterContext, useLocation } from 'react-router-dom';

/** Closed screen-type list (mirror of `contexto_tela.TELA_TIPOS`). */
export const TELA_TIPOS = [
  'inicio',
  'processos_lista',
  'processo',
  'processo_novo',
  'leads_lista',
  'lead',
  'painel',
  'conversas_whatsapp',
  'conexao',
  'avaliacao',
  'equipe',
  'configuracoes',
  'bia_conversas',
  'bia_propostas',
  'pagina',
] as const;

export type TelaTipo = (typeof TELA_TIPOS)[number];

/** Types that identify one record (and so require an `id`). */
const TIPOS_COM_ID: ReadonlySet<string> = new Set(['processo', 'lead']);

export interface TelaRef {
  tipo: TelaTipo;
  id: string | null;
}

export interface ScreenContextNavItem {
  href: string;
  label: string;
}

export interface ScreenContextValue {
  tela: TelaRef;
  /** Local display label for a "talking about" chip. NEVER sent to the server. */
  rotulo: string | null;
  /** True when a page declared the context (vs the nav-derived default). */
  declarada: boolean;
  pathname: string;
}

const PADRAO: TelaRef = { tipo: 'pagina', id: null };

const VALOR_INICIAL: ScreenContextValue = { tela: PADRAO, rotulo: null, declarada: false, pathname: '' };

/** Is `tela` a coherent `{tipo,id}` under the closed list? */
export function telaValida(tela: { tipo: string; id: string | null }): tela is TelaRef {
  if (!(TELA_TIPOS as readonly string[]).includes(tela.tipo)) return false;
  return TIPOS_COM_ID.has(tela.tipo) ? !!tela.id : tela.id === null;
}

interface Declaracao {
  token: symbol;
  pathname: string;
  tela: TelaRef;
}

interface Registro {
  valor: ScreenContextValue;
  declarar: (d: Declaracao) => void;
  soltar: (token: symbol) => void;
}

const ValorContext = createContext<Registro | null>(null);

function rotuloDoNav(pathname: string, navItems: readonly ScreenContextNavItem[]): string | null {
  let melhor: ScreenContextNavItem | null = null;
  for (const item of navItems) {
    const base = item.href.replace(/\/+$/, '') || '/';
    const bate = base === '/' ? pathname === '/' : pathname === base || pathname.startsWith(`${base}/`);
    if (bate && (!melhor || base.length > (melhor.href.replace(/\/+$/, '') || '/').length)) melhor = item;
  }
  return melhor ? melhor.label : null;
}

export interface ScreenContextProviderProps {
  pathname: string;
  /** Flat nav entries, only used for the local display label. */
  navItems?: readonly ScreenContextNavItem[];
  /** Product mapping from a pathname to a typed screen (null = use the default). */
  resolveTela?: (pathname: string) => TelaRef | null;
  children?: ReactNode;
}

export function ScreenContextProvider({
  pathname,
  navItems = [],
  resolveTela,
  children,
}: ScreenContextProviderProps) {
  const [declaracao, setDeclaracao] = useState<Declaracao | null>(null);

  const declarar = useCallback((d: Declaracao) => setDeclaracao(d), []);
  const soltar = useCallback(
    (token: symbol) => setDeclaracao((atual) => (atual && atual.token === token ? null : atual)),
    [],
  );

  const padrao = useMemo<TelaRef>(() => {
    const resolvida = resolveTela?.(pathname) ?? null;
    if (!resolvida) return PADRAO;
    if (!telaValida(resolvida)) {
      console.error('[screen-context] resolveTela devolveu uma tela fora da lista fechada', resolvida);
      return PADRAO;
    }
    return resolvida;
  }, [pathname, resolveTela]);

  // Keyed by content: a host that rebuilds the array every render must not
  // churn the context value (and every consumer) for an unchanged nav.
  const navChave = navItems.map((i) => `${i.href}\u0000${i.label}`).join('\u0001');
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const rotulo = useMemo(() => rotuloDoNav(pathname, navItems), [pathname, navChave]);

  const registro = useMemo<Registro>(() => {
    // D-12: only a declaration made for THIS pathname counts.
    const vigente = declaracao && declaracao.pathname === pathname ? declaracao : null;
    return {
      valor: {
        tela: vigente ? vigente.tela : padrao,
        rotulo,
        declarada: vigente !== null,
        pathname,
      },
      declarar,
      soltar,
    };
  }, [declaracao, pathname, padrao, rotulo, declarar, soltar]);

  return <ValorContext.Provider value={registro}>{children}</ValorContext.Provider>;
}

/** `ScreenContextProvider` fed by react-router's location. */
function RouterProvider(props: Omit<ScreenContextProviderProps, 'pathname'>) {
  const { pathname } = useLocation();
  return <ScreenContextProvider pathname={pathname} {...props} />;
}

/**
 * Picks the router-fed provider inside a router and `window.location` outside
 * one, so a host (the seed layout) can mount it without knowing which it is.
 */
export function ScreenContextAutoProvider(props: Omit<ScreenContextProviderProps, 'pathname'>) {
  const emRouter = useInRouterContext();
  if (emRouter) return <RouterProvider {...props} />;
  const pathname = typeof window !== 'undefined' ? window.location.pathname : '/';
  return <ScreenContextProvider pathname={pathname} {...props} />;
}

/** The current screen context. Outside a provider: the safe default, never empty. */
export function useScreenContext(): ScreenContextValue {
  return useContext(ValorContext)?.valor ?? VALOR_INICIAL;
}

/**
 * A page declares a more specific context. The declaration belongs to the
 * pathname it was made on and is dropped when the page unmounts. An invalid
 * `{tipo,id}` is refused loudly (console.error) and the default stays.
 */
export function useDeclareScreenContext(tela: { tipo: string; id?: string | null } | null): void {
  const registro = useContext(ValorContext);
  const tokenRef = useRef<symbol>(Symbol('screen-context'));
  const pathname = registro?.valor.pathname ?? '';
  const tipo = tela?.tipo ?? null;
  const id = tela?.id ?? null;

  useEffect(() => {
    if (!registro || tipo === null) return undefined;
    const candidata = { tipo, id };
    if (!telaValida(candidata)) {
      console.error('[screen-context] declaração inválida ignorada', candidata);
      return undefined;
    }
    const token = tokenRef.current;
    registro.declarar({ token, pathname, tela: candidata });
    return () => registro.soltar(token);
    // `registro.declarar/soltar` are stable; `valor` changes must not re-declare.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tipo, id, pathname, registro?.declarar, registro?.soltar]);
}

export interface CorpoContextoTela {
  tela: { tipo: TelaTipo; id: string | null };
  anexar_tela: boolean;
}

/**
 * The `contexto_tela` request body: ONLY `tipo` + `id` and the `anexar` decision.
 * The label never travels; the server derives it.
 */
export function telaParaCorpo(
  valor: ScreenContextValue,
  opcoes: { anexar?: boolean } = {},
): CorpoContextoTela {
  return {
    tela: { tipo: valor.tela.tipo, id: valor.tela.id },
    anexar_tela: opcoes.anexar ?? true,
  };
}
