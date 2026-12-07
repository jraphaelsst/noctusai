/**
 * Where a step asks its question. Nothing expands inline under a button: a question that needs answers opens a DRAWER on the
 * right (a bottom sheet on a phone) with a title, the questions, and the two buttons right under them (main action + Cancelar);
 * closing it with typed answers asks first (seed `SideDrawer` `dirty`, and the same question on "Cancelar"). A short yes/no is a
 * small dialog. Both are portaled to `body`, so a button inside a closing menu can keep its overlay alive. The panel carries the
 * module's look (`pv`), because a portal leaves the page that owns it.
 */
import type { ReactNode } from "react";
import { createPortal } from "react-dom";
import { SideDrawer, useConfirm } from "@noctusai/lib/components";
import { Dialog } from "@noctusai/lib/design-system";

import { Btn } from "./ui";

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
  const confirmar = useConfirm();
  if (!aberta) return null;
  const cancelarComGuarda = async () => {
    if (!sujo || await confirmar({ title: "Sair sem enviar? O que você digitou será perdido.", confirmLabel: "Sair sem enviar", cancelLabel: "Continuar preenchendo", tone: "danger" })) aoFechar();
  };
  return createPortal(
    <SideDrawer
      open
      onOpenChange={(o) => { if (!o) aoFechar(); }}
      title={titulo}
      description={descricao}
      dirty={sujo}
      width="md"
      testId="gaveta"
      className="pv proc-gaveta max-w-[440px] bg-background text-foreground max-sm:h-[92%] max-sm:self-end max-sm:rounded-t-2xl [&_h2]:text-2xl [&_h2]:font-bold"
      confirmMessage="Sair sem enviar? O que você digitou será perdido."
      confirmLabel="Sair sem enviar"
      cancelLabel="Continuar preenchendo"
    >
      <div className="grid gap-[18px] p-2 max-sm:p-0">
        {children}
        <div className="flex flex-wrap gap-2.5">
          <Btn type="submit" form={formId} variant="primary" busy={ocupado} disabled={bloquear}>{principal}</Btn>
          <Btn type="button" variant="outline" onClick={() => void cancelarComGuarda()}>{cancelar}</Btn>
        </div>
      </div>
    </SideDrawer>,
    document.body,
  );
}

/** A short yes/no: a small centered dialog. The form inside carries its own buttons. */
export function Pergunta({ aberta, aoFechar, titulo, children }: { aberta: boolean; aoFechar: () => void; titulo: string; children: ReactNode }) {
  if (!aberta) return null;
  return createPortal(
    <Dialog open onClose={aoFechar} title={titulo} className="pv max-w-md bg-background p-6 text-foreground [&_h2]:text-2xl [&_h2]:font-bold">
      {children}
    </Dialog>,
    document.body,
  );
}
