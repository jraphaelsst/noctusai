/**
 * Small shared pieces of the work-screen look: the person's disc (30 px), a short name, the stage pill, the thin segmented progress
 * and the deadline words. Domain-free: the caller maps its own statuses to a colour and a label.
 */
import type { CSSProperties, HTMLAttributes, ReactNode } from 'react';

const PALETTE = ['#2251d1', '#0f766e', '#566176', '#7c3aed', '#b45309', '#be185d'];
/** A person keeps one colour on every screen: derived from the user id, never from a name. */
export const avatarColor = (id: string | null | undefined): string => {
  if (!id) return '#64748b';
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return PALETTE[h % PALETTE.length]!;
};

export const initialOf = (name: string): string => (name.trim()[0] ?? '?').toUpperCase();
export const firstName = (name: string): string => name.trim().split(/\s+/)[0] ?? name;

/** First name; when two people in the same list share it, add the initial of the last name ("Ana S."). */
export function shortNames(people: { id: string; nome: string }[]): (id: string | null | undefined, nome: string) => string {
  const byFirst = new Map<string, Set<string>>();
  for (const p of people) { const k = firstName(p.nome).toLowerCase(); byFirst.set(k, (byFirst.get(k) ?? new Set()).add(p.id)); }
  return (_id, nome) => {
    const [first, ...rest] = nome.trim().split(/\s+/);
    const ambiguous = (byFirst.get((first ?? '').toLowerCase())?.size ?? 0) > 1;
    return ambiguous && rest.length ? `${first} ${rest[rest.length - 1]![0]!.toUpperCase()}.` : (first ?? nome);
  };
}

/** The person's disc: 30 px, the initial, a colour from the id. The only avatar size of a work screen. */
export function WorkAvatar({ id, name, className }: { id?: string | null; name: string; className?: string }) {
  return <span aria-hidden="true" className={`ws-av ${className ?? ''}`} style={{ background: avatarColor(id) }}>{initialOf(name)}</span>;
}

/** The pill: the hue tinted into the surface, a dot and the word. `large` is the stage heading of a list. */
export function StagePill({ color, label, large, ...rest }: { color: string; label: ReactNode; large?: boolean } & Omit<HTMLAttributes<HTMLSpanElement>, 'color'>) {
  return (
    <span {...rest} className={`ws-pill${large ? ' ws-pill-lg' : ''}`} style={{ '--c': color } as CSSProperties}>
      {label}
    </span>
  );
}

export interface ProgressSegment {
  on: boolean;
  /** Any CSS background (a hex or a gradient). */
  color: string;
}

/** The thin segmented progress of a row or card: 8 px high, one segment per step, lit ones in their colour. */
export function SegmentedProgress({ segments, label, className }: { segments: ProgressSegment[]; label: string; className?: string }) {
  return (
    <span role="img" aria-label={label} className={`ws-progress ${className ?? ''}`}>
      {segments.map((s, k) => <i key={k} className={s.on ? 'on' : ''} style={{ '--c': s.color } as CSSProperties} />)}
    </span>
  );
}

/** The words of a deadline, already decided by the caller: late (red, bold), today (amber, bold), plain, or none (muted). */
export function DeadlineText({ tone, children }: { tone: 'late' | 'today' | 'plain' | 'none'; children: ReactNode }) {
  if (tone === 'none') return <span className="text-sm text-muted-foreground">{children}</span>;
  if (tone === 'late') return <span className="ws-late">{children}</span>;
  if (tone === 'today') return <span className="ws-today">{children}</span>;
  return <span>{children}</span>;
}
