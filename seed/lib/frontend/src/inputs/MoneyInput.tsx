/**
 * `<MoneyInput/>` -- BRL amount input over INTEGER CENTS (the wire format everywhere). The mask is live: every digit
 * typed shifts into the cents (`1` `2` `5` `0` `0` → `R$ 125,00`), so the user never types a separator and a float never
 * exists. `value`/`onChange` are cents (`null` = empty, never 0). Mobile: numeric keypad (`inputMode="numeric"`).
 */
import * as React from 'react';
import { formatCents } from '../organ-kit/money';
import { CONTROL_CLASS, FieldShell, describedBy } from './FieldShell';

export interface MoneyInputProps {
  id: string;
  label: string;
  value: number | null;
  onChange: (cents: number | null) => void;
  hint?: string;
  error?: string | null;
  required?: boolean;
  disabled?: boolean;
  readOnly?: boolean;
  /** Largest accepted amount in cents (default R$ 99.999.999,99). */
  maxCents?: number;
  className?: string;
}

const MAX_DEFAULT = 9_999_999_999;

export function MoneyInput({
  id, label, value, onChange, hint, error, required, disabled, readOnly, maxCents = MAX_DEFAULT, className,
}: MoneyInputProps): React.ReactElement {
  const handle = (e: React.ChangeEvent<HTMLInputElement>) => {
    const digits = e.target.value.replace(/\D/g, '').replace(/^0+/, '');
    if (!digits) return onChange(null);
    const cents = Number(digits);
    if (Number.isSafeInteger(cents) && cents <= maxCents) onChange(cents);
  };
  return (
    <FieldShell id={id} label={label} hint={hint} error={error} required={required}>
      <input
        id={id}
        type="text"
        inputMode="numeric"
        autoComplete="off"
        className={[CONTROL_CLASS, className].filter(Boolean).join(' ')}
        value={value == null ? '' : formatCents(value)}
        placeholder="R$ 0,00"
        onChange={handle}
        disabled={disabled}
        readOnly={readOnly}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(id, hint, error)}
      />
    </FieldShell>
  );
}
