import { useState } from 'react';
import { ApiError } from '@noctusai/lib/api';
import { useCountdown } from '../hooks/useCountdown';
import { api } from '../lib/api';

/** What the API answers about the confirmation message (`/signup`, `/signup/reenviar/{token}`). */
export interface Envio {
  email_enviado: boolean;
  motivo?: 'falha' | 'limite';
  aguarde_s: number;
}

const LIMITE = 'Já enviamos várias mensagens para este endereço. Use a mais recente ou peça outra daqui a uma hora.';
const FALHA = 'Não conseguimos enviar a mensagem agora. Tente de novo em instantes.';

export function avisoDeEnvio(envio: Envio): string | null {
  if (envio.email_enviado) return null;
  return envio.motivo === 'limite' ? LIMITE : FALHA;
}

/** "Send again". `token` is the handle from sign-up/login, or an expired link. */
export function ReenviarConfirmacao({ token, inicial, rotulo = 'Enviar de novo' }: {
  token: string; inicial?: Envio; rotulo?: string;
}) {
  const { secondsLeft, start } = useCountdown(inicial?.aguarde_s);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(() => (inicial ? avisoDeEnvio(inicial) : null));

  async function enviar() {
    setSending(true);
    setSent(false);
    setError(null);
    try {
      const { data } = await api.post<{ data: Envio }>(`/api/auth/signup/reenviar/${encodeURIComponent(token)}`);
      start(data.aguarde_s);
      setSent(data.email_enviado);
      setError(avisoDeEnvio(data));
    } catch (err) {
      const detail = err instanceof ApiError ? err.field('detail') : null;
      const wait = err instanceof ApiError ? err.retryAfterSeconds : null;
      if (wait) start(wait);
      setError(typeof detail === 'string' ? detail : FALHA);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="space-y-3">
      {error && (
        <div role="alert" className="rounded-md bg-danger-light px-3 py-2 text-sm text-danger-foreground">{error}</div>
      )}
      <p role="status" className="text-sm text-foreground empty:hidden">
        {sent && 'Enviamos um novo link. Abra a mensagem mais recente.'}
      </p>
      <button
        type="button"
        onClick={enviar}
        disabled={sending || secondsLeft > 0}
        className="w-full h-10 rounded-md bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {sending ? 'Enviando…' : secondsLeft > 0 ? `${rotulo} em ${secondsLeft}s` : rotulo}
      </button>
    </div>
  );
}
