/**
 * Fronts (frentes) — the per-principal access slice a nav item belongs to (one-agentic-ops ADR §A).
 *
 * `GET /api/frentes/me` answers which fronts the signed-in user holds and whether enforcement is on:
 * - modo `desligado` | `observar` → nothing is hidden (observe-only rollout);
 * - modo `aplicar` → an item declaring `frente` is hidden unless the user is admin or holds the front.
 * UX only — the server enforces (`require_front`).
 *
 * Loading never lies: while the answer is pending (or failed) `filterNavByFronts` shows everything,
 * exactly as the nav renders today — no flash-hide.
 */
import { useQuery } from '@tanstack/react-query';

export type FrontModo = 'desligado' | 'observar' | 'aplicar';
export type FrontNivel = 'read' | 'write';

export interface FrontGrant {
  key: string;
  label: string;
  nivel: FrontNivel;
}

export interface FrontsMe {
  modo: FrontModo;
  frentes: FrontGrant[];
  is_admin: boolean;
}

export const frontsKeys = {
  all: ['frentes'] as const,
  me: () => [...frontsKeys.all, 'me'] as const,
};

/** Fetcher for `GET /api/frentes/me`, injected by the product (lib stays infra-free, like usePageStatus). */
export type FetchFronts = () => Promise<FrontsMe>;

const NO_FETCH: FetchFronts = () => Promise.reject(new Error('useFronts: no fetcher'));

/** No fetcher, or `enabled=false` (no `frente`-tagged nav) ⇒ never calls an endpoint the product lacks. */
export function useFronts(fetchFronts?: FetchFronts, enabled = true) {
  const query = useQuery<FrontsMe>({
    queryKey: frontsKeys.me(),
    queryFn: fetchFronts ?? NO_FETCH,
    staleTime: 5 * 60 * 1000,
    enabled: enabled && !!fetchFronts,
  });
  return {
    fronts: query.data,
    showSkeleton: query.isPending && !query.data,
    isRefreshing: query.isFetching && !!query.data,
  };
}

/** write ⊇ read. Pending data (undefined) = allowed (UX never hides on unknown). */
export function canFront(
  key: string,
  nivel: FrontNivel,
  fronts: FrontsMe | undefined | null,
): boolean {
  if (!fronts) return true;
  if (fronts.modo !== 'aplicar' || fronts.is_admin) return true;
  const grant = fronts.frentes.find((f) => f.key === key);
  if (!grant) return false;
  return nivel === 'read' ? true : grant.nivel === 'write';
}

/**
 * Hide nav items declaring `frente` the user lacks (read level), recursing through sub-groups and
 * dropping groups left empty. Items/groups without `frente` are never touched. Composable before or
 * after `filterNavByPageStatus` (it keeps every other field, incl. `route`).
 */
export function filterNavByFronts<
  G extends { items: T[]; groups?: G[]; frente?: string },
  T extends { frente?: string },
>(groups: G[], fronts: FrontsMe | undefined | null): G[] {
  if (!fronts || fronts.modo !== 'aplicar' || fronts.is_admin) return groups;
  const visible = (f?: string) => !f || canFront(f, 'read', fronts);
  const walk = (g: G): G | null => {
    if (!visible(g.frente)) return null;
    const items = g.items.filter((i) => visible(i.frente));
    const sub = (g.groups ?? []).map(walk).filter((x): x is G => x !== null);
    const hadContent = g.items.length > 0 || (g.groups?.length ?? 0) > 0;
    if (hadContent && items.length === 0 && sub.length === 0) return null;
    const out: G = { ...g, items };
    if (g.groups) out.groups = sub;
    return out;
  };
  return groups.map(walk).filter((x): x is G => x !== null);
}
