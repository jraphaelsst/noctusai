/**
 * Tests for `createProductLayout`'s dual auth mode: the default
 * `supabase`-based path (unchanged — backward compat) and the
 * `sessionAuth` cookie-session sibling (`erp-httponly-cookie-session-2026-07`
 * roadmap, Slice-3 blocker finding).
 *
 * The load-bearing test in this file is "session mode — clicking logout
 * calls sessionAuth.onLogout and never touches supabase.auth.signOut": it
 * proves the seam actually prevents the silent-no-op logout bug (session
 * mode is constructed with NO `supabase` client at all, so a wrong branch
 * that fell through to `supabase!.auth.signOut()` would throw a
 * `TypeError` on `undefined.auth` — the test would fail loudly, not
 * silently pass with the wrong handler having (not) fired).
 */
import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { act, render, screen, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Home } from "lucide-react";
import { createProductLayout, type ProductLayoutConfig, type LayoutSessionAuth } from "../src/layout";
import type { NavGroupWithRoute } from "@noctusai/lib";
import type { NavGroup } from "@noctusai/lib/design-system";

// ── Fixtures ────────────────────────────────────────────────────────────────

const NAV_GROUPS: NavGroupWithRoute[] = [
  {
    key: "main",
    label: "Main",
    items: [
      { name: "Dashboard", href: "/dashboard", route: "dashboard" },
      { name: "Reports", href: "/reports", route: "reports" },
    ],
  },
];

const NAV_FALLBACK: NavGroup[] = [
  {
    key: "main",
    label: "Main",
    items: [
      { name: "Dashboard", href: "/dashboard" },
      { name: "Reports", href: "/reports" },
    ],
  },
];

const NotificationBell = () => <span data-testid="notification-bell-stub" />;

function baseConfig(): Omit<ProductLayoutConfig, "supabase" | "sessionAuth"> {
  return {
    brandIcon: Home,
    brandTitle: "Test Product",
    navGroups: NAV_GROUPS,
    navGroupsFallback: NAV_FALLBACK,
    useAuthStore: () => ({ user: { id: "u1", email: "u1@example.com" } }),
    NotificationBell,
  };
}

/** Fake Supabase client — the minimum `.auth`/`.from` surface layout.tsx touches. */
function makeSupabaseClient() {
  return {
    auth: {
      signOut: vi.fn().mockResolvedValue({ error: null }),
      updateUser: vi.fn().mockResolvedValue({ error: null }),
      refreshSession: vi.fn().mockResolvedValue({ data: { session: null }, error: null }),
    },
    from: vi.fn(() => ({
      select: vi.fn().mockResolvedValue({ data: [] }),
    })),
  };
}

/** Fake `sessionAuth` — every required field is a spy so tests can prove
 * invocation, not just presence. */
function makeSessionAuth(): LayoutSessionAuth {
  return {
    onLogout: vi.fn().mockResolvedValue(undefined),
    onUpdatePassword: vi.fn().mockResolvedValue(undefined),
    onUpdateProfile: vi.fn().mockResolvedValue(undefined),
    onExtend: vi.fn().mockResolvedValue(undefined),
  };
}

function renderLayout(Layout: React.ComponentType<{ children: React.ReactNode }>) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <Layout>
        <div data-testid="child-content">child</div>
      </Layout>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  // Prevent jsdom's "Not implemented: navigation" noise when handleLogout /
  // InactivityWarning.onExpired assign `window.location.href`.
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  delete (window as any).location;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  (window as any).location = { href: "" };
});

// ── Construction validation ──────────────────────────────────────────────────

describe("createProductLayout — construction validation", () => {
  it("throws when neither `supabase` nor `sessionAuth` is provided", () => {
    expect(() => createProductLayout({ ...baseConfig() } as ProductLayoutConfig)).toThrow(
      /must provide either `sessionAuth`.*or `supabase`/,
    );
  });
});

// ── Supabase mode (backward compat — existing ~10 products, unchanged) ──────

describe("createProductLayout — supabase mode (backward compat)", () => {
  it("renders successfully with only `supabase` (the pre-existing config shape)", () => {
    const supabase = makeSupabaseClient();
    const Layout = createProductLayout({ ...baseConfig(), supabase });
    renderLayout(Layout);
    expect(screen.getByTestId("child-content")).toBeInTheDocument();
    expect(screen.getByTestId("sidebar-brand")).toHaveTextContent("Test Product");
  });

  it("clicking logout calls supabase.auth.signOut() and redirects", async () => {
    const supabase = makeSupabaseClient();
    const Layout = createProductLayout({ ...baseConfig(), supabase });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("logout-button"));

    await waitFor(() => expect(supabase.auth.signOut).toHaveBeenCalledTimes(1));
  });

  it("clicking update-password calls supabase.auth.updateUser({ password })", async () => {
    const supabase = makeSupabaseClient();
    const Layout = createProductLayout({ ...baseConfig(), supabase });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("update-password-button"));

    await waitFor(() =>
      expect(supabase.auth.updateUser).toHaveBeenCalledWith({ password: "new-pass-123" }),
    );
  });

  it("clicking update-profile (no enrichment override) calls the default supabase.auth.updateUser", async () => {
    const supabase = makeSupabaseClient();
    const Layout = createProductLayout({ ...baseConfig(), supabase });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("update-profile-button"));

    await waitFor(() =>
      expect(supabase.auth.updateUser).toHaveBeenCalledWith({
        data: { full_name: "New Name", phone: "555" },
      }),
    );
  });

  it("InactivityWarning.onExtend calls supabase.auth.refreshSession()", async () => {
    const supabase = makeSupabaseClient();
    const Layout = createProductLayout({ ...baseConfig(), supabase });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("inactivity-extend-button"));

    await waitFor(() => expect(supabase.auth.refreshSession).toHaveBeenCalledTimes(1));
  });
});

// ── "Voltar ao NoctusAI" target ─────────────────────────────────────────────

describe("createProductLayout — BackToCore", () => {
  it("links to core's /painel dashboard (not the public site root) for SSO users", () => {
    const supabase = makeSupabaseClient();
    const Layout = createProductLayout({
      ...baseConfig(),
      useAuthStore: () => ({
        user: { id: "u1", email: "u1@example.com", user_metadata: { org_role: "admin" } },
      }),
      supabase,
    });
    renderLayout(Layout);
    const link = screen.getByRole("link", { name: /Voltar ao NoctusAI/ });
    expect(link.getAttribute("href")).toMatch(/\/painel$/);
  });
  function renderSso(supabase: ReturnType<typeof makeSupabaseClient>) {
    renderLayout(
      createProductLayout({
        ...baseConfig(),
        useAuthStore: () => ({
          user: { id: "u1", email: "u1@example.com", user_metadata: { org_role: "admin" } },
        }),
        supabase,
      }),
    );
    return screen.getByRole("link", { name: /Voltar ao NoctusAI/ });
  }

  it("Voltar (primary click) ends THIS product session: signOut scope local, never global, marker left, then core", async () => {
    const stub = await import("./stubs/design-system");
    stub.orgSelectionCalls.length = 0;
    localStorage.clear();
    const supabase = makeSupabaseClient();
    const link = renderSso(supabase);
    fireEvent.click(link);
    await waitFor(() => expect(window.location.href).toMatch(/\/painel$/));
    expect(supabase.auth.signOut).toHaveBeenCalledTimes(1);
    expect(supabase.auth.signOut).toHaveBeenCalledWith({ scope: "local" });
    expect(localStorage.getItem("noctus:entry")).toBe("left");
    // the org selection is bound to the session: end it while the token is still valid
    expect(stub.orgSelectionCalls).toEqual(["end"]);
  });

  it.each([
    ["ctrl", { ctrlKey: true }],
    ["meta", { metaKey: true }],
    ["shift", { shiftKey: true }],
    ["middle button", { button: 1 }],
  ])("Voltar with %s (new tab/window) is a plain link: no revoke", async (_label, init) => {
    const supabase = makeSupabaseClient();
    const link = renderSso(supabase);
    fireEvent.click(link, init);
    await new Promise((r) => setTimeout(r, 20));
    expect(supabase.auth.signOut).not.toHaveBeenCalled();
  });
});

// ── Session mode (cookie-session sibling — `sessionAuth`) ───────────────────

describe("createProductLayout — session mode (sessionAuth)", () => {
  it("renders successfully with only `sessionAuth` (no supabase client at all)", () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);
    expect(screen.getByTestId("child-content")).toBeInTheDocument();
  });

  it(
    "clicking logout calls sessionAuth.onLogout and NEVER touches supabase.auth.signOut " +
      "(the silent no-op bug this seam exists to prevent)",
    async () => {
      const sessionAuth = makeSessionAuth();
      // No `supabase` is passed at all — if handleLogout's branch were wrong
      // and fell through to `supabase!.auth.signOut()`, this would throw
      // (reading `.auth` off `undefined`) instead of silently no-op'ing.
      const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
      renderLayout(Layout);

      fireEvent.click(screen.getByTestId("logout-button"));

      await waitFor(() => expect(sessionAuth.onLogout).toHaveBeenCalledTimes(1));
    },
  );

  it("clicking update-password calls sessionAuth.onUpdatePassword with the new password", async () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("update-password-button"));

    await waitFor(() =>
      expect(sessionAuth.onUpdatePassword).toHaveBeenCalledWith("new-pass-123"),
    );
  });

  it("clicking update-profile (no enrichment override) calls sessionAuth.onUpdateProfile", async () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("update-profile-button"));

    await waitFor(() =>
      expect(sessionAuth.onUpdateProfile).toHaveBeenCalledWith({
        name: "New Name",
        email: "new@example.com",
        phone: "555",
      }),
    );
  });

  it("a `useLayoutEnrichment.onUpdateProfile` override still wins over sessionAuth.onUpdateProfile", async () => {
    const sessionAuth = makeSessionAuth();
    const enrichmentOverride = vi.fn().mockResolvedValue(undefined);
    const Layout = createProductLayout({
      ...baseConfig(),
      sessionAuth,
      useLayoutEnrichment: () => ({ onUpdateProfile: enrichmentOverride }),
    });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("update-profile-button"));

    await waitFor(() => expect(enrichmentOverride).toHaveBeenCalledTimes(1));
    expect(sessionAuth.onUpdateProfile).not.toHaveBeenCalled();
  });

  it("InactivityWarning.onExtend calls sessionAuth.onExtend", async () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("inactivity-extend-button"));

    await waitFor(() => expect(sessionAuth.onExtend).toHaveBeenCalledTimes(1));
  });

  it("falls back to unfiltered `navGroupsFallback` when `useStatusPaginas` is omitted", () => {
    const sessionAuth = makeSessionAuth(); // no useStatusPaginas
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    expect(screen.getByTestId("sidebar-nav-group-count")).toHaveTextContent("1");
    expect(screen.getByTestId("sidebar-nav-item-count")).toHaveTextContent("2");
  });

  it("a role-dependent nav (`useLayoutEnrichment().navGroups`) changes the menu without unmounting the page: typed text survives", async () => {
    // The product knows the role only after its first paint: the nav grows, the page below it must not be remounted
    // (a remount resets every useState on the page: text typed right after the load vanished in the campo-de-provas run).
    let role: "unknown" | "staff" = "unknown";
    const listeners = new Set<() => void>();
    const setRole = (r: typeof role) => { role = r; listeners.forEach((l) => l()); };
    const EXTRA = { key: "extra", label: "Extra", items: [{ name: "Extra", href: "/extra", route: "extra" }] };
    const Layout = createProductLayout({
      ...baseConfig(),
      sessionAuth: makeSessionAuth(),
      useLayoutEnrichment: () => {
        const [, force] = React.useReducer((n: number) => n + 1, 0);
        React.useEffect(() => { listeners.add(force); return () => { listeners.delete(force); }; }, []);
        return { navGroups: role === "staff" ? [...NAV_GROUPS, EXTRA] : NAV_GROUPS };
      },
    });
    const Page = () => { const [v, setV] = React.useState(""); return <input aria-label="busca" value={v} onChange={(e) => setV(e.target.value)} />; };
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<QueryClientProvider client={queryClient}><Layout><Page /></Layout></QueryClientProvider>);
    fireEvent.change(screen.getByLabelText("busca"), { target: { value: "CP0034" } });
    expect(screen.getByTestId("sidebar-nav-group-count")).toHaveTextContent("1");
    act(() => setRole("staff"));
    await waitFor(() => expect(screen.getByTestId("sidebar-nav-group-count")).toHaveTextContent("2"));
    expect(screen.getByLabelText("busca")).toHaveValue("CP0034");
  });

  it("filters nav via `useStatusPaginas` when the product supplies one", () => {
    const sessionAuth: LayoutSessionAuth = {
      ...makeSessionAuth(),
      useStatusPaginas: () => ({
        data: [{ id: "1", nome_pagina: "dashboard", status: "producao" }],
      }),
    };
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    // Only "dashboard" is listed — "reports" is unlisted and therefore
    // hidden (`isPageVisible`'s documented "unlisted pages are hidden" rule).
    expect(screen.getByTestId("sidebar-nav-group-count")).toHaveTextContent("1");
    expect(screen.getByTestId("sidebar-nav-item-count")).toHaveTextContent("1");
  });

  it("prefers `sessionAuth` when BOTH `sessionAuth` and `supabase` are provided", async () => {
    const supabase = makeSupabaseClient();
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), supabase, sessionAuth });
    renderLayout(Layout);

    fireEvent.click(screen.getByTestId("logout-button"));

    await waitFor(() => expect(sessionAuth.onLogout).toHaveBeenCalledTimes(1));
    expect(supabase.auth.signOut).not.toHaveBeenCalled();
  });
});

describe("org picker gate (layout)", () => {
  it("mounts <OrgSelectionGate/> once", () => {
    renderLayout(createProductLayout({ ...baseConfig(), supabase: makeSupabaseClient() }));
    expect(screen.getAllByTestId("org-selection-gate-stub")).toHaveLength(1);
  });

  it("renders the product children INSIDE <OrgContentGate> (no content behind a required picker)", () => {
    renderLayout(createProductLayout({ ...baseConfig(), supabase: makeSupabaseClient() }));
    const gate = screen.getByTestId("org-content-gate-stub");
    expect(gate).toContainElement(screen.getByTestId("child-content"));
  });

  it("hides the header bell + AI badges while the org picker is required, restores them after", async () => {
    const stub = await import("./stubs/design-system");
    stub.orgEntryState.pending = true;
    try {
      const { unmount } = renderLayout(createProductLayout({ ...baseConfig(), supabase: makeSupabaseClient() }));
      expect(screen.queryByTestId("notification-bell-stub")).toBeNull();
      expect(screen.queryByTestId("llm-spend-badge-stub")).toBeNull();
      expect(screen.queryByTestId("ai-credit-badge-stub")).toBeNull();
      expect(screen.queryByTestId("org-switcher-stub")).toBeNull(); // the picker itself is up
      expect(screen.getByTestId("logout-button")).toBeInTheDocument(); // avatar/name stays
      unmount();
      stub.orgEntryState.pending = false;
      renderLayout(createProductLayout({ ...baseConfig(), supabase: makeSupabaseClient() }));
      expect(screen.getByTestId("notification-bell-stub")).toBeInTheDocument();
      // the AI credit card (balance + Recarregar) rides in the default AI badge stack
      expect(screen.getByTestId("ai-credit-badge-stub")).toBeInTheDocument();
      // the member org switcher (multi-org S5) rides in the header actions
      expect(screen.getByTestId("org-switcher-stub")).toBeInTheDocument();
    } finally {
      stub.orgEntryState.pending = false;
    }
  });

  it("logout ends the org selection best-effort BEFORE signOut", async () => {
    const stub = await import("./stubs/design-system");
    stub.orgSelectionCalls.length = 0;
    const supabase = makeSupabaseClient();
    renderLayout(createProductLayout({ ...baseConfig(), supabase }));
    fireEvent.click(screen.getByTestId("logout-button"));
    await waitFor(() => expect(supabase.auth.signOut).toHaveBeenCalled());
    expect(stub.orgSelectionCalls).toEqual(["end"]);
  });
});

describe("mobile sidebar drawer closes on navigation (2026-09-28 fix)", () => {
  it("closes the drawer when a nav item is picked — it used to stay open", async () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    expect(screen.getByTestId("app-shell-stub")).toHaveAttribute("data-sidebar-open", "false");

    fireEvent.click(screen.getByTestId("menu-toggle-button"));
    expect(screen.getByTestId("app-shell-stub")).toHaveAttribute("data-sidebar-open", "true");

    // The bug: `onNavigate` was never wired, so this click used to leave
    // the drawer open over the page it had just navigated to.
    fireEvent.click(screen.getByTestId("sidebar-nav-item"));
    expect(screen.getByTestId("app-shell-stub")).toHaveAttribute("data-sidebar-open", "false");
  });
});

describe("helpChat layout option", () => {
  it("mounts the HelpChatBubble organ when `helpChat` is provided", () => {
    const sessionAuth = makeSessionAuth();
    const getBaseUrl = () => "https://api.example.com";
    const getAuthToken = async () => "tok";
    const Layout = createProductLayout({
      ...baseConfig(),
      sessionAuth,
      helpChat: { title: "Assistente Teste", getBaseUrl, getAuthToken, starters: ["a", "b"] },
    });
    renderLayout(Layout);

    expect(screen.getByTestId("help-chat-bubble-stub")).toBeInTheDocument();
    expect(screen.getByTestId("help-chat-title")).toHaveTextContent("Assistente Teste");
    expect(screen.getByTestId("help-chat-starters-count")).toHaveTextContent("2");
  });

  it("renders no bubble at all when `helpChat` is omitted", () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    expect(screen.queryByTestId("help-chat-bubble-stub")).not.toBeInTheDocument();
  });
});

describe("screen-context provider (Bia v0 S2)", () => {
  it("mounts the provider around the shell, fed with the nav labels + hrefs", () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({ ...baseConfig(), sessionAuth });
    renderLayout(Layout);

    const provider = screen.getByTestId("screen-context-provider-stub");
    expect(provider.getAttribute("data-nav-hrefs")).toBe("/dashboard=Dashboard,/reports=Reports");
    expect(provider.getAttribute("data-has-resolver")).toBe("false");
    // The page children render INSIDE it, so a page's declaration reaches it.
    expect(provider).toContainElement(screen.getByTestId("child-content"));
  });

  it("passes the product's `resolveTela` through", () => {
    const sessionAuth = makeSessionAuth();
    const Layout = createProductLayout({
      ...baseConfig(),
      sessionAuth,
      screenContext: { resolveTela: () => null },
    });
    renderLayout(Layout);
    expect(screen.getByTestId("screen-context-provider-stub").getAttribute("data-has-resolver")).toBe("true");
  });
});

describe("effective org of the visit (multi-org S5b) — subtitle + role follow /api/me/access", () => {
  const TOKEN_META = { org_name: "Org Token", org_role: "member" };
  const accessFor = (org: { id: string; nome: string } | null, orgRole: string | null) => ({
    has_access: true,
    product_slug: "test",
    org,
    org_selection: {
      available: true, required: false, mfa_required: false, acting: false,
      org, home_org: null, selection_id: "sel-1", org_role: orgRole,
    },
  });

  function renderWith(metadata: Record<string, unknown>) {
    return renderLayout(createProductLayout({
      ...baseConfig(),
      useAuthStore: () => ({ user: { id: "u1", email: "u1@example.com", user_metadata: metadata } }),
      supabase: makeSupabaseClient(),
    }));
  }

  async function withAccess(data: unknown, fn: () => void) {
    const stub = await import("./stubs/design-system");
    stub.meAccessState.data = data;
    try { fn(); } finally { stub.meAccessState.data = undefined; }
  }

  it("access pending: the SSO token's org + role stand in", async () => {
    await withAccess(undefined, () => {
      renderWith(TOKEN_META);
      expect(screen.getByTestId("sidebar-subtitle")).toHaveTextContent("Org Token");
      expect(screen.getByTestId("header-user-role")).toHaveTextContent("Membro");
    });
  });

  it("after a member switch: the shell shows the NEW org's name and the role in it", async () => {
    await withAccess(accessFor({ id: "org-b", nome: "Org B" }, "manager"), () => {
      renderWith(TOKEN_META);
      expect(screen.getByTestId("sidebar-subtitle")).toHaveTextContent("Org B");
      expect(screen.getByTestId("header-user-role")).toHaveTextContent("Gerente");
    });
  });

  it("the token's admin role does not survive a switch into an org where the user is a member", async () => {
    await withAccess(accessFor({ id: "org-b", nome: "Org B" }, "member"), () => {
      renderWith({ org_name: "Org Token", org_role: "owner" });
      expect(screen.getByTestId("header-user-role")).toHaveTextContent("Membro");
      expect(screen.getByTestId("header-user-role")).not.toHaveTextContent("Administrador");
    });
  });

  it("staff acting in another org: the subtitle is the picked org (platform admin label kept)", async () => {
    await withAccess(accessFor({ id: "org-c", nome: "Cliente C" }, "admin"), () => {
      renderWith({ org_name: "NoctusAI HQ", org_role: "owner", noctus_role: "admin" });
      expect(screen.getByTestId("sidebar-subtitle")).toHaveTextContent("Cliente C");
      expect(screen.getByTestId("header-user-role")).toHaveTextContent("Administrador");
    });
  });

  it("access answered without an org: never falls back to the token's org", async () => {
    await withAccess({ has_access: false, product_slug: "test", org: null }, () => {
      renderWith(TOKEN_META);
      expect(screen.getByTestId("sidebar-subtitle")).toHaveTextContent("NoctusAI");
      expect(screen.getByTestId("sidebar-subtitle")).not.toHaveTextContent("Org Token");
    });
  });
});
