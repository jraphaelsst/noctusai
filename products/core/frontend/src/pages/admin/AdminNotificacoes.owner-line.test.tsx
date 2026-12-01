/** Admin Notificações > "Quem recebe os avisos": list, add (field errors), toggle, remove, line status — all cache writes. */
/// <reference types="@testing-library/jest-dom" />
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import '@testing-library/jest-dom';
import type { ReactNode } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ConfirmProvider } from '@noctusai/lib/components';
import { createNotificationCatalogApi, NotificationCatalogApiProvider } from '../../lib/notificationCatalog';
import { createOwnerLineApi, OwnerLineApiProvider, type OwnerLineHttp } from '../../lib/ownerLine';
import { AdminNotificacoes } from './AdminNotificacoes';

afterEach(cleanup);

type Route = (body?: unknown) => unknown | Promise<unknown>;
function fake(routes: Record<string, Route>) {
  const calls: Array<{ method: string; path: string; body?: unknown }> = [];
  const h = (method: string) => async (path: string, body?: unknown) => {
    calls.push({ method, path, body });
    const r = routes[`${method} ${path.split('?')[0]}`];
    if (!r) throw new Error(`no fake route for ${method} ${path}`);
    return r(body);
  };
  const http = { get: h('GET'), post: h('POST'), put: h('PUT'), patch: h('PATCH'), delete: h('DELETE') };
  return { http, calls, routes };
}

const R = '/api/admin/notifications/recipients';
const A = {
  id: 'a1', numero: '+5511999998888', nome: 'Raphael', email: 'dono@example.test', ativo: true,
  canais_cliente: ['whatsapp'], canais_interno: ['email'], created_at: '2026-11-10T10:00:00Z',
};
const B = {
  id: 'b2', numero: '+5521988887777', nome: null, email: null, ativo: false,
  canais_cliente: ['whatsapp'], canais_interno: [], created_at: '2026-11-10T11:00:00Z',
};
const LINE_OFF = () => ({ data: { configurada: false, instancia: null } });

function wrap(f: ReturnType<typeof fake>, ui: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return (
    <QueryClientProvider client={qc}>
      <NotificationCatalogApiProvider value={createNotificationCatalogApi(f.http as never)}>
        <OwnerLineApiProvider value={createOwnerLineApi(f.http as OwnerLineHttp)}>
          <ConfirmProvider>{ui}</ConfirmProvider>
        </OwnerLineApiProvider>
      </NotificationCatalogApiProvider>
    </QueryClientProvider>
  );
}
const base = (extra: Record<string, Route> = {}) => ({
  'GET /api/admin/notifications': () => ({ data: { window_days: 30, sends_truncated: false, products: [] } }),
  'GET /api/admin/notifications/owner-line': LINE_OFF,
  [`GET ${R}`]: () => ({ data: { items: [A, B] } }),
  ...extra,
});

describe('Quem recebe os avisos', () => {
  it('lists recipients formatted, with the not-configured line status', async () => {
    render(wrap(fake(base()), <AdminNotificacoes />));
    expect(await screen.findByText('+55 11 99999-8888')).toBeInTheDocument();
    expect(screen.getByText('Sem nome')).toBeInTheDocument();
    expect(await screen.findByText(/Linha NoctusAI: não configurada — os avisos por WhatsApp ficam registrados como falha/)).toBeInTheDocument();
  });

  it('shows the connected line with its instance', async () => {
    const f = fake(base({ 'GET /api/admin/notifications/owner-line': () => ({ data: { configurada: true, instancia: 'noc-l3' } }) }));
    render(wrap(f, <AdminNotificacoes />));
    expect(await screen.findByText('Linha NoctusAI: conectada (noc-l3)')).toBeInTheDocument();
  });

  it('empty state tells what to do', async () => {
    render(wrap(fake(base({ [`GET ${R}`]: () => ({ data: { items: [] } }) })), <AdminNotificacoes />));
    expect(await screen.findByText(/Ninguém cadastrado para receber os avisos/)).toBeInTheDocument();
  });

  it('a failed list is an error state, not an empty one', async () => {
    const f = fake(base({ [`GET ${R}`]: () => { throw new Error('boom'); } }));
    render(wrap(f, <AdminNotificacoes />));
    await waitFor(() => expect(screen.queryByText(/Ninguém cadastrado/)).not.toBeInTheDocument());
    expect(await screen.findAllByRole('button', { name: /tentar novamente/i })).not.toHaveLength(0);
  });

  it('rejects an invalid number client-side without calling the server', async () => {
    const f = fake(base());
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 11 99999-8888');
    fireEvent.change(screen.getByLabelText('Número (WhatsApp)'), { target: { value: '123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }));
    expect(await screen.findByText(/Número inválido/)).toBeInTheDocument();
    expect(screen.getByLabelText('Número (WhatsApp)')).toHaveAttribute('aria-invalid', 'true');
    expect(f.calls.some((c) => c.method === 'POST')).toBe(false);
  });

  it('add appends the server row while the refetch is still pending', async () => {
    const C = {
      id: 'c3', numero: '+5531977776666', nome: 'Ana', email: null, ativo: true,
      canais_cliente: ['whatsapp'], canais_interno: [], created_at: '2026-11-10T12:00:00Z',
    };
    const f = fake(base({ [`POST ${R}`]: () => ({ data: C }) }));
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 11 99999-8888');
    f.routes[`GET ${R}`] = () => new Promise(() => {});
    fireEvent.change(screen.getByLabelText('Número (WhatsApp)'), { target: { value: '(31) 97777-6666' } });
    fireEvent.change(screen.getByLabelText('Nome (opcional)'), { target: { value: 'Ana' } });
    fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }));
    expect(await screen.findByText('+55 31 97777-6666')).toBeInTheDocument();
    expect(f.calls.find((c) => c.method === 'POST')!.body).toEqual({
      numero: '(31) 97777-6666', nome: 'Ana', canais_cliente: ['whatsapp'], canais_interno: [],
    });
    expect(screen.getByLabelText('Número (WhatsApp)')).toHaveValue('');
  });

  it('maps 409 and 422 to field errors in pt-BR', async () => {
    const f = fake(base({ [`POST ${R}`]: () => { throw Object.assign(new Error('x'), { status: 409, code: 'numero_duplicado' }); } }));
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 11 99999-8888');
    fireEvent.change(screen.getByLabelText('Número (WhatsApp)'), { target: { value: '11999998888' } });
    fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }));
    expect(await screen.findByText('Este número já está na lista de destinatários.')).toBeInTheDocument();
    f.routes[`POST ${R}`] = () => { throw Object.assign(new Error('x'), { status: 422, code: 'numero_invalido' }); };
    fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }));
    await waitFor(() => expect(screen.getByLabelText('Número (WhatsApp)')).toHaveAttribute('aria-invalid', 'true'));
    expect(await screen.findByText(/Número inválido\. Use DDD/)).toBeInTheDocument();
  });

  it('toggle flips at once and sends PATCH', async () => {
    const f = fake(base({ [`PATCH ${R}/b2`]: () => ({ data: { ...B, ativo: true } }) }));
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 21 98888-7777');
    f.routes[`GET ${R}`] = () => new Promise(() => {});
    const sw = screen.getByRole('switch', { name: /Ativar avisos para \+55 21 98888-7777/ });
    fireEvent.click(sw);
    await waitFor(() => expect(screen.getByRole('switch', { name: /Pausar avisos para \+55 21/ })).toBeChecked());
    expect(f.calls.find((c) => c.method === 'PATCH')!.body).toEqual({ ativo: true });
  });

  it('remove asks first, then deletes the row from the list', async () => {
    const f = fake(base({ [`DELETE ${R}/a1`]: () => ({ data: null }) }));
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 11 99999-8888');
    f.routes[`GET ${R}`] = () => new Promise(() => {});
    fireEvent.click(screen.getByRole('button', { name: 'Remover Raphael' }));
    const dialog = await screen.findByRole('dialog');
    expect(f.calls.some((c) => c.method === 'DELETE')).toBe(false);
    fireEvent.click(within(dialog).getByRole('button', { name: 'Remover' }));
    await waitFor(() => expect(screen.queryByText('+55 11 99999-8888')).not.toBeInTheDocument());
    expect(screen.getByText('+55 21 98888-7777')).toBeInTheDocument();
  });

  it('channel switches per audience: client WhatsApp/e-mail, internal e-mail only (never WhatsApp)', async () => {
    const f = fake(base({ [`PATCH ${R}/a1`]: (body) => ({ data: { ...A, ...(body as object) } }) }));
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 11 99999-8888');
    const wa = screen.getByRole('switch', { name: 'Raphael — avisos do cliente: WhatsApp' });
    expect(wa).toBeChecked();
    expect(screen.getByRole('switch', { name: 'Raphael — avisos do cliente: E-mail' })).not.toBeChecked();
    expect(screen.getByRole('switch', { name: 'Raphael — avisos internos NoctusAI: E-mail' })).toBeChecked();
    expect(screen.queryByRole('switch', { name: /avisos internos NoctusAI: WhatsApp/ })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('switch', { name: 'Raphael — avisos do cliente: E-mail' }));
    await waitFor(() => expect(f.calls.some((c) => c.method === 'PATCH')).toBe(true));
    expect(f.calls.find((c) => c.method === 'PATCH')!.body).toEqual({ canais_cliente: ['whatsapp', 'email'] });
  });

  it('a channel without its address cannot be switched on', async () => {
    render(wrap(fake(base()), <AdminNotificacoes />));
    await screen.findByText('+55 21 98888-7777');
    expect(screen.getByRole('switch', { name: '+55 21 98888-7777 — avisos do cliente: E-mail' })).toBeDisabled();
    expect(screen.getByRole('switch', { name: '+55 21 98888-7777 — avisos internos NoctusAI: E-mail' })).toBeDisabled();
  });

  it('adds an e-mail-only person with internal e-mail on by default', async () => {
    const D = {
      id: 'd4', numero: null, nome: 'Ops', email: 'ops@example.test', ativo: true,
      canais_cliente: [], canais_interno: ['email'], created_at: '2026-11-10T13:00:00Z',
    };
    let items: unknown[] = [A, B];
    const f = fake(base({
      [`GET ${R}`]: () => ({ data: { items } }),
      [`POST ${R}`]: () => {
        items = [A, B, D];
        return { data: D };
      },
    }));
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 11 99999-8888');
    fireEvent.change(screen.getByLabelText('E-mail (opcional)'), { target: { value: 'ops@example.test' } });
    fireEvent.change(screen.getByLabelText('Nome (opcional)'), { target: { value: 'Ops' } });
    fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }));
    expect(await screen.findByText('Ops')).toBeInTheDocument();
    expect(f.calls.find((c) => c.method === 'POST')!.body).toEqual({
      email: 'ops@example.test', nome: 'Ops', canais_cliente: [], canais_interno: ['email'],
    });
  });

  it('neither a number nor an e-mail is refused client-side', async () => {
    const f = fake(base());
    render(wrap(f, <AdminNotificacoes />));
    await screen.findByText('+55 11 99999-8888');
    fireEvent.click(screen.getByRole('button', { name: 'Adicionar' }));
    expect(await screen.findByText('Informe um WhatsApp (com DDD) ou um e-mail.')).toBeInTheDocument();
    expect(f.calls.some((c) => c.method === 'POST')).toBe(false);
  });
});

describe('Quem recebe — per kind × person × channel', () => {
  const counts = { sent: 0, partial: 0, failed: 0, suppressed: 0, no_recipient: 0 };
  const kindRow = (product: string, k: string, canais: string[], audiencia: string) => ({
    product, kind: k, titulo: `Título ${k}`, descricao: 'd', gatilho: 'g', canais, audiencia, enabled: true,
    toggled_at: null, registered_at: null, last_seen_at: null, counts_30d: counts, last_dispatch: null, last_sent_at: null,
  });
  const catalog = () => ({
    data: {
      window_days: 30, sends_truncated: false,
      products: [
        { product: 'social-wiring', kinds: [kindRow('social-wiring', 'lead', ['whatsapp', 'email'], 'cliente')], enabled_count: 1, total: 1, declared: true },
        { product: 'core', kinds: [kindRow('core', 'skill_scout_novo_skill', ['email'], 'interno')], enabled_count: 1, total: 1, declared: true },
      ],
    },
  });
  const KP = `${R}/a1/kinds/social-wiring/lead`;

  it('a client kind shows each person with the audience default, and a toggle saves a per-kind choice', async () => {
    let a1: Record<string, unknown> = { ...A, canais_por_tipo: [] };
    const f = fake(base({
      'GET /api/admin/notifications': catalog,
      [`GET ${R}`]: () => ({ data: { items: [a1, B] } }),
      [`PUT ${KP}`]: (body) => {
        a1 = { ...A, canais_por_tipo: [{ product: 'social-wiring', kind: 'lead', ...(body as object) }] };
        return { data: a1 };
      },
    }));
    render(wrap(f, <AdminNotificacoes />));
    const card = (await screen.findByText('Título lead')).closest('li')!;
    fireEvent.click(within(card as HTMLElement).getByRole('button', { name: 'Quem recebe' }));
    const wa = await screen.findByRole('switch', { name: 'WhatsApp de Raphael para "Título lead"' });
    expect(wa).toBeChecked();
    const mail = screen.getByRole('switch', { name: 'e-mail de Raphael para "Título lead"' });
    expect(mail).not.toBeChecked();
    fireEvent.click(wa);
    await waitFor(() => expect(f.calls.some((c) => c.method === 'PUT')).toBe(true));
    expect(f.calls.find((c) => c.method === 'PUT')).toMatchObject({ path: KP, body: { canais: [] } });
    expect(await screen.findByRole('button', { name: 'Usar padrão' })).toBeInTheDocument();
  });

  it('an internal kind offers e-mail only — never WhatsApp — and "Usar padrão" clears the choice', async () => {
    const choice = { product: 'core', kind: 'skill_scout_novo_skill', canais: [] };
    const IP = `${R}/a1/kinds/core/skill_scout_novo_skill`;
    let a1 = { ...A, canais_por_tipo: [choice] };
    const f = fake(base({
      'GET /api/admin/notifications': catalog,
      [`GET ${R}`]: () => ({ data: { items: [a1, B] } }),
      [`DELETE ${IP}`]: () => {
        a1 = { ...A, canais_por_tipo: [] };
        return { data: a1 };
      },
    }));
    render(wrap(f, <AdminNotificacoes />));
    const card = (await screen.findByText('Título skill_scout_novo_skill')).closest('li')!;
    fireEvent.click(within(card as HTMLElement).getByRole('button', { name: 'Quem recebe' }));
    const mail = await screen.findByRole('switch', { name: 'e-mail de Raphael para "Título skill_scout_novo_skill"' });
    expect(mail).not.toBeChecked();
    expect(screen.queryByRole('switch', { name: /WhatsApp de .* para "Título skill_scout_novo_skill"/ })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Usar padrão' }));
    await waitFor(() => expect(f.calls.some((c) => c.method === 'DELETE' && c.path === IP)).toBe(true));
    await waitFor(() => expect(screen.getByRole('switch', { name: 'e-mail de Raphael para "Título skill_scout_novo_skill"' })).toBeChecked());
  });
});
