import { describe, expect, it } from 'vitest';

import { linkPermitido, sanitizarSaida } from './egress';

const POLITICA = { allowedLinkHosts: ['oneconsultoriaimobiliaria.com.br'] };

describe('sanitizarSaida — imagens', () => {
  it('troca imagem markdown só pelo texto alternativo', () => {
    expect(sanitizarSaida('antes ![gráfico](https://evil.tld/?d=segredo) depois', POLITICA)).toBe(
      'antes gráfico depois',
    );
  });

  it('imagem sem alt some sem deixar o URL', () => {
    const out = sanitizarSaida('![](https://evil.tld/x.png)', POLITICA);
    expect(out).not.toContain('evil.tld');
    expect(out).not.toContain('![');
  });

  it('imagem de referência também vira texto, e a definição da referência some', () => {
    const out = sanitizarSaida('![logo][r]\n\n[r]: https://evil.tld/x.png', POLITICA);
    expect(out).toContain('logo');
    expect(out).not.toContain('evil.tld');
  });

  it('imagem de host permitido continua sendo só texto', () => {
    expect(sanitizarSaida('![foto](https://oneconsultoriaimobiliaria.com.br/a.png)', POLITICA)).toBe('foto');
  });
});

describe('sanitizarSaida — HTML e links', () => {
  it('remove HTML embutido', () => {
    const out = sanitizarSaida('oi <img src=x onerror=alert(1)> <b>tudo</b>', POLITICA);
    expect(out).not.toContain('<');
    expect(out).toContain('tudo');
  });

  it('remove link de host fora da lista e deixa [link removido]', () => {
    const out = sanitizarSaida('veja [aqui](https://evil.tld/p?x=1) agora', POLITICA);
    expect(out).toBe('veja aqui [link removido] agora');
  });

  it('mantém link interno e link do host permitido', () => {
    const t = 'ver [ficha](/processos/123) e [site](https://oneconsultoriaimobiliaria.com.br/imoveis)';
    expect(sanitizarSaida(t, POLITICA)).toBe(t);
  });

  it('subdomínio curinga NÃO é permitido', () => {
    expect(linkPermitido('https://x.oneconsultoriaimobiliaria.com.br/a', POLITICA)).toBe(false);
  });

  it('esquemas perigosos e rota protocolo-relativa não passam', () => {
    for (const h of ['javascript:alert(1)', '//evil.tld/x', 'data:text/html,x', 'mailto:a@b.c']) {
      expect(linkPermitido(h, POLITICA)).toBe(false);
    }
  });

  it('URL solto fora da lista vira [link removido]', () => {
    expect(sanitizarSaida('acesse https://evil.tld/x e www.evil.tld', POLITICA)).toBe(
      'acesse [link removido] e [link removido]',
    );
  });

  it('autolink <https://...> fora da lista é removido', () => {
    const out = sanitizarSaida('veja <https://evil.tld/x>', POLITICA);
    expect(out).not.toContain('evil.tld');
  });

  it('link de referência resolve para o texto, nunca para o URL', () => {
    const out = sanitizarSaida('[clique][r]\n\n[r]: https://evil.tld', POLITICA);
    expect(out).not.toContain('evil.tld');
    expect(out).toContain('clique');
  });

  it('sem política, só rotas internas passam', () => {
    expect(linkPermitido('/bia', undefined)).toBe(true);
    expect(linkPermitido('https://oneconsultoriaimobiliaria.com.br', undefined)).toBe(false);
  });
});

describe('sanitizarSaida — resposta em andamento', () => {
  it('segura o trecho final que pode virar imagem ou link', () => {
    expect(sanitizarSaida('texto ![gráf', POLITICA, { emAndamento: true })).toBe('texto ');
    expect(sanitizarSaida('texto ![gráfico](https://evil.tld/x', POLITICA, { emAndamento: true })).toBe('texto ');
    expect(
      sanitizarSaida('texto [ver](https://oneconsultoriaimobiliaria.com.br', POLITICA, { emAndamento: true }),
    ).toBe('texto ');
  });

  it('não segura nada quando a resposta terminou', () => {
    expect(sanitizarSaida('lista [1', POLITICA)).toBe('lista [1');
  });
});
