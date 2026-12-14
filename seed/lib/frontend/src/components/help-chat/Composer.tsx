/**
 * `<ChatComposer/>` — the message box + send button of the help chat, pulled
 * out of `HelpChatBubble` so the conversations page (Bia v0 S4) reuses the very
 * same control. Pure refactor of the bubble's form: same markup, same keys
 * (Enter sends, Shift+Enter breaks the line), same disabled rules.
 *
 * `draftNotice` (opt-in) says out loud that what is typed has not been sent
 * yet — the "a draft says it is unsaved" rule — and asks before the page is
 * left while there is text in the box.
 */
import * as React from "react";
import { Send } from "lucide-react";

import { UnsavedChangesNotice, useBeforeUnloadGuard } from "../UnsavedChanges";

export interface ChatComposerProps {
  value: string;
  onChange: (value: string) => void;
  /** Called with Enter (without Shift) and on form submit. */
  onSubmit: () => void;
  /** The textarea itself is disabled (e.g. the assistant is not configured). */
  disabled?: boolean;
  /** A reply is streaming: the send button is off, the textarea stays editable. */
  sending?: boolean;
  placeholder?: string;
  /** Show "Rascunho ainda não enviado" + a before-unload guard while there is text. */
  draftNotice?: boolean;
  /** Extra line under the form (e.g. a disclosure). */
  footer?: React.ReactNode;
}

export const DRAFT_NOT_SENT_MESSAGE = "Rascunho ainda não enviado.";

export const ChatComposer = React.forwardRef<HTMLTextAreaElement, ChatComposerProps>(function ChatComposer(
  { value, onChange, onSubmit, disabled = false, sending = false, placeholder = "Digite sua pergunta...", draftNotice = false, footer },
  ref,
) {
  const hasDraft = draftNotice && value.trim() !== "";
  useBeforeUnloadGuard(hasDraft);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit();
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSubmit();
    }
  };

  return (
    <>
      <form onSubmit={handleSubmit} className="flex items-end gap-2 border-t border-border p-3 pb-1">
        <textarea
          ref={ref}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          placeholder={placeholder}
          rows={1}
          className="min-h-[40px] max-h-32 flex-1 resize-none rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={disabled || sending || !value.trim()}
          aria-label="Enviar"
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-primary text-primary-foreground disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
      {draftNotice && (
        <UnsavedChangesNotice dirty={hasDraft} className="px-3 text-[11px] leading-tight text-muted-foreground">
          {DRAFT_NOT_SENT_MESSAGE}
        </UnsavedChangesNotice>
      )}
      {footer}
    </>
  );
});
