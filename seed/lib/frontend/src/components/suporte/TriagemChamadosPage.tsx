/**
 * `<TriagemChamadosPage/>` -- the NoctusAI team's queue of every org's tickets (platform admin only; Core mounts it).
 * Filters (state / product / category / priority), oldest first as the server sorts; detail with the full thread (internal notes
 * included), the bubble conversation, the event timeline, and the actions: assume, reply, internal note, ask the customer,
 * resolve (with a reason), close, re-categorise, priority.
 *
 * The gate is the server's (the admin suporte router is tier `platform`); mount this page behind the product's admin route.
 */
import * as React from 'react';
import { Button } from '../../design-system/ui/Button';
import { Skeleton } from '../../design-system/ui/Skeleton';
import { createSuporteHooks, type FiltrosEquipe, type SuporteApi, type SuporteHooks } from './createSuporteHooks';
import {
  CATEGORIAS, CATEGORIA_LABEL, ESTADO_LABEL_EQUIPE, MOTIVOS_AO_RESOLVER, MOTIVO_RESOLUCAO_LABEL,
  type ChamadoCategoria, type ChamadoEstado, type MotivoResolucao,
} from './labels';
import { ErrorState, EstadoBadge, Timeline, formatarData } from './ui-parts';

const SELECT = 'rounded-md border border-input bg-background px-2 py-1.5 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring';
const ESTADOS = Object.keys(ESTADO_LABEL_EQUIPE) as ChamadoEstado[];

export interface TriagemChamadosPageProps {
  api?: SuporteApi;
  hooks?: SuporteHooks;
  /** Base path of the platform-admin triage router (e.g. the product's `/api/admin/suporte/chamados`). */
  equipePath?: string;
}

function DetalheEquipe({ id, hooks }: { id: string; hooks: SuporteHooks }) {
  const q = hooks.useChamadoEquipe(id);
  const assumir = hooks.useAssumir(id);
  const responder = hooks.useResponderEquipe(id);
  const aguardar = hooks.useAguardarCliente(id);
  const resolver = hooks.useResolver(id);
  const fechar = hooks.useFechar(id);
  const triar = hooks.useTriar(id);
  const [texto, setTexto] = React.useState('');
  const [motivo, setMotivo] = React.useState<MotivoResolucao>('orientacao_dada');

  if (q.showSkeleton) return <div aria-busy="true" className="space-y-2"><Skeleton className="h-6 w-1/2" /><Skeleton className="h-32 w-full" /></div>;
  if (q.isError || !q.data) return <ErrorState message="Não foi possível carregar o chamado." onRetry={() => void q.refetch()} />;
  const c = q.data;
  const aberto = c.estado === 'aberto';
  const emCurso = c.estado === 'em_atendimento' || c.estado === 'aguardando_cliente';
  const ocupado = assumir.isPending || responder.isPending || aguardar.isPending || resolver.isPending || fechar.isPending;

  return (
    <article className="space-y-4" aria-label={`Chamado ${c.numero}`}>
      <header className="space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-lg font-semibold text-foreground">#{c.numero} · {c.titulo}</h2>
          <EstadoBadge estado={c.estado} equipe />
        </div>
        <p className="text-xs text-muted-foreground">
          {c.produto} · {c.autor_nome || 'sem nome'}{c.autor_email ? ` (${c.autor_email})` : ''} · org {c.org_id.slice(0, 8)} · {formatarData(c.created_at)}
          {c.pagina_atual ? ` · página ${c.pagina_atual}` : ''}{q.isRefreshing ? ' · atualizando...' : ''}
        </p>
        <div className="flex flex-wrap gap-2">
          <label className="text-xs">Categoria{' '}
            <select aria-label="Categoria" className={SELECT} value={c.categoria} onChange={(e) => triar.mutate({ categoria: e.target.value as ChamadoCategoria })}>
              {CATEGORIAS.map((k) => <option key={k} value={k}>{CATEGORIA_LABEL[k]}</option>)}
            </select>
          </label>
          <label className="text-xs">Prioridade{' '}
            <select aria-label="Prioridade" className={SELECT} value={c.prioridade} onChange={(e) => triar.mutate({ prioridade: e.target.value as 'normal' | 'alta' })}>
              <option value="normal">Normal</option>
              <option value="alta">Alta</option>
            </select>
          </label>
        </div>
      </header>

      <p className="whitespace-pre-wrap rounded-md bg-muted px-3 py-2 text-sm">{c.descricao}</p>

      {c.conversa && c.conversa.length > 0 && (
        <details className="rounded-md border border-border px-3 py-2">
          <summary className="cursor-pointer text-sm font-medium">Conversa com o assistente ({c.conversa.length} mensagens)</summary>
          <ul className="mt-2 space-y-1 text-sm">
            {c.conversa.map((m, i) => (
              <li key={i}><span className="font-medium">{m.papel === 'user' ? 'Cliente' : 'Assistente'}:</span> {m.conteudo}</li>
            ))}
          </ul>
        </details>
      )}

      <section aria-label="Mensagens" className="space-y-2">
        {c.mensagens.length === 0 && <p className="text-sm text-muted-foreground">Sem mensagens ainda.</p>}
        {c.mensagens.map((m) => (
          <div key={m.id} className={m.interna ? 'rounded-md border border-dashed border-border bg-muted/50 px-3 py-2' : m.autor_tipo === 'equipe' ? 'rounded-md border border-primary/30 bg-primary/5 px-3 py-2' : 'rounded-md border border-border px-3 py-2'}>
            <p className="text-xs font-medium text-muted-foreground">
              {m.interna ? 'Nota interna' : m.autor_tipo === 'equipe' ? 'Equipe' : 'Cliente'} · {m.autor_nome ?? ''} · {formatarData(m.created_at)}
            </p>
            <p className="whitespace-pre-wrap text-sm">{m.conteudo}</p>
          </div>
        ))}
      </section>

      {c.estado !== 'fechado' && (
        <section aria-label="Ações" className="space-y-2">
          {aberto && <Button type="button" size="sm" disabled={ocupado} onClick={() => assumir.mutate()}>Assumir chamado</Button>}
          {c.estado !== 'resolvido' && (
            <>
              <label htmlFor="triagem-texto" className="text-sm font-medium">Mensagem</label>
              <textarea
                id="triagem-texto" rows={3} value={texto} maxLength={4000} onChange={(e) => setTexto(e.target.value)}
                className="w-full resize-y rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
              />
              <div className="flex flex-wrap gap-2">
                <Button type="button" size="sm" disabled={!texto.trim() || ocupado}
                  onClick={() => responder.mutate({ conteudo: texto.trim(), interna: false }, { onSuccess: () => setTexto('') })}>
                  Responder ao cliente
                </Button>
                <Button type="button" size="sm" variant="outline" disabled={!texto.trim() || responder.isPending}
                  onClick={() => responder.mutate({ conteudo: texto.trim(), interna: true }, { onSuccess: () => setTexto('') })}>
                  Nota interna
                </Button>
                {emCurso && c.estado !== 'aguardando_cliente' && (
                  <Button type="button" size="sm" variant="outline" disabled={ocupado}
                    onClick={() => aguardar.mutate({ conteudo: texto.trim() || undefined }, { onSuccess: () => setTexto('') })}>
                    Aguardar cliente
                  </Button>
                )}
              </div>
            </>
          )}
          {emCurso && (
            <div className="flex flex-wrap items-center gap-2">
              <select aria-label="Motivo da resolução" className={SELECT} value={motivo} onChange={(e) => setMotivo(e.target.value as MotivoResolucao)}>
                {MOTIVOS_AO_RESOLVER.map((m) => <option key={m} value={m}>{MOTIVO_RESOLUCAO_LABEL[m]}</option>)}
              </select>
              <Button type="button" size="sm" disabled={ocupado}
                onClick={() => resolver.mutate({ motivo_resolucao: motivo, conteudo: texto.trim() || undefined }, { onSuccess: () => setTexto('') })}>
                Resolver
              </Button>
            </div>
          )}
          {aberto && (
            <div className="flex gap-2">
              <Button type="button" size="sm" variant="outline" disabled={ocupado} onClick={() => fechar.mutate({ motivo_resolucao: 'duplicado' })}>Fechar como duplicado</Button>
              <Button type="button" size="sm" variant="outline" disabled={ocupado} onClick={() => fechar.mutate({ motivo_resolucao: 'fora_de_escopo' })}>Fechar como fora de escopo</Button>
            </div>
          )}
          {c.estado === 'resolvido' && <p className="text-sm text-muted-foreground">Resolvido. O chamado fecha quando o cliente avaliar ou depois de 7 dias.</p>}
        </section>
      )}
      {c.nota ? <p className="text-sm">Avaliação do cliente: {c.nota} de 5{c.comentario_avaliacao ? ` — ${c.comentario_avaliacao}` : ''}</p> : null}
      <Timeline eventos={c.eventos} />
    </article>
  );
}

export function TriagemChamadosPage({ api, hooks: hooksProp, equipePath }: TriagemChamadosPageProps) {
  const hooks = React.useMemo(() => hooksProp ?? createSuporteHooks(api as SuporteApi, { equipePath }), [hooksProp, api, equipePath]);
  const [filtros, setFiltros] = React.useState<FiltrosEquipe>({ estado: '', produto: '', categoria: '', prioridade: '' });
  const [selecionado, setSelecionado] = React.useState<string | null>(null);
  const fila = hooks.useFilaEquipe(filtros);
  const set = (k: keyof FiltrosEquipe) => (e: React.ChangeEvent<HTMLSelectElement>) => setFiltros((f) => ({ ...f, [k]: e.target.value }));

  return (
    <div className="mx-auto max-w-6xl space-y-4 p-4">
      <header>
        <h1 className="text-2xl font-bold text-foreground">Chamados de suporte</h1>
        <p className="text-sm text-muted-foreground">Fila de todas as organizações, do mais antigo para o mais novo.</p>
      </header>
      <div className="flex flex-wrap gap-2" role="search" aria-label="Filtros">
        <select aria-label="Estado" className={SELECT} value={filtros.estado} onChange={set('estado')}>
          <option value="">Todos os estados</option>
          {ESTADOS.map((e) => <option key={e} value={e}>{ESTADO_LABEL_EQUIPE[e]}</option>)}
        </select>
        <select aria-label="Produto" className={SELECT} value={filtros.produto} onChange={set('produto')}>
          <option value="">Todos os produtos</option>
          <option value="core">Core</option>
          <option value="assistant">Assistant</option>
          <option value="social-wiring">Social Wiring</option>
        </select>
        <select aria-label="Assunto" className={SELECT} value={filtros.categoria} onChange={set('categoria')}>
          <option value="">Todos os assuntos</option>
          {CATEGORIAS.map((k) => <option key={k} value={k}>{CATEGORIA_LABEL[k]}</option>)}
        </select>
        <select aria-label="Prioridade (filtro)" className={SELECT} value={filtros.prioridade} onChange={set('prioridade')}>
          <option value="">Qualquer prioridade</option>
          <option value="normal">Normal</option>
          <option value="alta">Alta</option>
        </select>
      </div>
      <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
        <section aria-label="Fila" className="space-y-2">
          {fila.showSkeleton ? (
            <div aria-busy="true" className="space-y-2">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
          ) : fila.isError ? (
            <ErrorState message="Não foi possível carregar a fila." onRetry={() => void fila.refetch()} />
          ) : (fila.data?.data.length ?? 0) === 0 ? (
            <p className="rounded-lg border border-dashed border-border px-4 py-8 text-center text-sm text-muted-foreground">Nenhum chamado com esses filtros.</p>
          ) : (
            <ul className="space-y-2">
              {fila.data!.data.map((c) => (
                <li key={c.id}>
                  <button type="button" onClick={() => setSelecionado(c.id)} aria-current={selecionado === c.id}
                    className="w-full rounded-md border border-border px-3 py-2 text-left hover:bg-accent aria-[current=true]:border-primary">
                    <span className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-medium">{c.prioridade === 'alta' ? '! ' : ''}#{c.numero} · {c.titulo}</span>
                      <EstadoBadge estado={c.estado} equipe />
                    </span>
                    <span className="text-xs text-muted-foreground">{c.produto} · {CATEGORIA_LABEL[c.categoria]} · {formatarData(c.created_at)}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section aria-label="Detalhe do chamado">
          {selecionado
            ? <DetalheEquipe id={selecionado} hooks={hooks} />
            : <p className="rounded-lg border border-dashed border-border px-4 py-8 text-center text-sm text-muted-foreground">Escolha um chamado da fila.</p>}
        </section>
      </div>
    </div>
  );
}
