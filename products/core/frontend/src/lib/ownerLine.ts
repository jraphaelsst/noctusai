/**
 * Core Notificações — "Quem recebe os avisos": typed client + react-query hooks for the ONE shared recipient list
 * (`/api/admin/notifications/recipients`: name, WhatsApp, e-mail and the channels each person gets per audience —
 * `canais_cliente` for the client org's notices, `canais_interno` for NoctusAI's own, e-mail only) and the line
 * status (`/api/admin/notifications/owner-line`).
 *
 * The HTTP client arrives through `OwnerLineApiContext` (default: the app's `api`) so tests render the page with a
 * fake client. Every write is a cache write: add appends, PATCH replaces the row, DELETE removes it.
 */
import { createContext, createElement, useContext, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useCacheWriteMutation, listOps } from '@noctusai/lib/cache-writes';
import { isValidPhone } from '@noctusai/lib';
import { api } from './api';

export type CanalCliente = 'whatsapp' | 'email';
/** Internal (NoctusAI) notices go by e-mail only — never WhatsApp (owner rule 2026-11-30; the server refuses it too). */
export type CanalInterno = 'email';

export interface OwnerRecipient {
  id: string;
  numero: string | null;
  nome: string | null;
  email: string | null;
  canais_cliente: CanalCliente[];
  canais_interno: CanalInterno[];
  /** Per-KIND choices that override the audience default for that one kind (none ⇒ the default applies). */
  canais_por_tipo: KindChoice[];
  ativo: boolean;
  created_at: string;
}

export interface KindChoice {
  product: string;
  kind: string;
  canais: CanalCliente[];
}

export type Audiencia = 'cliente' | 'interno';

/** What this person actually receives for one kind: their per-kind choice, else their audience default. */
export function effectiveChannels(
  r: Pick<OwnerRecipient, 'canais_cliente' | 'canais_interno' | 'canais_por_tipo'>,
  audiencia: Audiencia,
  product: string,
  kind: string,
): { canais: CanalCliente[]; personalizado: boolean } {
  const choice = (r.canais_por_tipo ?? []).find((c) => c.product === product && c.kind === kind);
  const allowed: CanalCliente[] = audiencia === 'interno' ? ['email'] : ['whatsapp', 'email'];
  const base = choice ? choice.canais : audiencia === 'interno' ? r.canais_interno : r.canais_cliente;
  return { canais: base.filter((c) => allowed.includes(c)), personalizado: Boolean(choice) };
}

export interface AddRecipientBody {
  numero?: string;
  email?: string;
  nome?: string;
  canais_cliente: CanalCliente[];
  canais_interno: CanalInterno[];
}

export interface PatchRecipientBody {
  ativo?: boolean;
  nome?: string;
  email?: string | null;
  canais_cliente?: CanalCliente[];
  canais_interno?: CanalInterno[];
}

export interface OwnerRecipientList {
  items: OwnerRecipient[];
}

export interface OwnerLineStatus {
  configurada: boolean;
  instancia: string | null;
}

export interface OwnerLineHttp {
  get<T = any>(path: string): Promise<T>;
  post<T = any>(path: string, body?: unknown): Promise<T>;
  patch<T = any>(path: string, body?: unknown): Promise<T>;
  put<T = any>(path: string, body?: unknown): Promise<T>;
  delete<T = any>(path: string): Promise<T>;
}

const BASE = '/api/admin/notifications';
const kindPath = (id: string, product: string, kind: string) =>
  `${BASE}/recipients/${encodeURIComponent(id)}/kinds/${encodeURIComponent(product)}/${encodeURIComponent(kind)}`;

export function createOwnerLineApi(http: OwnerLineHttp) {
  const unwrap = async <T,>(p: Promise<{ data: T }>) => (await p).data;
  return {
    recipients: () => unwrap<OwnerRecipientList>(http.get(`${BASE}/recipients`)),
    line: () => unwrap<OwnerLineStatus>(http.get(`${BASE}/owner-line`)),
    add: (body: AddRecipientBody) => unwrap<OwnerRecipient>(http.post(`${BASE}/recipients`, body)),
    patch: (id: string, body: PatchRecipientBody) =>
      unwrap<OwnerRecipient>(http.patch(`${BASE}/recipients/${encodeURIComponent(id)}`, body)),
    remove: async (id: string) => {
      await http.delete(`${BASE}/recipients/${encodeURIComponent(id)}`);
    },
    setKind: (id: string, product: string, kind: string, canais: CanalCliente[]) =>
      unwrap<OwnerRecipient>(http.put(kindPath(id, product, kind), { canais })),
    clearKind: (id: string, product: string, kind: string) =>
      unwrap<OwnerRecipient>(http.delete(kindPath(id, product, kind))),
  };
}

export type OwnerLineApi = ReturnType<typeof createOwnerLineApi>;

const OwnerLineApiContext = createContext<OwnerLineApi>(createOwnerLineApi(api as unknown as OwnerLineHttp));

export function OwnerLineApiProvider({ value, children }: { value: OwnerLineApi; children: ReactNode }) {
  return createElement(OwnerLineApiContext.Provider, { value }, children);
}

export const ownerLineKeys = {
  recipients: ['admin', 'notifications', 'recipients'] as const,
  line: ['admin', 'notifications', 'owner-line'] as const,
};

export function useOwnerRecipients() {
  const a = useContext(OwnerLineApiContext);
  return useQuery({
    queryKey: ownerLineKeys.recipients,
    queryFn: a.recipients,
    placeholderData: (prev) => prev,
  });
}

export function useOwnerLineStatus() {
  const a = useContext(OwnerLineApiContext);
  return useQuery({ queryKey: ownerLineKeys.line, queryFn: a.line, placeholderData: (prev) => prev });
}

/** Server order is created_at ascending; a new row lands last. */
const inEnvelope = (fn: (l: OwnerRecipient[]) => OwnerRecipient[] | undefined) => (old: OwnerRecipientList | undefined) =>
  listOps.within(old, 'items', fn as never) as OwnerRecipientList | undefined;

export function useAddOwnerRecipient() {
  const a = useContext(OwnerLineApiContext);
  return useCacheWriteMutation<OwnerRecipient, AddRecipientBody>({
    mutationFn: (v) => a.add(v),
    targets: () => [
      {
        queryKey: ownerLineKeys.recipients,
        commit: (old: OwnerRecipientList | undefined, saved: OwnerRecipient) =>
          inEnvelope((l) => listOps.append(l, saved))(old),
      },
    ],
  });
}

export function usePatchOwnerRecipient() {
  const a = useContext(OwnerLineApiContext);
  return useCacheWriteMutation<OwnerRecipient, { id: string } & PatchRecipientBody>({
    mutationFn: ({ id, ...body }) => a.patch(id, body),
    targets: (v) => [
      {
        queryKey: ownerLineKeys.recipients,
        optimistic: (old: OwnerRecipientList | undefined) => {
          const { id, ...changes } = v;
          return inEnvelope((l) => listOps.patch(l, id, changes))(old);
        },
        commit: (old: OwnerRecipientList | undefined, saved: OwnerRecipient) =>
          inEnvelope((l) => listOps.replace(l, v.id, saved))(old),
      },
    ],
  });
}

export type KindChannelsVars = {
  id: string;
  product: string;
  kind: string;
  /** null ⇒ back to the person's audience default for this kind */
  canais: CanalCliente[] | null;
};

/** Per-kind toggle (recipient × kind × channel). The server returns the whole recipient; it replaces the cached row. */
export function useSetKindChannels() {
  const a = useContext(OwnerLineApiContext);
  return useCacheWriteMutation<OwnerRecipient, KindChannelsVars>({
    mutationFn: (v) => (v.canais === null ? a.clearKind(v.id, v.product, v.kind) : a.setKind(v.id, v.product, v.kind, v.canais)),
    targets: (v) => [
      {
        queryKey: ownerLineKeys.recipients,
        optimistic: (old: OwnerRecipientList | undefined) =>
          inEnvelope((l) =>
            l.map((r) => {
              if (r.id !== v.id) return r;
              const others = (r.canais_por_tipo ?? []).filter((c) => !(c.product === v.product && c.kind === v.kind));
              return {
                ...r,
                canais_por_tipo: v.canais === null ? others : [...others, { product: v.product, kind: v.kind, canais: v.canais }],
              };
            }),
          )(old),
        commit: (old: OwnerRecipientList | undefined, saved: OwnerRecipient) =>
          inEnvelope((l) => listOps.replace(l, v.id, saved))(old),
      },
    ],
  });
}

export function useRemoveOwnerRecipient() {
  const a = useContext(OwnerLineApiContext);
  return useCacheWriteMutation<void, { id: string }>({
    mutationFn: (v) => a.remove(v.id),
    targets: (v) => [
      {
        queryKey: ownerLineKeys.recipients,
        optimistic: inEnvelope((l) => listOps.remove(l, v.id)),
        commit: inEnvelope((l) => listOps.remove(l, v.id)),
      },
    ],
  });
}

// ---- validation (client mirror of the contract; the server stays the authority) -------------------------------

export type AddFormErrors = { numero?: string; nome?: string; email?: string };

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function isValidEmail(email: string): boolean {
  return email.trim().length <= 254 && EMAIL_RE.test(email.trim());
}

export function validateAddRecipient(numero: string, nome: string, email = ''): AddFormErrors {
  const errors: AddFormErrors = {};
  if (!numero.trim() && !email.trim()) errors.numero = 'Informe um WhatsApp (com DDD) ou um e-mail.';
  else if (numero.trim() && !isValidPhone(numero))
    errors.numero = 'Número inválido. Use DDD + número, por exemplo (11) 99999-9999.';
  if (email.trim() && !isValidEmail(email)) errors.email = 'E-mail inválido. Ex.: nome@empresa.com.br';
  if (nome.trim().length > 80) errors.nome = 'O nome pode ter no máximo 80 caracteres.';
  return errors;
}

/** The channels a new person starts with: client notices by WhatsApp when there is a number; NoctusAI notices by
 * e-mail when there is an e-mail. Every one can be switched on the row right after. */
export function defaultChannels(numero: string, email: string): Pick<AddRecipientBody, 'canais_cliente' | 'canais_interno'> {
  return {
    canais_cliente: numero.trim() ? ['whatsapp'] : [],
    canais_interno: email.trim() ? ['email'] : [],
  };
}

/** Map a server refusal to a field error (pt-BR); null = not a field problem (shown as a general alert). */
export function serverAddError(err: unknown): AddFormErrors | null {
  const e = err as { status?: number | null; code?: string | null; message?: string } | null;
  const code = e?.code ?? '';
  if (code === 'email_duplicado') return { email: 'Este e-mail já está na lista de destinatários.' };
  if (code === 'email_invalido') return { email: 'E-mail inválido. Ex.: nome@empresa.com.br' };
  if (code === 'contato_obrigatorio') return { numero: 'Informe um WhatsApp (com DDD) ou um e-mail.' };
  if (e?.status === 409 || code === 'numero_duplicado')
    return { numero: 'Este número já está na lista de destinatários.' };
  if (e?.status === 422 || code === 'numero_invalido')
    return { numero: 'Número inválido. Use DDD + número, por exemplo (11) 99999-9999.' };
  return null;
}
