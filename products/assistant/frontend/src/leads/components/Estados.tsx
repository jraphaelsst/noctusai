/** The states of a Leads read in one place: skeleton (no data yet) -> error (no data) -> empty -> content. A refetch never blanks the content. */
import type { ReactNode } from "react";
import { QueryStates, WorkReadError } from "@noctusai/lib/components";

import type { WithSignals } from "@/processos/hooks";

export function Estados<T>({ q, vazio, isEmpty, skeletonRows, children }: {
  q: WithSignals<T>;
  vazio: ReactNode;
  isEmpty?: (d: T) => boolean;
  skeletonRows?: number;
  children: (d: T) => ReactNode;
}) {
  return (
    <QueryStates q={q} empty={vazio} isEmpty={isEmpty} skeletonRows={skeletonRows}
      renderError={(s) => <WorkReadError q={s} testId="erro-leitura" />}>
      {children}
    </QueryStates>
  );
}
