/// <reference types="@testing-library/jest-dom" />
import * as React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MoneyInput, DateField, MaskedInput } from './index';
import {
  brToIso, isValidCnpj, isValidCpf, isValidDocumento, isoToBr, maskCpfCnpj, maskPhoneBR, toE164,
} from './masks';

afterEach(() => cleanup());

describe('masks', () => {
  it('masks phone, cpf/cnpj and converts to E.164', () => {
    expect(maskPhoneBR('11999998888')).toBe('(11) 99999-8888');
    expect(maskPhoneBR('+5511999998888')).toBe('(11) 99999-8888');
    expect(maskCpfCnpj('52998224725')).toBe('529.982.247-25');
    expect(maskCpfCnpj('11222333000181')).toBe('11.222.333/0001-81');
    expect(toE164('(11) 99999-8888')).toBe('+5511999998888');
    expect(toE164('1199')).toBeNull();
    // the server refuses what is not in the Brazilian plan (a mobile that does not start with 9, area code 0x): the form must too
    expect(toE164('(11) 11111-1111')).toBeNull();
    expect(toE164('(01) 99999-8888')).toBeNull();
    expect(toE164('(11) 3333-4444')).toBe('+551133334444');
  });
  it('validates check digits', () => {
    expect(isValidCpf('529.982.247-25')).toBe(true);
    expect(isValidCpf('529.982.247-24')).toBe(false);
    expect(isValidCpf('111.111.111-11')).toBe(false);
    expect(isValidCnpj('11.222.333/0001-81')).toBe(true);
    expect(isValidCnpj('11.222.333/0001-82')).toBe(false);
    expect(isValidDocumento('123')).toBe(false);
  });
  it('converts dates and refuses impossible ones', () => {
    expect(isoToBr('2026-12-05')).toBe('05/12/2026');
    expect(brToIso('05/12/2026')).toBe('2026-12-05');
    expect(brToIso('31/02/2026')).toBeNull();
  });
});

describe('MoneyInput', () => {
  function Harness({ onValue }: { onValue: (v: number | null) => void }) {
    const [v, setV] = React.useState<number | null>(null);
    return <MoneyInput id="m" label="Valor" value={v} onChange={(c) => { setV(c); onValue(c); }} />;
  }
  it('shifts typed digits into integer cents with the pt-BR mask', async () => {
    const user = userEvent.setup();
    const seen = vi.fn();
    render(<Harness onValue={seen} />);
    const input = screen.getByLabelText('Valor');
    await user.type(input, '125000');
    expect(seen).toHaveBeenLastCalledWith(125000);
    expect((input as HTMLInputElement).value.replace(/\s/g, ' ')).toMatch(/R\$\s?1\.250,00/);
  });
  it('empties to null, never 0', async () => {
    const user = userEvent.setup();
    const seen = vi.fn();
    render(<Harness onValue={seen} />);
    const input = screen.getByLabelText('Valor');
    await user.type(input, '5');
    await user.clear(input);
    expect(seen).toHaveBeenLastCalledWith(null);
  });
  it('names an error through aria-invalid + aria-describedby', () => {
    render(<MoneyInput id="m" label="Valor" value={null} onChange={() => {}} error="Informe o valor." />);
    const input = screen.getByLabelText('Valor');
    expect(input).toHaveAttribute('aria-invalid', 'true');
    expect(input).toHaveAccessibleDescription('Informe o valor.');
  });
});

describe('DateField', () => {
  function Harness({ onValue, min }: { onValue: (v: string) => void; min?: string }) {
    const [v, setV] = React.useState('');
    return <DateField id="d" label="Validade" value={v} min={min} onChange={(i) => { setV(i); onValue(i); }} />;
  }
  it('masks dd/mm/aaaa and emits ISO', async () => {
    const user = userEvent.setup();
    const seen = vi.fn();
    render(<Harness onValue={seen} />);
    const input = screen.getByLabelText('Validade');
    await user.type(input, '05122026');
    expect(input).toHaveValue('05/12/2026');
    expect(seen).toHaveBeenLastCalledWith('2026-12-05');
  });
  it('says why an impossible date is refused', async () => {
    const user = userEvent.setup();
    render(<Harness onValue={() => {}} />);
    const input = screen.getByLabelText('Validade');
    await user.type(input, '31022026');
    await user.tab();
    expect(screen.getByRole('alert')).toHaveTextContent('Data inválida');
  });
  it('refuses a date before min', async () => {
    const user = userEvent.setup();
    const seen = vi.fn();
    render(<Harness onValue={seen} min="2026-12-10" />);
    await user.type(screen.getByLabelText('Validade'), '05122026');
    await user.tab();
    expect(seen).toHaveBeenLastCalledWith('');
    expect(screen.getByRole('alert')).toHaveTextContent('antes de 10/12/2026');
  });
});

describe('DateField validity seam (onValidityChange)', () => {
  function Harness({ min, onValidity }: { min?: string; onValidity: (invalid: boolean) => void }) {
    const [v, setV] = React.useState('');
    return <DateField id="d" label="Validade" value={v} min={min} onChange={setV} onValidityChange={onValidity} />;
  }
  it('reports invalid for an impossible, incomplete or out-of-range text, and valid again once fixed or cleared', async () => {
    const user = userEvent.setup();
    const seen = vi.fn();
    render(<Harness min="2026-12-10" onValidity={seen} />);
    const input = screen.getByLabelText('Validade');
    expect(seen).toHaveBeenLastCalledWith(false); // empty is "not filled", never "invalid"
    await user.type(input, '0512');
    expect(seen).toHaveBeenLastCalledWith(true); // incomplete
    await user.type(input, '2026');
    expect(seen).toHaveBeenLastCalledWith(true); // 05/12/2026 is before min
    await user.clear(input);
    await user.type(input, '15122026');
    expect(seen).toHaveBeenLastCalledWith(false);
    await user.clear(input);
    await user.type(input, '31022027');
    expect(seen).toHaveBeenLastCalledWith(true); // 31/02 does not exist
    await user.clear(input);
    expect(seen).toHaveBeenLastCalledWith(false);
  });
  it('tells the parent the text is gone when the field unmounts (no stale "invalid")', async () => {
    const user = userEvent.setup();
    const seen = vi.fn();
    const { unmount } = render(<Harness onValidity={seen} />);
    await user.type(screen.getByLabelText('Validade'), '3102');
    expect(seen).toHaveBeenLastCalledWith(true);
    unmount();
    expect(seen).toHaveBeenLastCalledWith(false);
  });
  it('a parent that does not pass the prop behaves as before', async () => {
    const user = userEvent.setup();
    const seen = vi.fn();
    render(<DateField id="d" label="Validade" value="" onChange={seen} />);
    await user.type(screen.getByLabelText('Validade'), '3102');
    expect(seen).toHaveBeenLastCalledWith('');
  });
});

describe('MaskedInput', () => {
  function Harness({ kind }: { kind: 'tel' | 'cpf' | 'doc' | 'cep' }) {
    const [v, setV] = React.useState('');
    return <MaskedInput id="x" label="Campo" kind={kind} value={v} onChange={setV} />;
  }
  it('masks a phone live', async () => {
    const user = userEvent.setup();
    render(<Harness kind="tel" />);
    await user.type(screen.getByLabelText('Campo'), '11999998888');
    expect(screen.getByLabelText('Campo')).toHaveValue('(11) 99999-8888');
  });
  it('flags a CPF with wrong check digits on blur', async () => {
    const user = userEvent.setup();
    render(<Harness kind="cpf" />);
    await user.type(screen.getByLabelText('Campo'), '52998224724');
    await user.tab();
    expect(screen.getByRole('alert')).toHaveTextContent('CPF inválido');
  });
  it('accepts a valid CPF without an error', async () => {
    const user = userEvent.setup();
    render(<Harness kind="doc" />);
    await user.type(screen.getByLabelText('Campo'), '52998224725');
    await user.tab();
    expect(screen.queryByRole('alert')).toBeNull();
  });
  it('masks a CEP', async () => {
    const user = userEvent.setup();
    render(<Harness kind="cep" />);
    await user.type(screen.getByLabelText('Campo'), '06000000');
    expect(screen.getByLabelText('Campo')).toHaveValue('06000-000');
  });
});
