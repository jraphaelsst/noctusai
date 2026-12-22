import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ApiError } from '@noctusai/lib/api';
import { ReenviarConfirmacao } from '../components/ReenviarConfirmacao';
import { api, setRefreshToken, setToken } from '../lib/api';
import { useAuth } from '../lib/auth-context';
import { entryQuery, launchProduct, readSsoEntry, type SsoEntry } from '../lib/sso-entry';

const MIN_LEN = 6;

interface Cadastro { email: string; nome: string; empresa: string; produto: string | null; next: string | null }
type EstadoDoLink =
  | ({ estado: 'pendente' | 'expirado' } & Cadastro)
  | { estado: 'usado' | 'cadastro_expirado' };
interface Confirmada {
  email: string;
  conta_existente: boolean;
  produto: string | null;
  next: string | null;
  next_step?: { action: 'subscribe'; plan_price_id: string } | { action: 'accept_invite'; token: string };
}
type Tela =
  | { em: 'carregando' | 'sem-conexao' | 'invalido' | 'usado' | 'cadastro_expirado' }
  | { em: 'expirado' | 'pendente'; cadastro: Cadastro }
  | { em: 'conta-existente'; login: string }
  | { em: 'pronta'; aviso: string; para: string; rotulo: string };

const LINK = 'block w-full h-10 leading-10 rounded-md bg-primary text-center text-sm font-medium text-primary-foreground hover:bg-primary/90';

/**
 * The link carries the token in the fragment, which browsers never send to a server. It then moves to this
 * history entry's state, out of the address bar, so a reload still finds it. Pure: a render may repeat.
 */
function tokenDoLink(): string | null {
  return new URLSearchParams(window.location.hash.replace(/^#/, '')).get('token')
    ?? (window.history.state as { confirmacao?: string } | null)?.confirmacao ?? null;
}

function entrada(c: { produto: string | null; next: string | null }): SsoEntry | null {
  return c.produto ? readSsoEntry(new URLSearchParams({ produto: c.produto, next: c.next ?? '' })) : null;
}

/** Where a refused link leaves the page, by the API's error code. */
function telaDoErro(err: unknown): Tela['em'] | null {
  switch (err instanceof ApiError ? err.code : null) {
    case 'link_invalido': return 'invalido';
    case 'link_usado': return 'usado';
    case 'cadastro_expirado': return 'cadastro_expirado';
    case 'link_expirado': return 'expirado';
    default: return null;
  }
}

/**
 * `/confirmar-email#token=` -- opened from the sign-up e-mail, on any device. Reading the link confirms nothing
 * (mail scanners open links): the account is created when its holder chooses the password here. That password is
 * the account's, so whoever only typed this address in a sign-up form has no way in.
 */
export function ConfirmarEmail() {
  const [token] = useState(tokenDoLink);
  useEffect(() => {
    if (token) window.history.replaceState({ ...window.history.state, confirmacao: token }, '', window.location.pathname + window.location.search);
  }, [token]);
  const [tela, setTela] = useState<Tela>(token ? { em: 'carregando' } : { em: 'invalido' });

  const carregar = useCallback(async () => {
    if (!token) return;
    setTela({ em: 'carregando' });
    try {
      const { data } = await api.get<{ data: EstadoDoLink }>(`/api/auth/signup/confirmar/${encodeURIComponent(token)}`);
      setTela(data.estado === 'pendente' || data.estado === 'expirado'
        ? { em: data.estado, cadastro: data }
        : { em: data.estado });
    } catch (err) {
      const em = telaDoErro(err);
      setTela(em === 'invalido' || em === 'cadastro_expirado' ? { em } : { em: 'sem-conexao' });
    }
  }, [token]);

  useEffect(() => { void carregar(); }, [carregar]);

  switch (tela.em) {
    case 'carregando':
      return <Shell><p role="status" className="text-sm text-muted-foreground">Abrindo o seu cadastro…</p></Shell>;
    case 'sem-conexao':
      return (
        <Shell>
          <p role="alert" className="text-sm text-foreground">Não foi possível abrir o seu cadastro agora. O link continua valendo.</p>
          <button type="button" onClick={() => void carregar()} className={LINK}>Tentar de novo</button>
        </Shell>
      );
    case 'invalido':
      return (
        <Shell>
          <p className="text-sm text-foreground">
            Este link não é válido. Abra o link direto da mensagem mais recente que enviamos, sem cortar o endereço.
          </p>
          <Link to="/login" className={LINK}>Entrar</Link>
          <CriarDeNovo />
        </Shell>
      );
    case 'usado':
      return (
        <Shell>
          <p className="text-sm text-foreground">Este e-mail já foi confirmado. É só entrar com a sua senha.</p>
          <Link to="/login" className={LINK}>Entrar</Link>
          <EsqueciSenha />
        </Shell>
      );
    case 'cadastro_expirado':
      return (
        <Shell>
          <p className="text-sm text-foreground">
            Este cadastro ficou muito tempo sem confirmação e foi apagado. Crie a conta de novo para receber outro link.
          </p>
          <Link to="/login?mode=signup" className={LINK}>Criar conta de novo</Link>
        </Shell>
      );
    case 'expirado':
      return (
        <Shell>
          <p className="text-sm text-foreground">
            Este link venceu. Podemos enviar outro para <strong className="wrap-anywhere">{tela.cadastro.email}</strong>.
          </p>
          <ReenviarConfirmacao token={token!} rotulo="Enviar um novo link" />
        </Shell>
      );
    case 'conta-existente':
      return (
        <Shell>
          <p className="text-sm text-foreground">
            E-mail confirmado. Este endereço já tinha uma conta NoctusAI, então continua valendo a senha que você já usa
            (e não a que você digitou agora).
          </p>
          <Link to={tela.login} className={LINK}>Entrar</Link>
          <EsqueciSenha />
        </Shell>
      );
    case 'pronta':
      return (
        <Shell>
          <p role="status" className="text-sm text-foreground">{tela.aviso}</p>
          <Link to={tela.para} className={LINK}>{tela.rotulo}</Link>
        </Shell>
      );
    default:
      return <Formulario token={token!} cadastro={tela.cadastro} onTela={setTela} />;
  }
}

function Formulario({ token, cadastro, onTela }: { token: string; cadastro: Cadastro; onTela: (t: Tela) => void }) {
  const [nome, setNome] = useState(cadastro.nome);
  const [empresa, setEmpresa] = useState(cadastro.empresa);
  const [password, setPassword] = useState('');
  const [erroSenha, setErroSenha] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const { refresh, logout, user } = useAuth();

  async function continuar(conta: Confirmada) {
    const entry = entrada(conta);
    const passo = conta.next_step;
    const depois = passo?.action === 'accept_invite' ? `/invite/${encodeURIComponent(passo.token)}`
      : passo?.action === 'subscribe' ? `/pricing?plan_price_id=${encodeURIComponent(passo.plan_price_id)}`
      : null;
    if (conta.conta_existente) {
      onTela({ em: 'conta-existente', login: passo?.action === 'accept_invite' ? depois! : `/login${entryQuery(entry)}` });
      return;
    }
    // The account exists from here on: whatever fails next is about signing in, never about the confirmation.
    try {
      if (user && user.email.trim().toLowerCase() !== conta.email.toLowerCase()) await logout({ strict: true });
      const res = await api.post('/api/auth/login', { email: conta.email, password });
      if (res.mfa_required) throw new Error('mfa');
      setToken(res.access_token);
      if (res.refresh_token) setRefreshToken(res.refresh_token);
      await refresh();
    } catch {
      onTela({
        em: 'pronta', aviso: 'Conta confirmada! Agora é só entrar com o seu e-mail e a senha que você acabou de escolher.',
        para: passo?.action === 'accept_invite' ? depois! : `/login${entryQuery(entry)}`, rotulo: 'Entrar',
      });
      return;
    }
    if (depois) {
      navigate(depois, { replace: true });
    } else if (entry) {
      try {
        await launchProduct(entry);
      } catch {
        onTela({ em: 'pronta', aviso: 'Conta confirmada! Não foi possível abrir o produto agora; você pode abri-lo pelo NoctusAI.', para: '/', rotulo: 'Ir para o NoctusAI' });
      }
    } else {
      navigate('/', { replace: true });
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    setErroSenha('');
    if (password.length < MIN_LEN) {
      setErroSenha(`A senha precisa ter ao menos ${MIN_LEN} caracteres.`);
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.post<{ data: Confirmada }>(
        `/api/auth/signup/confirmar/${encodeURIComponent(token)}`, { password, nome, empresa });
      await continuar(data);
    } catch (err) {
      const em = telaDoErro(err);
      if (em === 'expirado') onTela({ em, cadastro });
      else if (em === 'invalido' || em === 'usado' || em === 'cadastro_expirado') onTela({ em });
      else {
        const detail = err instanceof ApiError ? err.field('detail') : null;
        setError(typeof detail === 'string' ? detail : 'Não foi possível concluir agora. Tente de novo em instantes; o seu link continua valendo.');
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <Shell>
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <p className="text-sm text-foreground">
          Falta pouco: escolha a senha da conta <strong className="wrap-anywhere">{cadastro.email}</strong>.
        </p>
        <Campo id="confirmar-nome" label="Seu nome" value={nome} onChange={setNome} autoComplete="name" />
        <Campo id="confirmar-empresa" label="Nome da empresa" value={empresa} onChange={setEmpresa} autoComplete="organization" />
        <Campo
          id="confirmar-senha" label="Senha" type="password" value={password} onChange={setPassword}
          autoComplete="new-password" error={erroSenha} hint="Pode ser a mesma que você digitou no cadastro."
        />
        {error && (
          <div role="alert" className="rounded-md bg-danger-light px-3 py-2 text-sm text-destructive">{error}</div>
        )}
        <button
          type="submit"
          disabled={busy}
          className="w-full h-10 rounded-md bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {busy ? 'Confirmando…' : 'Confirmar e entrar'}
        </button>
        <p className="text-xs text-muted-foreground">
          Não pediu esta conta? Feche esta página: sem a sua confirmação, nada é criado com o seu e-mail.
        </p>
      </form>
    </Shell>
  );
}

function CriarDeNovo() {
  return <Link to="/login?mode=signup" className="block text-center text-sm text-primary hover:text-primary/80">Criar conta de novo</Link>;
}
function EsqueciSenha() {
  return <Link to="/esqueci-senha" className="block text-center text-sm text-primary hover:text-primary/80">Esqueci minha senha</Link>;
}

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md bg-card rounded-lg border border-border shadow-md p-8 space-y-4">
        <h1 className="text-xl font-bold text-foreground">Confirmar e-mail</h1>
        {children}
      </div>
    </div>
  );
}

function Campo({ id, label, value, onChange, type = 'text', autoComplete, error, hint }: {
  id: string; label: string; value: string; onChange: (v: string) => void;
  type?: string; autoComplete?: string; error?: string; hint?: string;
}) {
  const nota = error || hint;
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="text-sm font-medium text-foreground">{label}</label>
      <input
        id={id}
        type={type}
        autoComplete={autoComplete}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={!!error}
        aria-describedby={nota ? `${id}-nota` : undefined}
        className="w-full h-10 rounded-md border border-input bg-background px-3 text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-primary/20 focus:border-primary"
      />
      {nota && <p id={`${id}-nota`} className={`text-sm ${error ? 'text-destructive' : 'text-muted-foreground'}`}>{nota}</p>}
    </div>
  );
}
