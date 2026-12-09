/**
 * The movable board of the work-screen kit (`WorkBoard` + `movement`): the policy seam decides what is offered and what asks for a reason, the
 * board owns the menu, the dialog and the refusal message, the consumer's `onMove` is the only write. No `movement` = the old read-only board.
 */
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import '@testing-library/jest-dom/vitest';

import { WorkBoard } from './list';
import type { BoardMovement } from './board-move';

interface Card { id: string; stage: string; nome: string }
const COLS = ['a', 'b', 'c'] as const;
const cards: Card[] = [{ id: '1', stage: 'a', nome: 'Um' }, { id: '2', stage: 'c', nome: 'Dois' }];

function board(movement?: BoardMovement<Card>) {
  return render(
    <WorkBoard<Card>
      columns={COLS.map((c) => ({ id: c, label: c.toUpperCase(), color: '#000', count: String(cards.filter((x) => x.stage === c).length), cards: cards.filter((x) => x.stage === c) }))}
      getId={(c) => c.id} getStage={(c) => c.stage} renderCard={(c) => <b>{c.nome}</b>} onOpen={() => {}}
      movement={movement} cardLabel={(c) => c.nome}
    />,
  );
}
const card = (id: string) => document.querySelector(`[data-kanban-card-id="${id}"]`) as HTMLElement;
// forward = to a later column; back = to an earlier one (and then a reason is asked)
const policy: BoardMovement<Card>['policy'] = (_c, from, to) => (to === 'c' && from === 'a' ? { allowed: false, why: 'Aqui não.' } : { allowed: true, needsReason: to < from });

describe('WorkBoard movement seam', () => {
  it('without `movement` the board is read-only: no menu, no drag handle', () => {
    board();
    expect(screen.queryByRole('button', { name: /Mover para…/ })).toBeNull();
    expect(card('1')).not.toHaveAttribute('aria-roledescription', 'sortable');
  });

  it('the menu lists only the columns the policy allows, and a forward pick saves at once without a reason', () => {
    const onMove = vi.fn();
    board({ policy, onMove });
    fireEvent.click(within(card('1')).getByRole('button', { name: /Mover para…/ }));
    expect(screen.getAllByRole('menuitem').map((o) => o.textContent)).toEqual(['B']);   // not A (current), not C (refused by the policy)
    fireEvent.click(screen.getByRole('menuitem', { name: 'B' }));
    expect(onMove).toHaveBeenCalledWith(cards[0], 'b', undefined);
  });

  it('a back move asks for the reason first; an empty reason sends nothing; with one it saves', async () => {
    const onMove = vi.fn().mockResolvedValue(undefined);
    board({ policy, onMove });
    fireEvent.click(within(card('2')).getByRole('button', { name: /Mover para…/ }));
    fireEvent.click(screen.getByRole('menuitem', { name: 'A' }));
    const form = await screen.findByRole('form', { name: 'Voltar para A' });
    expect(onMove).not.toHaveBeenCalled();
    fireEvent.click(within(form).getByRole('button', { name: 'Mover' }));
    expect(within(form).getByText('Escreva o motivo para continuar.')).toBeInTheDocument();
    expect(onMove).not.toHaveBeenCalled();
    fireEvent.change(within(form).getByLabelText('Motivo'), { target: { value: 'Porque sim' } });
    fireEvent.click(within(form).getByRole('button', { name: 'Mover' }));
    await waitFor(() => expect(onMove).toHaveBeenCalledWith(cards[1], 'a', 'Porque sim'));
    await waitFor(() => expect(screen.queryByRole('form')).toBeNull());
  });

  it('a rejected save shows the message of the error and keeps the dialog open for a retry', async () => {
    const onMove = vi.fn().mockRejectedValue(new Error('A venda mudou.'));
    board({ policy, onMove });
    fireEvent.click(within(card('2')).getByRole('button', { name: /Mover para…/ }));
    fireEvent.click(screen.getByRole('menuitem', { name: 'A' }));
    const form = await screen.findByRole('form', { name: 'Voltar para A' });
    fireEvent.change(within(form).getByLabelText('Motivo'), { target: { value: 'x' } });
    fireEvent.click(within(form).getByRole('button', { name: 'Mover' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('A venda mudou.');
    expect(screen.getByRole('form', { name: 'Voltar para A' })).toBeInTheDocument();
  });

  it('a card the policy never lets move is not offered the menu nor the drag', () => {
    board({ policy: () => ({ allowed: false }), onMove: vi.fn() });
    expect(screen.queryByRole('button', { name: /Mover para…/ })).toBeNull();
    expect(card('1')).not.toHaveAttribute('aria-roledescription', 'sortable');
  });
});
