/**
 * `<AICreditBadge/>` + top-up dialog: no wallet / balance / low / zero / refusal / purchase.
 * The HTTP client is injected (`client` prop) so no module is mocked except the infra seam.
 */
/// <reference types="@testing-library/jest-dom" />
import { describe, it, expect, afterEach, vi } from 'vitest';
import { render, screen, cleanup, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

vi.mock('@noctusai/seed/infra', () => ({
  useAuthStore: () => ({ user: { user_metadata: { org_id: 'org-1', org_role: 'owner' } } }),
  coreApi: { get: vi.fn(), post: vi.fn() },
  api: { get: vi.fn(() => new Promise(() => {})) },
}));

import { AICreditBadge } from './AICreditBadge';

afterEach(cleanup);

const BALANCE = { exists: true, mode: 'prepaid', balance_brl: 37.2, state: 'ok' };
const body = (over: Record<string, unknown> = {}) => ({ data: { ...BALANCE, ...over } });
/** `/api/credits/balance` answers every member; `/api/credits/wallet` (gateways) answers managers only. */
const client = (balance: unknown, gateways: string[] = ['asaas']) =>
  vi.fn((url: string) => (url === '/api/credits/wallet' ? Promise.resolve({ data: { gateways } }) : typeof balance === 'function' ? balance() : balance));

/** The dialog's submit button: the last "Recarregar" on screen (the header trigger comes first). */
const lastRecarregar = () => {
  const buttons = screen.getAllByRole('button', { name: 'Recarregar' });
  return buttons[buttons.length - 1];
};

function mount(client: { get: ReturnType<typeof vi.fn>; post?: ReturnType<typeof vi.fn> }, props: Record<string, unknown> = {}) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AICreditBadge client={{ get: client.get, post: client.post ?? vi.fn() } as never} orgId="org-1" canManage {...props} />
    </QueryClientProvider>,
  );
}

describe('<AICreditBadge/>', () => {
  it('shows a skeleton while loading, never a zero', async () => {
    mount({ get: vi.fn(() => new Promise(() => {})) });
    expect(await screen.findByRole('status', { name: /carregando saldo/i })).toBeInTheDocument();
    expect(screen.queryByText(/R\$/)).not.toBeInTheDocument();
  });

  it('reads the balance endpoint and shows the balance in reais with a Recarregar action for a manager', async () => {
    const get = client(body());
    mount({ get });
    expect(await screen.findByText(/37,20.*de IA/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /recarregar/i })).toBeInTheDocument();
    expect(get).toHaveBeenCalledWith('/api/credits/balance');
    expect(get).not.toHaveBeenCalledWith('/api/credits/wallet'); // gateways only when the dialog opens
  });

  it('a plain member sees the balance but no Recarregar, and never asks for the wallet', async () => {
    const get = client(body());
    mount({ get }, { canManage: false });
    expect(await screen.findByText(/37,20.*de IA/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /recarregar/i })).not.toBeInTheDocument();
    expect(get).not.toHaveBeenCalledWith('/api/credits/wallet');
  });

  it('renders nothing when the org has no wallet', async () => {
    const get = client(body({ exists: false }));
    const { container } = mount({ get });
    await waitFor(() => expect(get).toHaveBeenCalled());
    await waitFor(() => expect(container.textContent).toBe(''));
  });

  it('renders nothing for a BYOK org', async () => {
    const get = client(body({ mode: 'byok' }));
    const { container } = mount({ get });
    await waitFor(() => expect(get).toHaveBeenCalled());
    await waitFor(() => expect(container.textContent).toBe(''));
  });

  it('turns amber when the balance is low', async () => {
    mount({ get: client(body({ state: 'low' })) });
    const card = await screen.findByTestId('ai-credit-card');
    expect(card.className).toContain('amber');
  });

  it('at zero a manager reads "IA pausada — recarregar"', async () => {
    mount({ get: client(body({ balance_brl: 0, state: 'zero' })) });
    expect(await screen.findByText('IA pausada — recarregar')).toBeInTheDocument();
  });

  it('at zero a member reads "IA pausada — fale com o administrador" and cannot top up', async () => {
    mount({ get: client(body({ balance_brl: 0, state: 'blocked' })) }, { canManage: false });
    expect(await screen.findByText('IA pausada — fale com o administrador')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /recarregar/i })).not.toBeInTheDocument();
  });

  it('a refusal (403) renders nothing: the designed answer for a non-member', async () => {
    const get = vi.fn().mockRejectedValue(new Error('[403] Restrito a membros da organização'));
    const { container } = mount({ get });
    await waitFor(() => expect(get).toHaveBeenCalled());
    await waitFor(() => expect(container.textContent).toBe(''));
  });

  it('a real failure says the balance is unavailable instead of going silent', async () => {
    mount({ get: vi.fn().mockRejectedValue(new Error('[500] boom')) });
    // the hook retries once (1s back-off) before it calls a read failed
    expect(await screen.findByText('Saldo de IA indisponível', {}, { timeout: 4000 })).toBeInTheDocument();
  });

  it('Recarregar with no gateway says the top-up is unavailable', async () => {
    mount({ get: client(body(), []) });
    fireEvent.click(await screen.findByRole('button', { name: /recarregar/i }));
    expect(await screen.findByText('Recarga indisponível no momento.')).toBeInTheDocument();
  });

  it('opens the charge and offers the gateway checkout, then refetches the balance', async () => {
    const get = client(body());
    const post = vi.fn().mockResolvedValue({
      data: { purchase_id: 'p1', credits: 10000, amount_cents: 10000, checkout_url: 'https://pay.example/c/1', gateway: 'asaas', pix_qr: null },
    });
    mount({ get, post });
    fireEvent.click(await screen.findByRole('button', { name: /recarregar crédito/i }));
    fireEvent.change(await screen.findByLabelText('CPF ou CNPJ'), { target: { value: '12345678901' } });
    fireEvent.click(screen.getByRole('button', { name: /R\$\s?100,00/ }));
    fireEvent.click(lastRecarregar());
    await waitFor(() => expect(post).toHaveBeenCalledWith('/api/credits/purchase', {
      amount_brl: '100.00', gateway: 'asaas', billing_method: 'pix', tax_id: '12345678901',
    }));
    const link = await screen.findByRole('link', { name: /ir para o pagamento/i });
    expect(link).toHaveAttribute('href', 'https://pay.example/c/1');
    await waitFor(() => expect(get.mock.calls.filter(([u]) => u === '/api/credits/balance').length).toBeGreaterThan(1));
  });

  it('surfaces a purchase refusal on the form', async () => {
    const post = vi.fn().mockRejectedValue(new Error('[422] valor inválido'));
    mount({ get: client(body()), post });
    fireEvent.click(await screen.findByRole('button', { name: /recarregar crédito/i }));
    fireEvent.change(await screen.findByLabelText('CPF ou CNPJ'), { target: { value: '12345678901' } });
    fireEvent.click(lastRecarregar());
    expect(await screen.findByRole('alert')).toHaveTextContent('valor inválido');
  });
});
