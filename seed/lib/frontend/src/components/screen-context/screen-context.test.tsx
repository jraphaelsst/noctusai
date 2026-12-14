/// <reference types="@testing-library/jest-dom" />
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useNavigate, useParams } from 'react-router-dom';
import type { ReactNode } from 'react';

import {
  ScreenContextAutoProvider,
  ScreenContextProvider,
  TELA_TIPOS,
  telaParaCorpo,
  useDeclareScreenContext,
  useScreenContext,
} from './index';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const PROCESSO_ID = '0b7f6d9e-3c1a-4e55-9a39-7a2d3f6a1c11';
const OUTRO_ID = '5a1c2d3e-4f50-4a61-8b72-93a4b5c6d7e8';

function Probe() {
  const ctx = useScreenContext();
  return (
    <div>
      <span data-testid="tipo">{ctx.tela.tipo}</span>
      <span data-testid="id">{ctx.tela.id ?? 'null'}</span>
      <span data-testid="rotulo">{ctx.rotulo ?? 'null'}</span>
      <span data-testid="declarada">{String(ctx.declarada)}</span>
    </div>
  );
}

function ProcessoPage() {
  const { id } = useParams();
  useDeclareScreenContext({ tipo: 'processo', id: id ?? null });
  return <p>ficha</p>;
}

function Nav({ to, children }: { to: string; children: ReactNode }) {
  const navigate = useNavigate();
  return <button onClick={() => navigate(to)}>{children}</button>;
}

const navItems = [
  { href: '/', label: 'Início' },
  { href: '/processos', label: 'Processos' },
  { href: '/leads', label: 'Leads' },
];

function app(initial: string, extra: Partial<React.ComponentProps<typeof ScreenContextAutoProvider>> = {}) {
  return render(
    <MemoryRouter initialEntries={[initial]}>
      <ScreenContextAutoProvider navItems={navItems} {...extra}>
        <Probe />
        <Nav to="/processos">ir-lista</Nav>
        <Nav to={`/processos/${OUTRO_ID}`}>ir-outra-ficha</Nav>
        <Nav to="/leads">ir-leads</Nav>
        <Routes>
          <Route path="/processos/:id" element={<ProcessoPage />} />
          <Route path="*" element={null} />
        </Routes>
      </ScreenContextAutoProvider>
    </MemoryRouter>,
  );
}

const text = (id: string) => screen.getByTestId(id).textContent;

describe('screen-context: default derived from navigation', () => {
  it('AC-01: every screen publishes a context, never empty, never a raw URL', () => {
    app('/leads/abc/inesperado');
    expect(text('tipo')).toBe('pagina');
    expect(text('id')).toBe('null');
  });

  it('uses the nav label (local display only) via longest-prefix match', () => {
    app('/processos');
    expect(text('rotulo')).toBe('Processos');
  });

  it('a product resolver maps a path to a typed screen', () => {
    app('/leads', { resolveTela: (p: string) => (p === '/leads' ? { tipo: 'leads_lista', id: null } : null) });
    expect(text('tipo')).toBe('leads_lista');
  });

  it('a resolver answering outside the closed list falls back to pagina, loudly', () => {
    const erro = vi.spyOn(console, 'error').mockImplementation(() => {});
    app('/leads', { resolveTela: () => ({ tipo: 'inventado' as never, id: null }) });
    expect(text('tipo')).toBe('pagina');
    expect(erro).toHaveBeenCalled();
  });
});

describe('screen-context: pages declare a more specific context', () => {
  it('AC-02: a processo page declares {tipo:processo, id}', () => {
    app(`/processos/${PROCESSO_ID}`);
    expect(text('tipo')).toBe('processo');
    expect(text('id')).toBe(PROCESSO_ID);
    expect(text('declarada')).toBe('true');
  });

  it('D-12: navigating away returns the context to the new screen automatically', () => {
    app(`/processos/${PROCESSO_ID}`);
    act(() => screen.getByText('ir-leads').click());
    expect(text('tipo')).toBe('pagina');
    expect(text('id')).toBe('null');
    expect(text('rotulo')).toBe('Leads');
    expect(text('declarada')).toBe('false');
  });

  it('D-12: going from one ficha to another follows the new id', () => {
    app(`/processos/${PROCESSO_ID}`);
    act(() => screen.getByText('ir-outra-ficha').click());
    expect(text('id')).toBe(OUTRO_ID);
  });

  it('D-12: a declaration made for one pathname is never shown for another', () => {
    // A declarer that stays mounted across navigation re-declares for the new
    // path; the label and the pathname always belong to the CURRENT screen.
    function Fixo() {
      useDeclareScreenContext({ tipo: 'painel', id: null });
      return null;
    }
    render(
      <MemoryRouter initialEntries={['/painel']}>
        <ScreenContextAutoProvider navItems={navItems}>
          <Probe />
          <Fixo />
          <Nav to="/leads">ir-leads</Nav>
        </ScreenContextAutoProvider>
      </MemoryRouter>,
    );
    expect(text('tipo')).toBe('painel');
    act(() => screen.getByText('ir-leads').click());
    expect(text('rotulo')).toBe('Leads');
  });

  it('the declaration is dropped when the declaring page unmounts', () => {
    app(`/processos/${PROCESSO_ID}`);
    expect(text('declarada')).toBe('true');
    act(() => screen.getByText('ir-lista').click());
    expect(text('declarada')).toBe('false');
  });

  it('rejects an invalid declaration loudly and keeps the default', () => {
    const erro = vi.spyOn(console, 'error').mockImplementation(() => {});
    function Ruim() {
      useDeclareScreenContext({ tipo: 'processo', id: null });
      return null;
    }
    render(
      <MemoryRouter>
        <ScreenContextAutoProvider navItems={navItems}>
          <Probe />
          <Ruim />
        </ScreenContextAutoProvider>
      </MemoryRouter>,
    );
    expect(text('tipo')).toBe('pagina');
    expect(erro).toHaveBeenCalled();
  });
});

describe('screen-context: wire payload', () => {
  it('AC-03: only tipo + id leave the browser, never the label', () => {
    const corpo = telaParaCorpo({
      tela: { tipo: 'processo', id: PROCESSO_ID },
      rotulo: 'Meu processo secreto',
      declarada: true,
      pathname: '/x',
    });
    expect(corpo).toEqual({ tela: { tipo: 'processo', id: PROCESSO_ID }, anexar_tela: true });
    expect(JSON.stringify(corpo)).not.toContain('secreto');
  });

  it('anexar_tela=false carries the "solto" decision', () => {
    const corpo = telaParaCorpo(
      { tela: { tipo: 'inicio', id: null }, rotulo: 'Início', declarada: false, pathname: '/' },
      { anexar: false },
    );
    expect(corpo.anexar_tela).toBe(false);
  });

  it('TELA_TIPOS mirrors the contract list', () => {
    expect([...TELA_TIPOS]).toEqual([
      'inicio', 'processos_lista', 'processo', 'processo_novo', 'leads_lista', 'lead', 'painel',
      'conversas_whatsapp', 'conexao', 'avaliacao', 'equipe', 'configuracoes', 'bia_conversas',
      'bia_propostas', 'pagina',
    ]);
  });
});

describe('screen-context: providers and fallbacks', () => {
  it('the explicit-pathname provider needs no router', () => {
    render(
      <ScreenContextProvider pathname="/leads" navItems={navItems}>
        <Probe />
      </ScreenContextProvider>,
    );
    expect(text('rotulo')).toBe('Leads');
  });

  it('the auto provider works without a router (window.location)', () => {
    render(
      <ScreenContextAutoProvider navItems={navItems}>
        <Probe />
      </ScreenContextAutoProvider>,
    );
    expect(text('tipo')).toBe('pagina');
  });

  it('useScreenContext outside any provider is the safe default, not a crash', () => {
    render(<Probe />);
    expect(text('tipo')).toBe('pagina');
    expect(text('id')).toBe('null');
  });
});
