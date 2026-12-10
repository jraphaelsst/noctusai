/**
 * The lock on the work-screen standard (KB § PATTERNS/frontend/work-screen-standard.md): the kit's sizes are the approved ones, and a
 * change that ENLARGES them (a bigger avatar, a taller control, a hero number, a wider drawer) fails here. To change a size on purpose,
 * change `tokens.ts`, the CSS and the pattern doc together, in a change the owner has seen.
 */
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';

import { WORK_CLASSES, WORK_PILL_TEXT, WORK_SIZES } from './tokens';
import { WorkAvatar, StagePill, SegmentedProgress } from './atoms';
import { WorkButton, WorkHeader, WORK_PAGE } from './primitives';
import { WorkScreen } from './WorkScreen';
import { WorkBoard } from './list';

const DIR = __dirname;
const css = readFileSync(join(DIR, 'workscreen.css'), 'utf8');
const sources = readdirSync(DIR).filter((f) => /\.tsx?$/.test(f) && !f.includes('.test.')).map((f) => [f, readFileSync(join(DIR, f), 'utf8')] as const);

/** The declarations of the first rule whose selector matches `sel` exactly. */
function rule(sel: string): string {
  const esc = sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const m = css.match(new RegExp(`(?:^|[}\\n])\\s*${esc}\\s*\\{([^}]*)\\}`));
  if (!m) throw new Error(`rule not found: ${sel}`);
  return m[1]!;
}
const px = (decl: string, prop: string): number => {
  const m = decl.match(new RegExp(`(?:^|[;\\s])${prop}:\\s*(\\d+)px`));
  if (!m) throw new Error(`${prop} not found in: ${decl}`);
  return Number(m[1]);
};

describe('work-screen sizes (CSS)', () => {
  it('the page text is 16 px', () => expect(px(rule('.ws'), 'font-size')).toBe(WORK_SIZES.text));
  it('the avatar is 30 px, round', () => {
    const r = rule('.ws .ws-av');
    expect(px(r, 'width')).toBe(WORK_SIZES.avatar);
    expect(px(r, 'height')).toBe(WORK_SIZES.avatar);
  });
  it('the segmented progress is 8 px high', () => expect(px(rule('.ws .ws-progress i'), 'height')).toBe(WORK_SIZES.progress));
  it('the stage bar is 12 px high', () => expect(px(rule('.ws .ws-stagebar i'), 'height')).toBe(WORK_SIZES.stageBar));
  it('the pill text is 14 px (16 px as a heading)', () => {
    expect(px(rule('.ws .ws-pill'), 'font-size')).toBe(WORK_PILL_TEXT.normal);
    expect(px(rule('.ws .ws-pill-lg'), 'font-size')).toBe(WORK_PILL_TEXT.large);
  });
  it('secondary text never goes below 14 px', () => {
    for (const sel of ['.ws .ws-head', '.ws .ws-row small', '.ws .ws-stagebar > div']) expect(px(rule(sel), 'font-size')).toBe(WORK_SIZES.textSecondary);
  });
  it('no font size in the CSS is larger than the 30 px figure', () => {
    const sizes = [...css.matchAll(/font-size:\s*(\d+)px/g)].map((m) => Number(m[1]));
    expect(Math.max(...sizes)).toBeLessThanOrEqual(WORK_SIZES.figure);
  });
});

describe('work-screen sizes (markup)', () => {
  it('the kit never uses a text size above the 30 px title/figure, nor an arbitrary control taller than 46 px', () => {
    for (const [file, src] of sources) {
      for (const m of src.matchAll(/text-\[(\d+)px\]/g)) expect(Number(m[1]), `${file} ${m[0]}`).toBeLessThanOrEqual(WORK_SIZES.title);
      for (const line of src.split('\n').filter((l) => !/TEXTAREA/.test(l))) for (const m of line.matchAll(/min-h-\[(\d+)px\]/g)) expect(Number(m[1]), `${file} ${m[0]}`).toBeLessThanOrEqual(WORK_SIZES.control);
      for (const m of src.matchAll(/(?:^|[\s'"`])size-(\d+)(?=[\s'"`])/g)) expect(Number(m[1]) * 4, `${file} ${m[0]}`).toBeLessThanOrEqual(WORK_SIZES.control);
    }
  });
  it('the tokens and the class names agree', () => {
    expect(WORK_CLASSES.control).toBe(`min-h-[${WORK_SIZES.control}px]`);
    expect(WORK_CLASSES.touch).toBe('min-h-11');
    expect(WORK_SIZES.touch).toBe(44);
    expect(WORK_CLASSES.titleDesktop).toBe(`sm:text-[${WORK_SIZES.title}px]`);
    expect(WORK_CLASSES.titlePhone).toBe(`text-[${WORK_SIZES.titlePhone}px]`);
    expect(WORK_CLASSES.page).toBe(`max-w-[${WORK_SIZES.page}px]`);
    expect(WORK_CLASSES.drawer).toBe(`max-w-[${WORK_SIZES.drawer}px]`);
    expect(WORK_CLASSES.figure).toBe(`text-[clamp(22px,2.6vw,${WORK_SIZES.figure}px)]`);
  });
  it('the page, the buttons and the header carry those classes', () => {
    expect(WORK_PAGE).toContain(WORK_CLASSES.page);
    const { container } = render(<WorkScreen><WorkHeader title="Titulo" action={<WorkButton variant="primary">Salvar</WorkButton>} /></WorkScreen>);
    expect(container.firstElementChild?.className).toMatch(/\bws\b/);
    expect(container.querySelector('h1')?.className).toContain(WORK_CLASSES.titleDesktop);
    expect(container.querySelector('h1')?.className).toContain(WORK_CLASSES.titlePhone);
    expect(container.querySelector('button')?.className).toContain(WORK_CLASSES.control);
  });
  it('the drawer is at most 440 px and the figure tile at most 30 px', () => {
    const drawer = readFileSync(join(DIR, 'drawer.tsx'), 'utf8');
    const figures = readFileSync(join(DIR, 'figures.tsx'), 'utf8');
    expect(drawer).toContain(WORK_CLASSES.drawer);
    expect(figures).toContain(WORK_CLASSES.figure);
  });
  it('the avatar, the pill and the progress render with the kit classes (their size lives in the CSS above)', () => {
    const { container } = render(<><WorkAvatar name="Ana" /><StagePill color="#2563eb" label="Etapa" /><SegmentedProgress label="1 de 2" segments={[{ on: true, color: '#2563eb' }, { on: false, color: '#2563eb' }]} /></>);
    expect(container.querySelector('.ws-av')).not.toBeNull();
    expect(container.querySelector('.ws-pill')).not.toBeNull();
    expect(container.querySelectorAll('.ws-progress i')).toHaveLength(2);
  });
});

describe('WorkBoard card menu slot', () => {
  const columns = [{ id: 'a', label: 'A', color: '#000', count: '2', cards: [{ id: '1', nome: 'Ana' }, { id: '2', nome: 'Bia' }] }];
  const board = (opened: string[], menu?: (c: { id: string; nome: string }) => React.ReactNode) => (
    <WorkBoard columns={columns} getId={(c) => c.id} getStage={() => 'a'} renderCard={(c) => <b>{c.nome}</b>} cardMenu={menu} onOpen={(c) => opened.push(c.id)} />
  );
  it('draws the menu only on the cards that return one', () => {
    render(board([], (c) => (c.id === '1' ? <button type="button">Menu {c.nome}</button> : null)));
    expect(screen.getByText('Menu Ana')).toBeTruthy();
    expect(screen.queryByText('Menu Bia')).toBeNull();
  });
  it('using the menu never opens the card, while the card itself still opens', () => {
    const opened: string[] = [];
    render(board(opened, (c) => <button type="button">Menu {c.nome}</button>));
    const botao = screen.getByText('Menu Ana');
    fireEvent.click(botao);
    fireEvent.keyDown(botao, { key: 'Enter' });
    fireEvent.keyDown(botao, { key: ' ' });
    expect(opened).toEqual([]);
    fireEvent.click(screen.getByText('Ana'));
    expect(opened).toEqual(['1']);
  });
  it('without the slot nothing changes', () => {
    render(board([]));
    expect(screen.queryByTestId('work-card-menu')).toBeNull();
  });
});
