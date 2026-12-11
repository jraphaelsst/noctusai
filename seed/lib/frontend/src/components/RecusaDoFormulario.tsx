/**
 * RecusaDoFormulario — the on-screen half of the form-refusal organ
 * (`../form-refusal`): the sentence a refused submit says, at the form, in
 * view. Renders nothing without a refusal, so it is always safe to mount.
 *
 *     const recusa = useRecusaDoFormulario();
 *     <RecusaDoFormulario recusa={recusa.recusa} />
 *
 * `role="alert"` announces it; on every new refusal it scrolls itself into
 * view (a drawer body scrolls and its button sits at the bottom — the message
 * the user cannot see is the bug this organ exists to prevent). When the
 * refusal names fields, mark them `aria-invalid` and call
 * `focarPrimeiroInvalido` (or `aplicarRecusaAoFormulario`) to take the focus
 * to the first one. KB § PATTERNS/frontend/silent-refusal.md.
 */
import { useEffect, useRef } from 'react';

import type { RecusaDeSubmit as Recusa } from '../form-refusal';
import { cn } from '../utils';

export interface RecusaDoFormularioProps {
  recusa: Recusa | null | undefined;
  /** Scroll into view when a refusal appears (default true). */
  rolar?: boolean;
  className?: string;
  id?: string;
  'data-testid'?: string;
}

export function RecusaDoFormulario({ recusa, rolar = true, className, id, 'data-testid': testId = 'recusa-do-formulario' }: RecusaDoFormularioProps) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (recusa && rolar) ref.current?.scrollIntoView?.({ block: 'nearest' });
  }, [recusa, rolar]);
  if (!recusa) return null;
  return (
    <div
      ref={ref}
      id={id}
      role="alert"
      data-recusa-formulario=""
      data-testid={testId}
      className={cn('rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm text-destructive', className)}
    >
      {recusa.mensagem}
    </div>
  );
}
