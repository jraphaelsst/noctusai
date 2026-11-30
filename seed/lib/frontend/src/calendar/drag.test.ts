import { describe, expect, it } from 'vitest';

import { DRAG_IDLE, dragReducer, type DragAction, type DragState } from './drag';

const hm = (h: number, m = 0) => h * 60 + m;
const run = (actions: DragAction[], from: DragState = DRAG_IDLE) => actions.reduce(dragReducer, from);
const at = (min: number, y: number, dayIndex = 0): DragAction => ({ type: 'pointer', dayIndex, min, x: 10, y });

describe('drag-to-create', () => {
  it('press + release without moving = click-create 1 h draft at the 30-min slot', () => {
    const s = run([{ type: 'press', target: { kind: 'slot' }, dayIndex: 2, min: hm(7, 15), x: 10, y: 100 }, at(hm(7, 15), 102), { type: 'release' }]);
    expect(s).toEqual({ phase: 'done', outcome: { type: 'click-create', dayIndex: 2, range: { start: hm(7), end: hm(8) } } });
  });
  it('moving >= 4 px starts a live 15-min snapped ghost; release = drag-create', () => {
    let s = run([{ type: 'press', target: { kind: 'slot' }, dayIndex: 0, min: hm(5), x: 10, y: 240 }, at(hm(6), 288)]);
    expect(s).toMatchObject({ phase: 'creating', range: { start: hm(5), end: hm(6, 15) } });
    s = run([at(hm(6, 40), 320)], s);
    expect(s).toMatchObject({ phase: 'creating', range: { start: hm(5), end: hm(6, 45) } });
    s = run([at(hm(6, 40), 320, 3)], s); // a timed create stays in its column
    expect(s).toMatchObject({ dayIndex: 0 });
    expect(run([{ type: 'release' }], s)).toEqual({ phase: 'done', outcome: { type: 'drag-create', dayIndex: 0, range: { start: hm(5), end: hm(6, 45) } } });
  });
  it('Esc cancels, reset returns to idle', () => {
    const s = run([{ type: 'press', target: { kind: 'slot' }, dayIndex: 0, min: hm(5), x: 0, y: 0 }, at(hm(6), 50), { type: 'cancel' }]);
    expect(s).toEqual({ phase: 'done', outcome: { type: 'cancel' } });
    expect(dragReducer(s, { type: 'reset' })).toEqual(DRAG_IDLE);
  });
});

describe('move / resize', () => {
  const item = { kind: 'item' as const, id: 'e1', part: 'body' as const, range: { start: hm(9), end: hm(10) }, dayIndex: 1 };
  it('a click on an item opens it', () => {
    expect(run([{ type: 'press', target: item, dayIndex: 1, min: hm(9, 20), x: 0, y: 0 }, { type: 'release' }])).toEqual({
      phase: 'done',
      outcome: { type: 'open', id: 'e1' },
    });
  });
  it('move keeps the grab offset, snaps 15 min and can change day', () => {
    const s = run([{ type: 'press', target: item, dayIndex: 1, min: hm(9, 20), x: 0, y: 0 }, at(hm(11, 33), 120, 3), { type: 'release' }]);
    expect(s).toEqual({
      phase: 'done',
      outcome: { type: 'move', id: 'e1', dayIndex: 3, range: { start: hm(11, 15), end: hm(12, 15) }, from: { dayIndex: 1, range: { start: hm(9), end: hm(10) } } },
    });
  });
  it('a drag back to the same place is a no-op', () => {
    const s = run([{ type: 'press', target: item, dayIndex: 1, min: hm(9, 20), x: 0, y: 0 }, at(hm(12), 150, 1), at(hm(9, 20), 0, 1), { type: 'release' }]);
    expect(s).toEqual({ phase: 'done', outcome: { type: 'none' } });
  });
  it('bottom-edge resize grows in 15-min steps', () => {
    const s = run([
      { type: 'press', target: { ...item, part: 'resize' }, dayIndex: 1, min: hm(10), x: 0, y: 0 },
      at(hm(11, 8), 60, 4),
      { type: 'release' },
    ]);
    expect(s).toMatchObject({ phase: 'done', outcome: { type: 'resize', dayIndex: 1, range: { start: hm(9), end: hm(11, 15) } } });
  });
});
