/**
 * `<SuporteHelpChat/>` -- the help bubble WITH the "Abrir chamado" escalation wired to the Suporte organ: one mount gives a
 * product the assistant, the ticket form (pre-filled from the conversation, linked to it) and nothing else to write.
 *
 * The form needs no AI: when the assistant is down or the org has no credits the bubble still offers "Abrir chamado".
 */
import * as React from 'react';
import { HelpChatBubble, type HelpChatBubbleProps, type HelpChatMessage } from '../help-chat/HelpChatBubble';
import { AbrirChamadoDialog } from './AbrirChamadoDialog';
import { createSuporteHooks, type SuporteApi, type SuporteHooks } from './createSuporteHooks';

export interface SuporteHelpChatProps extends Omit<HelpChatBubbleProps, 'onAbrirChamado'> {
  api?: SuporteApi;
  hooks?: SuporteHooks;
}

/** The member's own questions, newest last, as the ticket's starting description. */
export function transcriptDoChat(messages: HelpChatMessage[], max = 3): string {
  const perguntas = messages.filter((m) => m.role === 'user').slice(-max).map((m) => m.content.trim()).filter(Boolean);
  return perguntas.length ? `Perguntei ao assistente:\n${perguntas.map((p) => `- ${p}`).join('\n')}\n\nContinuo com o problema: ` : '';
}

export function SuporteHelpChat({ api, hooks: hooksProp, ...bubble }: SuporteHelpChatProps) {
  const hooks = React.useMemo(() => hooksProp ?? createSuporteHooks(api as SuporteApi), [hooksProp, api]);
  const [ctx, setCtx] = React.useState<{ conversaId: string | null; messages: HelpChatMessage[] } | null>(null);
  return (
    <>
      <HelpChatBubble {...bubble} onAbrirChamado={setCtx} />
      <AbrirChamadoDialog
        open={ctx !== null}
        onClose={() => setCtx(null)}
        hooks={hooks}
        conversaId={ctx?.conversaId}
        transcript={ctx ? transcriptDoChat(ctx.messages) : undefined}
      />
    </>
  );
}
