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

const WALLET = { exists: true, mode: 'prepaid', balance_credits: 3720, balance_brl: 37.2, consumed_pct: 0.2, credit_unit_brl: 0.01, blocked: false };
const body = (over: Record<string, unknown> = {}, gateways: string[] = ['asaas']) => ({ data: { wallet: { ...WALLET, ...over }, gateways } });

function mount(client: { get: ReturnType<typeof vi.fn>; post?: ReturnType<typeof vi.fn> }, props: Record<string, unknown> = {}) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AICreditBadge client={{ get: client.get, post: client.post ?? vi.fn() } as never} orgId="org-1" canRead {...props} />
    </QueryClientProvider>,
  );
}

describe('<AICreditBadge/>', () => {
  it('shows a skeleton while loading, never a zero', async () => {
    mount({ get: vi.fn(() => new Promise(() => {})) });
    expect(await screen.findByRole('status', { name: /carregando saldo/i })).toBeInTheDocument();
    expect(screen.queryByText(/R\$/)).not.toBeInTheDocument();
  });

  it('shows the balance in reais with a Recarregar action', async () => {
    mount({ get: vi.fn().mockResolvedValue(body()) });
    expect(await screen.findByText(/37,20.*de IA/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /recarregar/i })).toBeInTheDocument();
  });

  it('renders nothing when the org has no wallet', async () => {
    const get = vi.fn().mockResolvedValue(body({ exists: false }));
    const { container } = mount({ get });
    await waitFor(() => expect(get).toHaveBeenCalled());
    await waitFor(() => expect(container.textContent).toBe(''));
  });

  it('renders nothing for a BYOK org', async () => {
    const get = vi.fn().mockResolvedValue(body({ mode: 'byok' }));
    const { container } = mount({ get });
    await waitFor(() => expect(get).toHaveBeenCalled());
    await waitFor(() => expect(container.textContent).toBe(''));
  });

  it('turns amber at 80% consumed', async () => {
    mount({ get: vi.fn().mockResolvedValue(body({ consumed_pct: 0.85 })) });
    const card = await screen.findByTestId('ai-credit-card');
    expect(card.className).toContain('amber');
  });

  it('at zero says the AI is paused', async () => {
    mount({ get: vi.fn().mockResolvedValue(body({ balance_credits: 0, balance_brl: 0 })) });
    expect(await screen.findByText('IA pausada — recarregar')).toBeInTheDocument();
  });

  it('a refusal (403) renders nothing: the designed answer for non-managers', async () => {
    const get = vi.fn().mockRejectedValue(new Error('[403] Restrito a administradores da organização'));
    const { container } = mount({ get });
    await waitFor(() => expect(get).toHaveBeenCalled());
    await waitFor(() => expect(container.textContent).toBe(''));
  });

  it('a real failure says the balance is unavailable instead of going silent', async () => {
    mount({ get: vi.fn().mockRejectedValue(new Error('[500] boom')) });
    // the hook retries once (1s back-off) before it calls a read failed
    expect(await screen.findByText('Saldo de IA indisponível', {}, { timeout: 4000 })).toBeInTheDocument();
  });

  it('does not even ask when the viewer cannot manage the org', () => {
    const get = vi.fn();
    const { container } = mount({ get }, { canRead: false });
    expect(get).not.toHaveBeenCalled();
    expect(container.textContent).toBe('');
  });

  it('Recarregar with no gateway says the top-up is unavailable', async () => {
    mount({ get: vi.fn().mockResolvedValue(body({}, [])) });
    fireEvent.click(await screen.findByRole('button', { name: /recarregar/i }));
    expect(await screen.findByText('Recarga indisponível no momento.')).toBeInTheDocument();
  });

  it('opens the charge and offers the gateway checkout, then refetches the balance', async () => {
    const get = vi.fn().mockResolvedValue(body());
    const post = vi.fn().mockResolvedValue({
      data: { purchase_id: 'p1', credits: 10000, amount_cents: 10000, checkout_url: 'https://pay.example/c/1', gateway: 'asaas', pix_qr: null },
    });
    mount({ get, post });
    fireEvent.click(await screen.findByRole('button', { name: /recarregar crédito/i }));
    fireEvent.change(await screen.findByLabelText('CPF ou CNPJ'), { target: { value: '12345678901' } });
    fireEvent.click(screen.getByRole('button', { name: /R\$\s?100,00/ }));
    fireEvent.click(screen.getAllByRole('button', { name: 'Recarregar' }).at(-1)!);
    await waitFor(() => expect(post).toHaveBeenCalledWith('/api/credits/purchase', {
      amount_brl: '100.00', gateway: 'asaas', billing_method: 'pix', tax_id: '12345678901',
    }));
    const link = await screen.findByRole('link', { name: /ir para o pagamento/i });
    expect(link).toHaveAttribute('href', 'https://pay.example/c/1');
    await waitFor(() => expect(get.mock.calls.length).toBeGreaterThan(1));
  });

  it('surfaces a purchase refusal on the form', async () => {
    const post = vi.fn().mockRejectedValue(new Error('[422] valor inválido'));
    mount({ get: vi.fn().mockResolvedValue(body()), post });
    fireEvent.click(await screen.findByRole('button', { name: /recarregar crédito/i }));
    fireEvent.change(await screen.findByLabelText('CPF ou CNPJ'), { target: { value: '12345678901' } });
    fireEvent.click(screen.getAllByRole('button', { name: 'Recarregar' }).at(-1)!);
    expect(await screen.findByRole('alert')).toHaveTextContent('valor inválido');
  });
});
