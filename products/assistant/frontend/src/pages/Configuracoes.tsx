/**
 * `/configuracoes/*` -- settings, one tab per sub-route (the seed `SectionTabsPage`). Grows by adding an entry to
 * `SECTIONS`: a new tab is one object (`key` = the URL segment), nothing else changes. Conta (read-only
 * identity of the signed-in user / org, from the SSO context), Google, and -- for the owner only -- Leads, Relatórios, Canais e atendentes and Processos (module settings).
 */
import { lazy, Suspense } from "react";
import { SectionTabsPage, WorkSkeleton, type SectionTab } from "@noctusai/lib/components";
import { useEffectiveSSOContext } from "@noctusai/lib/design-system";
import { useAuthStore } from "@noctusai/seed/infra";
import { BarChart3, Link2, Tags, UserCircle, Users, Workflow } from "lucide-react";

import { useEuLead } from "@/leads/hooks";
import GoogleTab from "@/pages/GoogleTab";
import { useEu } from "@/processos/hooks";

function Item({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-border bg-muted/50 px-4 py-3">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="text-sm font-semibold text-foreground truncate">{value}</p>
    </div>
  );
}

function Conta() {
  const user = useAuthStore((s) => s.user);
  const sso = useEffectiveSSOContext();
  return (
    <div className="grid gap-3 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3" data-testid="configuracoes-conta">
      <Item label="Usuário" value={user?.email || "—"} />
      <Item label="Organização" value={sso.org.name || "—"} />
      <Item label="Papel na organização" value={sso.org.role || "—"} />
    </div>
  );
}

const LeadsConfig = lazy(() => import("@/configuracoes/LeadsConfig"));
const RelatoriosLeadsConfig = lazy(() => import("@/configuracoes/RelatoriosLeadsConfig"));
const CadastrosLeadsConfig = lazy(() => import("@/configuracoes/CadastrosLeadsConfig"));
const ProcessosConfig = lazy(() => import("@/configuracoes/ProcessosConfig"));
const carregando = <WorkSkeleton rows={4} />;

export default function Configuracoes() {
  // "Leads" and "Processos" are the owner's (the server refuses anyone else's save with 403): each tab shows only to that module's owner.
  const euLead = useEuLead();
  const euProcessos = useEu();
  // a deep link to /configuracoes/leads must not bounce to the first tab while "who am I" is still on its way
  if (euLead.showSkeleton || euProcessos.showSkeleton) return carregando;
  const sections: SectionTab[] = [
    { key: "conta", label: "Conta", icon: <UserCircle className="h-4 w-4" />, render: () => <Conta /> },
    { key: "google", label: "Google", icon: <Link2 className="h-4 w-4" />, render: () => <GoogleTab /> },
    {
      key: "leads", label: "Leads", icon: <Users className="h-4 w-4" />, visible: !!euLead.data?.papeis.includes("dono"),
      render: () => <Suspense fallback={carregando}><LeadsConfig /></Suspense>,
    },
    {
      key: "relatorios", label: "Relatórios", icon: <BarChart3 className="h-4 w-4" />, visible: !!euLead.data?.papeis.includes("dono"),
      render: () => <Suspense fallback={carregando}><RelatoriosLeadsConfig /></Suspense>,
    },
    {
      key: "cadastros", label: "Canais e atendentes", icon: <Tags className="h-4 w-4" />, visible: !!euLead.data?.papeis.includes("dono"),
      render: () => <Suspense fallback={carregando}><CadastrosLeadsConfig /></Suspense>,
    },
    {
      key: "processos", label: "Processos", icon: <Workflow className="h-4 w-4" />, visible: euProcessos.data?.papel === "dono",
      render: () => <Suspense fallback={carregando}><ProcessosConfig /></Suspense>,
    },
  ];
  return <SectionTabsPage basePath="/configuracoes" title="Configurações" description="Ajustes da sua conta e, para o dono, dos leads e dos processos." sections={sections} />;
}
