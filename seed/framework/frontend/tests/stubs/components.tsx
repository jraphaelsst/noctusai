/**
 * Test-time stub for `@noctusai/lib/components`.
 *
 * `layout.tsx` imports `HelpChatBubble` from here (the `helpChat` layout
 * option, 2026-09-28). The REAL component pulls `react-markdown` +
 * `remark-gfm` + `rehype-slug` (for rendering streamed assistant replies) —
 * not installed in this package for the same reason `design-system.tsx`
 * stubs the Radix/lucide surface: this harness tests FRAMEWORK wiring, not
 * organ internals (those are `seed/lib/frontend`'s own test suite —
 * `HelpChatBubble.test.tsx`).
 */
import React from "react";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const HelpChatBubble: React.FC<any> = ({ title, endpoint, starters }) => (
  <div data-testid="help-chat-bubble-stub">
    <span data-testid="help-chat-title">{title}</span>
    <span data-testid="help-chat-endpoint">{endpoint ?? ""}</span>
    <span data-testid="help-chat-starters-count">{starters?.length ?? 0}</span>
  </div>
);

/** Real one needs a QueryClientProvider; its own suite is seed/lib/frontend/src/components/JobPollingPausedNotice.test.tsx. */
export const JobPollingPausedNotice: React.FC = () => null;

/**
 * Screen-context organ stub: the real one needs react-router's context hooks
 * only through `useInRouterContext`, but this harness tests layout wiring, so
 * the provider is a pass-through that records it was mounted.
 */
export const ScreenContextAutoProvider: React.FC<{
  children?: React.ReactNode;
  navItems?: { href: string; label: string }[];
  resolveTela?: unknown;
}> = ({ children, navItems, resolveTela }) => (
  <div
    data-testid="screen-context-provider-stub"
    data-nav-hrefs={(navItems ?? []).map((i) => `${i.href}=${i.label}`).join(",")}
    data-has-resolver={String(typeof resolveTela === "function")}
  >
    {children}
  </div>
);

/** Suporte bubble stub (the `helpChat.suporteApi` branch); its own suite is seed/lib/frontend/src/components/suporte/suporte.test.tsx. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const SuporteHelpChat: React.FC<any> = ({ title }) => (
  <div data-testid="suporte-help-chat-stub">
    <span data-testid="help-chat-title">{title}</span>
  </div>
);
