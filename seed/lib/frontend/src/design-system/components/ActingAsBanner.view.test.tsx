/// <reference types="@testing-library/jest-dom" />
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { ActingAsBannerView } from './ActingAsBanner';

afterEach(() => cleanup());

describe('ActingAsBannerView', () => {
  it('is sticky AND opaque: content scrolling beneath it must not show through (no alpha on the background)', () => {
    render(<ActingAsBannerView orgNome="ONE" onSwitch={() => {}} />);
    const bar = screen.getByTestId('acting-as-banner');
    expect(bar.className).toContain('sticky');
    const fundo = bar.className.split(/\s+/).filter((c) => /^(dark:)?bg-/.test(c));
    expect(fundo.length).toBeGreaterThan(0);
    for (const c of fundo) expect(c, `translucent background class: ${c}`).not.toMatch(/\/\d+$/);
  });
});
