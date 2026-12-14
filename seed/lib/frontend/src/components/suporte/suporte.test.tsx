/**
 * Suporte organ: member list/detail (4 states, org-admin view-only), open-ticket form (cache write, never only invalidate),
 * team queue + actions, and the help bubble's "Abrir chamado" escalation (works with no assistant).
 */
/// <reference types="@testing-library/jest-dom" />
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { render, screen, fireEvent, cleanup, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

import { MeusChamadosPage } from './MeusChamadosPage';
import { TriagemChamadosPage } from './TriagemChamadosPage';
import { SuporteHelpChat, transcriptDoChat } from './SuporteHelpChat';
import { SUPORTE_KEYS } from './createSuporteHooks';
import type { Chamado, ChamadoDetalhe, SuporteApi } from './createSuporteHooks';

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), warning: vi.fn() } }));
afterEach(cleanup);
beforeEach(() => vi.clearAllMocks());

const base = (over: Partial<Chamado> = {}): Chamado => ({
  id: 'c1', numero: 1, org_id: 'o1', autor_id: 'u1', autor_nome: 'Ana', produto: 'core', titulo: 'Não salva', descricao: 'Nada acontece',
  estado: 'aberto', origem: 'botao_direto', categoria: 'defeito', prioridade: 'normal', created_at: '2026-12-01T10:00:00Z', updated_at: '2026-12-01T10:00:00Z', ...over,
});
const det = (over: Partial<ChamadoDetalhe> = {}): ChamadoDetalhe => ({
  ...base(), mensagens: [], eventos: [{ event_type: 'created', created_at: '2026-12-01T10:00:00Z' }], ...over,
});

function wrap(ui: React.ReactNode, qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })) {
  return { qc, ...render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>) };
}
function api(over: Partial<Record<'get' | 'post' | 'patch', any>> = {}): SuporteApi {
  return {
    get: over.get ?? vi.fn(async () => ({ data: [], total: 0 })),
    post: over.post ?? vi.fn(async () => ({ data: base() })),
    patch: over.patch ?? vi.fn(async () => ({ data: base() })),
  } as SuporteApi;
}

describe('MeusChamadosPage', () => {
  it('shows a skeleton first, then the list', async () => {
    const get = vi.fn(async () => ({ data: [base()], total: 1 }));
    wrap(<MeusChamadosPage api={api({ get })} />);
    expect(document.querySelector('[aria-busy="true"]')).toBeInTheDocument();
    expect(await screen.findByText(/#1 · Não salva/)).toBeInTheDocument();
    expect(get).toHaveBeenCalledWith('/api/suporte/chamados', { escopo: 'meus', limit: 200 });
  });

  it('empty state offers to open a ticket', async () => {
    wrap(<MeusChamadosPage api={api()} />);
    expect(await screen.findByText('Você ainda não abriu nenhum chamado.')).toBeInTheDocument();
  });

  it('error state is an alert with a retry', async () => {
    const get = vi.fn(async () => { throw new Error('boom'); });
    wrap(<MeusChamadosPage api={api({ get })} />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível carregar os chamados.');
    expect(screen.getByRole('button', { name: /Tentar novamente/ })).toBeInTheDocument();
  });

  it('opening a ticket writes the server row into the list cache (no refetch needed)', async () => {
    const criado = base({ id: 'c9', numero: 9, titulo: 'Novo problema' });
    let enviado = false;
    const post = vi.fn(async () => { enviado = true; return { data: criado }; });
    // the server list after the write already holds the row, so the background refetch cannot erase what the commit put on screen
    const get = vi.fn(async (path: string) => (path.endsWith('/c9') ? { data: det({ ...criado }) } : { data: enviado ? [criado] : [], total: enviado ? 1 : 0 }));
    const { qc } = wrap(<MeusChamadosPage api={api({ get, post })} />);
    await screen.findByText('Você ainda não abriu nenhum chamado.');
    fireEvent.click(screen.getAllByRole('button', { name: 'Abrir chamado' })[0]);
    fireEvent.change(screen.getByLabelText('Resumo'), { target: { value: 'Novo problema' } });
    fireEvent.change(screen.getByLabelText('Descrição'), { target: { value: 'Detalhes do problema' } });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar chamado' }));
    await waitFor(() => expect(post).toHaveBeenCalled());
    const body = (post.mock.calls[0] as any[])[1];
    expect(body).toMatchObject({ titulo: 'Novo problema', descricao: 'Detalhes do problema', categoria: 'outro' });
    expect(body.produto).toBeUndefined(); // the product is the server's, never the form's
    await waitFor(() => expect((qc.getQueryData(SUPORTE_KEYS.meus) as any)?.data?.[0]?.id).toBe('c9'));
  });

  it('org admin sees the org tab (read-only: no reply form on a colleague ticket)', async () => {
    const colega = base({ id: 'c2', numero: 2, autor_id: 'u2', autor_nome: 'Caio', titulo: 'Do colega' });
    const get = vi.fn(async (path: string, params?: any) => {
      if (path.endsWith('/c2')) return { data: det({ ...colega }) };
      return { data: params?.escopo === 'org' ? [colega] : [], total: params?.escopo === 'org' ? 1 : 0 };
    });
    wrap(<MeusChamadosPage api={api({ get })} isOrgAdmin userId="u1" />);
    fireEvent.click(await screen.findByRole('tab', { name: /Da organização/ }));
    fireEvent.click(await screen.findByText(/#2 · Do colega/));
    expect(await screen.findByLabelText('Chamado 2')).toBeInTheDocument();
    expect(screen.queryByLabelText(/Adicionar uma mensagem/)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Cancelar chamado' })).not.toBeInTheDocument();
  });

  it('a plain member never requests the org scope', async () => {
    const get = vi.fn(async () => ({ data: [], total: 0 }));
    wrap(<MeusChamadosPage api={api({ get })} />);
    await screen.findByText('Você ainda não abriu nenhum chamado.');
    expect(screen.queryByRole('tab')).not.toBeInTheDocument();
    expect(get.mock.calls.every((c) => (c as any[])[1]?.escopo !== 'org')).toBe(true);
  });

  it('a resolved ticket asks for a rating and can be reopened', async () => {
    const resolvido = base({ estado: 'resolvido' });
    const get = vi.fn(async (path: string) => (path.endsWith('/c1') ? { data: det({ ...resolvido }) } : { data: [resolvido], total: 1 }));
    const post = vi.fn(async () => ({ data: { ...resolvido, estado: 'fechado', nota: 5 } }));
    wrap(<MeusChamadosPage api={api({ get, post })} userId="u1" />);
    fireEvent.click(await screen.findByText(/#1 · Não salva/));
    fireEvent.click(await screen.findByRole('button', { name: 'Nota 5 de 5' }));
    fireEvent.click(screen.getByRole('button', { name: 'Enviar avaliação' }));
    await waitFor(() => expect(post).toHaveBeenCalled());
    expect((post.mock.calls[0] as any[]).slice(0, 2)).toEqual(['/api/suporte/chamados/c1/avaliacao', { nota: 5, comentario: undefined }]);
  });

  it('a refused reply is shown next to the form and the typed text is kept', async () => {
    const aberto = base();
    const get = vi.fn(async (path: string) => (path.endsWith('/c1') ? { data: det() } : { data: [aberto], total: 1 }));
    const post = vi.fn(async () => { throw new Error('Chamado encerrado.'); });
    wrap(<MeusChamadosPage api={api({ get, post })} userId="u1" />);
    fireEvent.click(await screen.findByText(/#1 · Não salva/));
    const caixa = await screen.findByLabelText('Adicionar uma mensagem');
    fireEvent.change(caixa, { target: { value: 'Ainda não funciona' } });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));
    expect(await screen.findByTestId('recusa-do-formulario')).toBeInTheDocument();
    expect(caixa).toHaveValue('Ainda não funciona');
  });
});

describe('TriagemChamadosPage', () => {
  it('lists the queue with filters and acts on a ticket (assume writes the row back)', async () => {
    const c = base();
    const get = vi.fn(async (path: string) => (path.endsWith('/c1') ? { data: det() } : { data: [c], total: 1 }));
    const post = vi.fn(async () => ({ data: { ...c, estado: 'em_atendimento' } }));
    wrap(<TriagemChamadosPage equipePath="/api/admin/suporte/chamados" api={api({ get, post })} />);
    fireEvent.click(await screen.findByText(/#1 · Não salva/));
    fireEvent.click(await screen.findByRole('button', { name: 'Assumir chamado' }));
    await waitFor(() => expect(post).toHaveBeenCalled());
    expect((post.mock.calls[0] as any[])[0]).toBe('/api/admin/suporte/chamados/c1/assumir');
    expect(await screen.findAllByText('Em atendimento')).not.toHaveLength(0);
  });

  it('empty and error states', async () => {
    wrap(<TriagemChamadosPage equipePath="/api/admin/suporte/chamados" api={api()} />);
    expect(await screen.findByText('Nenhum chamado com esses filtros.')).toBeInTheDocument();
    cleanup();
    wrap(<TriagemChamadosPage equipePath="/api/admin/suporte/chamados" api={api({ get: vi.fn(async () => { throw new Error('x'); }) })} />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível carregar a fila.');
  });
});

describe('SuporteHelpChat escalation', () => {
  const bubble = { title: 'Assistente Core', getBaseUrl: () => '', getAuthToken: async () => 't' };
  it('"Abrir chamado" works with no assistant call and links no conversation before the first message', async () => {
    const post = vi.fn(async () => ({ data: base() }));
    wrap(<SuporteHelpChat {...bubble} api={api({ post })} />);
    fireEvent.click(screen.getByRole('button', { name: 'Abrir Assistente Core' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Abrir chamado' }));
    fireEvent.change(await screen.findByLabelText('Resumo'), { target: { value: 'Preciso de ajuda' } });
    fireEvent.change(screen.getByLabelText('Descrição'), { target: { value: 'Algo travou' } });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar chamado' }));
    await waitFor(() => expect(post).toHaveBeenCalled());
    expect((post.mock.calls[0] as any[])[1].conversa_id).toBeUndefined();
  });

  it('transcriptDoChat quotes the last user questions only', () => {
    expect(transcriptDoChat([])).toBe('');
    const t = transcriptDoChat([
      { role: 'user', content: 'a' }, { role: 'assistant', content: 'resp' }, { role: 'user', content: 'b' },
    ]);
    expect(t).toContain('- a');
    expect(t).toContain('- b');
    expect(t).not.toContain('resp');
  });
});
