/** Signing up from an invitation: the invitation waits for the e-mail to be confirmed. */
import '@testing-library/jest-dom/vitest';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ApiError } from '@noctusai/lib/api';
import { AcceptInvite } from './AcceptInvite';

const h = vi.hoisted(() => ({ apiPost: vi.fn() }));
vi.mock('../lib/api', () => ({ api: { post: h.apiPost }, isAuthenticated: () => false, setToken: vi.fn() }));
vi.mock('../lib/auth-context', () => ({ useAuth: () => ({ user: null, refresh: vi.fn() }) }));

beforeEach(() => vi.clearAllMocks());
afterEach(() => cleanup());
const abrir = () => render(
  <MemoryRouter initialEntries={['/invite/inv-1']}>
    <Routes><Route path="/invite/:token" element={<AcceptInvite />} /></Routes>
  </MemoryRouter>);

it('signs up carrying the invitation, and asks to confirm instead of signing in', async () => {
  h.apiPost.mockResolvedValue({ data: { email: 'ana@exemplo.com', reenvio: 'h-1', email_enviado: true, aguarde_s: 0 } });
  abrir();
  fireEvent.click(screen.getByRole('button', { name: /criar agora/ }));
  fireEvent.change(screen.getByPlaceholderText('Seu nome completo'), { target: { value: 'Ana' } });
  fireEvent.change(screen.getByPlaceholderText('seu@email.com'), { target: { value: 'ana@exemplo.com' } });
  fireEvent.change(screen.getByPlaceholderText('Mínimo 6 caracteres'), { target: { value: 'password1' } });
  fireEvent.click(screen.getByRole('button', { name: 'Criar conta e aceitar' }));
  expect(await screen.findByRole('heading', { name: 'Confirme seu e-mail' })).toBeInTheDocument();
  expect(h.apiPost.mock.calls).toEqual([['/api/auth/signup',
    { nome: 'Ana', email: 'ana@exemplo.com', password: 'password1', empresa: 'Ana', convite: 'inv-1' }]]);
});

it('signing in before confirming offers to send again', async () => {
  h.apiPost.mockRejectedValue(new ApiError(403, 'm', { detail: 'm', code: 'email_not_confirmed', reenvio: 'h-2' }));
  abrir();
  fireEvent.change(screen.getByPlaceholderText('seu@email.com'), { target: { value: 'ana@exemplo.com' } });
  fireEvent.change(screen.getByPlaceholderText('Sua senha'), { target: { value: 'password1' } });
  fireEvent.click(screen.getByRole('button', { name: 'Entrar e aceitar' }));
  expect(await screen.findByRole('button', { name: 'Enviar de novo' })).toBeInTheDocument();
});
