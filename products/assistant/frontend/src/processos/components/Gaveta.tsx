/**
 * Where a step asks its question: the kit's right side drawer (`WorkDrawer`, a bottom sheet on a phone) and small dialog (`WorkDialog`),
 * under this module's names and with its words for "leave without sending". Nothing expands inline under a button.
 */
import type { ReactNode } from "react";
import { WorkDialog, WorkDrawer } from "@noctusai/lib/components";

export function Gaveta({ aberta, aoFechar, titulo, descricao, sujo, formId, principal, cancelar = "Cancelar", ocupado, bloquear, children }: {
  aberta: boolean;
  aoFechar: () => void;
  titulo: string;
  descricao?: ReactNode;
  /** Typed answers that would be lost: closing asks first. */
  sujo?: boolean;
  /** The `<form id>` the main button submits (the form lives in the body). */
  formId: string;
  principal: string;
  cancelar?: string;
  ocupado?: boolean;
  bloquear?: boolean;
  children: ReactNode;
}) {
  return (
    <WorkDrawer open={aberta} onClose={aoFechar} title={titulo} description={descricao} dirty={sujo} formId={formId} primary={principal}
      cancel={cancelar} busy={ocupado} blocked={bloquear}>
      {children}
    </WorkDrawer>
  );
}

/** A short yes/no: a small centered dialog. The form inside carries its own buttons. */
export const Pergunta = ({ aberta, aoFechar, titulo, children }: { aberta: boolean; aoFechar: () => void; titulo: string; children: ReactNode }) => (
  <WorkDialog open={aberta} onClose={aoFechar} title={titulo}>{children}</WorkDialog>
);
