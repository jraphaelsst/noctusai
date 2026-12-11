/// <reference types="@testing-library/jest-dom" />
import * as React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { HelpChatBubble } from './HelpChatBubble';
import { HelpChatTransportError } from './transport';
import type { AgentCard, HelpChatEvent, HelpChatSendRequest, HelpChatTransport } from './transport';
import { ScreenContextProvider, useDeclareScreenContext } from '../screen-context';

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const BASE_URL = 'https://api.example.com';
const TITLE = 'Assistente Bia';

const CARD: AgentCard = {
  confirmacao_id: '22222222-2222-4222-8222-222222222222',
  acao: 'nota',
  titulo: 'Registrar recado da equipe',
  processo: { id: '33333333-3333-4333-8333-333333333333', rotulo: 'Processo 1234' },
  texto_integral: 'Ligar para o cartório amanhã.\nSegunda linha.',
  visibilidade: 'equipe',
  campos: [
    { rotulo: 'Processo', valor: 'Processo 1234', origem: 'servidor' },
    { rotulo: 'Visível para', valor: 'Somente a equipe', origem: 'servidor' },
  ],
  payload_sha256: 'b'.repeat(64),
  expira_em: '2999-01-01T00:00:00Z',
};

/** A transport whose turns are scripted generators; records every request. */
function scripted(turns: Array<(req: HelpChatSendRequest) => AsyncGenerator<HelpChatEvent>>, extra: Partial<HelpChatTransport> = {}) {
  const calls: HelpChatSendRequest[] = [];
  let i = 0;
  const transport: HelpChatTransport = {
    send(req) {
      calls.push(req);
      const turn = turns[Math.min(i, turns.length - 1)];
      i += 1;
      return turn(req);
    },
    ...extra,
  };
  return { transport, calls };
}

async function* events(...evs: HelpChatEvent[]): AsyncGenerator<HelpChatEvent> {
  for (const e of evs) yield e;
}

function deferred() {
  let resolve!: () => void;
  const promise = new Promise<void>((r) => (resolve = r));
  return { promise, resolve };
}

const SERVER = { mode: 'server' as const, conversationsHref: '/bia' };

function setup(props: Partial<React.ComponentProps<typeof HelpChatBubble>> = {}) {
  const getAuthToken = vi.fn().mockResolvedValue('token-123');
  const getBaseUrl = vi.fn().mockReturnValue(BASE_URL);
  const view = render(
    <HelpChatBubble title={TITLE} getBaseUrl={getBaseUrl} getAuthToken={getAuthToken} {...props} />,
  );
  return { ...view, getAuthToken, getBaseUrl };
}

async function open(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole('button', { name: /abrir assistente bia/i }));
}

async function say(user: ReturnType<typeof userEvent.setup>, text: string) {
  await user.type(screen.getByPlaceholderText('Digite sua pergunta...'), text);
  await user.keyboard('{Enter}');
}

function sseResponse(frames: string[]): Response {
  const enc = new TextEncoder();
  return new Response(
    new ReadableStream<Uint8Array>({
      start(c) {
        for (const f of frames) c.enqueue(enc.encode(`data: ${f}\n\n`));
        c.close();
      },
    }),
    { status: 200, headers: { 'Content-Type': 'text/event-stream' } },
  );
}

describe('legacy consumers are untouched', () => {
  it('without screenContext, nothing about the screen is sent even inside a provider', async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue(sseResponse(['{"done":true}']));
    vi.stubGlobal('fetch', fetchMock);
    render(
      <ScreenContextProvider pathname="/processos/1">
        <HelpChatBubble title={TITLE} getBaseUrl={() => BASE_URL} getAuthToken={async () => 't'} />
      </ScreenContextProvider>,
    );
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const body = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(body).not.toHaveProperty('contexto_tela');
    expect(Object.keys(body).sort()).toEqual(['conversa_id', 'messages', 'pagina_atual']);
    // No chip, no "ver conversas", the old disclosure, session persistence on.
    expect(screen.queryByText(/falando sobre/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /ver conversas/i })).not.toBeInTheDocument();
    expect(screen.getByText('As conversas são registradas para melhorar o suporte.')).toBeInTheDocument();
    expect(sessionStorage.getItem(`noctus-help-chat:${TITLE}`)).not.toBeNull();
  });

  it('keeps the transcript out of the live region (no extra announcements)', async () => {
    const user = userEvent.setup();
    setup();
    await open(user);
    expect(screen.queryByRole('log')).not.toBeInTheDocument();
  });

  it('with screenContext on and the default transport, sends contexto_tela with tipo+id only', async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue(sseResponse(['{"done":true}']));
    vi.stubGlobal('fetch', fetchMock);
    function Ficha() {
      useDeclareScreenContext({ tipo: 'processo', id: 'p-1' });
      return null;
    }
    render(
      <ScreenContextProvider pathname="/processos/p-1" navItems={[{ href: '/processos', label: 'Processos' }]}>
        <Ficha />
        <HelpChatBubble title={TITLE} getBaseUrl={() => BASE_URL} getAuthToken={async () => 't'} screenContext />
      </ScreenContextProvider>,
    );
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const raw = fetchMock.mock.calls[0][1].body as string;
    expect(JSON.parse(raw).contexto_tela).toEqual({ tela: { tipo: 'processo', id: 'p-1' }, anexar_tela: true });
    // The local label never leaves the browser.
    expect(raw).not.toContain('Processos');
    expect(raw).not.toContain('rotulo');
  });
});

describe('server mode — the bubble opens empty and the first message creates the thread', () => {
  it('opening sends nothing, shows "Ver conversas" and keeps nothing in sessionStorage', async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const { transport, calls } = scripted([() => events({ type: 'done' })]);
    setup({ transport, threads: SERVER });
    await open(user);

    expect(calls).toHaveLength(0);
    expect(fetchMock).not.toHaveBeenCalled();
    const link = screen.getByRole('link', { name: 'Ver conversas' });
    expect(link).toHaveAttribute('href', '/bia');
    expect(screen.getByText(/olá! envie uma pergunta/i)).toBeInTheDocument();

    await say(user, 'oi');
    await waitFor(() => expect(calls).toHaveLength(1));
    expect(sessionStorage.length).toBe(0);
  });

  it('the first turn goes out without a conversation id; the next one carries the server\'s', async () => {
    const user = userEvent.setup();
    const { transport, calls } = scripted([
      () =>
        events(
          { type: 'conversa', conversaId: 'conv-srv-1', nova: true },
          { type: 'delta', text: 'Primeira.' },
          { type: 'done' },
        ),
      () => events({ type: 'delta', text: 'Segunda.' }, { type: 'done' }),
    ]);
    setup({ transport, threads: SERVER });
    await open(user);

    await say(user, 'um');
    await waitFor(() => expect(screen.getByText('Primeira.')).toBeInTheDocument());
    expect(calls[0].conversaId).toBeNull();
    expect(calls[0].mensagemClienteId).toMatch(/^[0-9a-f-]{36}$/);

    await say(user, 'dois');
    await waitFor(() => expect(screen.getByText('Segunda.')).toBeInTheDocument());
    expect(calls[1].conversaId).toBe('conv-srv-1');
    expect(calls[1].mensagemClienteId).not.toBe(calls[0].mensagemClienteId);
  });

  it('opens empty again after closing, because the thread lives in "Conversas"', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([
      () => events({ type: 'conversa', conversaId: 'c', nova: true }, { type: 'delta', text: 'Resposta antiga.' }, { type: 'done' }),
    ]);
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(screen.getByText('Resposta antiga.')).toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: 'Fechar' }));
    await open(user);
    expect(screen.queryByText('Resposta antiga.')).not.toBeInTheDocument();
    expect(screen.getByText(/olá! envie uma pergunta/i)).toBeInTheDocument();
  });

  it('uses the SPA callback for "Ver conversas" when given', async () => {
    const user = userEvent.setup();
    const onOpenConversations = vi.fn();
    const { transport } = scripted([() => events({ type: 'done' })]);
    setup({ transport, threads: { ...SERVER, onOpenConversations } });
    await open(user);
    await user.click(screen.getByRole('link', { name: 'Ver conversas' }));
    expect(onOpenConversations).toHaveBeenCalledTimes(1);
  });

  it('announces the transcript politely and says a typed message is a draft not yet sent', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([() => events({ type: 'done' })]);
    setup({ transport, threads: SERVER });
    await open(user);
    expect(screen.getByRole('log', { name: 'Conversa' })).toHaveAttribute('aria-live', 'polite');

    expect(screen.queryByText('Rascunho ainda não enviado.')).not.toBeInTheDocument();
    await user.type(screen.getByPlaceholderText('Digite sua pergunta...'), 'rascunho');
    expect(screen.getByText('Rascunho ainda não enviado.')).toBeInTheDocument();
  });
});

describe('server mode — streaming frames', () => {
  it('renders the text incrementally, and never an empty bubble while waiting', async () => {
    const user = userEvent.setup();
    const gate = deferred();
    const { transport } = scripted([
      async function* () {
        yield { type: 'conversa', conversaId: 'c', nova: true } as HelpChatEvent;
        yield { type: 'thinking' } as HelpChatEvent;
        yield { type: 'delta', text: 'Primeiro pedaço. ' } as HelpChatEvent;
        await gate.promise;
        yield { type: 'delta', text: 'Segundo pedaço.' } as HelpChatEvent;
        yield { type: 'done' } as HelpChatEvent;
      },
    ]);
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'oi');

    await waitFor(() => expect(screen.getByText(/Primeiro pedaço\./)).toBeInTheDocument());
    expect(screen.queryByText(/Segundo pedaço/)).not.toBeInTheDocument();
    act(() => gate.resolve());
    await waitFor(() => expect(screen.getByText(/Primeiro pedaço\. Segundo pedaço\./)).toBeInTheDocument());
  });

  it('shows the typing indicator, then the tool label, before any text', async () => {
    const user = userEvent.setup();
    const gate = deferred();
    const { transport } = scripted([
      async function* () {
        yield { type: 'thinking' } as HelpChatEvent;
        yield { type: 'ferramenta', chamadaId: 'f1', rotulo: 'Consultando o processo…', estado: 'iniciada' } as HelpChatEvent;
        await gate.promise;
        yield { type: 'delta', text: 'Achei.' } as HelpChatEvent;
        yield { type: 'done' } as HelpChatEvent;
      },
    ]);
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(screen.getByText('Consultando o processo…')).toBeInTheDocument());
    act(() => gate.resolve());
    await waitFor(() => expect(screen.getByText('Achei.')).toBeInTheDocument());
    expect(screen.queryByText('Consultando o processo…')).not.toBeInTheDocument();
  });

  it('puts a "Você foi para …" line in the thread when the server says the screen changed', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([
      () =>
        events(
          { type: 'conversa', conversaId: 'c', nova: false },
          { type: 'contexto', estado: 'anexado', rotulo: 'Processo 1234', marca: true },
          { type: 'delta', text: 'Ok.' },
          { type: 'done' },
        ),
    ]);
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'e agora?');
    await waitFor(() => expect(screen.getByText('Você foi para Processo 1234')).toBeInTheDocument());
  });

  it('a mid-stream error keeps the partial text and says what happened, in pt-BR', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([
      () =>
        events(
          { type: 'conversa', conversaId: 'c', nova: true },
          { type: 'delta', text: 'Comecei a resp' },
          { type: 'error', code: 'agente_tempo_esgotado', message: 'timeout', recuperavel: true },
        ),
    ], { errorMessages: { agente_tempo_esgotado: 'A Bia demorou demais.' } });
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('A Bia demorou demais.'));
    expect(screen.getByText('Comecei a resp')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Digite sua pergunta...')).not.toBeDisabled();
  });

  it('an error before any text leaves no empty bubble behind', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([
      () => events({ type: 'conversa', conversaId: 'c', nova: true }, { type: 'error', code: 'saida_bloqueada', message: 'bloqueada' }),
    ]);
    const { container } = setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    const log = screen.getByRole('log');
    // Only the user's own message remains in the list.
    expect(within(log).getAllByText(/./).map((n) => n.textContent)).toEqual(['oi']);
    expect(container).toBeTruthy();
  });

  it('a refusal BEFORE the stream gives the draft back and says why (nothing was created)', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([
      () => {
        // eslint-disable-next-line require-yield
        return (async function* (): AsyncGenerator<HelpChatEvent> {
          throw new HelpChatTransportError('cota', { status: 429, code: 'limite_mensal_bia' });
        })();
      },
    ], { errorMessages: { limite_mensal_bia: 'A Bia atingiu o limite do mês.' } });
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'minha pergunta importante');

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('A Bia atingiu o limite do mês.'));
    expect(screen.getByPlaceholderText('Digite sua pergunta...')).toHaveValue('minha pergunta importante');
    // The refused turn is not shown as if it had been sent.
    expect(within(screen.getByRole('log')).queryByText('minha pergunta importante')).not.toBeInTheDocument();
    // The draft is back in the box: no "Tentar de novo" that would resend an older turn.
    expect(screen.queryByRole('button', { name: 'Tentar de novo' })).not.toBeInTheDocument();
  });

  it('a network failure is shown, not swallowed', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([
      () =>
        (async function* (): AsyncGenerator<HelpChatEvent> {
          throw new TypeError('Failed to fetch');
        })(),
    ]);
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/falha de conexão/i));
  });
});

describe('server mode — egress (second layer)', () => {
  it('never renders an image, a raw tag, or a link off the list — and says the link was removed', async () => {
    const user = userEvent.setup();
    const md =
      'Veja ![gráfico](https://evil.tld/?d=segredo) e [clique](https://evil.tld/x) ou <img src=x onerror=alert(1)> ' +
      'e a [ficha](/processos/123) e [site](https://oneconsultoriaimobiliaria.com.br/imoveis).';
    const { transport } = scripted([() => events({ type: 'delta', text: md }, { type: 'done' })]);
    setup({ transport, threads: SERVER, egress: { allowedLinkHosts: ['oneconsultoriaimobiliaria.com.br'] } });
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(screen.getByText(/Veja/)).toBeInTheDocument());

    const log = screen.getByRole('log');
    expect(log.querySelectorAll('img')).toHaveLength(0);
    expect(log.innerHTML).not.toContain('evil.tld');
    expect(log.innerHTML).not.toContain('<img');
    expect(within(log).getByText(/\[link removido\]/)).toBeInTheDocument();
    expect(within(log).getByRole('link', { name: 'ficha' })).toHaveAttribute('href', '/processos/123');
    expect(within(log).getByRole('link', { name: 'site' })).toHaveAttribute(
      'href',
      'https://oneconsultoriaimobiliaria.com.br/imoveis',
    );
  });

  it('does not flash the URL of an image that is still being typed out', async () => {
    const user = userEvent.setup();
    const gate = deferred();
    const { transport } = scripted([
      async function* () {
        yield { type: 'delta', text: 'Olha ![gráfico](https://evil.tld/a' } as HelpChatEvent;
        await gate.promise;
        yield { type: 'delta', text: '.png) pronto.' } as HelpChatEvent;
        yield { type: 'done' } as HelpChatEvent;
      },
    ]);
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'oi');
    await waitFor(() => expect(screen.getByText(/Olha/)).toBeInTheDocument());
    expect(screen.getByRole('log').innerHTML).not.toContain('evil.tld');
    act(() => gate.resolve());
    await waitFor(() => expect(screen.getByText(/Olha gráfico pronto\./)).toBeInTheDocument());
    expect(screen.getByRole('log').innerHTML).not.toContain('evil.tld');
  });
});

describe('server mode — the confirm card', () => {
  async function sendWithCard(
    user: ReturnType<typeof userEvent.setup>,
    decidirCard: HelpChatTransport['decidirCard'],
    errorMessages?: Record<string, string>,
  ) {
    const { transport } = scripted(
      [
        () =>
          events(
            { type: 'conversa', conversaId: 'c', nova: true },
            { type: 'delta', text: 'Posso registrar isto para você.' },
            { type: 'card', card: CARD },
            { type: 'done' },
          ),
      ],
      { decidirCard, errorMessages },
    );
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'anota isso');
    await waitFor(() => expect(screen.getByRole('region', { name: CARD.titulo })).toBeInTheDocument());
    return screen.getByRole('region', { name: CARD.titulo });
  }

  it('shows exactly what the server drew — title, fields and the full text — with nothing to edit', async () => {
    const user = userEvent.setup();
    const card = await sendWithCard(user, vi.fn());
    expect(within(card).getByText('Somente a equipe')).toBeInTheDocument();
    expect(within(card).getByText('Texto do seu pedido')).toBeInTheDocument();
    const quote = card.querySelector('blockquote')!;
    expect(quote.textContent).toBe(CARD.texto_integral);
    // Frozen: no text field, no contenteditable, no link inside the card.
    expect(card.querySelectorAll('input, textarea, select, [contenteditable], a')).toHaveLength(0);
  });

  it('approving sends the card exactly as received (hash untouched) and shows the server\'s sentence', async () => {
    const user = userEvent.setup();
    const decidir = vi.fn().mockResolvedValue({ estado: 'gravada', mensagem: 'Anotado no Processo 1234.' });
    const card = await sendWithCard(user, decidir);
    await user.click(within(card).getByRole('button', { name: 'Aprovar' }));
    await waitFor(() => expect(within(card).getByText('Anotado no Processo 1234.')).toBeInTheDocument());
    expect(decidir).toHaveBeenCalledTimes(1);
    expect(decidir.mock.calls[0][0]).toEqual(CARD);
    expect(decidir.mock.calls[0][0].payload_sha256).toBe('b'.repeat(64));
    expect(decidir.mock.calls[0][1]).toBe('aprovar');
    expect(within(card).queryByRole('button', { name: 'Aprovar' })).not.toBeInTheDocument();
  });

  it('a double tap is one request', async () => {
    const user = userEvent.setup();
    const gate = deferred();
    const decidir = vi.fn().mockImplementation(async () => {
      await gate.promise;
      return { estado: 'gravada' };
    });
    const card = await sendWithCard(user, decidir);
    const aprovar = within(card).getByRole('button', { name: 'Aprovar' });
    await user.dblClick(aprovar);
    act(() => gate.resolve());
    await waitFor(() => expect(within(card).getByText('Pronto, registrado.')).toBeInTheDocument());
    expect(decidir).toHaveBeenCalledTimes(1);
  });

  it('refusing records nothing and says so', async () => {
    const user = userEvent.setup();
    const decidir = vi.fn().mockResolvedValue({ estado: 'recusada' });
    const card = await sendWithCard(user, decidir);
    await user.click(within(card).getByRole('button', { name: 'Recusar' }));
    await waitFor(() => expect(within(card).getByText(/Nada foi registrado/)).toBeInTheDocument());
  });

  it('a server refusal is shown in pt-BR; a changed card stops offering buttons', async () => {
    const user = userEvent.setup();
    const decidir = vi
      .fn()
      .mockRejectedValue(new HelpChatTransportError('hash', { status: 409, code: 'hash_divergente' }));
    const card = await sendWithCard(user, decidir, { hash_divergente: 'O pedido mudou. Peça de novo.' });
    await user.click(within(card).getByRole('button', { name: 'Aprovar' }));
    await waitFor(() => expect(within(card).getByRole('alert')).toHaveTextContent('O pedido mudou. Peça de novo.'));
    expect(within(card).queryByRole('button', { name: 'Aprovar' })).not.toBeInTheDocument();
    expect(within(card).queryByRole('button', { name: 'Recusar' })).not.toBeInTheDocument();
  });

  it('a network failure leaves the card decidable and says so', async () => {
    const user = userEvent.setup();
    const decidir = vi
      .fn()
      .mockRejectedValueOnce(new HelpChatTransportError('Falha de conexão. Verifique sua internet e tente novamente.', { status: 0, code: 'sem_conexao' }))
      .mockResolvedValueOnce({ estado: 'gravada', mensagem: 'Anotado no Processo 1234.' });
    const card = await sendWithCard(user, decidir);
    await user.click(within(card).getByRole('button', { name: 'Aprovar' }));
    await waitFor(() => expect(within(card).getByRole('alert')).toHaveTextContent(/falha de conexão/i));
    await user.click(within(card).getByRole('button', { name: 'Aprovar' }));
    await waitFor(() => expect(within(card).getByText('Anotado no Processo 1234.')).toBeInTheDocument());
    expect(within(card).queryByRole('alert')).not.toBeInTheDocument();
  });

  it('when the write failed, offers "Tentar de novo" through the re-run route', async () => {
    const user = userEvent.setup();
    const decidir = vi
      .fn()
      .mockResolvedValueOnce({ estado: 'falhou' })
      .mockResolvedValueOnce({ estado: 'gravada', mensagem: 'Anotado no Processo 1234.' });
    const card = await sendWithCard(user, decidir);
    await user.click(within(card).getByRole('button', { name: 'Aprovar' }));
    await user.click(await within(card).findByRole('button', { name: 'Tentar de novo' }));
    await waitFor(() => expect(within(card).getByText('Anotado no Processo 1234.')).toBeInTheDocument());
    expect(decidir.mock.calls[1][1]).toBe('reexecutar');
  });

  it('an expired card offers no buttons and says it expired', async () => {
    const user = userEvent.setup();
    const { transport } = scripted([
      () =>
        events(
          { type: 'conversa', conversaId: 'c', nova: true },
          { type: 'card', card: { ...CARD, expira_em: '2001-01-01T00:00:00Z' } },
          { type: 'done' },
        ),
    ], { decidirCard: vi.fn() });
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'anota');
    const card = await screen.findByRole('region', { name: CARD.titulo });
    expect(within(card).getByText('Esse pedido venceu. Peça de novo.')).toBeInTheDocument();
    expect(within(card).queryByRole('button')).not.toBeInTheDocument();
  });

  it('without a way to decide, the card is read-only and says so', async () => {
    const user = userEvent.setup();
    const card = await sendWithCard(user, undefined);
    expect(within(card).getByText('Este pedido não pode ser respondido aqui.')).toBeInTheDocument();
    expect(within(card).queryByRole('button')).not.toBeInTheDocument();
  });
});

describe('screen context chip', () => {
  function Pagina({ id }: { id: string }) {
    useDeclareScreenContext({ tipo: 'processo', id });
    return null;
  }

  function Host({ pathname, id, transport }: { pathname: string; id: string; transport: HelpChatTransport }) {
    return (
      <ScreenContextProvider pathname={pathname} navItems={[{ href: '/processos', label: 'Processos' }]}>
        <Pagina key={pathname} id={id} />
        <HelpChatBubble
          title={TITLE}
          getBaseUrl={() => BASE_URL}
          getAuthToken={async () => 't'}
          transport={transport}
          threads={SERVER}
          screenContext
        />
      </ScreenContextProvider>
    );
  }

  it('shows "Falando sobre", lets go with Soltar, and sends anexar_tela=false until "Usar esta tela"', async () => {
    const user = userEvent.setup();
    const { transport, calls } = scripted([() => events({ type: 'done' })]);
    render(<Host pathname="/processos/p-1" id="p-1" transport={transport} />);
    await open(user);

    expect(screen.getByText(/Falando sobre:/)).toHaveTextContent('Processos');
    await user.click(screen.getByRole('button', { name: 'Soltar' }));
    expect(screen.getByText('Sem contexto')).toBeInTheDocument();

    await say(user, 'um');
    await waitFor(() => expect(calls).toHaveLength(1));
    expect(calls[0].contextoTela).toEqual({ tela: { tipo: 'processo', id: 'p-1' }, anexar_tela: false });

    await user.click(screen.getByRole('button', { name: 'Usar esta tela' }));
    await say(user, 'dois');
    await waitFor(() => expect(calls).toHaveLength(2));
    expect(calls[1].contextoTela?.anexar_tela).toBe(true);
  });

  it('a let-go context comes back when ANOTHER record opens — and only then', async () => {
    const user = userEvent.setup();
    const { transport, calls } = scripted([() => events({ type: 'done' })]);
    const { rerender } = render(<Host pathname="/processos/p-1" id="p-1" transport={transport} />);
    await open(user);
    await user.click(screen.getByRole('button', { name: 'Soltar' }));

    // Same record re-rendered: still let go.
    rerender(<Host pathname="/processos/p-1" id="p-1" transport={transport} />);
    expect(screen.getByText('Sem contexto')).toBeInTheDocument();

    // Another record: attached again.
    rerender(<Host pathname="/processos/p-2" id="p-2" transport={transport} />);
    await waitFor(() => expect(screen.getByText(/Falando sobre:/)).toBeInTheDocument());
    await say(user, 'oi');
    await waitFor(() => expect(calls).toHaveLength(1));
    expect(calls[0].contextoTela).toEqual({ tela: { tipo: 'processo', id: 'p-2' }, anexar_tela: true });
  });
});

describe('rating goes through the transport', () => {
  it('asks for a rating after the attendance ends and sends it with the server\'s conversation id', async () => {
    const user = userEvent.setup();
    const avaliar = vi.fn().mockResolvedValue(undefined);
    const { transport } = scripted(
      [() => events({ type: 'conversa', conversaId: 'conv-9', nova: true }, { type: 'delta', text: 'Feito.' }, { type: 'encerrado' }, { type: 'done' })],
      { avaliar },
    );
    setup({ transport, threads: SERVER });
    await open(user);
    await say(user, 'obrigado');
    await user.click(await screen.findByRole('button', { name: 'Nota 5 de 5' }));
    await user.click(screen.getByRole('button', { name: 'Enviar avaliação' }));
    await waitFor(() => expect(avaliar).toHaveBeenCalledTimes(1));
    expect(avaliar.mock.calls[0][0]).toMatchObject({ conversaId: 'conv-9', nota: 5, motivo: 'concluido' });
    await waitFor(() => expect(screen.getByText('Obrigado pela avaliação.')).toBeInTheDocument());
  });
});
