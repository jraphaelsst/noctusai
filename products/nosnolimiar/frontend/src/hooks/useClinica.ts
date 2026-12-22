/** The clinic's zone, its clock and the screen size: what the calendar and the date labels are drawn from. */
import * as React from "react";
import { formatSessionWhen, zonedParts } from "@noctusai/lib";

import { clientsHooks } from "@/lib/crm";

/** The clinic's zone (São Paulo until the server's config answers). */
export function useFuso(): string {
  return clientsHooks.useClientsConfig().data?.timezone || "America/Sao_Paulo";
}

/** `seg, 28/12/2026 14:00` in the clinic's zone. */
export function useQuando(): (iso: string | null | undefined) => string {
  const tz = useFuso();
  return React.useCallback((iso) => formatSessionWhen(iso, tz), [tz]);
}

/** The clinic's wall clock as a local `Date` (what the grid compares days with); ticks every minute. */
export function useAgora(tz: string): Date {
  const [ms, setMs] = React.useState(() => Date.now());
  React.useEffect(() => {
    // poll-budget: 60s; 0 calls/tick (only re-reads the device clock); worst 0/day per open tab; hidden=runs
    const t = setInterval(() => setMs(Date.now()), 60_000);
    return () => clearInterval(t);
  }, []);
  return React.useMemo(() => {
    const p = zonedParts(new Date(ms).toISOString(), tz);
    return p ? new Date(`${p.date}T${p.time}:00`) : new Date(ms);
  }, [ms, tz]);
}

const PHONE = "(max-width: 767px)";
const mql = () => (typeof window !== "undefined" && typeof window.matchMedia === "function" ? window.matchMedia(PHONE) : null);
const subscribe = (cb: () => void) => {
  const m = mql();
  m?.addEventListener("change", cb);
  return () => m?.removeEventListener("change", cb);
};
export const useCelular = (): boolean => React.useSyncExternalStore(subscribe, () => mql()?.matches ?? false, () => false);
