/**
 * `<AICreditTopUpDialog/>` — "Recarregar": add AI credit to the org's wallet.
 *
 * Presets (R$ 20 / 50 / 100 / outro), the payment method the enabled gateway offers, then the
 * gateway's checkout (opened in a new tab so the page and its drafts stay put; the balance
 * refetches when the user comes back). No gateway enabled → "Recarga indisponível no momento".
 * Provider cost and margin are never shown — only what the org pays.
 */
import { useState } from 'react';

import { Button } from '../ui/Button';
import { Dialog, DialogBody, DialogFooter, DialogHeader } from '../ui/Dialog';
import { Field, Select } from '../ui/FormControls';
import { Input } from '../ui/Input';

import {
  useAICreditPurchase,
  type CreditBillingMethod,
  type AICreditPurchaseResult,
  type AICreditsClient,
  type CreditGateway,
} from './useAICredits';

const PRESETS = [20, 50, 100] as const;
const MIN_BRL = 10;
const MAX_BRL = 50000;

const brl = (v: number) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(v);

export interface AICreditTopUpDialogProps {
  open: boolean;
  onClose: () => void;
  orgId: string;
  gateways: CreditGateway[];
  /** The gateway list is still being read: say so instead of "indisponível". */
  gatewaysLoading?: boolean;
  /** Same client the wallet was read with (default: `coreApi`). */
  client?: AICreditsClient;
}

export function AICreditTopUpDialog({ open, onClose, orgId, gateways, gatewaysLoading = false, client }: AICreditTopUpDialogProps) {
  const buy = useAICreditPurchase(orgId, client);
  const [preset, setPreset] = useState<number | 'other'>(50);
  const [custom, setCustom] = useState('');
  const [method, setMethod] = useState<CreditBillingMethod>('pix');
  const [taxId, setTaxId] = useState('');
  const [result, setResult] = useState<AICreditPurchaseResult | null>(null);

  const gateway: CreditGateway | null = gateways.includes('asaas') ? 'asaas' : gateways.includes('stripe') ? 'stripe' : null;
  const value = preset === 'other' ? Number(custom.replace(',', '.')) : preset;
  const amountOk = Number.isFinite(value) && value >= MIN_BRL && value <= MAX_BRL;
  const taxOk = gateway !== 'asaas' || taxId.replace(/\D/g, '').length >= 11;
  const canSubmit = gateway !== null && amountOk && taxOk && !buy.isPending;

  const close = () => {
    setResult(null);
    buy.reset();
    onClose();
  };

  return (
    <Dialog open={open} onClose={close} title="Recarregar crédito de IA" className="max-w-md">
      <DialogHeader>
        <h2 className="text-base font-semibold text-foreground">Recarregar crédito de IA</h2>
      </DialogHeader>
      <DialogBody>
        {gateway === null ? (
          <p className="text-sm text-muted-foreground" role="status">
            {gatewaysLoading ? 'Carregando…' : 'Recarga indisponível no momento.'}
          </p>
        ) : result ? (
          <div className="space-y-3 text-sm" role="status">
            <p className="font-medium text-foreground">
              Cobrança de {brl(result.amount_cents / 100)} criada.
            </p>
            <p className="text-muted-foreground">O crédito entra no saldo assim que o pagamento for confirmado.</p>
            {result.pix_qr && (
              <div className="space-y-2">
                <img src={`data:image/png;base64,${result.pix_qr.encoded_image}`} alt="QR Code Pix" className="h-40 w-40" />
                <code className="block break-all rounded-md bg-muted p-2 text-xs text-foreground">{result.pix_qr.payload}</code>
              </div>
            )}
            {result.checkout_url && (
              <a
                href={result.checkout_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex h-9 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:opacity-90"
              >
                Ir para o pagamento
              </a>
            )}
          </div>
        ) : (
          <form
            id="ai-credit-topup-form"
            className="space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              if (!canSubmit || gateway === null) return;
              buy.mutate(
                {
                  amount_brl: value.toFixed(2),
                  gateway,
                  billing_method: gateway === 'stripe' ? 'card' : method,
                  ...(gateway === 'asaas' ? { tax_id: taxId.trim() } : {}),
                },
                { onSuccess: setResult },
              );
            }}
          >
            <fieldset className="space-y-2">
              <legend className="text-sm font-medium text-foreground">Valor</legend>
              <div className="flex flex-wrap gap-2">
                {PRESETS.map((p) => (
                  <Button key={p} type="button" variant={preset === p ? 'primary' : 'outline'} aria-pressed={preset === p} onClick={() => setPreset(p)}>
                    {brl(p).replace(/ /g, ' ')}
                  </Button>
                ))}
                <Button type="button" variant={preset === 'other' ? 'primary' : 'outline'} aria-pressed={preset === 'other'} onClick={() => setPreset('other')}>
                  Outro
                </Button>
              </div>
              {preset === 'other' && (
                <Field label="Outro valor (R$)">
                  <Input inputMode="decimal" value={custom} onChange={(e) => setCustom(e.target.value)} aria-label="Outro valor em reais" aria-invalid={custom !== '' && !amountOk} />
                </Field>
              )}
              {preset === 'other' && custom !== '' && !amountOk && (
                <p role="alert" className="text-xs text-destructive">Informe um valor entre {brl(MIN_BRL)} e {brl(MAX_BRL)}.</p>
              )}
            </fieldset>
            {gateway === 'asaas' && (
              <>
                <Field label="Forma de pagamento">
                  <Select aria-label="Forma de pagamento" value={method} onChange={(e) => setMethod(e.target.value as CreditBillingMethod)}>
                    <option value="pix">Pix</option>
                    <option value="boleto">Boleto</option>
                    <option value="card">Cartão</option>
                  </Select>
                </Field>
                <Field label="CPF/CNPJ">
                  <Input value={taxId} onChange={(e) => setTaxId(e.target.value)} aria-label="CPF ou CNPJ" aria-invalid={taxId !== '' && !taxOk} />
                </Field>
              </>
            )}
            {gateway === 'stripe' && <p className="text-xs text-muted-foreground">Pagamento por cartão.</p>}
            {buy.error && <p role="alert" className="text-sm text-destructive">{buy.error.message}</p>}
          </form>
        )}
      </DialogBody>
      <DialogFooter className="gap-2">
        <Button type="button" variant="outline" onClick={close}>{result ? 'Fechar' : 'Cancelar'}</Button>
        {gateway !== null && !result && (
          <Button type="submit" form="ai-credit-topup-form" variant="primary" disabled={!canSubmit}>
            {buy.isPending ? 'Gerando cobrança…' : 'Recarregar'}
          </Button>
        )}
      </DialogFooter>
    </Dialog>
  );
}
