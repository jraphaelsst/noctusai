/**
 * Assistant App — the simplest possible product.
 *
 * Infrastructure comes from @/infra (one file, one createProductInfra call).
 * Structure comes from createProductApp + createProductLayout.
 * This file only defines pages and nav — zero boilerplate.
 */
import { lazy } from "react";
import { Navigate } from "react-router-dom";
import { createProductApp, createProductLayout } from "@noctusai/seed";
import infra from '@noctusai/seed/infra';
import type { NavGroupWithRoute } from "@noctusai/lib";
import type { NavGroup } from "@noctusai/lib/design-system";
import {
  LayoutDashboard, Users, Home, MessageCircle, MessageSquare, Smartphone, Settings, ClipboardCheck, ListChecks,
} from "lucide-react";

import { useEu } from "@/processos/hooks";
import { semProcessos } from "@/processos/errors";
import { ABAS_PROCESSOS } from "@/pages/processos/abas";

// Pages
const Landing = lazy(() => import("@/pages/Landing"));
const Login = lazy(() => import("@/pages/Login"));
const AcceptInvite = lazy(() => import("@/pages/AcceptInvite"));
const ForgotPassword = lazy(() => import("@/pages/ForgotPassword"));
const Dashboard = lazy(() => import("@/pages/Dashboard"));
const Equipe = lazy(() => import("@/pages/Equipe"));
// Settings (seed `SectionTabsPage`) -- `/configuracoes/*`; the tab is a sub-route.
const Configuracoes = lazy(() => import("@/pages/Configuracoes"));
const NotFound = lazy(() => import("@/pages/NotFound"));
// WhatsApp pairing page (seed `WhatsAppConnectionsPage` organ).
const Conexao = lazy(() => import("@/pages/Conexao"));
// The owner's conversations (seed `WhatsAppInbox` organ).
const Conversas = lazy(() => import("@/pages/Conversas"));
const Avaliacao = lazy(() => import("@/pages/avaliacao/Avaliacao"));
// Processos de venda (rev8): the module (tabs = URLs), one case (tabs = URLs), Nova proposta (steps). Acessos/Avisos left the menu (they redirect).
const ProcessosLista = lazy(() => import("@/pages/processos/ProcessosLista"));
const ProcessoFicha = lazy(() => import("@/pages/processos/ProcessoFicha"));
const RegistrarProposta = lazy(() => import("@/pages/processos/RegistrarProposta"));
const IrParaProcessos = lazy(() => Promise.resolve({ default: () => <Navigate to="/processos" replace /> }));

// Nav: the module's own group (label beside the icon, the sidebar opens expanded) for everyone; the platform's group for staff.
// UX only: the role comes from GET /eu and the server decides what each role may read or do.
const PROCESSOS: NavGroupWithRoute = {
  key: "processos",
  label: "Processos de venda",
  icon: ListChecks,
  defaultOpen: true,
  items: [
    { name: "Processos", href: "/processos", icon: ListChecks, route: "processos" },
  ],
};
const PRINCIPAL: NavGroupWithRoute = {
  key: "principal",
  label: "Principal",
  icon: Home,
  defaultOpen: true,
  items: [
    { name: "Painel", href: "/painel", icon: LayoutDashboard, route: "dashboard" },
    { name: "Conversas", href: "/conversas", icon: MessageSquare, route: "conversas" },
    { name: "Conexão", href: "/conexao", icon: Smartphone, route: "conexao" },
    { name: "Avaliação", href: "/avaliacao", icon: ClipboardCheck, route: "avaliacao" },
    { name: "Equipe", href: "/equipe", icon: Users, route: "equipe" },
    { name: "Configurações", href: "/configuracoes/conta", icon: Settings, route: "configuracoes" },
  ],
};

/** The fallback nav (before page-status answers): the same groups without the `route` key. */
const toFallback = (groups: NavGroupWithRoute[]): NavGroup[] =>
  groups.map((g) => ({
    key: g.key,
    label: g.label,
    icon: g.icon,
    defaultOpen: g.defaultOpen,
    items: g.items.map((i) => ({ name: i.name, href: i.href, icon: i.icon })),
  }));

const STAFF_GROUPS = [PROCESSOS, PRINCIPAL];
const CORRETOR_GROUPS = [PROCESSOS];

const layoutBase = {
  brandIcon: MessageCircle,
  brandTitle: "Assistant",
  railMode: "expanded" as const,
  ...infra.appConfig,
  NotificationBell: infra.NotificationBell,
};
const StaffLayout = createProductLayout({ ...layoutBase, navGroups: STAFF_GROUPS, navGroupsFallback: toFallback(STAFF_GROUPS) });
const CorretorLayout = createProductLayout({ ...layoutBase, navGroups: CORRETOR_GROUPS, navGroupsFallback: toFallback(CORRETOR_GROUPS) });

/** Staff nav for staff, and for an org this module does not serve (the platform's pages still work there); the restricted nav while the role is unknown. */
function RoleLayout(props: any) {
  const eu = useEu();
  const staff = (eu.data && eu.data.papel !== "corretor") || (eu.isError && semProcessos(eu.error));
  return staff ? <StaffLayout {...props} /> : <CorretorLayout {...props} />;
}
const Layout = lazy(() => Promise.resolve({ default: RoleLayout }));

/** `/` goes to Processos for the users of this module; an org it does not serve keeps the product's Painel. */
function InicioImpl() {
  const eu = useEu();
  if (eu.isError && semProcessos(eu.error)) return <Dashboard />;
  if (eu.data) return <Navigate to="/processos" replace />;
  return null;
}
const Inicio = lazy(() => Promise.resolve({ default: InicioImpl }));

export default createProductApp({
  routes: [
    { path: "/", component: Inicio },
    { path: "/processos", component: ProcessosLista },
    // Each tab of the module is a static route: a case id (`/processos/:id`) can never be mistaken for a tab.
    ...ABAS_PROCESSOS.map((aba) => ({ path: `/processos/${aba}`, component: ProcessosLista })),
    { path: "/processos/novo", component: RegistrarProposta },
    { path: "/processos/acessos", component: IrParaProcessos },
    { path: "/processos/avisos", component: IrParaProcessos },
    { path: "/painel", component: Dashboard },
    { path: "/processos/:id/*", component: ProcessoFicha },
    { path: "/conversas", component: Conversas },
    { path: "/conexao", component: Conexao },
    { path: "/avaliacao", component: Avaliacao },
    { path: "/equipe", component: Equipe },
    { path: "/configuracoes/*", component: Configuracoes },
  ],
  Layout,
  ...infra.appConfig,
  Landing,
  Login,
  AcceptInvite,
  ForgotPassword,
  NotFound,
});
