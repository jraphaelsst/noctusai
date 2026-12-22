/** The seams a host uses to draw its OWN hours on the calendar views (GridItem.estilo / etiqueta / travado, renderItem). */
import { cleanup, createEvent, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { GridItem } from './items';
import { TimeGrid, type TimeGridProps } from './TimeGrid';
import { MiniMonth, MonthView, ScheduleView } from './Views';

afterEach(cleanup);
const NOW = new Date(2026, 11, 21, 9, 0);
const item = (over: Partial<GridItem> = {}): GridItem => ({
  key: 'k1', kind: 'evento', id: 'k1', titulo: 'Ana', day: '2026-12-21', allDay: false, start: 840, end: 890, spanDays: 1,
  cor: 'red', concluida: false, hasGuests: false, ...over,
});
const free = item({ key: 'k2', id: 'k2', titulo: 'Livre', start: 900, end: 950, estilo: 'livre', etiqueta: 'Horário livre', travado: true });

function grid(over: Partial<TimeGridProps> = {}) {
  const props: TimeGridProps = {
    days: [new Date(2026, 11, 21)], items: [item(), free], now: NOW, draft: null, selectedKey: null, dimPast: false,
    onCreate: vi.fn(), onOpen: vi.fn(), onMove: vi.fn(), onResize: vi.fn(), onToggleTask: vi.fn(), onSelect: vi.fn(), ...over,
  };
  render(<TimeGrid {...props} />);
  return props;
}

describe('TimeGrid host items', () => {
  it('etiqueta names the item and is written on the card; an item without one is unchanged', () => {
    grid();
    const card = screen.getByRole('button', { name: /^Horário livre: Livre, Segunda-feira, 21 de dezembro/ });
    expect(card).toHaveAttribute('data-estilo', 'livre');
    expect(within(card).getByText('Horário livre')).toBeInTheDocument();
    expect(card.style.background).not.toBe('red');
    const plain = screen.getByRole('button', { name: /^Evento: Ana/ });
    expect(plain).not.toHaveAttribute('data-estilo');
    expect(plain.style.background).toBe('red');
  });

  it('a locked item opens on click and Enter, and never moves or resizes', () => {
    const p = grid();
    const card = screen.getByTestId('agenda-item-k2');
    expect(card.querySelector('[data-resize]')).toBeNull();
    const down = createEvent.pointerDown(card);
    Object.defineProperty(down, 'button', { value: 0 });
    fireEvent(card, down);
    fireEvent.pointerUp(window);
    expect(p.onOpen).not.toHaveBeenCalled();
    fireEvent.click(card);
    expect(p.onOpen).toHaveBeenCalledTimes(1);
    fireEvent.keyDown(card, { key: 'ArrowDown', altKey: true });
    fireEvent.keyDown(card, { key: 'ArrowDown', altKey: true, shiftKey: true });
    expect(p.onMove).not.toHaveBeenCalled();
    expect(p.onResize).not.toHaveBeenCalled();
    fireEvent.keyDown(card, { key: 'Enter' });
    expect(p.onOpen).toHaveBeenCalledTimes(2);
  });

  it('hideAllDay and cellHint', () => {
    grid({ hideAllDay: true, cellHint: 'Enter cria um horário.' });
    expect(screen.queryByRole('button', { name: /dia inteiro/ })).toBeNull();
    expect(screen.getByRole('gridcell')).toHaveAccessibleName(/Enter cria um horário\./);
  });

  it('a touch that turns into a scroll (pointercancel) creates nothing and leaves the grid usable', () => {
    const p = grid({ items: [] });
    const cell = screen.getByRole('gridcell');
    // jsdom has no PointerEvent: give the plain event the fields the grid reads
    const press = () => {
      const e = createEvent.pointerDown(cell);
      for (const [k, value] of Object.entries({ button: 0, clientX: 5, clientY: 400 })) Object.defineProperty(e, k, { value });
      fireEvent(cell, e);
    };
    press();
    fireEvent(window, new Event('pointercancel'));
    fireEvent.pointerUp(window);
    expect(p.onCreate).not.toHaveBeenCalled();
    press();
    fireEvent.pointerUp(window);
    expect(p.onCreate).toHaveBeenCalledTimes(1);
  });
});

describe('ScheduleView and MonthView host items', () => {
  const base = { items: [item(), free], now: NOW, onToggleTask: vi.fn() };
  it('renderItem draws the row; emptyText replaces the generic sentence', () => {
    const onOpen = vi.fn();
    const { rerender } = render(<ScheduleView {...base} onOpen={onOpen} from={NOW} days={7} renderItem={(it, open) => <button onClick={open}>linha {it.titulo}</button>} />);
    fireEvent.click(screen.getByRole('button', { name: 'linha Livre' }));
    expect(onOpen).toHaveBeenCalledWith(free, expect.anything());
    rerender(<ScheduleView {...base} items={[]} onOpen={onOpen} from={NOW} days={7} emptyText="Nenhum horário." />);
    expect(screen.getByText('Nenhum horário.')).toBeInTheDocument();
  });

  it('MiniMonth: marks says which days have something, and onMonthChange tells the host the month shown', () => {
    const onMonthChange = vi.fn();
    render(<MiniMonth anchor={NOW} now={NOW} range={{ from: '', to: '' }} onPick={vi.fn()} marks={new Set(['2026-12-28'])} onMonthChange={onMonthChange} />);
    expect(screen.getByRole('button', { name: 'Segunda-feira, 28 de dezembro, com horários' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Terça-feira, 29 de dezembro' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Próximo mês' }));
    expect(onMonthChange).toHaveBeenCalledWith(new Date(2027, 0, 1));
  });

  it('the month says the etiqueta, so free and taken differ by more than colour', () => {
    render(<MonthView {...base} onOpen={vi.fn()} anchor={NOW} onCreateDay={vi.fn()} onShowDay={vi.fn()} />);
    expect(screen.getByRole('button', { name: /Horário livre: Livre/ })).toBeInTheDocument();
  });
});
