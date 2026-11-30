import { describe, it, expect } from 'vitest';
import { canFront, filterNavByFronts, frontsKeys, type FrontsMe } from './fronts';

const me = (over: Partial<FrontsMe> = {}): FrontsMe => ({
  modo: 'aplicar',
  is_admin: false,
  frentes: [{ key: 'permutas', label: 'Permutas', nivel: 'read' }],
  ...over,
});
const item = (name: string, frente?: string) => ({ name, href: `/${name}`, ...(frente ? { frente } : {}) });
const groups = () => [
  { key: 'a', label: 'A', items: [item('p', 'permutas'), item('c', 'campanhas'), item('free')] },
  { key: 'b', label: 'B', items: [item('c2', 'campanhas')] },
  { key: 'c', label: 'C', items: [], groups: [{ key: 'c1', label: 'C1', items: [item('c3', 'campanhas')] }] },
];

describe('canFront', () => {
  it('pending/unknown allows (no flash-hide)', () => expect(canFront('x', 'read', undefined)).toBe(true));
  it('observar/desligado allow', () => {
    expect(canFront('x', 'write', me({ modo: 'observar' }))).toBe(true);
    expect(canFront('x', 'write', me({ modo: 'desligado' }))).toBe(true);
  });
  it('admin allows', () => expect(canFront('x', 'write', me({ is_admin: true }))).toBe(true));
  it('aplicar: needs grant; write needs write level', () => {
    expect(canFront('permutas', 'read', me())).toBe(true);
    expect(canFront('permutas', 'write', me())).toBe(false);
    expect(canFront('campanhas', 'read', me())).toBe(false);
  });
});

describe('filterNavByFronts', () => {
  it('returns input untouched while loading or when not aplicar/admin', () => {
    const g = groups();
    expect(filterNavByFronts(g, undefined)).toBe(g);
    expect(filterNavByFronts(g, me({ modo: 'observar' }))).toBe(g);
    expect(filterNavByFronts(g, me({ is_admin: true }))).toBe(g);
  });
  it('hides ungranted tagged items, keeps untagged, drops emptied groups recursively', () => {
    const out = filterNavByFronts(groups(), me());
    expect(out.map((g) => g.key)).toEqual(['a']);
    expect(out[0].items.map((i) => i.name)).toEqual(['p', 'free']);
  });
  it('hides a group whose own frente is missing', () => {
    const g = [{ key: 'z', label: 'Z', frente: 'campanhas', items: [item('q')] }];
    expect(filterNavByFronts(g, me())).toEqual([]);
  });
  it('keys are hierarchical', () => expect(frontsKeys.me()).toEqual(['frentes', 'me']));
});
