import { describe, expect, it } from 'vitest';

import { FRAME_TIPOS, formatarFrame, validarGramatica } from './frames';

describe('frames vocabulary (twin of help_chat/frames.py)', () => {
  it('has the contract frame list, in order', () => {
    expect([...FRAME_TIPOS]).toEqual([
      'conversa', 'contexto', 'pensando', 'ferramenta', 'delta', 'card', 'proposta',
      'mensagem', 'titulo', 'done', 'erro',
    ]);
  });

  it('formats one SSE frame on a single data line', () => {
    expect(formatarFrame('delta', { texto: 'olá\nmundo' })).toBe(
      'event: delta\ndata: {"texto":"olá\\nmundo"}\n\n',
    );
  });

  it('refuses an unknown frame', () => {
    expect(() => formatarFrame('inventado' as never, {})).toThrow();
  });

  it('accepts valid turns and rejects invalid ones', () => {
    expect(validarGramatica(['conversa', 'contexto', 'pensando', 'ferramenta', 'delta', 'mensagem', 'titulo', 'done'])).toBe(true);
    expect(validarGramatica(['conversa', 'erro'])).toBe(true);
    expect(validarGramatica(['conversa', 'contexto', 'card', 'delta', 'mensagem', 'done'])).toBe(false);
    expect(validarGramatica(['conversa', 'contexto', 'mensagem'])).toBe(false);
    expect(validarGramatica([])).toBe(false);
  });
});
