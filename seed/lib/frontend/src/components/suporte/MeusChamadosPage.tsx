/**
 * `<MeusChamadosPage/>` -- "Meus chamados": the member's tickets (list + detail), and for an org admin the org's tickets
 * (view only: replying / cancelling / reopening / rating stay with the author -- owner decision S5).
 *
 * Four honest states: loading skeleton (first load only), empty (with the "Abrir chamado" action), error (retry), data.
 * `isOrgAdmin` is UX only -- the backend decides (`escopo=org` is 403 for a plain member).
 */
import * as React from 'react';
import { useQuery } from '@tanstack/react-query';
import { LifeBuoy, Plus, Star } from 'lucide-react';
import { Button } from '../../design-system/ui/Button';
import { Skeleton } from '../../design-system/ui/Skeleton';
import { ADMIN_ROLES } from '../../roles';
import { resolveEffectiveSSOContext } from '../../sso';
import { meAccessQueryOptions, type MeAccess } from '../../access';
import { AbrirChamadoDialog } from './AbrirChamadoDialog';
import { createSuporteHooks, type SuporteApi, type SuporteHooks } from './createSuporteHooks';
import { CATEGORIA_LABEL, MOTIVO_RESOLUCAO_LABEL } from './labels';
import { ErrorState, EstadoBadge, Timeline, formatarData } from './ui-parts';
import { useRecusaDoFormulario } from '../../form-refusal';
import { RecusaDoFormulario } from '../RecusaDoFormulario';

export interface MeusChamadosPageProps {
  api?: SuporteApi;
  /** Test seam / custom client. */
  hooks?: SuporteHooks;
  /** Shows the "Do meu time" tab (org admin view). UX only. */
  isOrgAdmin?: boolean;
  /** The caller's user id: replying/cancelling is shown only on tickets the caller authored. */
  userId?: string | null;
  /** The signed-in user (`useAuthStore((s) => s.user)`): derives `userId` and, via `/api/me/access`, the org-admin tab (override with `isOrgAdmin`). */
  user?: { id?: string; user_metadata?: Record<string, any> | null } | null;
}

function Detalhe({ id, hooks, userId }: { id: string; hooks: SuporteHooks; userId?: string | null }) {
  const q = hooks.useChamado(id);
  const responder = hooks.useResponder(id);
  const cancelar = hooks.useCancelar(id);
  const reabrir = hooks.useReabrir(id);
  const avaliar = hooks.useAvaliar(id);
  const [texto, setTexto] = React.useState('');
  const [nota, setNota] = React.useState(0);
  const [comentario, setComentario] = React.useState('');
  const recusaResposta = useRecusaDoFormulario({ mensagemPadrao: 'Não foi possível enviar a mensagem. Tente novamente.' });

  if (q.showSkeleton) return <div aria-busy="true" className="space-y-2"><Skeleton className="h-6 w-1/2" /><Skeleton className="h-24 w-full" /></div>;
  if (q.isError || !q.data) return <ErrorState message="Não foi possível carregar o chamado." onRetry={() => void q.refetch()} />;
  const c = q.data;
  const autor = !userId || c.autor_id === userId;
  const encerrado = c.estado === 'fechado';

  return (
    <article className="space-y-4" aria-label={`Chamado ${c.numero}`}>
      <header className="space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-lg font-semibold text-foreground">#{c.numero} · {c.titulo}</h2>
          <EstadoBadge estado={c.estado} />
        </div>
        <p className="text-xs text-muted-foreground">
          {CATEGORIA_LABEL[c.categoria]} · aberto em {formatarData(c.created_at)}
          {!autor && c.autor_nome ? ` · por ${c.autor_nome}` : ''}
          {c.motivo_resolucao ? ` · ${MOTIVO_RESOLUCAO_LABEL[c.motivo_resolucao]}` : ''}
          {q.isRefreshing ? ' · atualizando...' : ''}
        </p>
      </header>
      <p className="whitespace-pre-wrap rounded-md bg-muted px-3 py-2 text-sm">{c.descricao}</p>

      <section aria-label="Mensagens" className="space-y-2">
        {c.mensagens.length === 0 && <p className="text-sm text-muted-foreground">Ainda não há respostas. A equipe NoctusAI responde por aqui.</p>}
        {c.mensagens.map((m) => (
          <div key={m.id} className={m.autor_tipo === 'equipe' ? 'rounded-md border border-primary/30 bg-primary/5 px-3 py-2' : 'rounded-md border border-border px-3 py-2'}>
            <p className="text-xs font-medium text-muted-foreground">
              {m.autor_tipo === 'equipe' ? 'Equipe NoctusAI' : (m.autor_nome || 'Você')} · {formatarData(m.created_at)}
            </p>
            <p className="whitespace-pre-wrap text-sm">{m.conteudo}</p>
          </div>
        ))}
      </section>

      {autor && c.estado === 'aberto' && (
        <Button type="button" variant="outline" size="sm" disabled={cancelar.isPending} onClick={() => cancelar.mutate()}>
          Cancelar chamado
        </Button>
      )}

      {autor && (c.estado === 'aberto' || c.estado === 'em_atendimento' || c.estado === 'aguardando_cliente') && (
        <form
          className="space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (!texto.trim()) return;
            recusaResposta.limpar();
            responder.mutate(texto.trim(), { onSuccess: () => setTexto(''), onError: (err) => recusaResposta.registrar(err) });
          }}
        >
          <label htmlFor="suporte-resposta" className="text-sm font-medium">{c.estado === 'aguardando_cliente' ? 'Responder à equipe' : 'Adicionar uma mensagem'}</label>
          <textarea
            id="suporte-resposta" rows={3} value={texto} maxLength={4000} onChange={(e) => setTexto(e.target.value)}
            className="w-full resize-y rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
          />
          <RecusaDoFormulario recusa={recusaResposta.recusa} />
          <Button type="submit" size="sm" disabled={!texto.trim() || responder.isPending}>{responder.isPending ? 'Enviando...' : 'Enviar'}</Button>
        </form>
      )}

      {autor && c.estado === 'resolvido' && (
        <section aria-label="Avaliação" className="space-y-2 rounded-md border border-border p-3">
          <p className="text-sm font-medium">Chamado resolvido. Como foi o atendimento?</p>
          <div className="flex items-center gap-1" role="group" aria-label="Nota do atendimento">
            {[1, 2, 3, 4, 5].map((n) => (
              <button
                key={n} type="button" aria-pressed={nota === n} aria-label={`Nota ${n} de 5`} onClick={() => setNota(n)}
                className="flex h-9 w-9 items-center justify-center rounded-md hover:bg-accent focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
              >
                <Star className={n <= nota ? 'h-5 w-5 fill-primary text-primary' : 'h-5 w-5 text-muted-foreground'} aria-hidden="true" />
              </button>
            ))}
          </div>
          <textarea
            aria-label="Comentário (opcional)" rows={2} value={comentario} maxLength={1000} placeholder="Quer deixar um comentário? (opcional)"
            onChange={(e) => setComentario(e.target.value)}
            className="w-full resize-none rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
          />
          <div className="flex gap-2">
            <Button type="button" size="sm" disabled={!nota || avaliar.isPending} onClick={() => avaliar.mutate({ nota, comentario: comentario.trim() || undefined })}>
              Enviar avaliação
            </Button>
            <Button type="button" size="sm" variant="outline" disabled={reabrir.isPending} onClick={() => reabrir.mutate()}>
              O problema continua: reabrir
            </Button>
          </div>
        </section>
      )}
      {encerrado && c.nota ? <p className="text-sm text-muted-foreground">Sua avaliação: {c.nota} de 5.</p> : null}
      {encerrado && !c.nota && <p className="text-sm text-muted-foreground">Chamado encerrado. Para outro assunto, abra um novo chamado.</p>}

      <Timeline eventos={c.eventos} />
    </article>
  );
}

export function MeusChamadosPage({ api, hooks: hooksProp, isOrgAdmin: isOrgAdminProp, userId: userIdProp, user }: MeusChamadosPageProps) {
  const hooks = React.useMemo(() => hooksProp ?? createSuporteHooks(api as SuporteApi), [hooksProp, api]);
  // The EFFECTIVE org's role (multi-org), same cache entry as the shell. UX only: `escopo=org` is 403 for a plain member server-side.
  const access = useQuery<MeAccess>({
    ...meAccessQueryOptions(() => (api as SuporteApi).get<MeAccess>('/api/me/access')),
    enabled: isOrgAdminProp === undefined && !!user && !!api,
  });
  const isOrgAdmin = isOrgAdminProp ?? (user ? (ADMIN_ROLES as string[]).includes(resolveEffectiveSSOContext(user.user_metadata ?? undefined, access.data).org.role) : false);
  const userId = userIdProp ?? user?.id ?? null;
  const [escopo, setEscopo] = React.useState<'meus' | 'org'>('meus');
  const [selecionado, setSelecionado] = React.useState<string | null>(null);
  const [abrindo, setAbrindo] = React.useState(false);
  const lista = hooks.useMeusChamados(escopo, escopo === 'meus' || isOrgAdmin);

  return (
    <div className="mx-auto max-w-5xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-foreground"><LifeBuoy className="h-6 w-6" aria-hidden="true" />Meus chamados</h1>
          <p className="text-sm text-muted-foreground">Os pedidos de ajuda que você enviou para a equipe NoctusAI.</p>
        </div>
        <Button type="button" onClick={() => setAbrindo(true)}><Plus className="mr-1.5 h-4 w-4" />Abrir chamado</Button>
      </header>

      {isOrgAdmin && (
        <div role="tablist" aria-label="Escopo" className="flex gap-1">
          {(['meus', 'org'] as const).map((e) => (
            <button
              key={e} role="tab" type="button" aria-selected={escopo === e}
              onClick={() => { setEscopo(e); setSelecionado(null); }}
              className={escopo === e ? 'rounded-md bg-primary px-3 py-1.5 text-sm text-primary-foreground' : 'rounded-md px-3 py-1.5 text-sm hover:bg-accent'}
            >
              {e === 'meus' ? 'Meus' : 'Da organização (só leitura)'}
            </button>
          ))}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
        <section aria-label="Lista de chamados" className="space-y-2">
          {lista.showSkeleton ? (
            <div aria-busy="true" className="space-y-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
          ) : lista.isError ? (
            <ErrorState message="Não foi possível carregar os chamados." onRetry={() => void lista.refetch()} />
          ) : (lista.data?.data.length ?? 0) === 0 ? (
            <div className="rounded-lg border border-dashed border-border px-4 py-8 text-center">
              <p className="text-sm text-muted-foreground">{escopo === 'org' ? 'A organização ainda não abriu chamados.' : 'Você ainda não abriu nenhum chamado.'}</p>
              <Button type="button" className="mt-3" size="sm" onClick={() => setAbrindo(true)}>Abrir chamado</Button>
            </div>
          ) : (
            <ul className="space-y-2">
              {lista.data!.data.map((c) => (
                <li key={c.id}>
                  <button
                    type="button" onClick={() => setSelecionado(c.id)} aria-current={selecionado === c.id}
                    className="w-full rounded-md border border-border px-3 py-2 text-left hover:bg-accent aria-[current=true]:border-primary"
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-medium">#{c.numero} · {c.titulo}</span>
                      <EstadoBadge estado={c.estado} />
                    </span>
                    <span className="text-xs text-muted-foreground">{formatarData(c.created_at)}{escopo === 'org' && c.autor_nome ? ` · ${c.autor_nome}` : ''}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section aria-label="Detalhe do chamado">
          {selecionado
            ? <Detalhe id={selecionado} hooks={hooks} userId={userId} />
            : <p className="rounded-lg border border-dashed border-border px-4 py-8 text-center text-sm text-muted-foreground">Escolha um chamado para ver as respostas.</p>}
        </section>
      </div>

      <AbrirChamadoDialog open={abrindo} onClose={() => setAbrindo(false)} hooks={hooks} onCreated={(c) => { setEscopo('meus'); setSelecionado(c.id); }} />
    </div>
  );
}
