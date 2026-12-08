/**
 * Where a step asks its question. Nothing expands inline under a button: a question that needs answers opens a DRAWER on the right
 * (a bottom sheet on a phone) with a title, FEW questions, and the two buttons right under them (main action + Cancel); closing it
 * with typed answers asks first (seed `SideDrawer` `dirty`, and the same question on Cancel). A short yes/no is a small dialog. Both
 * are portaled to `body`, so a button inside a closing menu can keep its overlay alive. The panel carries the work-screen look
 * (`ws`), because a portal leaves the page that owns it.
 */
import type { ReactNode } from 'react';
import { createPortal } from 'react-dom';

import { Dialog } from '../../design-system/ui/Dialog';
import { SideDrawer } from '../SideDrawer';
import { useConfirm } from '../confirm';
import { WorkButton } from './primitives';

export function WorkDrawer({ open, onClose, title, description, dirty, formId, primary, cancel = 'Cancelar', busy, blocked, leaveMessage = 'Sair sem enviar? O que você digitou será perdido.', leaveLabel = 'Sair sem enviar', keepLabel = 'Continuar preenchendo', children }: {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: ReactNode;
  /** Typed answers that would be lost: closing asks first. */
  dirty?: boolean;
  /** The `<form id>` the main button submits (the form lives in the body). */
  formId: string;
  primary: string;
  cancel?: string;
  busy?: boolean;
  blocked?: boolean;
  leaveMessage?: string;
  leaveLabel?: string;
  keepLabel?: string;
  children: ReactNode;
}) {
  const confirm = useConfirm();
  if (!open) return null;
  const cancelGuarded = async () => {
    if (!dirty || await confirm({ title: leaveMessage, confirmLabel: leaveLabel, cancelLabel: keepLabel, tone: 'danger' })) onClose();
  };
  return createPortal(
    <SideDrawer
      open
      onOpenChange={(o) => { if (!o) onClose(); }}
      title={title}
      description={description}
      dirty={dirty}
      width="md"
      testId="gaveta"
      className="ws ws-drawer max-w-[440px] bg-background text-foreground max-sm:h-[92%] max-sm:self-end max-sm:rounded-t-2xl [&_h2]:text-2xl [&_h2]:font-bold"
      confirmMessage={leaveMessage}
      confirmLabel={leaveLabel}
      cancelLabel={keepLabel}
    >
      <div className="grid gap-[18px] p-2 max-sm:p-0">
        {children}
        <div className="flex flex-wrap gap-2.5">
          <WorkButton type="submit" form={formId} variant="primary" busy={busy} disabled={blocked}>{primary}</WorkButton>
          <WorkButton type="button" variant="outline" onClick={() => void cancelGuarded()}>{cancel}</WorkButton>
        </div>
      </div>
    </SideDrawer>,
    document.body,
  );
}

/** A short yes/no: a small centered dialog. The form inside carries its own buttons. */
export function WorkDialog({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  if (!open) return null;
  return createPortal(
    <Dialog open onClose={onClose} title={title} className="ws max-w-md bg-background p-6 text-foreground [&_h2]:text-2xl [&_h2]:font-bold">
      {children}
    </Dialog>,
    document.body,
  );
}
