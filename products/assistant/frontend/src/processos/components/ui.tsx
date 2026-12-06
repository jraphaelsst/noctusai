/** Small presentational primitives of the processos screens (mobile-first: 44 px touch targets, tokens only). */
import * as React from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, Loader2 } from "lucide-react";
import { Badge, Button, Skeleton, type ButtonProps } from "@noctusai/lib/design-system";
import { QueryErrorState } from "@noctusai/lib";

import type { WithSignals } from "../hooks";

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");

export function Card({ children, className, as: Tag = "section", ...rest }: React.HTMLAttributes<HTMLElement> & { as?: "section" | "div" | "form" | "article"; noValidate?: boolean }) {
  return (
    <Tag className={cx("rounded-lg border border-border bg-card p-4 space-y-3", className)} {...(rest as object)}>
      {children}
    </Tag>
  );
}

export function Btn({ className, busy, children, ...props }: ButtonProps & { busy?: boolean }) {
  return (
    <Button className={cx("min-h-11 px-4 text-sm", className)} disabled={props.disabled || busy} aria-busy={busy || undefined} {...props}>
      {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" /> : null}
      {children}
    </Button>
  );
}

export function Pill({ pressed, onClick, children, count }: { pressed: boolean; onClick: () => void; children: React.ReactNode; count?: number }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={cx(
        "inline-flex min-h-11 items-center gap-2 rounded-full border px-4 text-sm font-medium focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring",
        pressed ? "border-primary bg-primary text-primary-foreground" : "border-border bg-background text-foreground hover:bg-accent",
      )}
    >
      {children}
      {count != null ? <span className={cx("rounded-full px-2 text-xs", pressed ? "bg-primary-foreground/20" : "bg-muted")}>{count}</span> : null}
    </button>
  );
}

export const Meta = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <p className={cx("text-xs text-muted-foreground", className)}>{children}</p>
);

export function Chip({ tone = "muted", children }: { tone?: "muted" | "ok" | "warn" | "err" | "info"; children: React.ReactNode }) {
  const cls = {
    muted: "",
    ok: "border-green-600/30 bg-green-600/10 text-green-700 dark:text-green-400",
    warn: "border-amber-500/40 bg-amber-500/10 text-amber-700 dark:text-amber-400",
    err: "border-destructive/40 bg-destructive/10 text-destructive",
    info: "border-primary/30 bg-primary/10 text-primary",
  }[tone];
  return <Badge variant="muted" className={cls}>{children}</Badge>;
}

export function Voltar({ to, children }: { to: string; children: React.ReactNode }) {
  return (
    <Link to={to} className="inline-flex min-h-11 items-center gap-1 text-sm text-primary hover:underline">
      <ChevronLeft className="h-4 w-4" aria-hidden="true" />
      {children}
    </Link>
  );
}

export function ListSkeleton({ rows = 4, label = "Carregando" }: { rows?: number; label?: string }) {
  return (
    <div className="space-y-3" aria-busy="true">
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} height={84} width="100%" rounded="lg" announce={i === 0} label={label} />
      ))}
    </div>
  );
}

/** The four states of a query in one place: skeleton (no data yet) -> error (no data) -> empty -> content. A background refetch never blanks the content. */
export function Estados<T>({ q, vazio, isEmpty, skeletonRows, titleLoad, children }: {
  q: WithSignals<T>;
  vazio: React.ReactNode;
  isEmpty?: (d: T) => boolean;
  skeletonRows?: number;
  titleLoad?: string;
  children: (d: T) => React.ReactNode;
}) {
  if (q.showSkeleton) return <ListSkeleton rows={skeletonRows} />;
  if (q.isError && !q.data) return <QueryErrorState query={q} title={titleLoad} />;
  if (q.data === undefined) return null;
  if (isEmpty?.(q.data)) return <>{vazio}</>;
  return <>{children(q.data)}</>;
}

export const Vazio = ({ children }: { children: React.ReactNode }) => (
  <p className="rounded-lg border border-dashed border-border p-6 text-center text-sm text-muted-foreground">{children}</p>
);

export function Field({ id, label, children, hint }: { id: string; label: string; children: React.ReactNode; hint?: string }) {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-foreground">{label}</label>
      {children}
      {hint ? <p className="text-xs text-muted-foreground">{hint}</p> : null}
    </div>
  );
}
export const INPUT = "h-11 w-full rounded-md border border-input bg-background px-3 text-base focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50";
export const TEXTAREA = "min-h-[88px] w-full rounded-md border border-input bg-background px-3 py-2 text-base focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring";
