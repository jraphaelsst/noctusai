/**
 * `<DateField/>` -- a date typed as `dd/mm/aaaa` (mask applied live) that exchanges ISO `YYYY-MM-DD` with its parent.
 * `value` is ISO or `''`; `onChange` emits the ISO date once the text is a REAL calendar date, `''` otherwise (and the
 * field says why). `min`/`max` (ISO) bound it. Numeric keypad on mobile.
 *
 * `''` means both "nothing typed" and "typed something that is not a usable date", so a form cannot tell them apart from
 * `value` alone. `onValidityChange(invalid)` closes that gap: `true` while the text is non-empty but not a real, in-range date
 * (the same condition that makes the field show its red message), `false` when empty or valid, and `false` once more when the
 * field unmounts (no stale "invalid" after the field is gone). A form that must not submit a date the field rejects keeps that
 * flag and blocks on it. Optional: a parent that ignores it behaves exactly as before.
 */
import * as React from 'react';
import { brToIso, isoToBr, maskDateBr } from './masks';
import { CONTROL_CLASS, FieldShell, describedBy } from './FieldShell';

export interface DateFieldProps {
  id: string;
  label: string;
  value: string;
  onChange: (iso: string) => void;
  /** `true` while the typed text is not (yet) a usable date; see the file header. */
  onValidityChange?: (invalid: boolean) => void;
  hint?: string;
  error?: string | null;
  required?: boolean;
  disabled?: boolean;
  min?: string;
  max?: string;
  className?: string;
}

export function DateField({ id, label, value, onChange, onValidityChange, hint, error, required, disabled, min, max, className }: DateFieldProps): React.ReactElement {
  const [text, setText] = React.useState(() => isoToBr(value));
  const [touched, setTouched] = React.useState(false);
  // Adopt a value that changed from outside (form reset / server answer) -- never fight the user's typing.
  const lastEmitted = React.useRef(value);
  React.useEffect(() => {
    if (value !== lastEmitted.current) {
      lastEmitted.current = value;
      setText(isoToBr(value));
    }
  }, [value]);

  const iso = brToIso(text);
  // Derived from what is typed (never synced into state): the one definition of "this field rejects its text".
  const invalid = text !== '' && !(text.length === 10 && !!iso && (!min || iso >= min) && (!max || iso <= max));
  const report = React.useRef(onValidityChange);
  report.current = onValidityChange;
  React.useEffect(() => {
    report.current?.(invalid);
  }, [invalid]);
  React.useEffect(() => () => report.current?.(false), []);
  let local: string | null = null;
  if (text && touched) {
    if (text.length < 10 || !iso) local = 'Data inválida. Use dia/mês/ano, por exemplo 25/12/2026.';
    else if (min && iso < min) local = `A data não pode ser antes de ${isoToBr(min)}.`;
    else if (max && iso > max) local = `A data não pode ser depois de ${isoToBr(max)}.`;
  }
  const shown = error ?? local;

  const handle = (e: React.ChangeEvent<HTMLInputElement>) => {
    const masked = maskDateBr(e.target.value);
    setText(masked);
    const next = brToIso(masked);
    const ok = next && (!min || next >= min) && (!max || next <= max) ? next : '';
    lastEmitted.current = ok;
    onChange(ok);
  };
  return (
    <FieldShell id={id} label={label} hint={hint} error={shown} required={required}>
      <input
        id={id}
        type="text"
        inputMode="numeric"
        autoComplete="off"
        placeholder="dd/mm/aaaa"
        maxLength={10}
        className={[CONTROL_CLASS, className].filter(Boolean).join(' ')}
        value={text}
        onChange={handle}
        onBlur={() => setTouched(true)}
        disabled={disabled}
        aria-invalid={shown ? true : undefined}
        aria-describedby={describedBy(id, hint, shown)}
      />
    </FieldShell>
  );
}
