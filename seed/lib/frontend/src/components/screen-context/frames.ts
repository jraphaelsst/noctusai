/**
 * Shared SSE frame vocabulary for the Bia / help-chat stream (Bia v0, S1).
 *
 * TypeScript twin of `noctusai_lib/domain/help_chat/frames.py`; both come from
 * the one table in `projects/bia-v0/CONTRACT.md` §2. One vocabulary for
 * agents->BFF and BFF->browser.
 */

export const FRAME_TIPOS = [
  'conversa',
  'contexto',
  'pensando',
  'ferramenta',
  'delta',
  'card',
  'proposta',
  'mensagem',
  'titulo',
  'done',
  'erro',
] as const;

export type FrameTipo = (typeof FRAME_TIPOS)[number];

/** Frames only agents emits to the BFF (the browser never sees them). */
export const FRAMES_SO_AGENTS: ReadonlySet<FrameTipo> = new Set<FrameTipo>(['proposta']);

const LETRA: Partial<Record<FrameTipo, string>> = {
  conversa: 'C',
  contexto: 'X',
  pensando: 'P',
  ferramenta: 'F',
  delta: 'D',
  card: 'K',
  mensagem: 'M',
  titulo: 'T',
  done: 'Z',
  erro: 'E',
};

// C X P? (F|D)* K{0,2} M T? Z, or an `erro` anywhere after `conversa`.
const TURNO_OK = /^CXP?[FD]*K{0,2}MT?Z$/;
const TURNO_ERRO = /^C(?:XP?[FD]*K{0,2}(?:MT?)?)?E$/;

/** Serialize one frame as SSE text (a single `data:` line). */
export function formatarFrame(tipo: FrameTipo, dados: Record<string, unknown>): string {
  if (!(FRAME_TIPOS as readonly string[]).includes(tipo)) {
    throw new Error(`quadro desconhecido: ${String(tipo)}`);
  }
  return `event: ${tipo}\ndata: ${JSON.stringify(dados)}\n\n`;
}

/** True when `tipos` (the frame types of ONE turn, in order) is a valid turn. */
export function validarGramatica(tipos: readonly FrameTipo[]): boolean {
  let letras = '';
  for (const t of tipos) {
    const l = LETRA[t];
    if (!l) return false;
    letras += l;
  }
  return TURNO_OK.test(letras) || TURNO_ERRO.test(letras);
}
