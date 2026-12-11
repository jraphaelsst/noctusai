import { afterEach, describe, expect, it, vi } from 'vitest';

import { readTypedSseStream } from './frameStream';
import {
  AGENT_ERROR_MESSAGES,
  HelpChatTransportError,
  createAgentFrameTransport,
  createDefaultTransport,
} from './transport';
import type { AgentCard, HelpChatEvent, HelpChatSendRequest } from './transport';

afterEach(() => vi.unstubAllGlobals());

const BASE = 'https://api.example.com';

function sse(chunks: string[], status = 200): Response {
  const enc = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      for (const ch of chunks) c.enqueue(enc.encode(ch));
      c.close();
    },
  });
  return new Response(stream, { status, headers: { 'Content-Type': 'text/event-stream' } });
}

const frame = (event: string, data: unknown) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;

function req(over: Partial<HelpChatSendRequest> = {}): HelpChatSendRequest {
  return {
    texto: 'oi',
    history: [{ role: 'user', content: 'oi' }],
    conversaId: null,
    mensagemClienteId: '11111111-1111-4111-8111-111111111111',
    paginaAtual: '/processos/1',
    contextoTela: null,
    signal: new AbortController().signal,
    ...over,
  };
}

async function collect(it: AsyncIterable<HelpChatEvent>): Promise<HelpChatEvent[]> {
  const out: HelpChatEvent[] = [];
  for await (const e of it) out.push(e);
  return out;
}

const CARD: AgentCard = {
  confirmacao_id: '22222222-2222-4222-8222-222222222222',
  acao: 'nota',
  titulo: 'Registrar recado da equipe',
  processo: { id: '33333333-3333-4333-8333-333333333333', rotulo: 'Processo 1234' },
  texto_integral: 'Ligar para o cartório amanhã.',
  visibilidade: 'equipe',
  campos: [{ rotulo: 'Processo', valor: 'Processo 1234', origem: 'servidor' }],
  payload_sha256: 'a'.repeat(64),
  expira_em: '2030-01-01T00:00:00Z',
};

describe('readTypedSseStream', () => {
  it('keeps the event name, ignores pings, and survives chunks split mid-frame and CRLF', async () => {
    const full = `: ping\n\n${frame('delta', { texto: 'Olá' })}${frame('done', { turn_id: 't' })}`.replace(/\n/g, '\r\n');
    const cut = Math.floor(full.length / 2);
    const res = sse([full.slice(0, cut), full.slice(cut)]);
    const got: { event: string; data: unknown }[] = [];
    for await (const f of readTypedSseStream(res)) got.push(f);
    expect(got).toEqual([
      { event: 'delta', data: { texto: 'Olá' } },
      { event: 'done', data: { turn_id: 't' } },
    ]);
  });

  it('drops a frame whose data is not JSON without killing the stream', async () => {
    const res = sse([`event: delta\ndata: {nao-json\n\n${frame('done', {})}`]);
    const got: string[] = [];
    for await (const f of readTypedSseStream(res)) got.push(f.event);
    expect(got).toEqual(['done']);
  });
});

describe('createAgentFrameTransport — send', () => {
  const opts = { getBaseUrl: () => BASE, getAuthToken: async () => 'tok', basePath: '/api/bia' };

  it('opens a NEW conversation without a conversation id, sending only tipo+id', async () => {
    const fetchMock = vi.fn().mockResolvedValue(sse([frame('done', { turn_id: 't' })]));
    vi.stubGlobal('fetch', fetchMock);
    const t = createAgentFrameTransport(opts);
    await collect(
      t.send(req({ contextoTela: { tela: { tipo: 'processo', id: 'p-1' }, anexar_tela: true } })),
    );
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(`${BASE}/api/bia/conversas/nova/mensagens`);
    expect(init.headers.Authorization).toBe('Bearer tok');
    expect(init.headers.Accept).toBe('text/event-stream');
    const body = JSON.parse(init.body);
    expect(body).toEqual({
      texto: 'oi',
      mensagem_cliente_id: '11111111-1111-4111-8111-111111111111',
      tela: { tipo: 'processo', id: 'p-1' },
      anexar_tela: true,
    });
  });

  it('continues an existing conversation on its own path', async () => {
    const fetchMock = vi.fn().mockResolvedValue(sse([frame('done', {})]));
    vi.stubGlobal('fetch', fetchMock);
    await collect(createAgentFrameTransport(opts).send(req({ conversaId: 'abc' })));
    expect(fetchMock.mock.calls[0][0]).toBe(`${BASE}/api/bia/conversas/abc/mensagens`);
  });

  it('maps the whole turn grammar into events, in order', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        sse([
          frame('conversa', { conversa_id: 'c1', nova: true, turn_id: 't1', mensagem_usuario_id: 'm1' }),
          frame('contexto', { estado: 'anexado', tela: { tipo: 'processo', id: 'p' }, rotulo: 'Processo 1', marca: true }),
          frame('pensando', {}),
          frame('ferramenta', { chamada_id: 'f1', nome: 'processo_ver', rotulo: 'Consultando o processo…', estado: 'iniciada' }),
          frame('delta', { texto: 'Ola' }),
          frame('card', CARD),
          frame('mensagem', { mensagem_id: 'ma1', desfecho: 'respondida' }),
          frame('titulo', { conversa_id: 'c1', titulo: 'Processo 1', origem: 'sugerido' }),
          frame('done', { turn_id: 't1' }),
        ]),
      ),
    );
    const evs = await collect(createAgentFrameTransport(opts).send(req()));
    expect(evs.map((e) => e.type)).toEqual([
      'conversa', 'contexto', 'thinking', 'ferramenta', 'delta', 'card', 'mensagem', 'titulo', 'done',
    ]);
    expect(evs[0]).toMatchObject({ conversaId: 'c1', nova: true });
    expect(evs[1]).toMatchObject({ estado: 'anexado', rotulo: 'Processo 1', marca: true });
    expect(evs[5]).toMatchObject({ card: { confirmacao_id: CARD.confirmacao_id } });
  });

  it('maps a terminal erro frame', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(sse([frame('erro', { code: 'agente_tempo_esgotado', detail: 'demorou', recuperavel: true })])),
    );
    const evs = await collect(createAgentFrameTransport(opts).send(req()));
    expect(evs).toEqual([{ type: 'error', code: 'agente_tempo_esgotado', message: 'demorou', recuperavel: true }]);
  });

  it('throws HelpChatTransportError with the code for a refusal before the stream', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: 'cota', code: 'limite_mensal_bia' }), {
          status: 429,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    );
    const t = createAgentFrameTransport(opts);
    await expect(collect(t.send(req()))).rejects.toMatchObject({
      name: 'HelpChatTransportError',
      status: 429,
      code: 'limite_mensal_bia',
    });
    expect(AGENT_ERROR_MESSAGES.limite_mensal_bia).toMatch(/limite do mês/);
  });
});

describe('createAgentFrameTransport — card decision', () => {
  const opts = { getBaseUrl: () => BASE, getAuthToken: async () => 'tok', basePath: '/api/bia' };

  it('sends the decision with the payload hash exactly as the server gave it', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ estado: 'gravada', mensagem: 'Anotado no Processo 1234.' }), { status: 200 }),
    );
    vi.stubGlobal('fetch', fetchMock);
    const r = await createAgentFrameTransport(opts).decidirCard!(CARD, 'aprovar');
    expect(r).toEqual({ estado: 'gravada', mensagem: 'Anotado no Processo 1234.' });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(`${BASE}/api/bia/confirmacoes/${CARD.confirmacao_id}/decisao`);
    expect(JSON.parse(init.body)).toEqual({ decisao: 'aprovar', payload_sha256: CARD.payload_sha256 });
  });

  it('reexecutar uses its own route and sends only the hash', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ estado: 'gravada' }), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await createAgentFrameTransport(opts).decidirCard!(CARD, 'reexecutar');
    expect(fetchMock.mock.calls[0][0]).toBe(`${BASE}/api/bia/confirmacoes/${CARD.confirmacao_id}/reexecutar`);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ payload_sha256: CARD.payload_sha256 });
  });

  it('surfaces a refusal as a coded error, never as success', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'x', code: 'hash_divergente' }), { status: 409 })),
    );
    await expect(createAgentFrameTransport(opts).decidirCard!(CARD, 'aprovar')).rejects.toBeInstanceOf(
      HelpChatTransportError,
    );
  });

  it('rejects a 200 whose estado is not one it knows', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ estado: 'talvez' }), { status: 200 })));
    await expect(createAgentFrameTransport(opts).decidirCard!(CARD, 'aprovar')).rejects.toMatchObject({
      code: 'resposta_invalida',
    });
  });
});

describe('createDefaultTransport', () => {
  it('posts the legacy body and omits contexto_tela unless given', async () => {
    const fetchMock = vi.fn().mockResolvedValue(sse([`data: {"done":true}\n\n`]));
    vi.stubGlobal('fetch', fetchMock);
    const t = createDefaultTransport({
      getBaseUrl: () => BASE,
      getAuthToken: async () => null,
      endpoint: '/api/ajuda/chat',
      ratingEndpoint: '/api/ajuda/avaliacao',
    });
    await collect(t.send(req({ conversaId: 'conv-1' })));
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(`${BASE}/api/ajuda/chat`);
    expect(init.headers.Authorization).toBeUndefined();
    expect(JSON.parse(init.body)).toEqual({
      conversa_id: 'conv-1',
      messages: [{ role: 'user', content: 'oi' }],
      pagina_atual: '/processos/1',
    });
  });
});
