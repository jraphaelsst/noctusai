import { describe, expect, it } from 'vitest';

import {
  cardHeight,
  cascadeStyle,
  clickDraftRange,
  dragCreateRange,
  durationLabel,
  endTimeOptions,
  formatHM,
  isoWeek,
  layoutOverlaps,
  minutesAt,
  moveRange,
  parseHM,
  periodTitle,
  resizeRange,
  shiftPeriod,
  startOfWeek,
  startTimeOptions,
  viewDays,
  viewRange,
  ymd,
} from './time';

const hm = (h: number, m = 0) => h * 60 + m;

describe('grid geometry', () => {
  it('48 px per hour: card height = minutes/60 × 48 − 2', () => {
    expect(cardHeight(60)).toBe(46);
    expect(cardHeight(90)).toBe(70);
    expect(cardHeight(240)).toBe(190);
    expect(cardHeight(30)).toBe(22); // task chip
    expect(minutesAt(48 * 7)).toBe(hm(7));
  });
});

describe('snapping', () => {
  it('click makes a 1 h draft from the 30-min slot (07:15 -> 07:00-08:00)', () => {
    expect(clickDraftRange(hm(7, 15))).toEqual({ start: hm(7), end: hm(8) });
    expect(clickDraftRange(hm(7, 40))).toEqual({ start: hm(7, 30), end: hm(8, 30) });
    expect(clickDraftRange(hm(23, 50))).toEqual({ start: hm(23, 30), end: hm(24) });
  });
  it('drag-to-create covers whole 15-min cells (05:00 -> 06:40 = 05:00-06:45)', () => {
    expect(dragCreateRange(hm(5), hm(6, 40))).toEqual({ start: hm(5), end: hm(6, 45) });
  });
  it('dragging upward extends the start backwards; minimum is 15 min', () => {
    expect(dragCreateRange(hm(10, 5), hm(8, 50))).toEqual({ start: hm(8, 45), end: hm(10, 15) });
    expect(dragCreateRange(hm(10, 5), hm(10, 10))).toEqual({ start: hm(10), end: hm(10, 15) });
  });
  it('move keeps the grab offset + duration, snaps to 15 min, stays in the day', () => {
    const r = { start: hm(9), end: hm(10) };
    expect(moveRange(r, 20, hm(11, 27))).toEqual({ start: hm(11), end: hm(12) }); // 11:07 snaps to 11:00
    expect(moveRange(r, 20, hm(11, 30))).toEqual({ start: hm(11, 15), end: hm(12, 15) }); // 11:10 snaps to 11:15
    expect(moveRange(r, 0, hm(23, 50))).toEqual({ start: hm(23), end: hm(24) });
    expect(moveRange(r, 30, 0)).toEqual({ start: 0, end: hm(1) });
  });
  it('resize: 15-min steps, never shorter than 15 min', () => {
    const r = { start: hm(9), end: hm(10) };
    expect(resizeRange(r, hm(10, 38))).toEqual({ start: hm(9), end: hm(10, 45) });
    expect(resizeRange(r, hm(8))).toEqual({ start: hm(9), end: hm(9, 15) });
  });
});

describe('overlap cascade', () => {
  it('three overlapping events cascade with ascending z', () => {
    const out = layoutOverlaps([
      { id: 'b', start: hm(10, 30), end: hm(12) },
      { id: 'a', start: hm(10, 30), end: hm(13) },
      { id: 'c', start: hm(11, 30), end: hm(13) },
    ]);
    expect(out.map((s) => [s.id, s.depth])).toEqual([['a', 0], ['b', 1], ['c', 2]]);
    expect(out.map((s) => s.zIndex)).toEqual([5, 6, 7]);
  });
  it('non-overlapping events keep the full width (minus the 12 px gutter)', () => {
    const out = layoutOverlaps([
      { id: 'a', start: hm(9), end: hm(10) },
      { id: 'b', start: hm(10), end: hm(11) },
    ]);
    expect(out.every((s) => s.depth === 0)).toBe(true);
    expect(cascadeStyle(0).width).toBe('calc(100% - 12px)');
  });
});

describe('labels', () => {
  it('formats and parses times', () => {
    expect(formatHM(hm(7, 5))).toBe('07:05');
    expect(formatHM(hm(24))).toBe('00:00');
    expect(parseHM('7:30')).toBe(hm(7, 30));
    expect(parseHM('14h15')).toBe(hm(14, 15));
    expect(parseHM('25:00')).toBeNull();
  });
  it('end list: 15-min steps with relative durations', () => {
    const opts = endTimeOptions(hm(16, 30));
    expect(opts.slice(0, 3).map((o) => o.label)).toEqual(['16:45 (15 min)', '17:00 (30 min)', '17:15 (45 min)']);
    expect(opts.find((o) => o.minutes === hm(17, 30))!.label).toBe('17:30 (1 h)');
    expect(opts.find((o) => o.minutes === hm(18))!.label).toBe('18:00 (1,5 h)');
    expect(startTimeOptions()).toHaveLength(96);
    expect(durationLabel(75)).toBe('1 h 15 min');
  });
});

describe('dates and views', () => {
  const thu = new Date(2026, 11, 3); // quinta, 3 dez 2026
  it('weeks start on Sunday; week number is ISO', () => {
    expect(ymd(startOfWeek(thu))).toBe('2026-11-29');
    expect(isoWeek(new Date(2026, 10, 30))).toBe(49);
  });
  it('view days and ranges', () => {
    expect(viewDays('4dias', thu).map(ymd)).toEqual(['2026-12-03', '2026-12-04', '2026-12-05', '2026-12-06']);
    expect(viewDays('semana', thu, false)).toHaveLength(5);
    expect(viewRange('semana', thu)).toEqual({ from: '2026-11-29', to: '2026-12-06' });
    expect(ymd(shiftPeriod('mes', new Date(2026, 0, 31), 1))).toBe('2026-02-28');
  });
  it('period title spans months', () => {
    expect(periodTitle('semana', thu)).toBe('Nov. – dez. 2026');
    expect(periodTitle('mes', thu)).toBe('Dezembro de 2026');
  });
});
