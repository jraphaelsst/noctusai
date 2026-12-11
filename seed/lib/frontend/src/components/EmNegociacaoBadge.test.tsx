import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';

import { EmNegociacaoBadge, EM_NEGOCIACAO_HINT } from './EmNegociacaoBadge';

describe('EmNegociacaoBadge', () => {
  it('says the words (never colour alone) and explains that the property is not sold', () => {
    render(<EmNegociacaoBadge />);
    const badge = screen.getByTestId('em-negociacao');
    expect(badge).toHaveTextContent('Em negociação');
    expect(badge).toHaveAttribute('title', EM_NEGOCIACAO_HINT);
    expect(badge.className).toContain('text-red-800');
    expect(badge.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });

  it('takes an extra class from the screen', () => {
    render(<EmNegociacaoBadge className="ml-2" />);
    expect(screen.getByTestId('em-negociacao').className).toContain('ml-2');
  });
});
