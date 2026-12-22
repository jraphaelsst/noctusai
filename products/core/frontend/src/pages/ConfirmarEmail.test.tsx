/** The page the sign-up e-mail opens: proves the address, then continues the journey the person started. */
import '@testing-library/jest-dom/vitest';
import { StrictMode } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ApiError } from '@noctusai/lib/api';
import { ConfirmarEmail } from './ConfirmarEmail';

const h = vi.hoisted(() => ({
  apiGet: vi.fn(), apiPost: vi.fn(), logout: vi.fn(), refresh: vi.fn(), navigate: vi.fn(), launch: vi.fn(),
  setToken: vi.fn(), auth: { user: null as null | { email: string } },
}));
vi.mock('../lib/api', () => ({
  api: { get: h.apiGet, post: h.apiPost }, setToken: h.setToken, setRefreshToken: vi.fn(), storeMfaTokens: vi.fn(),
  createLoginMfaTransport: vi.fn(() => ({})),
}));
vi.mock('../lib/auth-context', () => ({
  useAuth: () => ({ refresh: h.refresh, logout: h.logout, user: h.auth.user, loading: false }),
}));
vi.mock('../lib/sso-entry', async (orig) => ({
  ...(await orig<typeof import('../lib/sso-entry')>()), launchProduct: h.launch,
}));
vi.mock('@noctusai/lib/components', () => ({
  MfaChallengeDialog: () => <div role="dialog" aria-label="Verificação em duas etapas" />,
}));
vi.mock('react-router-dom', async (orig) => ({
  ...(await orig<typeof import('react-router-dom')>()), useNavigate: () => h.navigate,
}));

const PENDENTE = { estado: 'pendente', email: 'ana@exemplo.com', nome: 'Ana', empresa: 'Ana Imóveis', produto: null, next: null };
const PRONTA = { user_id: 'u', org_id: 'o', email: 'ana@exemplo.com', conta_existente: false, produto: null, next: null };

let estado: unknown;
let confirmada: unknown;

function abrir(hash = '#token=tok-1') {
  window.history.replaceState(null, '', `/confirmar-email${hash}`);
  return render(<MemoryRouter initialEntries={['/confirmar-email']}><ConfirmarEmail /></MemoryRouter>);
}
async function confirmar(senha = 'minha-senha') {
  fireEvent.change(await screen.findByLabelText('Senha'), { target: { value: senha } });
  fireEvent.click(screen.getByRole('button', { name: 'Confirmar e entrar' }));
}
const posts = (path: string) => h.apiPost.mock.calls.filter((c) => c[0] === path);

beforeEach(() => {
  vi.clearAllMocks();
  h.auth.user = null;
  h.logout.mockResolvedValue(undefined);
  estado = PENDENTE;
  confirmada = PRONTA;
  h.apiGet.mockImplementation(async () => { if (estado instanceof Error) throw estado; return { data: estado }; });
  h.apiPost.mockImplementation(async (path: string) => {
    if (path === '/api/auth/login') return { access_token: 'x', refresh_token: 'y' };
    if (path.startsWith('/api/auth/signup/reenviar/')) return { data: { email_enviado: true, aguarde_s: 60 } };
    if (confirmada instanceof Error) throw confirmada;
    return { data: confirmada };
  });
});
afterEach(() => cleanup());

describe('confirming', () => {
  it('opening the link confirms nothing and takes the token out of the address bar', async () => {
    abrir();
    expect(await screen.findByText('ana@exemplo.com')).toBeInTheDocument();
    expect(window.location.hash).toBe('');
    expect(h.apiPost).not.toHaveBeenCalled();
  });

  it('keeps the link through a repeated render, a remount and a page reload', async () => {
    window.history.replaceState(null, '', '/confirmar-email#token=tok-1');
    const page = <StrictMode><MemoryRouter><ConfirmarEmail /></MemoryRouter></StrictMode>;
    const first = render(page);
    expect(await screen.findByText('ana@exemplo.com')).toBeInTheDocument();
    first.unmount();
    render(page);
    expect(window.location.hash).toBe('');
    expect(await screen.findByText('ana@exemplo.com')).toBeInTheDocument();
  });

  it('sends the password typed HERE, signs in and lands on the home', async () => {
    abrir();
    await confirmar();
    await waitFor(() => expect(h.navigate).toHaveBeenCalledWith('/', { replace: true }));
    expect(posts('/api/auth/signup/confirmar/tok-1')[0][1]).toEqual({ password: 'minha-senha', nome: 'Ana', empresa: 'Ana Imóveis' });
    expect(posts('/api/auth/login')[0][1]).toEqual({ email: 'ana@exemplo.com', password: 'minha-senha' });
  });

  it('continues to the paid plan chosen at sign-up', async () => {
    confirmada = { ...PRONTA, next_step: { action: 'subscribe', plan_price_id: 'py' } };
    abrir();
    await confirmar();
    await waitFor(() => expect(h.navigate).toHaveBeenCalledWith('/pricing?plan_price_id=py', { replace: true }));
  });

  it('continues to the invitation', async () => {
    confirmada = { ...PRONTA, next_step: { action: 'accept_invite', token: 'inv-1' } };
    abrir();
    await confirmar();
    await waitFor(() => expect(h.navigate).toHaveBeenCalledWith('/invite/inv-1', { replace: true }));
  });

  it('continues to the product the person came from', async () => {
    confirmada = { ...PRONTA, produto: 'agents', next: '/x' };
    abrir();
    await confirmar();
    await waitFor(() => expect(h.launch).toHaveBeenCalledWith({ produto: 'agents', next: '/x', prompt: 'login' }));
  });

  it('a product that refuses to open is not a dead end: the account is ready', async () => {
    confirmada = { ...PRONTA, produto: 'agents', next: null };
    h.launch.mockRejectedValueOnce(new ApiError(403, 'Sem licença'));
    abrir();
    await confirmar();
    expect(await screen.findByRole('link', { name: 'Ir para o NoctusAI' })).toHaveAttribute('href', '/');
  });

  it('an account that already had a password is told to use it', async () => {
    confirmada = { ...PRONTA, conta_existente: true, produto: 'agents', next: null };
    abrir();
    await confirmar();
    expect(await screen.findByText(/continua valendo a senha que você já usa/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Entrar' })).toHaveAttribute('href', '/login?produto=agents');
    expect(screen.getByRole('link', { name: 'Esqueci minha senha' })).toBeInTheDocument();
    expect(posts('/api/auth/login')).toHaveLength(0);
  });

  it('ends a session of someone else open in this browser before signing in', async () => {
    h.auth.user = { email: 'outra@exemplo.com' };
    abrir();
    await confirmar();
    await waitFor(() => expect(h.logout).toHaveBeenCalledWith({ strict: true }));
  });

  it('refuses a short password on the page', async () => {
    abrir();
    await confirmar('123');
    expect(await screen.findByText(/ao menos 6 caracteres/)).toBeInTheDocument();
    expect(h.apiPost).not.toHaveBeenCalled();
  });

  it('a failure keeps the form and the link', async () => {
    confirmada = new ApiError(503, 'Não foi possível concluir agora.', { detail: 'Não foi possível concluir agora.', code: 'confirmacao_indisponivel' });
    abrir();
    await confirmar();
    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível concluir agora.');
    expect(screen.getByRole('button', { name: 'Confirmar e entrar' })).toBeEnabled();
  });
});

describe('no dead ends', () => {
  it('expired link: asks for another one from the page itself', async () => {
    estado = { ...PENDENTE, estado: 'expirado' };
    abrir();
    fireEvent.click(await screen.findByRole('button', { name: 'Enviar um novo link' }));
    await waitFor(() => expect(posts('/api/auth/signup/reenviar/tok-1')).toHaveLength(1));
    expect(await screen.findByText(/Enviamos um novo link/)).toBeInTheDocument();
  });

  it('expired between opening and confirming', async () => {
    confirmada = new ApiError(410, 'expirou', { detail: 'expirou', code: 'link_expirado' });
    abrir();
    await confirmar();
    expect(await screen.findByRole('button', { name: 'Enviar um novo link' })).toBeInTheDocument();
  });

  it('used link: goes to the login', async () => {
    estado = { estado: 'usado' };
    abrir();
    expect(await screen.findByRole('link', { name: 'Entrar' })).toHaveAttribute('href', '/login');
  });

  it('abandoned sign-up: starts again', async () => {
    estado = { estado: 'cadastro_expirado' };
    abrir();
    expect(await screen.findByRole('link', { name: 'Criar conta de novo' })).toHaveAttribute('href', '/login?mode=signup');
  });

  it.each([['no token', '', null], ['a link the server does not know', '#token=zzz', 404]])('%s', async (_n, hash, status) => {
    if (status) estado = new ApiError(status, 'x', { detail: 'x', code: 'link_invalido' });
    abrir(hash);
    expect(await screen.findByText(/Este link não é válido/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Entrar' })).toBeInTheDocument();
  });

  it('server unreachable: says so and offers to try again, never "invalid"', async () => {
    estado = new ApiError(null, 'sem rede', undefined, null, 'network');
    abrir();
    const retry = await screen.findByRole('button', { name: 'Tentar de novo' });
    expect(screen.queryByText(/não é válido/)).toBeNull();
    estado = PENDENTE;
    fireEvent.click(retry);
    expect(await screen.findByText('ana@exemplo.com')).toBeInTheDocument();
  });
});
