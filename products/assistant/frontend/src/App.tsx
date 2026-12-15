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
import infra, { api } from '@noctusai/seed/infra';
import type { NavGroupWithRoute } from "@noctusai/lib";
import type { NavGroup } from "@noctusai/lib/design-system";
import {
  LayoutDashboard, Users, Home, MessageCircle, MessageSquare, Smartphone, Settings, ClipboardCheck, ListChecks, UserPlus, LifeBuoy,
} from "lucide-react";

import { useEu } from "@/processos/hooks";
import { semProcessos } from "@/processos/errors";
import { ABAS_PROCESSOS } from "@/pages/processos/abas";
import { ABAS_LEADS } from "@/pages/leads/abas";
import { ehEquipe, useEuLead } from "@/leads/hooks";

// Pages
const Landing = lazy(() => import("@/pages/Landing"));
const Login = lazy(() => import("@/pages/Login"));
const AcceptInvite = lazy(() => import("@/pages/AcceptInvite"));
const ForgotPassword = lazy(() => import("@/pages/ForgotPassword"));
const Dashboard = lazy(() => import("@/pages/Dashboard"));
const Equipe = lazy(() => import("@/pages/Equipe"));
const Chamados = lazy(() => import("@/pages/Chamados"));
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
const NovaPropostaRota = lazy(() => import("@/pages/processos/NovaPropostaRota"));
// Leads (pre-venda): the module (tabs = URLs) and one lead (tabs = URLs). The sidebar link is for the staff of this module only.
const LeadsLista = lazy(() => import("@/pages/leads/LeadsLista"));
const LeadFicha = lazy(() => import("@/pages/leads/LeadFicha"));
const RelatorioLeads = lazy(() => import("@/pages/leads/RelatorioLeads"));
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
// NOC-REMEDIATE[leads-status-pagina]: the `leads` nav page has no `status_pagina` row yet (a backend migration, outside this slice), and an unlisted
// route is hidden from everyone: until `('leads','producao')` is inserted this link borrows the row of `processos`. Switch `route` to "leads" with it. — 2026-12-07
const LEADS: NavGroupWithRoute = {
  key: "leads",
  label: "Leads",
  icon: UserPlus,
  defaultOpen: true,
  items: [
    { name: "Leads", href: "/leads", icon: UserPlus, route: "processos" },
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
    // NOC-REMEDIATE[suporte-nav-status-pagina]: `chamados` has no status_pagina row yet; the link borrows the `dashboard` row like `leads` does above. — 2026-12-11
    { name: "Meus chamados", href: "/chamados", icon: LifeBuoy, route: "dashboard" },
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
const COM_LEADS = (g: NavGroupWithRoute[]) => [LEADS, ...g];

const layoutBase = {
  brandIcon: MessageCircle,
  brandTitle: "Assistant",
  railMode: "expanded" as const,
  ...infra.appConfig,
  NotificationBell: infra.NotificationBell,
  // Help bubble + "Abrir chamado" (seed Suporte organ) on every authenticated page: /api/ajuda/chat + /api/suporte.
  helpChat: {
    title: "Assistente do Assistant",
    getBaseUrl: () => import.meta.env.VITE_BACKEND_API_URL ?? "",
    getAuthToken: infra.getAuthToken,
    suporteApi: api,
    starters: ["Como conecto o WhatsApp?", "Como registro uma proposta?", "Como convido alguém para a equipe?"],
  },
};
// The four navs are built once: the layout gets the same array for the same role (its identity never changes between renders).
const NAV_POR_PAPEL = {
  staff: { base: STAFF_GROUPS, leads: COM_LEADS(STAFF_GROUPS) },
  corretor: { base: CORRETOR_GROUPS, leads: COM_LEADS(CORRETOR_GROUPS) },
};
// ONE layout for every role: the nav follows the role through `useLayoutEnrichment`, the Layout component never changes. Swapping between
// several `createProductLayout()` results by role (as this file did) unmounts the page below the moment the role arrives, which
// emptied what a person had typed in the first seconds after the load.
const BaseLayout = createProductLayout({
  ...layoutBase,
  navGroups: CORRETOR_GROUPS,
  navGroupsFallback: toFallback(CORRETOR_GROUPS),
  // Staff nav for staff, and for an org this module does not serve (the platform's pages still work there); the restricted nav while the
  // role is unknown. "Leads" goes above Processos for the staff of the pre-venda module (a member without a role never gets the link).
  useLayoutEnrichment: () => {
    const eu = useEu();
    const staff = (eu.data && eu.data.papel !== "corretor") || (eu.isError && semProcessos(eu.error));
    const leads = ehEquipe(useEuLead().data);
    return { navGroups: NAV_POR_PAPEL[staff ? "staff" : "corretor"][leads ? "leads" : "base"] };
  },
});
const Layout = lazy(() => Promise.resolve({ default: BaseLayout }));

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
    { path: "/processos/novo", component: NovaPropostaRota },
    { path: "/processos/acessos", component: IrParaProcessos },
    { path: "/processos/avisos", component: IrParaProcessos },
    { path: "/leads", component: LeadsLista },
    // Each tab of the module is a static route: a lead id (`/leads/:id`) can never be mistaken for a tab.
    ...ABAS_LEADS.map((aba) => ({ path: `/leads/${aba}`, component: LeadsLista })),
    // One report of the leads: the link of the WhatsApp / e-mail notice. Static first segment, so it wins over a lead id.
    { path: "/leads/relatorios/:id", component: RelatorioLeads },
    { path: "/leads/:id/*", component: LeadFicha },
    { path: "/painel", component: Dashboard },
    { path: "/processos/:id/*", component: ProcessoFicha },
    { path: "/conversas", component: Conversas },
    { path: "/conexao", component: Conexao },
    { path: "/avaliacao", component: Avaliacao },
    { path: "/equipe", component: Equipe },
    { path: "/chamados", component: Chamados },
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
