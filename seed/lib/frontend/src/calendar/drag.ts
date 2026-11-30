/**
 * Calendar organ -- the grid pointer state machine (spec §13.1 drag-to-create, §13.2 move / resize).
 *
 *   idle --press--> pressing --(moved < 4 px) release--> done{click-create | open}
 *                            --(moved >= 4 px)--------> creating | moving | resizing
 *   creating/moving/resizing --pointer--> (live, 15-min snap) --release--> done{drag-create | move | resize | none}
 *   any --cancel (Esc)--> done{cancel}
 *
 * Pure: the component feeds it pointer positions already converted to (dayIndex, minutes) and renders the state.
 * `done` carries the outcome for the component to act on, then the component dispatches `reset`.
 */
import { clickDraftRange, dragCreateRange, DRAG_THRESHOLD_PX, moveRange, resizeRange, type MinuteRange } from './time';

export type PressTarget =
  | { kind: 'slot' }
  | { kind: 'item'; id: string; part: 'body' | 'resize'; range: MinuteRange; dayIndex: number };

export type DragOutcome =
  | { type: 'click-create'; dayIndex: number; range: MinuteRange }
  | { type: 'drag-create'; dayIndex: number; range: MinuteRange }
  | { type: 'open'; id: string }
  | { type: 'move'; id: string; dayIndex: number; range: MinuteRange; from: { dayIndex: number; range: MinuteRange } }
  | { type: 'resize'; id: string; dayIndex: number; range: MinuteRange; from: { dayIndex: number; range: MinuteRange } }
  | { type: 'none' }
  | { type: 'cancel' };

export type DragState =
  | { phase: 'idle' }
  | { phase: 'pressing'; target: PressTarget; dayIndex: number; pressMin: number; x: number; y: number }
  | { phase: 'creating'; dayIndex: number; pressMin: number; range: MinuteRange }
  | {
      phase: 'moving';
      id: string;
      origDay: number;
      origRange: MinuteRange;
      grabOffset: number;
      dayIndex: number;
      range: MinuteRange;
    }
  | { phase: 'resizing'; id: string; dayIndex: number; origRange: MinuteRange; range: MinuteRange }
  | { phase: 'done'; outcome: DragOutcome };

export type DragAction =
  | { type: 'press'; target: PressTarget; dayIndex: number; min: number; x: number; y: number }
  | { type: 'pointer'; dayIndex: number; min: number; x: number; y: number }
  | { type: 'release' }
  | { type: 'cancel' }
  | { type: 'reset' };

export const DRAG_IDLE: DragState = { phase: 'idle' };

const sameRange = (a: MinuteRange, b: MinuteRange) => a.start === b.start && a.end === b.end;

export function dragReducer(state: DragState, action: DragAction): DragState {
  switch (action.type) {
    case 'reset':
      return DRAG_IDLE;
    case 'cancel':
      return state.phase === 'idle' || state.phase === 'done' ? state : { phase: 'done', outcome: { type: 'cancel' } };
    case 'press':
      if (state.phase !== 'idle' && state.phase !== 'done') return state;
      return { phase: 'pressing', target: action.target, dayIndex: action.dayIndex, pressMin: action.min, x: action.x, y: action.y };
    case 'pointer': {
      if (state.phase === 'pressing') {
        const moved = Math.hypot(action.x - state.x, action.y - state.y);
        if (moved < DRAG_THRESHOLD_PX) return state;
        const t = state.target;
        if (t.kind === 'slot') {
          return { phase: 'creating', dayIndex: state.dayIndex, pressMin: state.pressMin, range: dragCreateRange(state.pressMin, action.min) };
        }
        if (t.part === 'resize') {
          return { phase: 'resizing', id: t.id, dayIndex: t.dayIndex, origRange: t.range, range: resizeRange(t.range, action.min) };
        }
        const grabOffset = state.pressMin - t.range.start;
        return {
          phase: 'moving',
          id: t.id,
          origDay: t.dayIndex,
          origRange: t.range,
          grabOffset,
          dayIndex: action.dayIndex,
          range: moveRange(t.range, grabOffset, action.min),
        };
      }
      // A timed create stays in its column (multi-day timed creation is done in the editor).
      if (state.phase === 'creating') return { ...state, range: dragCreateRange(state.pressMin, action.min) };
      if (state.phase === 'moving') return { ...state, dayIndex: action.dayIndex, range: moveRange(state.origRange, state.grabOffset, action.min) };
      if (state.phase === 'resizing') return { ...state, range: resizeRange(state.origRange, action.min) };
      return state;
    }
    case 'release': {
      if (state.phase === 'pressing') {
        const t = state.target;
        if (t.kind === 'slot') return { phase: 'done', outcome: { type: 'click-create', dayIndex: state.dayIndex, range: clickDraftRange(state.pressMin) } };
        return { phase: 'done', outcome: { type: 'open', id: t.id } };
      }
      if (state.phase === 'creating') return { phase: 'done', outcome: { type: 'drag-create', dayIndex: state.dayIndex, range: state.range } };
      if (state.phase === 'moving') {
        if (state.dayIndex === state.origDay && sameRange(state.range, state.origRange)) return { phase: 'done', outcome: { type: 'none' } };
        return {
          phase: 'done',
          outcome: { type: 'move', id: state.id, dayIndex: state.dayIndex, range: state.range, from: { dayIndex: state.origDay, range: state.origRange } },
        };
      }
      if (state.phase === 'resizing') {
        if (sameRange(state.range, state.origRange)) return { phase: 'done', outcome: { type: 'none' } };
        return {
          phase: 'done',
          outcome: { type: 'resize', id: state.id, dayIndex: state.dayIndex, range: state.range, from: { dayIndex: state.dayIndex, range: state.origRange } },
        };
      }
      return state;
    }
  }
}
