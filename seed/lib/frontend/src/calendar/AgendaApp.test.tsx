import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import * as React from 'react';
import { describe, expect, it } from 'vitest';

import { AgendaApp } from './AgendaApp';
import { createFakeAgendaApi, type FakeAgendaSeed } from './api';
import { NOTIFICACOES_PADRAO, PERMISSOES_PADRAO, type Evento, type Tarefa } from './types';

const NOW = new Date(2026, 11, 3, 9, 30); // qui., 3 de dez. de 2026

const task = (p: Partial<Tarefa>): Tarefa => ({
  id: 't', lista_id: 'lista-padrao', parent_id: null, titulo: 'T', detalhes: null, data: null, hora: null, prazo: null,
  concluida: false, concluida_em: null, estrela: false, estrela_em: null, posicao: 0, recorrencia: null, ...p,
});
const evento = (p: Partial<Evento>): Evento => ({
  id: 'e1', agenda_id: 'cal-principal', titulo: 'Reunião', inicio: new Date(2026, 11, 3, 14, 0).toISOString(), fim: new Date(2026, 11, 3, 15, 0).toISOString(),
  dia_inteiro: false, fuso_horario: 'America/Sao_Paulo', recorrencia: null, convidados: [], permissoes: PERMISSOES_PADRAO,
  local: null, descricao: null, cor: null, disponibilidade: 'ocupado', visibilidade: 'padrao', notificacoes: NOTIFICACOES_PADRAO, link_video: null, ...p,
});

function setup(seed: FakeAgendaSeed = {}) {
  const api = createFakeAgendaApi(seed);
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const user = userEvent.setup();
  render(
    <QueryClientProvider client={qc}>
      <div style={{ height: 800 }}>
        <AgendaApp api={api} now={() => NOW} organizer={{ email: 'eu@org.com', nome: 'Eu' }} renderContactAction={(g) => <button type="button">WhatsApp {g.email}</button>} />
      </div>
    </QueryClientProvider>,
  );
  return { api, user };
}

describe('<AgendaApp/>', () => {
  it('renders the week with the event, the today circle and the now-line', async () => {
    setup({ eventos: [evento({})] });
    expect(await screen.findByTestId('agenda-item-evento:e1')).toHaveTextContent('Reunião');
    expect(screen.getByTestId('agenda-period-title')).toHaveTextContent(/dez/i);
    expect(screen.getByTestId('agenda-now-line')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /3 de dezembro.*\(hoje\)/i })).toHaveAttribute('aria-current', 'date');
  });

  it('completes a task from its circle in place, with Desfazer restoring it', async () => {
    const { api, user } = setup({ tarefas: [task({ id: 'a', titulo: 'Ligar', data: '2026-12-03', hora: '11:00' })] });
    const chip = await screen.findByTestId('agenda-item-tarefa:a');
    await user.click(within(chip).getByRole('button', { name: 'Marcar "Ligar" como concluída' }));
    expect(screen.queryByTestId('agenda-task-detail')).not.toBeInTheDocument();
    expect(await screen.findByTestId('agenda-toast')).toHaveTextContent('Tarefa concluída');
    expect(api.state.tarefas[0].concluida).toBe(true);
    await user.click(within(screen.getByTestId('agenda-toast')).getByRole('button', { name: 'Desfazer' }));
    await waitFor(() => expect(api.state.tarefas[0].concluida).toBe(false));
    expect(await screen.findByText('Tarefa não concluída')).toBeInTheDocument();
  });

  it('quick-create (q) saves an event with "Evento salvo" and Desfazer deletes it', async () => {
    const { api, user } = setup();
    await screen.findByTestId('agenda-timegrid');
    await act(async () => {
      fireEvent.keyDown(window, { key: 'q' });
    });
    const panel = await screen.findByTestId('agenda-quick-create');
    await user.type(within(panel).getByLabelText('Título'), 'Visita');
    expect(screen.getByTestId('agenda-draft')).toHaveTextContent('Visita');
    await user.click(within(panel).getByTestId('agenda-save'));
    expect(await screen.findByTestId('agenda-toast')).toHaveTextContent('Evento salvo');
    await waitFor(() => expect(api.state.eventos.map((e) => e.titulo)).toEqual(['Visita']));
    await user.click(within(screen.getByTestId('agenda-toast')).getByRole('button', { name: 'Desfazer' }));
    await waitFor(() => expect(api.state.eventos).toEqual([]));
  });

  it('Esc discards the draft with no write', async () => {
    const { api, user } = setup();
    await screen.findByTestId('agenda-timegrid');
    await act(async () => {
      fireEvent.keyDown(window, { key: 'q' });
    });
    await screen.findByTestId('agenda-quick-create');
    await user.keyboard('{Escape}');
    await waitFor(() => expect(screen.queryByTestId('agenda-quick-create')).not.toBeInTheDocument());
    expect(api.calls.filter((c) => c.method.startsWith('create'))).toEqual([]);
  });

  it('deleting an event with guests asks first; "Não enviar" deletes without notifying', async () => {
    const guests = [
      { email: 'eu@org.com', nome: 'Eu', resposta: 'sim' as const, organizador: true },
      { email: 'cliente@x.com', nome: 'Cliente', resposta: 'pendente' as const },
    ];
    const { api, user } = setup({ eventos: [evento({ convidados: guests })] });
    const card = await screen.findByTestId('agenda-item-evento:e1');
    card.focus();
    await user.keyboard('{Enter}');
    const detail = await screen.findByTestId('agenda-event-detail');
    expect(within(detail).getAllByTestId('agenda-guest-contact-slot')).toHaveLength(2);
    expect(within(detail).getByRole('button', { name: 'WhatsApp cliente@x.com' })).toBeInTheDocument();
    await user.click(within(detail).getByTestId('agenda-detail-delete'));
    const dialog = await screen.findByTestId('agenda-guest-dialog');
    expect(dialog).toHaveTextContent('Enviar e-mails de cancelamento?');
    expect(api.state.eventos).toHaveLength(1);
    await user.click(within(dialog).getByTestId('agenda-nao-enviar'));
    await waitFor(() => expect(api.state.eventos).toHaveLength(0));
    expect(api.calls.find((c) => c.method === 'deleteEvento')?.args[1]).toEqual({ envio: 'nao_enviar' });
    expect(await screen.findByTestId('agenda-toast')).toHaveTextContent('Evento excluído');
  });

  it('switches to the month view and to the Tarefas full view', async () => {
    const { user } = setup({ tarefas: [task({ id: 'a', titulo: 'Relatório' })] });
    await screen.findByTestId('agenda-timegrid');
    await user.click(screen.getByTestId('agenda-view-switcher'));
    await user.click(within(screen.getByTestId('agenda-view-menu')).getByRole('menuitemradio', { name: /Mês/ }));
    expect(await screen.findByTestId('agenda-month')).toBeInTheDocument();
    await user.click(screen.getByRole('tab', { name: 'Tarefas' }));
    expect(await screen.findByTestId('agenda-tasks-full')).toHaveTextContent('Relatório');
  });
});
