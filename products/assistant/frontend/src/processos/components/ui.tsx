/**
 * Presentational primitives of the processos screens, built for readers who are older and not used to computers
 * (rev8): body text 16 px, secondary text 14 px at AA contrast, targets 44 px with room between them, a focus ring you can see,
 * errors in words next to what failed, hairline borders (structure felt, not seen). Fix the size HERE, never per screen.
 */
import * as React from "react";
import { AlertCircle, Loader2 } from "lucide-react";
import { Badge, Button, Skeleton, type ButtonProps } from "@noctusai/lib/design-system";

import { semProcessos } from "../errors";
import type { WithSignals } from "../hooks";

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");

/** Root class of every screen: 18 px body, relaxed lines. */
export const PAGE = "mx-auto w-full max-w-[1320px] space-y-6 text-base leading-normal text-foreground";
export const FOCO = "focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background";

export function Card({ children, className, as: Tag = "section", ...rest }: React.HTMLAttributes<HTMLElement> & { as?: "section" | "div" | "form" | "article"; noValidate?: boolean }) {
  return (
    <Tag className={cx("space-y-4 rounded-lg border border-border bg-card p-5", className)} {...(rest as object)}>
      {children}
    </Tag>
  );
}

export function Btn({ className, busy, children, variant, ...props }: ButtonProps & { busy?: boolean }) {
  const cheio = variant === "primary";
  return (
    <Button variant={variant}
      className={cx("min-h-[46px] rounded-[11px] border px-[18px] text-base font-semibold transition hover:brightness-95 active:scale-[0.97] motion-reduce:transition-none motion-reduce:active:scale-100 disabled:opacity-50",
        "focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55 focus-visible:ring-0 focus-visible:ring-offset-0",
        cheio ? "border-primary bg-primary text-primary-foreground hover:bg-primary" : "border-border bg-background text-foreground hover:bg-background", className)}
      disabled={props.disabled || busy} aria-busy={busy || undefined} {...props}>
      {busy ? <Loader2 className="mr-2 h-5 w-5 animate-spin" aria-hidden="true" /> : null}
      {children}
    </Button>
  );
}

/** A choice that reads as a button: one tap, the chosen one is filled and carries a check (never colour alone). */
export function Pill({ pressed, onClick, children, className }: { pressed: boolean; onClick: () => void; children: React.ReactNode; className?: string }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={cx(
        "inline-flex min-h-11 items-center rounded-full border px-4 text-base font-medium transition-colors duration-150 motion-reduce:transition-none",
        FOCO,
        pressed ? "border-primary bg-primary text-primary-foreground" : "border-border bg-background text-foreground hover:bg-accent",
        className,
      )}
    >
      {pressed ? <span aria-hidden="true" className="mr-2">✓</span> : null}
      {children}
    </button>
  );
}

/** Secondary text: 14 px, muted but at AA contrast. */
export const Meta = ({ children, className, ...rest }: React.HTMLAttributes<HTMLParagraphElement>) => (
  <p className={cx("text-sm text-muted-foreground", className)} {...rest}>{children}</p>
);

export function Chip({ tone = "muted", children }: { tone?: "muted" | "ok" | "warn" | "err" | "info"; children: React.ReactNode }) {
  const cls = {
    muted: "",
    ok: "border-green-700/50 bg-green-600/10 text-green-900 dark:text-green-300",
    warn: "border-amber-600/60 bg-amber-500/15 text-amber-950 dark:text-amber-200",
    err: "border-destructive/60 bg-destructive/10 text-foreground",
    info: "border-primary/40 bg-primary/10 text-foreground",
  }[tone];
  return <Badge variant="muted" className={cx("px-2.5 py-0.5 text-sm font-medium", cls)}>{children}</Badge>;
}

export function ListSkeleton({ rows = 3, label = "Carregando" }: { rows?: number; label?: string }) {
  return (
    <div className="space-y-3" aria-busy="true">
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} height={56} width="100%" rounded="lg" announce={i === 0} label={label} />
      ))}
    </div>
  );
}

/** An error in words, next to what failed, until it is fixed. Icon + text: colour is never the only signal. */
export function Alerta({ children, id, className, onAtualizar }: { children: React.ReactNode; id?: string; className?: string; onAtualizar?: () => void }) {
  return (
    <div id={id} role="alert" className={cx("flex items-start gap-3 rounded-lg border border-destructive/60 bg-destructive/10 p-3 text-base text-foreground", className)}>
      <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-destructive" aria-hidden="true" />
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
      <h1 className="text-xl font-semibold">Esta organização não usa Processos de venda</h1>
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
  <p className="rounded-lg border border-dashed border-border p-6 text-center text-base text-muted-foreground">{children}</p>
);

/** A VISIBLE label above the control, a hint under it, and the error right there (`aria-describedby` set by the caller via `${id}-erro`). */
export function Field({ id, label, children, hint, erro, oculto }: { id: string; label: string; children: React.ReactNode; hint?: string; erro?: string | null; oculto?: boolean }) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className={oculto ? "sr-only" : "block text-base font-medium text-foreground"}>{label}</label>
      {hint ? <p id={`${id}-hint`} className="text-sm text-muted-foreground">{hint}</p> : null}
      {children}
      {erro ? <p id={`${id}-erro`} role="alert" className="flex items-start gap-2 text-base font-medium text-foreground"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" aria-hidden="true" />{erro}</p> : null}
    </div>
  );
}
/** Props that tie a control to its Field's hint/error. */
export const campoProps = (id: string, erro?: string | null, hint?: string) => ({
  id,
  "aria-invalid": erro ? true : undefined,
  "aria-describedby": [hint ? `${id}-hint` : "", erro ? `${id}-erro` : ""].filter(Boolean).join(" ") || undefined,
});

export const INPUT = cx("h-11 w-full rounded-md border border-input bg-background px-3 text-base text-foreground placeholder:text-muted-foreground disabled:opacity-60 aria-[invalid=true]:border-destructive", FOCO);
export const TEXTAREA = cx("min-h-[96px] w-full rounded-md border border-input bg-background px-3 py-2 text-base text-foreground placeholder:text-muted-foreground aria-[invalid=true]:border-destructive", FOCO);

/** A new screen starts at the top (the old scroll position survived navigation) and names itself for the tab and screen readers. */
export function useAoAbrir(titulo: string): void {
  React.useEffect(() => {
    window.scrollTo(0, 0);
    document.querySelector("main")?.scrollTo?.(0, 0);
    document.title = `${titulo} · Processos de venda`;
  }, [titulo]);
}

/** A small status pill with a dot: the word carries the meaning, the colour only helps. */
export function Estado({ tom = "muted", children }: { tom?: "muted" | "ok" | "warn" | "err" | "info"; children: React.ReactNode }) {
  const dot = { muted: "bg-muted-foreground", ok: "bg-green-600", warn: "bg-amber-500", err: "bg-destructive", info: "bg-primary" }[tom];
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border border-border px-2.5 py-0.5 text-sm font-medium text-foreground">
      <span aria-hidden="true" className={cx("h-1.5 w-1.5 rounded-full", dot)} />
      {children}
    </span>
  );
}

/** Quiet section heading inside a tab. */
export const Titulo = ({ children, id }: { children: React.ReactNode; id?: string }) => (
  <h2 id={id} className="text-base font-semibold text-foreground">{children}</h2>
);

export function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = React.useState(value);
  React.useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}
