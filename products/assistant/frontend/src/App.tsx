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
  LayoutDashboard, Users, Home, MessageCircle, MessageSquare, Smartphone, Settings, ClipboardCheck, ListChecks, Plus, Bell, UserCheck,
} from "lucide-react";

import { usePapel } from "@/processos/hooks";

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
// Processos de venda (contract rev5): list, case, register proposal, access, notices. Triagem is NOT here (closed module, later).
const ProcessosLista = lazy(() => import("@/pages/processos/ProcessosLista"));
const ProcessoFicha = lazy(() => import("@/pages/processos/ProcessoFicha"));
const RegistrarProposta = lazy(() => import("@/pages/processos/RegistrarProposta"));
const Acessos = lazy(() => import("@/pages/processos/Acessos"));
const Avisos = lazy(() => import("@/pages/processos/Avisos"));

// Nav (role-aware). The staff (owner/admin) keep the product's own pages plus the processos group; a corretor sees ONLY
// Meus processos / Nova proposta / Avisos. UX only: the server decides what each role may read or do.
const PROCESSOS_STAFF: NavGroupWithRoute = {
  key: "processos",
  label: "Processos de venda",
  icon: ListChecks,
  defaultOpen: true,
  items: [
    { name: "Processos", href: "/processos", icon: ListChecks, route: "processos" },
    { name: "Acessos", href: "/processos/acessos", icon: UserCheck, route: "processos_acessos" },
    { name: "Avisos", href: "/processos/avisos", icon: Bell, route: "processos_avisos" },
  ],
};
const PROCESSOS_CORRETOR: NavGroupWithRoute = {
  key: "processos",
  label: "Processos de venda",
  icon: ListChecks,
  defaultOpen: true,
  items: [
    { name: "Meus processos", href: "/processos", icon: ListChecks, route: "processos" },
    { name: "Nova proposta", href: "/processos/novo", icon: Plus, route: "processos_novo" },
    { name: "Avisos", href: "/processos/avisos", icon: Bell, route: "processos_avisos" },
  ],
};
const PRINCIPAL: NavGroupWithRoute = {
  key: "principal",
  label: "Principal",
  icon: Home,
  defaultOpen: true,
  items: [
    { name: "Dashboard", href: "/", icon: LayoutDashboard, route: "dashboard" },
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

const STAFF_GROUPS = [PROCESSOS_STAFF, PRINCIPAL];
const CORRETOR_GROUPS = [PROCESSOS_CORRETOR];

const layoutBase = {
  brandIcon: MessageCircle,
  brandTitle: "Assistant",
  ...infra.appConfig,
  NotificationBell: infra.NotificationBell,
};
const StaffLayout = createProductLayout({ ...layoutBase, navGroups: STAFF_GROUPS, navGroupsFallback: toFallback(STAFF_GROUPS) });
const CorretorLayout = createProductLayout({ ...layoutBase, navGroups: CORRETOR_GROUPS, navGroupsFallback: toFallback(CORRETOR_GROUPS) });

function RoleLayout(props: any) {
  return usePapel() === "corretor" ? <CorretorLayout {...props} /> : <StaffLayout {...props} />;
}
const Layout = lazy(() => Promise.resolve({ default: RoleLayout }));

/** The home of a corretor is his list; everyone else keeps the product's Dashboard. */
function InicioImpl() {
  return usePapel() === "corretor" ? <Navigate to="/processos" replace /> : <Dashboard />;
}
const Inicio = lazy(() => Promise.resolve({ default: InicioImpl }));

export default createProductApp({
  routes: [
    { path: "/", component: Inicio },
    { path: "/processos", component: ProcessosLista },
    { path: "/processos/novo", component: RegistrarProposta },
    { path: "/processos/acessos", component: Acessos },
    { path: "/processos/avisos", component: Avisos },
    { path: "/processos/:id", component: ProcessoFicha },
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
