/**
 * Presentational primitives of the processos screens, built for readers who are older and not used to computers
 * (rev6 section 3): body text 18 px, nothing under 16 px, no light-grey text, targets 48 px, a focus ring you can see,
 * errors in words next to what failed. Fix the size HERE, never per screen.
 */
import * as React from "react";
import { AlertCircle, Loader2 } from "lucide-react";
import { Badge, Button, Skeleton, type ButtonProps } from "@noctusai/lib/design-system";

import { semProcessos } from "../errors";
import type { WithSignals } from "../hooks";

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");

/** Root class of every screen: 18 px body, relaxed lines. */
export const PAGE = "mx-auto w-full max-w-3xl space-y-5 text-lg leading-relaxed text-foreground";
const FOCO = "focus-visible:outline-hidden focus-visible:ring-4 focus-visible:ring-ring focus-visible:ring-offset-2";

export function Card({ children, className, as: Tag = "section", ...rest }: React.HTMLAttributes<HTMLElement> & { as?: "section" | "div" | "form" | "article"; noValidate?: boolean }) {
  return (
    <Tag className={cx("space-y-4 rounded-xl border border-border bg-card p-5", className)} {...(rest as object)}>
      {children}
    </Tag>
  );
}

export function Btn({ className, busy, children, ...props }: ButtonProps & { busy?: boolean }) {
  return (
    <Button className={cx("min-h-12 px-5 text-lg", FOCO, className)} disabled={props.disabled || busy} aria-busy={busy || undefined} {...props}>
      {busy ? <Loader2 className="mr-2 h-5 w-5 animate-spin" aria-hidden="true" /> : null}
      {children}
    </Button>
  );
}

export function Pill({ pressed, onClick, children }: { pressed: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={cx(
        "inline-flex min-h-12 items-center rounded-full border-2 px-5 text-lg font-medium",
        FOCO,
        pressed ? "border-primary bg-primary text-primary-foreground" : "border-foreground/40 bg-background text-foreground hover:bg-accent",
      )}
    >
      {pressed ? <span aria-hidden="true" className="mr-2">✓</span> : null}
      {children}
    </button>
  );
}

/** Secondary text: still 16 px+ and dark enough (4.5:1), never a pale grey. */
export const Meta = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <p className={cx("text-base text-foreground/80", className)}>{children}</p>
);

export function Chip({ tone = "muted", children }: { tone?: "muted" | "ok" | "warn" | "err" | "info"; children: React.ReactNode }) {
  const cls = {
    muted: "",
    ok: "border-green-700/50 bg-green-600/10 text-green-900 dark:text-green-300",
    warn: "border-amber-600/60 bg-amber-500/15 text-amber-950 dark:text-amber-200",
    err: "border-destructive/60 bg-destructive/10 text-foreground",
    info: "border-primary/40 bg-primary/10 text-foreground",
  }[tone];
  return <Badge variant="muted" className={cx("px-3 py-1 text-base", cls)}>{children}</Badge>;
}

export function ListSkeleton({ rows = 3, label = "Carregando" }: { rows?: number; label?: string }) {
  return (
    <div className="space-y-3" aria-busy="true">
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} height={96} width="100%" rounded="lg" announce={i === 0} label={label} />
      ))}
    </div>
  );
}

/** An error in words, next to what failed, until it is fixed. Icon + text: colour is never the only signal. */
export function Alerta({ children, id, className, onAtualizar }: { children: React.ReactNode; id?: string; className?: string; onAtualizar?: () => void }) {
  return (
    <div id={id} role="alert" className={cx("flex items-start gap-3 rounded-lg border-2 border-destructive bg-destructive/10 p-4 text-lg text-foreground", className)}>
      <AlertCircle className="mt-1 h-6 w-6 shrink-0 text-destructive" aria-hidden="true" />
      <div className="min-w-0 flex-1 space-y-2">
        <p>{children}</p>
        {onAtualizar ? <Btn type="button" variant="outline" onClick={onAtualizar}>Atualizar</Btn> : null}
      </div>
    </div>
  );
}

/** `org_sem_processos`: not an error, a calm statement (the org switch lives in the header). */
export function SemProcessos() {
  return (
    <Card as="div" className="text-center" data-testid="sem-processos">
      <h1 className="text-2xl font-bold">Esta organização não usa Processos de venda</h1>
      <p>Se você trabalha em outra organização, troque de organização no topo da página.</p>
    </Card>
  );
}

function ErroLeitura({ q }: { q: WithSignals<unknown> }) {
  return (
    <Card as="div" data-testid="erro-leitura">
      <Alerta>Não consegui carregar esta página. Confira sua internet e tente de novo.</Alerta>
      <Btn type="button" variant="outline" onClick={() => void q.refetch()}>Tentar de novo</Btn>
    </Card>
  );
}

/** The states of a query in one place: skeleton (no data yet) -> error (no data) -> empty -> content. A refetch never blanks the content. */
export function Estados<T>({ q, vazio, isEmpty, skeletonRows, children }: {
  q: WithSignals<T>;
  vazio: React.ReactNode;
  isEmpty?: (d: T) => boolean;
  skeletonRows?: number;
  children: (d: T) => React.ReactNode;
}) {
  if (q.showSkeleton) return <ListSkeleton rows={skeletonRows} />;
  if (q.isError && !q.data) return semProcessos(q.error) ? <SemProcessos /> : <ErroLeitura q={q} />;
  if (q.data === undefined) return null;
  if (isEmpty?.(q.data)) return <>{vazio}</>;
  return <>{children(q.data)}</>;
}

export const Vazio = ({ children }: { children: React.ReactNode }) => (
  <p className="rounded-xl border-2 border-dashed border-foreground/30 p-6 text-center text-lg text-foreground">{children}</p>
);

/** A VISIBLE label above the control, a hint under it, and the error right there (`aria-describedby` set by the caller via `${id}-erro`). */
export function Field({ id, label, children, hint, erro }: { id: string; label: string; children: React.ReactNode; hint?: string; erro?: string | null }) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-lg font-semibold text-foreground">{label}</label>
      {hint ? <p id={`${id}-hint`} className="text-base text-foreground/80">{hint}</p> : null}
      {children}
      {erro ? <p id={`${id}-erro`} role="alert" className="flex items-start gap-2 text-base font-medium text-foreground"><AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-destructive" aria-hidden="true" />{erro}</p> : null}
    </div>
  );
}
/** Props that tie a control to its Field's hint/error. */
export const campoProps = (id: string, erro?: string | null, hint?: string) => ({
  id,
  "aria-invalid": erro ? true : undefined,
  "aria-describedby": [hint ? `${id}-hint` : "", erro ? `${id}-erro` : ""].filter(Boolean).join(" ") || undefined,
});

export const INPUT = cx("h-12 w-full rounded-lg border-2 border-foreground/50 bg-background px-3 text-lg text-foreground placeholder:text-foreground/60 disabled:opacity-60 aria-[invalid=true]:border-destructive", FOCO);
export const TEXTAREA = cx("min-h-[112px] w-full rounded-lg border-2 border-foreground/50 bg-background px-3 py-2 text-lg text-foreground placeholder:text-foreground/60 aria-[invalid=true]:border-destructive", FOCO);

/** A new screen starts at the top (the old scroll position survived navigation) and names itself for the tab and screen readers. */
export function useAoAbrir(titulo: string): void {
  React.useEffect(() => {
    window.scrollTo(0, 0);
    document.querySelector("main")?.scrollTo?.(0, 0);
    document.title = `${titulo} · Processos de venda`;
  }, [titulo]);
}
