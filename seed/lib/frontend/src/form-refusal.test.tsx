/**
 * Form refusal organ — a refused submit is on screen: the sentence, the named fields marked, the first in view.
 * KB § PATTERNS/frontend/silent-refusal.md.
 */
import { act, cleanup, fireEvent, render, renderHook, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { ApiError } from './api';
import { RecusaDoFormulario } from './components/RecusaDoFormulario';
import { aplicarRecusaAoFormulario, focarPrimeiroInvalido, recusaDoFormulario, useRecusaDoFormulario } from './form-refusal';

afterEach(cleanup);

const e422 = (detail: unknown) => new ApiError(422, 'x', { detail });

describe('recusaDoFormulario — reads the server contract', () => {
  it('campos[] inside a detail object (processos BFF) -> every named field + the sentence + the code', () => {
    const r = recusaDoFormulario(e422({
      code: 'campo_invalido',
      detail: 'Confira o celular.',
      campos: [{ chave: 'telefone', mensagem: 'Celular inválido.' }, { chave: 'nome', mensagem: 'Digite o nome.' }],
    }));
    expect(r).toEqual({ mensagem: 'Confira o celular.', campos: { telefone: 'Celular inválido.', nome: 'Digite o nome.' }, status: 422, codigo: 'campo_invalido' });
  });

  it('campos[] at the body root works too', () => {
    const r = recusaDoFormulario(new ApiError(422, 'x', { code: 'campo_invalido', detail: 'Confira.', campos: [{ chave: 'a', mensagem: 'b' }] }));
    expect(r.campos).toEqual({ a: 'b' });
  });

  it('a single `chave` with the sentence names that one field', () => {
    const r = recusaDoFormulario(e422({ code: 'campo_invalido', detail: 'O arquivo está vazio.', chave: 'tamanho_bytes' }));
    expect(r.campos).toEqual({ tamanho_bytes: 'O arquivo está vazio.' });
  });

  it('a Pydantic list detail names its fields by the last loc segment', () => {
    const r = recusaDoFormulario(e422([{ loc: ['body', 'telefone'], msg: 'inválido', type: 'x' }, { loc: ['body', 'itens', 0, 'nome'], msg: 'obrigatório', type: 'y' }]));
    expect(r.campos).toEqual({ telefone: 'inválido', nome: 'obrigatório' });
    expect(r.mensagem).toBeTruthy();
  });

  it('a 5xx names no field and shows the reason class, never the raw text', () => {
    const r = recusaDoFormulario(new ApiError(502, '<html>Bad Gateway</html>', { campos: [{ chave: 'a', mensagem: 'b' }] }));
    expect(r.campos).toEqual({});
    expect(r.mensagem).toBe('O servidor está instável no momento.');
  });

  it('a transport failure has a sentence and no status', () => {
    const r = recusaDoFormulario(new ApiError(null, 'fetch failed', undefined, null, 'network'));
    expect(r.status).toBeNull();
    expect(r.mensagem).toBe('Sem conexão com o servidor.');
  });

  it('anything else still yields a sentence (never empty)', () => {
    expect(recusaDoFormulario(undefined, { mensagemPadrao: 'Tente de novo.' }).mensagem.length).toBeGreaterThan(0);
    expect(recusaDoFormulario('boom').mensagem.length).toBeGreaterThan(0);
  });
});

describe('aplicarRecusaAoFormulario — react-hook-form setError', () => {
  it('marks each named field, asks the first to take focus, and reports keys the form has no field for', () => {
    const setError = vi.fn();
    const recusa = recusaDoFormulario(e422({ code: 'campo_invalido', campos: [{ chave: 'telefone', mensagem: 'Celular inválido.' }, { chave: 'fantasma', mensagem: 'sem campo' }, { chave: 'nome', mensagem: 'Digite.' }] }));
    const r = aplicarRecusaAoFormulario(recusa, { setError, campoDe: (k) => ({ telefone: 'tel', nome: 'nome' } as Record<string, string>)[k] });
    expect(setError).toHaveBeenNthCalledWith(1, 'tel', { type: 'servidor', message: 'Celular inválido.' }, { shouldFocus: true });
    expect(setError).toHaveBeenNthCalledWith(2, 'nome', { type: 'servidor', message: 'Digite.' }, undefined);
    expect(r).toEqual({ marcados: ['tel', 'nome'], semCampo: ['fantasma'] });
  });

  it('without campoDe the server key is the field name', () => {
    const setError = vi.fn();
    aplicarRecusaAoFormulario(recusaDoFormulario(e422({ campos: [{ chave: 'nome', mensagem: 'x' }] })), { setError });
    expect(setError).toHaveBeenCalledWith('nome', { type: 'servidor', message: 'x' }, { shouldFocus: true });
  });
});

describe('focarPrimeiroInvalido', () => {
  it('focuses and scrolls to the first aria-invalid field', () => {
    render(<form><input id="a" /><input id="b" aria-invalid="true" /><input id="c" aria-invalid="true" /></form>);
    const rolar = vi.fn();
    (document.getElementById('b') as HTMLElement).scrollIntoView = rolar;
    expect(focarPrimeiroInvalido()?.id).toBe('b');
    expect(document.activeElement?.id).toBe('b');
    expect(rolar).toHaveBeenCalled();
  });

  it('falls back to the form-level alert when no field is marked', () => {
    render(<RecusaDoFormulario recusa={{ mensagem: 'Falhou.', campos: {}, status: 500, codigo: null }} />);
    expect(focarPrimeiroInvalido()?.getAttribute('role')).toBe('alert');
  });

  it('returns null when there is nothing to reach', () => {
    render(<form><input /></form>);
    expect(focarPrimeiroInvalido()).toBeNull();
  });
});

describe('useRecusaDoFormulario + <RecusaDoFormulario>', () => {
  it('a registered refusal is rendered as an alert and cleared by limpar()', () => {
    const hook = renderHook(() => useRecusaDoFormulario());
    expect(hook.result.current.recusa).toBeNull();
    act(() => { hook.result.current.registrar(e422({ code: 'campo_invalido', detail: 'Confira o celular.', campos: [{ chave: 'telefone', mensagem: 'Celular inválido.' }] })); });
    expect(hook.result.current.recusa?.campos.telefone).toBe('Celular inválido.');
    render(<RecusaDoFormulario recusa={hook.result.current.recusa} />);
    expect(screen.getByRole('alert').textContent).toBe('Confira o celular.');
    act(() => hook.result.current.limpar());
    expect(hook.result.current.recusa).toBeNull();
  });

  it('renders nothing without a refusal and scrolls itself into view with one', () => {
    const { container, rerender } = render(<RecusaDoFormulario recusa={null} />);
    expect(container.firstChild).toBeNull();
    const rolar = vi.fn();
    Element.prototype.scrollIntoView = rolar;
    rerender(<RecusaDoFormulario recusa={{ mensagem: 'x', campos: {}, status: 422, codigo: null }} />);
    expect(rolar).toHaveBeenCalled();
    fireEvent.click(screen.getByRole('alert'));
  });
});
