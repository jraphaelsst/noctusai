/**
 * FieldShell -- the label + hint + inline error wrapper the platform inputs share.
 * Bound label (`htmlFor`), error via `aria-invalid` + `aria-describedby` on the control (canon § 6).
 */
import * as React from 'react';

export interface FieldShellProps {
  id: string;
  label: string;
  hint?: string;
  error?: string | null;
  required?: boolean;
  children: React.ReactNode;
}

export function describedBy(id: string, hint?: string, error?: string | null): string | undefined {
  const ids = [error ? `${id}-erro` : null, hint ? `${id}-dica` : null].filter(Boolean);
  return ids.length ? ids.join(' ') : undefined;
}

export function FieldShell({ id, label, hint, error, required, children }: FieldShellProps): React.ReactElement {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-foreground">
        {label}
        {required ? <span className="text-destructive" aria-hidden="true"> *</span> : null}
      </label>
      {children}
      {hint ? (
        <p id={`${id}-dica`} className="text-xs text-muted-foreground">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={`${id}-erro`} role="alert" className="text-xs text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export const CONTROL_CLASS =
  'h-11 w-full rounded-md border border-input bg-background px-3 text-base ring-offset-background ' +
  'placeholder:text-muted-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring ' +
  'focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-destructive read-only:bg-muted';
