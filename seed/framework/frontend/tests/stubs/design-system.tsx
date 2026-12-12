/**
 * Test-time stub for `@noctusai/lib/design-system`.
 *
 * The framework's `createProductApp` imports `PageSkeleton` from the design
 * system. At runtime the real component (with lucide icons, Radix primitives,
 * and the full UI surface) is fine because consumer products install those
 * deps. In THIS test harness we don't want to pull the entire design-system
 * transitive-dep graph just to test routing/auth logic — so vitest aliases
 * `@noctusai/lib/design-system` to this minimal stub.
 *
 * `layout.test.tsx` (the `sessionAuth`/`supabase` dual-mode seam) additionally
 * needs `AppShell` / `Sidebar` / `Header` / `useTheme` / `useActivityRefresh` /
 * `InactivityWarning` / `AIBadgeStack` / badge components — stubbed below with
 * just enough surface to (a) not crash `createProductLayout`'s render and
 * (b) expose the injected handlers (`onLogout`, `onUpdatePassword`,
 * `onUpdateProfile`, `InactivityWarning.onExtend`) as clickable buttons so
 * tests can prove they're ACTUALLY invoked — not just present as props.
 *
 * If a future test actually needs to render a real design-system component,
 * extend this stub with an explicit-enough component (or remove the alias
 * for that test via `vi.doMock`).
 */
import React from "react";

export const BrandProvider: React.FC<{ children: React.ReactNode; authenticated?: boolean }> = ({ children }) => (
  <>{children}</>
);

export const PageSkeleton: React.FC = () => (
  <div data-testid="page-skeleton-stub" />
);

/**
 * `sidebar` mirrors the REAL `AppShell`'s contract added 2026-09-28: either
 * a plain `ReactNode` OR a render function receiving `{closeSidebar}` (so
 * `layout.tsx` can wire `<Sidebar onNavigate={closeSidebar}/>` — the fix for
 * the mobile drawer staying open after a nav pick, `AppShell.tsx`'s own
 * `AppShell.test.tsx` covers the REAL component; this stub owns real
 * `sidebarOpen` state too so `layout.test.tsx` can prove `layout.tsx` wires
 * the callback through, not just that it compiles.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const AppShell: React.FC<any> = ({ sidebar, header, children }) => {
  const [sidebarOpen, setSidebarOpen] = React.useState(false);
  const closeSidebar = () => setSidebarOpen(false);
  const toggleSidebar = () => setSidebarOpen((o) => !o);
  return (
    <div data-testid="app-shell-stub" data-sidebar-open={sidebarOpen}>
      <div data-testid="app-shell-sidebar">
        {typeof sidebar === "function" ? sidebar({ closeSidebar }) : sidebar}
      </div>
      <div data-testid="app-shell-header">
        {typeof header === "function" ? header({ onMenuToggle: toggleSidebar }) : header}
      </div>
      <div data-testid="app-shell-content">{children}</div>
    </div>
  );
};

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const Sidebar: React.FC<any> = ({ brandTitle, brandSubtitle, navGroups, standaloneItems, footerContent, onNavigate }) => (
  <nav data-testid="sidebar-stub">
    <span data-testid="sidebar-brand">{brandTitle}</span>
    <span data-testid="sidebar-subtitle">{brandSubtitle}</span>
    <span data-testid="sidebar-nav-group-count">{navGroups?.length ?? 0}</span>
    <span data-testid="sidebar-nav-item-count">
      {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
      {(navGroups ?? []).reduce((acc: number, g: any) => acc + (g.items?.length ?? 0), 0)}
    </span>
    <span data-testid="sidebar-standalone-count">{standaloneItems?.length ?? 0}</span>
    {/* Stands in for "the user clicked a nav item" — proves `onNavigate` (the
        `closeSidebar` wiring) is actually reachable from the sidebar, not
        just accepted as an unused prop. */}
    <button data-testid="sidebar-nav-item" onClick={() => onNavigate?.()}>
      Dashboard
    </button>
    {footerContent}
  </nav>
);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const Header: React.FC<any> = ({
  user,
  onLogout,
  onUpdatePassword,
  onUpdateProfile,
  onMenuToggle,
  actions,
}) => (
  <header data-testid="header-stub">
    <span data-testid="header-user-name">{user?.name}</span>
    <span data-testid="header-user-email">{user?.email}</span>
    <span data-testid="header-user-role">{user?.role}</span>
    <button data-testid="menu-toggle-button" onClick={() => onMenuToggle?.()}>
      Menu
    </button>
    <button data-testid="logout-button" onClick={() => { void onLogout(); }}>
      Sair
    </button>
    <button
      data-testid="update-password-button"
      onClick={() => { void onUpdatePassword("new-pass-123"); }}
    >
      Alterar senha
    </button>
    <button
      data-testid="update-profile-button"
      onClick={() => {
        void onUpdateProfile({ name: "New Name", email: "new@example.com", phone: "555" });
      }}
    >
      Atualizar perfil
    </button>
    <div data-testid="header-actions">{actions}</div>
  </header>
);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function useTheme({ initialTheme }: { initialTheme?: "light" | "dark" } = {}) {
  return { theme: initialTheme ?? "light", toggleTheme: () => {} };
}

// Real activity-tracking behavior (event listeners + interval) is unit-tested
// in `seed/lib/frontend`'s own `useActivityRefresh` suite — a no-op here
// keeps `layout.test.tsx` deterministic (no fake timers needed).
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function useActivityRefresh(_opts: any): void {
  // intentionally no-op
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const InactivityWarning: React.FC<any> = ({ onExtend, onExpired }) => (
  <div data-testid="inactivity-warning-stub">
    <button data-testid="inactivity-extend-button" onClick={() => { void onExtend(); }}>
      Continuar
    </button>
    <button data-testid="inactivity-expired-button" onClick={onExpired}>
      Expirado
    </button>
  </div>
);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const AIBadgeStack: React.FC<any> = ({ badges }) => (
  <div data-testid="ai-badge-stack-stub">{badges}</div>
);

export const PendingConsentBadge: React.FC = () => (
  <span data-testid="pending-consent-badge-stub" />
);

export const LLMSpendBadge: React.FC = () => (
  <span data-testid="llm-spend-badge-stub" />
);

export const AICreditBadge: React.FC = () => (
  <span data-testid="ai-credit-badge-stub" />
);

/** Org picker gate: inert in the harness (needs seed infra + a query client). */
export const OrgSelectionGate: React.FC = () => <div data-testid="org-selection-gate-stub" />;
/** Content gate: the harness has no picker state — a marked pass-through. */
export const OrgContentGate: React.FC<{ children?: React.ReactNode }> = ({ children }) => (
  <div data-testid="org-content-gate-stub">{children}</div>
);
/** Member org switcher (header): inert marker in the harness. */
export const OrgSwitcher: React.FC = () => <span data-testid="org-switcher-stub" />;
/** Harness switch: tests flip it to simulate a required picker / pending entry. */
export const orgEntryState = { pending: false };
export const useOrgHintIdentity = (_userId?: string | null): void => {};
export const useOrgEntryPending = (): boolean => orgEntryState.pending;
/** Call log so layout tests can assert the logout path ends the selection first. */
export const orgSelectionCalls: string[] = [];
export const endOrgSelectionBestEffort = async (): Promise<void> => {
  orgSelectionCalls.push("end");
};
/**
 * `/api/me/access` query stand-in (the real one needs seed infra). Tests set `data`
 * (undefined = still pending) to drive the shell's EFFECTIVE org (multi-org S5b).
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const meAccessState: { data: any } = { data: undefined };
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const useMeAccess = (): { data: any; isPending: boolean } => ({
  data: meAccessState.data,
  isPending: meAccessState.data === undefined,
});
