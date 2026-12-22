import { ReenviarConfirmacao, type Envio } from './ReenviarConfirmacao';

export interface Pendente {
  email: string;
  /** Resend handle; absent when the account was not requested here. */
  reenvio?: string;
  /** Set right after a sign-up: how the first message went. */
  envio?: Envio;
}

/** An error of `/login` meaning "right password, address not confirmed yet"; else `null`. */
export function pendenteDoLogin(err: unknown, email: string): Pendente | null {
  const e = err as { code?: unknown; field?: (key: string) => unknown } | null;
  if (e?.code !== 'email_not_confirmed') return null;
  const reenvio = e.field?.('reenvio');
  return { email, reenvio: typeof reenvio === 'string' ? reenvio : undefined };
}

/** "Confirm your e-mail": after sign-up, and when signing in before confirming. */
export function ConfirmacaoPendente({ pendente, onTrocarEmail, onVoltar }: {
  pendente: Pendente; onTrocarEmail: () => void; onVoltar: () => void;
}) {
  const { email, reenvio, envio } = pendente;
  const naoSaiu = envio && !envio.email_enviado && envio.motivo !== 'limite';
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold text-foreground">Confirme seu e-mail</h2>
      <p className="text-sm text-foreground">
        {naoSaiu ? 'Falta confirmar o endereço ' : envio ? 'Enviamos um link para ' : 'Sua conta ainda não foi confirmada. Enviamos um link para '}
        <strong className="wrap-anywhere">{email}</strong>
        {naoSaiu ? '.' : '. Abra a mensagem e toque no link para ativar a conta.'}
      </p>
      <p className="text-sm text-muted-foreground">
        O link vale por 24 horas e funciona em qualquer aparelho. Não chegou? Olhe a caixa de spam e confira se o
        endereço está certo.
      </p>
      {reenvio && <ReenviarConfirmacao key={reenvio} token={reenvio} inicial={envio} />}
      <button
        type="button"
        onClick={onTrocarEmail}
        className="w-full text-sm text-primary hover:text-primary/80 transition-colors"
      >
        {reenvio ? 'Usar outro e-mail' : 'Criar conta de novo'}
      </button>
      <button
        type="button"
        onClick={onVoltar}
        className="w-full text-sm text-primary hover:text-primary/80 transition-colors"
      >
        Já confirmei, entrar
      </button>
    </div>
  );
}
