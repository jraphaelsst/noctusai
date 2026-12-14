/**
 * `<AbrirChamadoDialog/>` -- the "open a ticket" form (title, description, category). Used by the help bubble's
 * "Abrir chamado" and by the "Meus chamados" page. Works with no AI and no credits (opening a ticket never calls a model).
 *
 * `conversaId` links the ticket to the bubble conversation the backend already stores; `transcript` pre-fills the description
 * (the member can edit it before sending). The product is stamped server-side, never sent from here.
 */
import * as React from 'react';
import { toast } from 'sonner';
import { Button } from '../../design-system/ui/Button';
import { Dialog, DialogBody, DialogFooter, DialogHeader } from '../../design-system/ui/Dialog';
import { Input } from '../../design-system/ui/Input';
import type { SuporteHooks, Chamado } from './createSuporteHooks';
import { CATEGORIAS, CATEGORIA_LABEL, type ChamadoCategoria } from './labels';

const SELECT_CLASS =
  'w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring';
export const TITULO_MAX = 200;
export const DESCRICAO_MAX = 4000;

export interface AbrirChamadoDialogProps {
  open: boolean;
  onClose: () => void;
  hooks: SuporteHooks;
  conversaId?: string | null;
  /** Pre-fills the description (e.g. the last questions of the bubble conversation). */
  transcript?: string;
  /** Called with the created ticket after the dialog closed. */
  onCreated?: (chamado: Chamado) => void;
}

export function AbrirChamadoDialog({ open, onClose, hooks, conversaId, transcript, onCreated }: AbrirChamadoDialogProps) {
  const abrir = hooks.useAbrirChamado();
  const [titulo, setTitulo] = React.useState('');
  const [descricao, setDescricao] = React.useState('');
  const [categoria, setCategoria] = React.useState<ChamadoCategoria>('outro');

  // Each time the dialog opens, start from the transcript (if any); never carry a previous draft over a sent ticket.
  React.useEffect(() => {
    if (open) setDescricao(transcript ?? '');
  }, [open, transcript]);

  function close() {
    setTitulo('');
    setDescricao('');
    setCategoria('outro');
    onClose();
  }

  const podeEnviar = titulo.trim().length >= 3 && descricao.trim().length >= 1 && !abrir.isPending;

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!podeEnviar) return;
    abrir.mutate(
      {
        titulo: titulo.trim(),
        descricao: descricao.trim().slice(0, DESCRICAO_MAX),
        categoria,
        pagina_atual: typeof window !== 'undefined' ? window.location.pathname : undefined,
        conversa_id: conversaId ?? undefined,
      },
      {
        onSuccess: (res) => {
          toast.success(`Chamado nº ${res.data.numero} aberto. A equipe NoctusAI vai responder aqui.`);
          close();
          onCreated?.(res.data);
        },
      },
    );
  }

  return (
    <Dialog open={open} onClose={close} title="Abrir chamado">
      <form onSubmit={submit}>
        <DialogHeader>
          <h2 className="text-lg font-semibold text-foreground">Abrir chamado</h2>
          <p className="mt-1 text-sm text-muted-foreground">Conte o que aconteceu. Uma pessoa da equipe NoctusAI responde por aqui.</p>
        </DialogHeader>
        <DialogBody className="space-y-4">
          <div>
            <label htmlFor="suporte-titulo" className="mb-1 block text-sm font-medium text-foreground">Resumo</label>
            <Input
              id="suporte-titulo" value={titulo} maxLength={TITULO_MAX} required placeholder="Ex.: não consigo salvar o cadastro"
              onChange={(e) => setTitulo(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="suporte-categoria" className="mb-1 block text-sm font-medium text-foreground">Assunto</label>
            <select
              id="suporte-categoria" className={SELECT_CLASS} value={categoria}
              onChange={(e) => setCategoria(e.target.value as ChamadoCategoria)}
            >
              {CATEGORIAS.map((c) => <option key={c} value={c}>{CATEGORIA_LABEL[c]}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="suporte-descricao" className="mb-1 block text-sm font-medium text-foreground">Descrição</label>
            <textarea
              id="suporte-descricao" value={descricao} rows={6} maxLength={DESCRICAO_MAX} required
              placeholder="O que você tentou fazer, o que esperava e o que aconteceu."
              className="w-full resize-y rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
              onChange={(e) => setDescricao(e.target.value)}
            />
            <p className="mt-1 text-xs text-muted-foreground">Não escreva senhas nem números de cartão.</p>
          </div>
          {abrir.isError && (
            <p role="alert" className="text-sm text-destructive">
              Não foi possível abrir o chamado. {abrir.error?.message || 'Tente novamente.'}
            </p>
          )}
        </DialogBody>
        <DialogFooter>
          <Button type="button" variant="outline" onClick={close} disabled={abrir.isPending}>Cancelar</Button>
          <Button type="submit" disabled={!podeEnviar}>{abrir.isPending ? 'Enviando...' : 'Enviar chamado'}</Button>
        </DialogFooter>
      </form>
    </Dialog>
  );
}
