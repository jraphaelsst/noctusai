/**
 * Primitives of the work-screen standard (KB § PATTERNS/frontend/work-screen-standard.md): the page root, the compact header, the
 * button, the choice pill, the muted text and the tag. Domain-free. Sizes come from `tokens.ts`; fix them HERE, never per screen.
 * Built for readers who are older and not used to computers: body text 16 px, secondary 14 px at AA contrast, controls 46 px with
 * room between them, a focus ring you can see, hairline borders (structure felt, not seen).
 */
import * as React from 'react';
import { Loader2 } from 'lucide-react';

import { Badge } from '../../design-system/ui/Badge';
import { Button, type ButtonProps } from '../../design-system/ui/Button';

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ');

/** Root class of every work screen: 16 px body, relaxed lines, the one page column. */
export const WORK_PAGE = 'mx-auto w-full max-w-[1320px] space-y-6 text-base leading-normal text-foreground';
export const WORK_FOCUS = 'focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background';
/** The focus outline of the kit's own controls (3 px, offset, the primary at 55 %). */
export const WORK_OUTLINE = 'focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55';
/** A primary action drawn as a link (`<Link>` / `<a>`): the same look as `WorkButton variant="primary"`. */
export const WORK_PRIMARY_LINK = `inline-flex min-h-[46px] items-center justify-center rounded-[11px] border border-primary bg-primary px-[18px] font-semibold text-primary-foreground transition hover:brightness-95 ${WORK_OUTLINE} max-sm:w-full`;
/** A secondary action drawn as a trigger: bordered, 46 px. */
export const WORK_SECONDARY_TRIGGER = `inline-flex min-h-[46px] items-center gap-2 rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 ${WORK_OUTLINE}`;

/** The root of a work screen: carries the `ws` look (palette, 16 px text) and the page column. */
export const WorkScreen = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(function WorkScreen({ className, ...rest }, ref) {
  return <div ref={ref} className={cx('ws', WORK_PAGE, className)} {...rest} />;
});

/** The compact header: a 30 px title (26 px on a phone) and ONE primary action at the right. Nothing else belongs here. */
export function WorkHeader({ title, action, className }: { title: React.ReactNode; action?: React.ReactNode; className?: string }) {
  return (
    <div className={cx('flex flex-wrap items-center justify-between gap-3', className)}>
      <h1 className="text-[26px] font-bold leading-[1.1] [text-wrap:balance] sm:text-[30px]">{title}</h1>
      {action}
    </div>
  );
}

export function WorkButton({ className, busy, children, variant, ...props }: ButtonProps & { busy?: boolean }) {
  const cheio = variant === 'primary';
  return (
    <Button variant={variant}
      className={cx('min-h-[46px] rounded-[11px] border px-[18px] text-base font-semibold transition hover:brightness-95 active:scale-[0.97] motion-reduce:transition-none motion-reduce:active:scale-100 disabled:opacity-50',
        'focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55 focus-visible:ring-0 focus-visible:ring-offset-0',
        cheio ? 'border-primary bg-primary text-primary-foreground hover:bg-primary' : 'border-border bg-background text-foreground hover:bg-background', className)}
      disabled={props.disabled || busy} aria-busy={busy || undefined} {...props}>
      {busy ? <Loader2 className="mr-2 h-5 w-5 animate-spin" aria-hidden="true" /> : null}
      {children}
    </Button>
  );
}

/** A choice that reads as a button: one tap, the chosen one is filled and carries a check (never colour alone). */
export function ChoicePill({ pressed, onClick, children, className }: { pressed: boolean; onClick: () => void; children: React.ReactNode; className?: string }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={cx(
        'inline-flex min-h-11 items-center rounded-full border px-4 text-base font-medium transition-colors duration-150 motion-reduce:transition-none',
        WORK_FOCUS,
        pressed ? 'border-primary bg-primary text-primary-foreground' : 'border-border bg-background text-foreground hover:bg-accent',
        className,
      )}
    >
      {pressed ? <span aria-hidden="true" className="mr-2">✓</span> : null}
      {children}
    </button>
  );
}

/** Secondary text: 14 px, muted but at AA contrast. */
export const MutedText = ({ children, className, ...rest }: React.HTMLAttributes<HTMLParagraphElement>) => (
  <p className={cx('text-sm text-muted-foreground', className)} {...rest}>{children}</p>
);

export type WorkTone = 'muted' | 'ok' | 'warn' | 'err' | 'info';

/** A small tag: tinted border and surface, 14 px text. */
export function WorkTag({ tone = 'muted', children }: { tone?: WorkTone; children: React.ReactNode }) {
  const cls = {
    muted: '',
    ok: 'border-green-700/50 bg-green-600/10 text-green-900 dark:text-green-300',
    warn: 'border-amber-600/60 bg-amber-500/15 text-amber-950 dark:text-amber-200',
    err: 'border-destructive/60 bg-destructive/10 text-foreground',
    info: 'border-primary/40 bg-primary/10 text-foreground',
  }[tone];
  return <Badge variant="muted" className={cx('px-2.5 py-0.5 text-sm font-medium', cls)}>{children}</Badge>;
}

/** A small status pill with a dot: the word carries the meaning, the colour only helps. */
export function ToneDot({ tone = 'muted', children }: { tone?: WorkTone; children: React.ReactNode }) {
  const dot = { muted: 'bg-muted-foreground', ok: 'bg-green-600', warn: 'bg-amber-500', err: 'bg-destructive', info: 'bg-primary' }[tone];
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border border-border px-2.5 py-0.5 text-sm font-medium text-foreground">
      <span aria-hidden="true" className={cx('h-1.5 w-1.5 rounded-full', dot)} />
      {children}
    </span>
  );
}

/** Quiet section heading inside a tab. */
export const WorkHeading = ({ children, id }: { children: React.ReactNode; id?: string }) => (
  <h2 id={id} className="text-base font-semibold text-foreground">{children}</h2>
);

/** A new screen starts at the top (the old scroll position survived navigation) and names itself for the tab and screen readers. */
export function useOnOpen(title: string): void {
  React.useEffect(() => {
    window.scrollTo(0, 0);
    document.querySelector('main')?.scrollTo?.(0, 0);
    document.title = title;
  }, [title]);
}

export function useDebouncedValue<T>(value: T, ms = 300): T {
  const [v, setV] = React.useState(value);
  React.useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}
