/**
 * `<SectionTabsPage/>` -- a settings-style page whose sections are tabs AND sub-routes.
 *
 * Mount it under a splat route (`<Route path="/configuracoes/*" .../>`) with the same `basePath`; it owns the
 * URL <-> tab sync so no product hand-rolls it: a section is deep-linkable (`/configuracoes/conexoes`), the browser
 * back button works, and the bare `basePath` or a segment it does not know (typo, stale bookmark) redirects
 * (replace) to the canonical URL of the first section, keeping `?query` and `#hash` (OAuth return links such as `?calendar=connected`). The page grows by adding an entry to `sections` -- nothing
 * else changes.
 *
 * Only the ACTIVE section is rendered (a section that loads data does not fetch while another tab is open).
 * `visible: false` hides a section the viewer may not use (UX gate only -- the server enforces the real one); if
 * every section is hidden nothing is rendered, never an empty shell.
 */
import * as React from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';

import { Tabs, TabsList, TabsTrigger } from '../../design-system/ui/tabs';
import { cn } from '../../utils';

export interface SectionTab {
  /** URL segment (`/<basePath>/<key>`), lowercase, no slashes. */
  key: string;
  label: string;
  icon?: React.ReactNode;
  /** `false` hides the tab and its route. Default true. */
  visible?: boolean;
  /** Small marker after the label (an unread count, a dot). The caller keeps its own accessible text in it. */
  badge?: React.ReactNode;
  render: () => React.ReactNode;
}

export interface SectionTabsPageProps {
  /** URL prefix the splat route is mounted at, e.g. `/configuracoes` (no trailing slash). */
  basePath: string;
  title: string;
  description?: string;
  sections: SectionTab[];
  className?: string;
  /**
   * Named seam: replaces the `title`/`description` block with the caller's own header (a record page whose heading is the
   * record, with its actions). The caller then owns the page's `<h1>`; `title` stays the tab list's accessible name.
   */
  header?: React.ReactNode;
  /** `comfortable` = 44 px tabs with 16 px labels (older users). Default keeps the settings look. */
  density?: 'default' | 'comfortable';
  /**
   * `underline` = a plain row of links with a 3 px line under the active one (a work screen's tabs), instead of the pill group.
   * Same Radix tabs underneath: keyboard, roles and URL sync are identical. Default `pill`.
   */
  variant?: 'pill' | 'underline';
}

const trimBase = (basePath: string) => basePath.replace(/\/+$/, '');

export function SectionTabsPage({ basePath, title, description, sections, className, header, density = 'default', variant = 'pill' }: SectionTabsPageProps) {
  const base = trimBase(basePath);
  const { pathname, search, hash } = useLocation();
  const navigate = useNavigate();
  const shown = sections.filter((s) => s.visible !== false);
  if (shown.length === 0) return null;

  const rest = (pathname.startsWith(base) ? pathname.slice(base.length) : '').replace(/^\/+|\/+$/g, '');
  const active = shown.find((s) => s.key === rest);
  if (!active) return <Navigate to={`${base}/${shown[0].key}${search}${hash}`} replace />;

  return (
    <div className={cn('space-y-4', className)} data-testid="section-tabs-page">
      {header ?? (
        <div>
          <h1 className="text-2xl font-bold text-foreground">{title}</h1>
          {description ? <p className="text-sm text-muted-foreground">{description}</p> : null}
        </div>
      )}
      <Tabs value={active.key} onValueChange={(key) => navigate(`${base}/${key}`)}>
        {/* A row that never wraps: on a narrow screen it scrolls sideways instead of breaking into lines. */}
        <div className="relative -mx-1 max-w-full overflow-x-auto px-1 pb-1" data-testid="section-tabs-scroll">
          <TabsList
            aria-label={title}
            className={cn(
              density === 'comfortable' && 'h-11',
              variant === 'underline' && 'h-auto w-full min-w-max justify-start gap-1 rounded-none border-b border-border bg-transparent p-0',
            )}
          >
            {shown.map((s) => (
              <TabsTrigger
                key={s.key}
                value={s.key}
                data-testid={`section-tab-${s.key}`}
                className={cn(
                  density === 'comfortable' && 'h-9 px-4 text-base',
                  variant === 'underline' &&
                    'h-auto rounded-none border-b-[3px] border-transparent bg-transparent px-3.5 py-3 text-base font-medium text-muted-foreground shadow-none data-[state=active]:border-primary data-[state=active]:bg-transparent data-[state=active]:font-bold data-[state=active]:text-foreground data-[state=active]:shadow-none',
                )}
              >
                {s.icon ? <span className="mr-1.5 inline-flex">{s.icon}</span> : null}
                {s.label}
                {s.badge ? <span className="ml-2 inline-flex">{s.badge}</span> : null}
              </TabsTrigger>
            ))}
          </TabsList>
        </div>
      </Tabs>
      <div role="tabpanel" aria-label={active.label} data-testid={`section-panel-${active.key}`}>
        {active.render()}
      </div>
    </div>
  );
}
