/**
 * Calendar organ -- keyboard shortcuts (spec §11). Ignored while focus is in a text field.
 */
import type { AgendaView } from './types';

export type ShortcutAction =
  | { type: 'help' }
  | { type: 'prev' }
  | { type: 'next' }
  | { type: 'today' }
  | { type: 'goto' }
  | { type: 'view'; view: AgendaView }
  | { type: 'create-editor' }
  | { type: 'quick-create'; allDay: boolean }
  | { type: 'edit' }
  | { type: 'delete' }
  | { type: 'undo' }
  | { type: 'save' }
  | { type: 'escape' }
  | { type: 'search' }
  | { type: 'settings' };

export interface ShortcutDoc {
  keys: string;
  label: string;
  group: 'Navegação' | 'Visualizações' | 'Ações' | 'Aplicativo';
}

export const SHORTCUT_DOCS: ShortcutDoc[] = [
  { keys: 'k / p', label: 'Período anterior', group: 'Navegação' },
  { keys: 'j / n', label: 'Próximo período', group: 'Navegação' },
  { keys: 't', label: 'Ir para hoje', group: 'Navegação' },
  { keys: 'g', label: 'Ir para a data', group: 'Navegação' },
  { keys: '1 / d', label: 'Dia', group: 'Visualizações' },
  { keys: '2 / w', label: 'Semana', group: 'Visualizações' },
  { keys: '3 / m', label: 'Mês', group: 'Visualizações' },
  { keys: '4 / x', label: '4 dias', group: 'Visualizações' },
  { keys: '5 / a', label: 'Programação', group: 'Visualizações' },
  { keys: '6 / y', label: 'Ano', group: 'Visualizações' },
  { keys: 'c', label: 'Criar evento (editor completo)', group: 'Ações' },
  { keys: 'q', label: 'Criação rápida (dia inteiro)', group: 'Ações' },
  { keys: 'Shift + c', label: 'Criação rápida (com horário)', group: 'Ações' },
  { keys: 'e', label: 'Editar o item selecionado', group: 'Ações' },
  { keys: 'Backspace / Delete', label: 'Excluir o item selecionado', group: 'Ações' },
  { keys: 'z / Ctrl + z', label: 'Desfazer a última ação', group: 'Ações' },
  { keys: 'Ctrl + s / Ctrl + Enter', label: 'Salvar (editor)', group: 'Ações' },
  { keys: 'Esc', label: 'Fechar / voltar para a agenda', group: 'Ações' },
  { keys: '?', label: 'Atalhos do teclado', group: 'Aplicativo' },
  { keys: '/', label: 'Pesquisar', group: 'Aplicativo' },
  { keys: 's', label: 'Configurações', group: 'Aplicativo' },
];

/** True when the key belongs to a field (typing must never fire a shortcut). */
export function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null;
  if (!el || typeof el.tagName !== 'string') return false;
  const tag = el.tagName.toLowerCase();
  if (tag === 'textarea' || tag === 'select') return true;
  if (tag === 'input') {
    const type = ((el as HTMLInputElement).type || 'text').toLowerCase();
    return !['checkbox', 'radio', 'button', 'submit', 'reset', 'range', 'color'].includes(type);
  }
  return el.isContentEditable === true;
}

export interface KeyLike {
  key: string;
  ctrlKey?: boolean;
  metaKey?: boolean;
  shiftKey?: boolean;
  altKey?: boolean;
  target?: EventTarget | null;
}

const VIEW_KEYS: Record<string, AgendaView> = {
  '1': 'dia', d: 'dia',
  '2': 'semana', w: 'semana',
  '3': 'mes', m: 'mes',
  '4': '4dias', x: '4dias',
  '5': 'programacao', a: 'programacao',
  '6': 'ano', y: 'ano',
};

export function resolveShortcut(e: KeyLike): ShortcutAction | null {
  const mod = !!(e.ctrlKey || e.metaKey);
  const key = e.key;
  // Save / Esc work inside the editor's fields too.
  if (mod && (key === 's' || key === 'Enter')) return { type: 'save' };
  if (key === 'Escape') return { type: 'escape' };
  if (isTypingTarget(e.target ?? null)) return null;
  if (e.altKey) return null;
  if (mod) {
    if (key === '/') return { type: 'help' };
    if (key.toLowerCase() === 'z') return { type: 'undo' };
    return null;
  }
  if (key === '?') return { type: 'help' };
  if (key === '/') return { type: 'search' };
  if (key === 'Backspace' || key === 'Delete') return { type: 'delete' };
  if (e.shiftKey && key.toLowerCase() === 'c') return { type: 'quick-create', allDay: false };
  const k = key.toLowerCase();
  if (k === 'k' || k === 'p') return { type: 'prev' };
  if (k === 'j' || k === 'n') return { type: 'next' };
  if (k === 't') return { type: 'today' };
  if (k === 'g') return { type: 'goto' };
  if (k === 'c') return { type: 'create-editor' };
  if (k === 'q') return { type: 'quick-create', allDay: true };
  if (k === 'e') return { type: 'edit' };
  if (k === 'z') return { type: 'undo' };
  if (k === 's') return { type: 'settings' };
  if (VIEW_KEYS[k]) return { type: 'view', view: VIEW_KEYS[k] };
  return null;
}
