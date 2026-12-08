/**
 * The Painel of the standard: FOUR figures (each opens the list it counts) and simple bars (a bar per stage, each opens the list
 * filtered on that stage). No donut, no gauge, no hero number: a number is 22-30 px and a bar is a plain rectangle.
 */
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

import { WorkBox } from './detail';
import { WORK_OUTLINE, cx } from './primitives';

/** The row of figure tiles: four on a desktop, two on a tablet/phone. */
export const FigureGrid = ({ children }: { children: ReactNode }) => <div className="mb-[22px] grid grid-cols-4 gap-3.5 max-[860px]:grid-cols-2">{children}</div>;

/** One figure: a number (fluid 22-30 px) and its words under it; the whole tile is a link to the list it counts. `alert` paints it red. */
export function FigureTile({ to, value, label, title, alert }: { to: string; value: string; label: string; title?: string; alert?: boolean }) {
  return (
    <Link to={to} className={cx('ws-shadow block rounded-2xl border border-border p-5 text-inherit no-underline max-[600px]:p-4', WORK_OUTLINE)}>
      <b title={title} className={cx('block whitespace-nowrap text-[clamp(22px,2.6vw,30px)] font-bold leading-[1.15]', alert && 'ws-late')}>{value}</b>{label}
    </Link>
  );
}

/** A box with a heading and bars inside. */
export function BarsBox({ title, children, className }: { title: ReactNode; children: ReactNode; className?: string }) {
  return (
    <WorkBox as="div" className={className}>
      <h2 className="mb-3 text-lg font-semibold">{title}</h2>
      {children}
    </WorkBox>
  );
}

const ROW = 'grid min-h-[38px] w-full grid-cols-[128px_minmax(0,1fr)_28px] items-center gap-3 border-0 bg-transparent p-0 text-left text-inherit max-[600px]:grid-cols-[112px_minmax(0,1fr)_24px]';

/** One bar row: the label, a bar as long as `n / max`, the number. With `onOpen` the row is a button. */
export function BarRow({ label, n, max, color, onOpen }: { label: ReactNode; n: number; max: number; color: string; onOpen?: () => void }) {
  const Tag = onOpen ? 'button' : 'div';
  return (
    <Tag type={onOpen ? 'button' : undefined} onClick={onOpen} className={ROW}>
      <span>{label}</span>
      <i className="ws-grow block h-5 min-w-[6px] rounded-md" style={{ width: `${max ? (n / max) * 100 : 0}%`, background: color }} />
      <b>{n}</b>
    </Tag>
  );
}

export interface BarSegment { value: number; color: string }

/** A bar row made of several coloured parts (a person's late / soon / later). `max` is the longest total of the box. */
export function StackedBarRow({ label, segments, max, onOpen }: { label: ReactNode; segments: BarSegment[]; max: number; onOpen?: () => void }) {
  const total = segments.reduce((a, s) => a + s.value, 0);
  return (
    <button type="button" onClick={onOpen} className={ROW}>
      <span className="ws-person">{label}</span>
      <span className="flex gap-0.5">{segments.map((s, i) => s.value ? <i key={i} className="block h-5 min-w-[6px] rounded-md" style={{ width: `${(s.value / max) * 100}%`, background: s.color }} /> : null)}</span>
      <b>{total}</b>
    </button>
  );
}

/** The key under a stacked bar. */
export function BarLegend({ items }: { items: readonly (readonly [string, string])[] }) {
  return (
    <div className="mt-2 flex flex-wrap gap-4 text-sm text-muted-foreground">
      {items.map(([label, color]) => <span key={label}><i className="mr-1.5 inline-block h-[11px] w-[11px] rounded-[3px]" style={{ background: color }} />{label}</span>)}
    </div>
  );
}
