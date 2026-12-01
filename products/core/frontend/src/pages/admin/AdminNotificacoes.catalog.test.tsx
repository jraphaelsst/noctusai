/** Admin Notificações > switches: EVERY live product is on the page — one with no declared kinds says so, and a kind
 *  switch is a cache write (flips at once, rolls back on a refusal). */
/// <reference types="@testing-library/jest-dom" />
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ConfirmProvider } from '@noctusai/lib/components';
import { createNotificationCatalogApi, NotificationCatalogApiProvider } from '../../lib/notificationCatalog';
import { createOwnerLineApi, OwnerLineApiProvider, type OwnerLineHttp } from '../../lib/ownerLine';
import { AdminNotificacoes } from './AdminNotificacoes';

afterEach(cleanup);

const counts = { sent: 0, partial: 0, failed: 0, suppressed: 0, no_recipient: 0 };
const kind = (product: string, k: string, canais: string[] = ['whatsapp'], audiencia = 'cliente') => ({
  product, kind: k, titulo: `Título ${k}`, descricao: 'd', gatilho: 'g', canais, audiencia, enabled: true, toggled_at: null,
  registered_at: null, last_seen_at: null, counts_30d: counts, last_dispatch: null, last_sent_at: null,
});
const CATALOG = {
  window_days: 30, sends_truncated: false,
  products: [
    { product: 'core', kinds: [kind('core', 'skill_scout_novo_skill', ['email'], 'interno')], enabled_count: 1, total: 1, declared: true },
    { product: 'social-wiring', kinds: [kind('social-wiring', 'lead', ['whatsapp', 'email'])], enabled_count: 1, total: 1, declared: true },
    { product: 'nosnolimiar', kinds: [], enabled_count: 0, total: 0, declared: false },
  ],
};

function render_(routes: Record<string, (b?: unknown) => unknown>) {
  const calls: Array<{ method: string; path: string; body?: unknown }> = [];
  const h = (method: string) => async (path: string, body?: unknown) => {
    calls.push({ method, path, body });
    const r = routes[`${method} ${path.split('?')[0]}`];
    if (!r) throw new Error(`no fake route for ${method} ${path}`);
    return r(body);
  };
  const http = { get: h('GET'), post: h('POST'), put: h('PUT'), patch: h('PATCH'), delete: h('DELETE') };
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <NotificationCatalogApiProvider value={createNotificationCatalogApi(http as never)}>
        <OwnerLineApiProvider value={createOwnerLineApi(http as OwnerLineHttp)}>
          <ConfirmProvider><AdminNotificacoes /></ConfirmProvider>
        </OwnerLineApiProvider>
      </NotificationCatalogApiProvider>
    </QueryClientProvider>,
  );
  return calls;
}
const BASE = {
  'GET /api/admin/notifications': () => ({ data: CATALOG }),
  'GET /api/admin/notifications/owner-line': () => ({ data: { configurada: true, instancia: 'x' } }),
  'GET /api/admin/notifications/recipients': () => ({ data: { items: [] } }),
};

describe('catalog covers every live product', () => {
  it('lists a live product that declares nothing, saying so, with its bulk switches disabled', async () => {
    render_(BASE);
    expect(await screen.findByRole('heading', { name: /nosnolimiar/ })).toBeInTheDocument();
    expect(screen.getByText(/não declara nenhum aviso para o dono/i)).toBeInTheDocument();
    const section = screen.getByRole('heading', { name: /nosnolimiar/ }).closest('section') as HTMLElement;
    for (const b of section.querySelectorAll('button')) expect(b).toBeDisabled();
  });

  it("shows each kind's audience: skill-scout is an internal NoctusAI notice by e-mail, the lead a client notice", async () => {
    render_(BASE);
    const scout = (await screen.findByText('Título skill_scout_novo_skill')).closest('li') as HTMLElement;
    expect(scout).toHaveTextContent('Aviso interno NoctusAI');
    expect(scout).toHaveTextContent('e-mail');
    expect(scout).not.toHaveTextContent('WhatsApp');
    expect(scout).not.toHaveTextContent('sino');
    const lead = screen.getByText('Título lead').closest('li') as HTMLElement;
    expect(lead).toHaveTextContent('Aviso do cliente');
  });

  it('flips a kind at once and rolls it back when the server refuses (never a silent failure)', async () => {
    const calls = render_({
      ...BASE,
      'PATCH /api/admin/notifications/core/skill_scout_novo_skill': () => { throw new Error('boom'); },
    });
    const sw = await screen.findByRole('switch', { name: /Desligar "Título skill_scout_novo_skill"/ });
    fireEvent.click(sw);
    await waitFor(() => expect(calls.some((c) => c.method === 'PATCH')).toBe(true));
    expect(await screen.findByText(/Não foi possível salvar: boom/)).toBeInTheDocument();
    expect(screen.getByRole('switch', { name: /Desligar "Título skill_scout_novo_skill"/ })).toBeChecked();
  });
});

describe('one shared recipient list', () => {
  it('tells the admin this is the one list for every notice, internal ones never by WhatsApp', async () => {
    render_(BASE);
    expect(await screen.findByText(/Uma única lista para todos os avisos/i)).toBeInTheDocument();
    expect(screen.getByText(/só por e-mail, do remetente noreply da plataforma — nunca por WhatsApp/)).toBeInTheDocument();
  });
});
