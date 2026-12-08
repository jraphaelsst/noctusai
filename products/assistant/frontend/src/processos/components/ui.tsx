/**
 * The processos screens' vocabulary over the seed work-screen kit (`@noctusai/lib/components`, KB § PATTERNS/frontend/work-screen-standard.md).
 * Every primitive is the kit's: its size and look are fixed THERE, never per screen. This file only gives them this module's names
 * and holds the two things that are about processos itself (the "this org does not use it" statement, the page title).
 */
import type * as React from "react";
import {
  ChoicePill, MutedText, QueryStates, ToneDot, WORK_FOCUS, WORK_INPUT, WORK_PAGE, WORK_TEXTAREA, WorkAlert, WorkButton, WorkCard, WorkEmpty,
  WorkField, WorkHeading, WorkReadError, WorkSkeleton, WorkTag, cx, fieldProps, useDebouncedValue, useOnOpen,
} from "@noctusai/lib/components";

import { semProcessos } from "../errors";
import type { WithSignals } from "../hooks";

export { cx };
export const PAGE = WORK_PAGE;
export const FOCO = WORK_FOCUS;
export const Card = WorkCard;
export const Btn = WorkButton;
export const Pill = ChoicePill;
export const Meta = MutedText;
export const Chip = WorkTag;
export const ListSkeleton = WorkSkeleton;
export const Alerta = ({ onAtualizar, ...rest }: Omit<React.ComponentProps<typeof WorkAlert>, "onRefresh"> & { onAtualizar?: () => void }) => <WorkAlert onRefresh={onAtualizar} {...rest} />;
export const Vazio = WorkEmpty;
export const Estado = ToneDot;
export const Titulo = WorkHeading;
export const INPUT = WORK_INPUT;
export const TEXTAREA = WORK_TEXTAREA;
export const campoProps = fieldProps;
export const useDebounced = useDebouncedValue;
export const Field = ({ erro, oculto, ...rest }: Omit<React.ComponentProps<typeof WorkField>, "error" | "hidden"> & { erro?: string | null; oculto?: boolean }) => <WorkField error={erro} hidden={oculto} {...rest} />;

/** `org_sem_processos`: not an error, a calm statement (the org switch lives in the header). */
export function SemProcessos() {
  return (
    <Card as="div" className="text-center" data-testid="sem-processos">
      <h1 className="text-xl font-semibold">Esta organização não usa Processos de venda</h1>
      <p>Se você trabalha em outra organização, troque de organização no topo da página.</p>
    </Card>
  );
}

/** The states of a query in one place: skeleton (no data yet) -> error (no data) -> empty -> content. A refetch never blanks the content. */
export function Estados<T>({ q, vazio, isEmpty, skeletonRows, children }: {
  q: WithSignals<T>;
  vazio: React.ReactNode;
  isEmpty?: (d: T) => boolean;
  skeletonRows?: number;
  children: (d: T) => React.ReactNode;
}) {
  return (
    <QueryStates q={q} empty={vazio} isEmpty={isEmpty} skeletonRows={skeletonRows}
      renderError={(s) => (semProcessos(s.error) ? <SemProcessos /> : <WorkReadError q={s} testId="erro-leitura" />)}>
      {children}
    </QueryStates>
  );
}

/** A new screen starts at the top and names itself for the tab and screen readers. */
export const useAoAbrir = (titulo: string): void => useOnOpen(`${titulo} · Processos de venda`);

/** A small icon button beside a fact of "Detalhes" (leads and sales): discreet, a 46 px target that does not grow the row, always with a name for screen readers. */
export function IconeDeFato({ nome, aoClicar, children }: { nome: string; aoClicar: () => void; children: React.ReactNode }) {
  return (
    <button type="button" aria-label={nome} title={nome} onClick={aoClicar}
      className="-my-3 ml-1 inline-flex h-[46px] w-[46px] shrink-0 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55">
      {children}
    </button>
  );
}

export const comIcone = (texto: React.ReactNode, icone: React.ReactNode) => <span className="inline-flex items-center justify-end">{texto}{icone}</span>;
