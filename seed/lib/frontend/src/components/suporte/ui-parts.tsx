/** Small shared pieces of the Suporte screens (state badge, error state, timeline, date). */
import * as React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { Badge, type BadgeVariant } from '../../design-system/ui/Badge';
import { Button } from '../../design-system/ui/Button';
import { ESTADO_LABEL, ESTADO_LABEL_EQUIPE, EVENTO_LABEL, type ChamadoEstado } from './labels';
import type { ChamadoEvento } from './createSuporteHooks';

const ESTADO_VARIANT: Record<ChamadoEstado, BadgeVariant> = {
  aberto: 'destructive', em_atendimento: 'default', aguardando_cliente: 'muted', resolvido: 'outline', fechado: 'outline',
};

export function EstadoBadge({ estado, equipe = false }: { estado: ChamadoEstado; equipe?: boolean }) {
  const label = (equipe ? ESTADO_LABEL_EQUIPE : ESTADO_LABEL)[estado] ?? estado;
  return <Badge variant={ESTADO_VARIANT[estado]}>{label}</Badge>;
}

export function formatarData(value: string | null | undefined): string {
  if (!value) return '—';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div role="alert" className="flex flex-col items-center gap-3 rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-8 text-center">
      <AlertCircle className="h-6 w-6 text-destructive" />
      <p className="text-sm text-foreground">{message}</p>
      <Button type="button" size="sm" variant="outline" onClick={onRetry}>
        <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
        Tentar novamente
      </Button>
    </div>
  );
}

export function Timeline({ eventos }: { eventos: ChamadoEvento[] }) {
  if (!eventos.length) return null;
  return (
    <ol aria-label="Histórico do chamado" className="space-y-1 border-l border-border pl-3 text-xs text-muted-foreground">
      {eventos.map((e, i) => (
        <li key={e.id ?? i}>
          <span className="font-medium text-foreground">{EVENTO_LABEL[e.event_type] ?? e.event_type}</span> · {formatarData(e.created_at)}
        </li>
      ))}
    </ol>
  );
}
