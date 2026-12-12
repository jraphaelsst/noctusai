/**
 * Form refusal — the ONE path a refused form submit takes, so the server's
 * answer is always on screen: the sentence at the form, the field it names
 * marked, and the first marked field in view.
 *
 * The class this closes (assistant "Novo lead", 2026-12-09): a 422
 * `campo_invalido` with `campos[]` came back, nobody read it, the alert was
 * off-screen, and the button "did nothing" in prod. Unit tests had proven only
 * the cache write. `check_silent_refusal` rule C (`form_submit_refusal_unrendered`)
 * is the backstop; this is the construction.
 *
 * The server contract it reads (social-wiring / processos BFF, `{detail, code, ...}`):
 *   - `campos: [{ chave, mensagem }]` and/or a single `chave` — the field(s) a 422 names,
 *     either at the body root or inside `detail` when `detail` is an object;
 *   - a FastAPI/Pydantic list `detail: [{ loc: [..., 'campo'], msg }]`;
 *   - otherwise a plain sentence (`detail` string, `error.message`, `message`).
 * A 5xx / transport failure has no fields: it is the form-level sentence only.
 *
 *     const recusa = useRecusaDoFormulario();
 *     mutation.mutate(body, { onSuccess: ..., onError: (err) => recusa.registrar(err) });
 *     <RecusaDoFormulario recusa={recusa.recusa} />
 *     // field i reads  recusa.recusa?.campos[chave]   (or, with react-hook-form:)
 *     // onError: (err) => aplicarRecusaAoFormulario(recusaDoFormulario(err), { setError })
 *
 * Marked fields must carry `aria-invalid="true"` — that is what
 * `focarPrimeiroInvalido` finds and what the platform's field components set.
 * KB § PATTERNS/frontend/silent-refusal.md.
 */
import { useCallback, useState } from 'react';

import { ApiError } from './api';
import { motivoDaRecusa } from './upload-refusal';

export interface RecusaDeSubmit {
  /** The form-level sentence, plain pt-BR: what happened. Always present. */
  mensagem: string;
  /** `chave -> message` for every field the server named (keys exactly as the server sent them). */
  campos: Record<string, string>;
  /** HTTP status of the refusal; `null` for a transport failure. */
  status: number | null;
  /** The server's machine code (`campo_invalido`, `versao_desatualizada`...), when it sent one. */
  codigo: string | null;
}

type Obj = Record<string, unknown>;
const isObj = (v: unknown): v is Obj => typeof v === 'object' && v !== null && !Array.isArray(v);

/** The object that carries `code` / `campos` / `chave`: `detail` when it is an object, else the body. */
function interior(body: unknown): Obj {
  if (!isObj(body)) return {};
  return isObj(body.detail) ? body.detail : body;
}

function camposDoCorpo(body: unknown): Record<string, string> {
  const out: Record<string, string> = {};
  const raiz = interior(body);
  if (Array.isArray(raiz.campos)) {
    for (const c of raiz.campos) {
      if (isObj(c) && typeof c.chave === 'string' && typeof c.mensagem === 'string') out[c.chave] = c.mensagem;
    }
  }
  const sozinha = typeof raiz.chave === 'string' ? raiz.chave : null;
  if (sozinha && !(sozinha in out)) {
    const msg = typeof raiz.detail === 'string' ? raiz.detail : typeof raiz.mensagem === 'string' ? raiz.mensagem : null;
    if (msg) out[sozinha] = msg;
  }
  // FastAPI / Pydantic: `detail: [{ loc: ['body', 'telefone'], msg }]` (a field is the last non-index segment).
  if (isObj(body) && Array.isArray(body.detail)) {
    for (const e of body.detail) {
      if (!isObj(e) || !Array.isArray(e.loc) || typeof e.msg !== 'string') continue;
      const nome = [...e.loc].reverse().find((s) => typeof s === 'string' && s !== 'body' && s !== 'query');
      if (typeof nome === 'string' && !(nome in out)) out[nome] = e.msg;
    }
  }
  return out;
}

const MENSAGEM_PADRAO = 'Não foi possível salvar. Confira os campos e tente de novo.';

/** What a failed submit says and which fields it names. Never throws; never returns an empty sentence. */
export function recusaDoFormulario(err: unknown, opcoes: { mensagemPadrao?: string; mensagem?: string } = {}): RecusaDeSubmit {
  const status = err instanceof ApiError ? err.status : typeof (err as { status?: unknown } | null)?.status === 'number' ? ((err as { status: number }).status) : null;
  const body = err instanceof ApiError ? err.body : isObj(err) ? err.body : undefined;
  const raiz = interior(body);
  const codigo = typeof raiz.code === 'string' ? raiz.code : null;
  const campos = status !== null && status >= 500 ? {} : camposDoCorpo(body);
  // A sentence the server wrote for this refusal wins; else the shared reason class (4xx words / 5xx class).
  const doServidor = typeof raiz.detail === 'string' ? raiz.detail : typeof (isObj(body) ? body.detail : undefined) === 'string' ? (body as Obj).detail as string : '';
  // `opcoes.mensagem`: the product's own wording for this refusal (e.g. its code -> sentence table) wins over the server's text.
  const mensagem = opcoes.mensagem || (doServidor && (status === null || status < 500) ? doServidor : motivoDaRecusa(err)) || opcoes.mensagemPadrao || MENSAGEM_PADRAO;
  return { mensagem, campos, status, codigo };
}

/** Structural `setError` of react-hook-form (kept structural so the seed takes no dependency on it). */
export type SetErrorDoFormulario = (
  nome: any, // eslint-disable-line @typescript-eslint/no-explicit-any
  erro: { type: string; message: string },
  opcoes?: { shouldFocus?: boolean },
) => void;

export interface AplicarRecusaOpcoes {
  setError: SetErrorDoFormulario;
  /** Maps the server's key to the form's field name (`telefone -> tel`); omit when they are the same. Return `null` to say "no such field". */
  campoDe?: (chave: string) => string | null | undefined;
  /** Where to look for the first invalid field after marking (default: `document`). */
  raiz?: ParentNode;
}

export interface RecusaAplicada {
  /** Form field names that were marked. */
  marcados: string[];
  /** Server keys the form has no field for — the sentence must carry them (render `recusa.mensagem`). */
  semCampo: string[];
}

/**
 * Marks every named field with `setError` (type `'servidor'`) and brings the first into view.
 * Keys the form cannot place are returned in `semCampo` — never dropped: render the form-level
 * `<RecusaDoFormulario>` for them.
 */
export function aplicarRecusaAoFormulario(recusa: RecusaDeSubmit, { setError, campoDe, raiz }: AplicarRecusaOpcoes): RecusaAplicada {
  const marcados: string[] = [];
  const semCampo: string[] = [];
  for (const [chave, mensagem] of Object.entries(recusa.campos)) {
    const nome = campoDe ? campoDe(chave) : chave;
    if (!nome) {
      semCampo.push(chave);
      continue;
    }
    setError(nome, { type: 'servidor', message: mensagem }, marcados.length === 0 ? { shouldFocus: true } : undefined);
    marcados.push(nome);
  }
  // `setError(..., shouldFocus)` focuses the registered input; the scroll (and a custom, non-registered field) is ours.
  // Wait one frame: the invalid state is not on the DOM until React renders it.
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(() => focarPrimeiroInvalido(raiz));
  else focarPrimeiroInvalido(raiz);
  return { marcados, semCampo };
}

/** Selector of what a refusal brings into view: the first invalid field, else the form-level alert. */
const INVALIDO = '[aria-invalid="true"]';
const ALERTA = '[data-recusa-formulario]';

/** Focuses + scrolls to the first `aria-invalid="true"` field (else the form's refusal alert). Returns what it reached. */
export function focarPrimeiroInvalido(raiz: ParentNode = document): HTMLElement | null {
  const alvo = (raiz.querySelector(INVALIDO) ?? raiz.querySelector(ALERTA)) as HTMLElement | null;
  if (!alvo) return null;
  if (typeof alvo.scrollIntoView === 'function') alvo.scrollIntoView({ block: 'center' });
  if (typeof alvo.focus === 'function') alvo.focus({ preventScroll: true });
  return alvo;
}

export interface UseRecusaDoFormulario {
  /** The last refusal, until the next submit or `limpar()`. RENDER IT (`<RecusaDoFormulario>`). */
  recusa: RecusaDeSubmit | null;
  /** Records `err` as the refusal (pass it to the mutation's `onError`). Returns it. */
  registrar: (err: unknown, opcoes?: { mensagem?: string }) => RecusaDeSubmit;
  limpar: () => void;
}

/** State for a form that is not on react-hook-form: the refusal, the named fields read from `recusa.campos[chave]`. */
export function useRecusaDoFormulario(opcoes: { mensagemPadrao?: string } = {}): UseRecusaDoFormulario {
  const [recusa, setRecusa] = useState<RecusaDeSubmit | null>(null);
  const { mensagemPadrao } = opcoes;
  const registrar = useCallback((err: unknown, opcoesDoErro: { mensagem?: string } = {}) => {
    const r = recusaDoFormulario(err, { mensagemPadrao, mensagem: opcoesDoErro.mensagem });
    setRecusa(r);
    return r;
  }, [mensagemPadrao]);
  const limpar = useCallback(() => setRecusa(null), []);
  return { recusa, registrar, limpar };
}
