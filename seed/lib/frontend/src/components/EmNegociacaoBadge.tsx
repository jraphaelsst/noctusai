/**
 * `<EmNegociacaoBadge/>` — the red "Em negociação" flag of a property, for the INTERNAL screens where the team browses properties (lists,
 * pickers, cards, the property page). One proposal is open for it: it is NOT sold and it does NOT block visits.
 *
 * Accessible by construction: the word carries the meaning (never colour alone), a flag icon backs it, and the red keeps AA contrast on its
 * tinted surface. The server derives the flag from the open proposals (`em_negociacao`); a screen renders this only when it is true.
 *
 * 🔴 Never render it on a public page (site, showcase, portal): the server does not send the flag there, and this component must not be the
 * thing that asks for it.
 */
import { Flag } from 'lucide-react';

export interface EmNegociacaoBadgeProps {
  className?: string;
}

export const EM_NEGOCIACAO_LABEL = 'Em negociação';
export const EM_NEGOCIACAO_HINT = 'Há uma proposta em andamento para este imóvel. Ele continua disponível para visitas.';

export function EmNegociacaoBadge({ className }: EmNegociacaoBadgeProps) {
  return (
    <span
      data-testid="em-negociacao"
      title={EM_NEGOCIACAO_HINT}
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border border-red-600 bg-red-50 px-2.5 py-0.5 text-sm font-semibold text-red-800 dark:border-red-500 dark:bg-red-950/40 dark:text-red-200${className ? ` ${className}` : ''}`}
    >
      <Flag className="h-3.5 w-3.5" aria-hidden="true" />
      {EM_NEGOCIACAO_LABEL}
    </span>
  );
}
