/**
 * The states of a work screen: loading, error, empty, content. A query is read through ONE component (`QueryStates`) so no screen
 * invents a fifth state: skeleton (nothing to show yet) -> error in words (no data) -> empty -> content; a refetch never blanks it.
 */
import * as React from 'react';
import { AlertCircle } from 'lucide-react';

import { Skeleton } from '../../design-system/ui/Skeleton';
import { WorkButton, cx } from './primitives';

/** The two signals of a query, computed in the hook (KB § PATTERNS/frontend/lying-loading-state.md). */
export interface QuerySignals<T> {
  showSkeleton: boolean;
  isError: boolean;
  error?: unknown;
  data: T | undefined;
  refetch: () => unknown;
}

/** A card: the work screen's one surface (hairline border, 20 px padding). */
export function WorkCard({ children, className, as: Tag = 'section', ...rest }: React.HTMLAttributes<HTMLElement> & { as?: 'section' | 'div' | 'form' | 'article'; noValidate?: boolean }) {
  return (
    <Tag className={cx('space-y-4 rounded-lg border border-border bg-card p-5', className)} {...(rest as object)}>
      {children}
    </Tag>
  );
}

export function WorkSkeleton({ rows = 3, label = 'Carregando' }: { rows?: number; label?: string }) {
  return (
    <div className="space-y-3" aria-busy="true">
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} height={56} width="100%" rounded="lg" announce={i === 0} label={label} />
      ))}
    </div>
  );
}

/** An error in words, next to what failed, until it is fixed. Icon + text: colour is never the only signal. */
export function WorkAlert({ children, id, className, onRefresh, refreshLabel = 'Atualizar' }: { children: React.ReactNode; id?: string; className?: string; onRefresh?: () => void; refreshLabel?: string }) {
  return (
    <div id={id} role="alert" className={cx('flex items-start gap-3 rounded-lg border border-destructive/60 bg-destructive/10 p-3 text-base text-foreground', className)}>
      <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-destructive" aria-hidden="true" />
      <div className="min-w-0 flex-1 space-y-2">
        <p>{children}</p>
        {onRefresh ? <WorkButton type="button" variant="outline" onClick={onRefresh}>{refreshLabel}</WorkButton> : null}
      </div>
    </div>
  );
}

/** A calm "nothing here": say what goes here and what to do next. */
export const WorkEmpty = ({ children }: { children: React.ReactNode }) => (
  <p className="rounded-lg border border-dashed border-border p-6 text-center text-base text-muted-foreground">{children}</p>
);

/** The default failed-read block: words, and a button to try again. */
export function WorkReadError<T>({ q, message = 'Não consegui carregar esta página. Confira sua internet e tente de novo.', retryLabel = 'Tentar de novo', testId = 'work-read-error' }: { q: QuerySignals<T>; message?: string; retryLabel?: string; testId?: string }) {
  return (
    <WorkCard as="div" data-testid={testId}>
      <WorkAlert>{message}</WorkAlert>
      <WorkButton type="button" variant="outline" onClick={() => void q.refetch()}>{retryLabel}</WorkButton>
    </WorkCard>
  );
}

/**
 * The states of a query in one place. `renderError` lets the product answer a known refusal in its own words (an org that does not
 * use the module is not an error, it is a calm statement); everything else gets the default block.
 */
export function QueryStates<T>({ q, empty, isEmpty, skeletonRows, renderError, children }: {
  q: QuerySignals<T>;
  empty: React.ReactNode;
  isEmpty?: (d: T) => boolean;
  skeletonRows?: number;
  renderError?: (q: QuerySignals<T>) => React.ReactNode | undefined;
  children: (d: T) => React.ReactNode;
}) {
  if (q.showSkeleton) return <WorkSkeleton rows={skeletonRows} />;
  if (q.isError && !q.data) return <>{renderError?.(q) ?? <WorkReadError q={q} />}</>;
  if (q.data === undefined) return null;
  if (isEmpty?.(q.data)) return <>{empty}</>;
  return <>{children(q.data)}</>;
}
