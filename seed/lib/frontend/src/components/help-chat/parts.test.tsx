/// <reference types="@testing-library/jest-dom" />
import * as React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { ChatComposer } from './Composer';
import { ChatTranscript } from './Transcript';
import type { TranscriptItem } from './Transcript';

afterEach(cleanup);

describe('ChatTranscript (reused by the conversations page)', () => {
  it('renders history: user text as text, assistant as markdown, context markers as a quiet line', () => {
    const items: TranscriptItem[] = [
      { role: 'user', content: '**não** é markdown' },
      { role: 'assistant', content: 'Isso **é** negrito' },
      { role: 'marca', content: 'Você foi para Processo 1234' },
    ];
    render(<ChatTranscript items={items} streaming={false} />);
    expect(screen.getByText('**não** é markdown')).toBeInTheDocument();
    expect(screen.getByText('negrito').tagName).toBe('STRONG');
    expect(screen.getByText('Você foi para Processo 1234')).toBeInTheDocument();
  });

  it('shows the empty state only when there is nothing to show', () => {
    const { rerender } = render(<ChatTranscript items={[]} streaming={false} empty={<p>vazio</p>} />);
    expect(screen.getByText('vazio')).toBeInTheDocument();
    rerender(<ChatTranscript items={[{ role: 'user', content: 'oi' }]} streaming={false} empty={<p>vazio</p>} />);
    expect(screen.queryByText('vazio')).not.toBeInTheDocument();
  });

  it('is a polite live region only when asked', () => {
    const { rerender } = render(<ChatTranscript items={[]} streaming={false} />);
    expect(screen.queryByRole('log')).not.toBeInTheDocument();
    rerender(<ChatTranscript items={[]} streaming={false} live />);
    expect(screen.getByRole('log', { name: 'Conversa' })).toHaveAttribute('aria-live', 'polite');
  });

  it('shows the typing indicator for an empty reply that is still streaming', () => {
    render(<ChatTranscript items={[{ role: 'user', content: 'oi' }, { role: 'assistant', content: '' }]} streaming />);
    expect(screen.getByRole('status', { name: 'Assistente digitando' })).toBeInTheDocument();
  });

  it('applies the host transform to assistant text only', () => {
    const transformContent = vi.fn((c: string) => c.toUpperCase());
    render(
      <ChatTranscript
        items={[{ role: 'user', content: 'meu texto' }, { role: 'assistant', content: 'resposta' }]}
        streaming={false}
        transformContent={transformContent}
      />,
    );
    expect(screen.getByText('RESPOSTA')).toBeInTheDocument();
    expect(screen.getByText('meu texto')).toBeInTheDocument();
  });
});

describe('ChatComposer (reused by the conversations page)', () => {
  function Harness(props: Partial<React.ComponentProps<typeof ChatComposer>>) {
    const [v, setV] = React.useState('');
    return <ChatComposer value={v} onChange={setV} onSubmit={props.onSubmit ?? (() => undefined)} {...props} />;
  }

  it('Enter sends, Shift+Enter breaks the line', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<Harness onSubmit={onSubmit} />);
    const box = screen.getByPlaceholderText('Digite sua pergunta...') as HTMLTextAreaElement;
    await user.type(box, 'a{Shift>}{Enter}{/Shift}b');
    expect(onSubmit).not.toHaveBeenCalled();
    expect(box.value).toBe('a\nb');
    await user.keyboard('{Enter}');
    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it('the send button is off for an empty box, while sending, and when disabled', async () => {
    const user = userEvent.setup();
    const { rerender } = render(<ChatComposer value="" onChange={() => undefined} onSubmit={() => undefined} />);
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled();
    rerender(<ChatComposer value="oi" onChange={() => undefined} onSubmit={() => undefined} />);
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeEnabled();
    rerender(<ChatComposer value="oi" onChange={() => undefined} onSubmit={() => undefined} sending />);
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled();
    rerender(<ChatComposer value="oi" onChange={() => undefined} onSubmit={() => undefined} disabled placeholder="x" />);
    expect(screen.getByPlaceholderText('x')).toBeDisabled();
    await user.tab();
  });

  it('says the draft was not sent only when asked, and only while there is text', async () => {
    const user = userEvent.setup();
    const { unmount } = render(<Harness />);
    await user.type(screen.getByPlaceholderText('Digite sua pergunta...'), 'oi');
    expect(screen.queryByText('Rascunho ainda não enviado.')).not.toBeInTheDocument();
    unmount();
    render(<Harness draftNotice />);
    expect(screen.queryByText('Rascunho ainda não enviado.')).not.toBeInTheDocument();
    await user.type(screen.getByPlaceholderText('Digite sua pergunta...'), 'oi');
    expect(screen.getByText('Rascunho ainda não enviado.')).toBeInTheDocument();
  });
});
