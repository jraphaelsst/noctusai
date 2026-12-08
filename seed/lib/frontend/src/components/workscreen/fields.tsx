/** Form pieces of a work screen (a drawer asks few things): a VISIBLE label, a hint under it, the error right there; 46 px controls. */
import * as React from 'react';
import { AlertCircle } from 'lucide-react';

import { WORK_FOCUS, cx } from './primitives';

/** A VISIBLE label above the control, a hint under it, and the error right there (`aria-describedby` set by the caller via `${id}-erro`). */
export function WorkField({ id, label, children, hint, error, hidden }: { id: string; label: string; children: React.ReactNode; hint?: string; error?: string | null; hidden?: boolean }) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className={hidden ? 'sr-only' : 'block text-base font-medium text-foreground'}>{label}</label>
      {hint ? <p id={`${id}-hint`} className="text-sm text-muted-foreground">{hint}</p> : null}
      {children}
      {error ? <p id={`${id}-erro`} role="alert" className="flex items-start gap-2 text-base font-medium text-foreground"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" aria-hidden="true" />{error}</p> : null}
    </div>
  );
}

/** Props that tie a control to its WorkField's hint/error. */
export const fieldProps = (id: string, error?: string | null, hint?: string) => ({
  id,
  'aria-invalid': error ? true : undefined,
  'aria-describedby': [hint ? `${id}-hint` : '', error ? `${id}-erro` : ''].filter(Boolean).join(' ') || undefined,
});

export const WORK_INPUT = cx('h-11 w-full rounded-md border border-input bg-background px-3 text-base text-foreground placeholder:text-muted-foreground disabled:opacity-60 aria-[invalid=true]:border-destructive', WORK_FOCUS);
export const WORK_TEXTAREA = cx('min-h-[96px] w-full rounded-md border border-input bg-background px-3 py-2 text-base text-foreground placeholder:text-muted-foreground aria-[invalid=true]:border-destructive', WORK_FOCUS);
/** The compact search box / select of the list toolbar: 46 px. */
export const WORK_TOOLBAR_FIELD = 'min-h-[46px] rounded-[11px] border border-border bg-background px-3.5 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55';
