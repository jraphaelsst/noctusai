/** Sign-up and sign-in before the e-mail is confirmed. */
import '@testing-library/jest-dom/vitest';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { ApiError } from '@noctusai/lib/api';
import { Login } from './Login';

const h = vi.hoisted(() => ({ apiGet: vi.fn(), apiPost: vi.fn(), refresh: vi.fn(), navigate: vi.fn() }));
vi.mock('../lib/api', () => ({
  api: { get: h.apiGet, post: h.apiPost }, setToken: vi.fn(), setRefreshToken: vi.fn(), storeMfaTokens: vi.fn(),
  createLoginMfaTransport: vi.fn(() => ({})),
}));
vi.mock('../lib/auth-context', () => ({ useAuth: () => ({ refresh: h.refresh, logout: vi.fn(), user: null, loading: false }) }));
vi.mock('@noctusai/lib/components', () => ({ MfaChallengeDialog: () => null }));
vi.mock('react-router-dom', async (orig) => ({
  ...(await orig<typeof import('react-router-dom')>()), useNavigate: () => h.navigate,
}));

const ENVIADO = { estado: 'confirmacao_pendente', email: 'ana@exemplo.com', reenvio: 'h-1', email_enviado: true, aguarde_s: 0 };
let signup: unknown;
let login: unknown;
let reenviar: unknown;
const answer = (v: unknown) => { if (v instanceof Error) throw v; return v; };
const posts = (path: string) => h.apiPost.mock.calls.filter((c) => c[0] === path);

function abrir(url = '/login?mode=signup') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(<QueryClientProvider client={qc}><MemoryRouter initialEntries={[url]}><Login /></MemoryRouter></QueryClientProvider>);
}
async function cadastrar() {
  fireEvent.change(await screen.findByLabelText('Seu nome'), { target: { value: 'Ana' } });
  fireEvent.change(screen.getByLabelText('Nome da empresa'), { target: { value: 'Ana Imóveis' } });
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'ana@exemplo.com' } });
  fireEvent.change(screen.getByLabelText('Senha'), { target: { value: 'password1' } });
  fireEvent.click(screen.getByRole('button', { name: 'Criar conta' }));
}
function entrar() {
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'ana@exemplo.com' } });
  fireEvent.change(screen.getByLabelText('Senha'), { target: { value: 'password1' } });
  fireEvent.click(screen.getByRole('button', { name: 'Entrar' }));
}

beforeEach(() => {
  vi.clearAllMocks();
  sessionStorage.clear();
  signup = { data: ENVIADO };
  login = { access_token: 'x' };
  reenviar = { data: { email_enviado: true, aguarde_s: 60 } };
  h.apiGet.mockImplementation(async (p: string) =>
    p.startsWith('/api/sso/produto/') ? { slug: 'agents', nome: 'Agentes', icone: null, landing_url: 'https://a.test' } : { data: [] });
  h.apiPost.mockImplementation(async (p: string) =>
    answer(p === '/api/auth/signup' ? signup : p === '/api/auth/login' ? login : reenviar));
});
afterEach(() => cleanup());

describe('after sign-up', () => {
  it('says what to do and does not sign in', async () => {
    abrir();
    await cadastrar();
    expect(await screen.findByRole('heading', { name: 'Confirme seu e-mail' })).toBeInTheDocument();
    expect(screen.getByText('ana@exemplo.com')).toBeInTheDocument();
    expect(posts('/api/auth/login')).toHaveLength(0);
  });

  it('sends again with the handle, then waits', async () => {
    abrir();
    await cadastrar();
    fireEvent.click(await screen.findByRole('button', { name: 'Enviar de novo' }));
    await waitFor(() => expect(posts('/api/auth/signup/reenviar/h-1')).toHaveLength(1));
    expect(await screen.findByRole('button', { name: /Enviar de novo em \d+s/ })).toBeDisabled();
  });

  it('a message that did not leave is said, and can be tried at once', async () => {
    signup = { data: { ...ENVIADO, email_enviado: false, motivo: 'falha' } };
    abrir();
    await cadastrar();
    expect(await screen.findByRole('alert')).toHaveTextContent(/Não conseguimos enviar/);
    expect(screen.getByRole('button', { name: 'Enviar de novo' })).toBeEnabled();
  });

  it('wrong address typed: goes back to the form, filled in', async () => {
    abrir();
    await cadastrar();
    fireEvent.click(await screen.findByRole('button', { name: 'Usar outro e-mail' }));
    expect(screen.getByLabelText('Seu nome')).toHaveValue('Ana');
    expect(screen.getByRole('button', { name: 'Criar conta' })).toBeInTheDocument();
  });

  it('carries the plan and the product the person came from', async () => {
    abrir('/login?mode=signup&plan_price_id=py&produto=agents&next=/x');
    await cadastrar();
    await waitFor(() => expect(posts('/api/auth/signup')).toHaveLength(1));
    expect(posts('/api/auth/signup')[0][1]).toEqual({
      nome: 'Ana', email: 'ana@exemplo.com', password: 'password1', empresa: 'Ana Imóveis',
      plan_price_id: 'py', produto: 'agents', next: '/x',
    });
  });

  it('closed sign-ups still point at the waitlist', async () => {
    signup = new ApiError(403, 'signup_closed', { detail: 'signup_closed' });
    abrir();
    await cadastrar();
    expect(await screen.findByRole('alert')).toHaveTextContent(/temporariamente fechados/);
  });
});

describe('signing in before confirming', () => {
  it('explains and offers to send again', async () => {
    login = new ApiError(403, 'm', { detail: 'Confirme seu e-mail.', code: 'email_not_confirmed', reenvio: 'h-2' });
    abrir('/login');
    entrar();
    expect(await screen.findByRole('heading', { name: 'Confirme seu e-mail' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Enviar de novo' }));
    await waitFor(() => expect(posts('/api/auth/signup/reenviar/h-2')).toHaveLength(1));
  });

  it('without a handle, the way out is signing up again', async () => {
    login = new ApiError(403, 'm', { detail: 'Confirme seu e-mail.', code: 'email_not_confirmed' });
    abrir('/login');
    entrar();
    expect(await screen.findByRole('heading', { name: 'Confirme seu e-mail' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Enviar de novo' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Criar conta de novo' }));
    expect(screen.getByRole('button', { name: 'Criar conta' })).toBeInTheDocument();
  });

  it('a wrong password keeps the ordinary answer', async () => {
    login = new ApiError(401, 'Email ou senha incorretos', { detail: 'Email ou senha incorretos' });
    abrir('/login');
    entrar();
    expect(await screen.findByRole('alert')).toHaveTextContent('Email ou senha incorretos');
    expect(screen.queryByText('Confirme seu e-mail')).toBeNull();
  });
});
