/**
 * The detail page of the standard: a way back, the title, a thin stage bar, subtabs (SectionTabsPage, real URLs), and under them ONE
 * tinted next-step card beside a small facts box. One thing at a time: a page never opens several panels at once.
 */
import type { CSSProperties, HTMLAttributes, ReactNode } from 'react';
import { Link } from 'react-router-dom';

import { WORK_OUTLINE, cx } from './primitives';

/** A surface: white, a hairline and a soft shadow (the one box of a work screen). */
export function WorkBox({ children, className, as: Tag = 'section', ...rest }: HTMLAttributes<HTMLElement> & { as?: 'section' | 'div' }) {
  return <Tag className={cx('ws-shadow rounded-2xl border border-border p-5 max-[600px]:p-4', className)} {...rest}>{children}</Tag>;
}

/** The "← back" link of a detail page. */
export function BackLink({ to, children }: { to: string; children: ReactNode }) {
  return <Link to={to} className={cx('mb-1.5 inline-block py-2 font-semibold text-[hsl(var(--ws-link))] no-underline', WORK_OUTLINE)}>{children}</Link>;
}

/** The title block of a detail page: a 30 px title (26 on a phone) and one muted line under it. */
export function DetailTitle({ title, subtitle }: { title: ReactNode; subtitle?: ReactNode }) {
  return (
    <div className="min-w-0">
      <h1 className="text-[26px] font-bold leading-[1.1] [overflow-wrap:anywhere] [text-wrap:balance] sm:text-[30px]">{title}</h1>
      {subtitle ? <p className="mt-1.5 text-base text-muted-foreground [overflow-wrap:anywhere]">{subtitle}</p> : null}
    </div>
  );
}

export interface StageBarItem {
  key: string;
  label: string;
  /** Any CSS background of the filled part (a hex or a gradient). */
  color: string;
  /** 0, 50 or 100: how much of the stage is filled. */
  fill: number;
  /** The stage the item is in now: bold, and `aria-current="step"`. */
  current?: boolean;
  /** Screen-reader words after the label ("feita", "agora", "depois"). */
  srWord?: string;
  /** When given, the stage is a link. */
  to?: string;
}

/** The stages of a detail page as a thin bar (12 px): done = full, now = half and bold, next = empty. On a phone the labels hide. */
export function StageBar({ stages, label }: { stages: StageBarItem[]; label: string }) {
  return (
    <nav aria-label={label} className="ws-stagebar" style={{ '--n': stages.length } as CSSProperties}>
      {stages.map((e) => {
        const content = (
          <>
            <i />
            <span>{e.label}</span>
            {e.srWord ? <span className="sr-only"> ({e.srWord})</span> : null}
          </>
        );
        return (
          <div key={e.key} className={e.current ? 'now' : undefined} style={{ '--c': e.color, '--w': `${e.fill}%` } as CSSProperties}>
            {e.to
              ? <Link to={e.to} aria-current={e.current ? 'step' : undefined} className={cx('block text-inherit no-underline', WORK_OUTLINE)}>{content}</Link>
              : content}
          </div>
        );
      })}
    </nav>
  );
}

/** The two-column body of a detail tab: the next step on the left, the facts on the right; one column on a phone. */
export function DetailColumns({ children, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return <div className="grid items-start gap-6 [grid-template-columns:minmax(0,1.7fr)_minmax(0,1fr)] max-[860px]:grid-cols-1" {...rest}>{children}</div>;
}

/** ONE tinted card: what to do next, in a sentence. `tint` is any CSS colour (the primary, or green when done); it is mixed to 9 %. */
export function NextStepCard({ id, tint = 'hsl(var(--primary))', eyebrow, title, children }: { id: string; tint?: string; eyebrow: ReactNode; title: ReactNode; children?: ReactNode }) {
  return (
    <section aria-labelledby={id} className="rounded-[18px] p-[26px] max-[600px]:p-[18px]" style={{ background: `color-mix(in srgb, ${tint} 9%, hsl(var(--background)))` }}>
      <p id={id}>{eyebrow}</p>
      <h2 className="mb-3.5 mt-1 text-[26px] font-semibold leading-[1.15]">{title}</h2>
      {children}
    </section>
  );
}

/** A small facts box: label at the left, the value bold at the right (text, or a few plain links), hairlines between. A fact without a value is not drawn. */
export function FactsBox({ id, title, facts }: { id: string; title: ReactNode; facts: readonly (readonly [string, ReactNode])[] }) {
  return (
    <WorkBox aria-labelledby={id}>
      <h2 id={id} className="mb-3 text-lg font-semibold">{title}</h2>
      <dl>
        {facts.filter(([, v]) => v).map(([k, v]) => (
          <div key={k} className="flex justify-between gap-4 border-b border-border py-[9px] last:border-0">
            <dt className="text-muted-foreground">{k}</dt>
            <dd className="text-right font-semibold [overflow-wrap:anywhere]">{v}</dd>
          </div>
        ))}
      </dl>
    </WorkBox>
  );
}
