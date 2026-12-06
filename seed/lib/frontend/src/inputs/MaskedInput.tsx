/**
 * `<MaskedInput kind=…/>` -- phone / CPF / CNPJ / CPF-or-CNPJ / CEP with a live pt-BR mask. The parent holds the
 * NORMALISED value (digits only; national digits for a phone -- convert with `toE164`), the screen shows the mask.
 * CPF/CNPJ get their check digits verified once the field is complete (inline error, never a silent accept).
 */
import * as React from 'react';
import { digitsOnly, isValidCnpj, isValidCpf, isValidDocumento, maskCep, maskCpfCnpj, maskPhoneBR } from './masks';
import { CONTROL_CLASS, FieldShell, describedBy } from './FieldShell';

export type MaskKind = 'tel' | 'cpf' | 'cnpj' | 'doc' | 'cep';

interface Spec {
  mask: (v: string) => string;
  max: number;
  placeholder: string;
  inputMode: 'tel' | 'numeric';
  autoComplete: string;
  invalid: (digits: string) => string | null;
}

const SPEC: Record<MaskKind, Spec> = {
  tel: {
    mask: maskPhoneBR, max: 11, placeholder: '(11) 99999-8888', inputMode: 'tel', autoComplete: 'tel-national',
    invalid: (d) => (d.length > 0 && d.length < 10 ? 'Telefone incompleto. Informe o DDD e o número.' : null),
  },
  cpf: {
    mask: (v) => maskCpfCnpj(digitsOnly(v).slice(0, 11)), max: 11, placeholder: '000.000.000-00', inputMode: 'numeric', autoComplete: 'off',
    invalid: (d) => (d.length === 0 ? null : d.length < 11 ? 'CPF incompleto.' : !isValidCpf(d) ? 'CPF inválido. Confira os números.' : null),
  },
  cnpj: {
    mask: maskCpfCnpj, max: 14, placeholder: '00.000.000/0000-00', inputMode: 'numeric', autoComplete: 'off',
    invalid: (d) => (d.length === 0 ? null : d.length < 14 ? 'CNPJ incompleto.' : !isValidCnpj(d) ? 'CNPJ inválido. Confira os números.' : null),
  },
  doc: {
    mask: maskCpfCnpj, max: 14, placeholder: 'CPF ou CNPJ', inputMode: 'numeric', autoComplete: 'off',
    invalid: (d) => (d.length === 0 ? null
      : d.length !== 11 && d.length !== 14 ? 'Documento incompleto. CPF tem 11 dígitos e CNPJ tem 14.'
      : !isValidDocumento(d) ? `${d.length === 11 ? 'CPF' : 'CNPJ'} inválido. Confira os números.` : null),
  },
  cep: {
    mask: maskCep, max: 8, placeholder: '00000-000', inputMode: 'numeric', autoComplete: 'postal-code',
    invalid: (d) => (d.length > 0 && d.length < 8 ? 'CEP incompleto.' : null),
  },
};

export interface MaskedInputProps {
  id: string;
  label: string;
  kind: MaskKind;
  /** Normalised digits (no mask). */
  value: string;
  onChange: (digits: string) => void;
  hint?: string;
  error?: string | null;
  required?: boolean;
  disabled?: boolean;
  className?: string;
}

export function MaskedInput({ id, label, kind, value, onChange, hint, error, required, disabled, className }: MaskedInputProps): React.ReactElement {
  const spec = SPEC[kind];
  const [touched, setTouched] = React.useState(false);
  const digits = digitsOnly(value);
  const local = touched ? spec.invalid(digits) : null;
  const shown = error ?? local;
  return (
    <FieldShell id={id} label={label} hint={hint} error={shown} required={required}>
      <input
        id={id}
        type="text"
        inputMode={spec.inputMode}
        autoComplete={spec.autoComplete}
        placeholder={spec.placeholder}
        className={[CONTROL_CLASS, className].filter(Boolean).join(' ')}
        value={spec.mask(digits)}
        onChange={(e) => onChange(digitsOnly(spec.mask(e.target.value)).slice(0, spec.max))}
        onBlur={() => setTouched(true)}
        disabled={disabled}
        aria-invalid={shown ? true : undefined}
        aria-describedby={describedBy(id, hint, shown)}
      />
    </FieldShell>
  );
}
