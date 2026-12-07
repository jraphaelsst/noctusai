import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import { SectionTabsPage, type SectionTab } from './SectionTabsPage';

const SECTIONS: SectionTab[] = [
  { key: 'conexoes', label: 'Conexões', render: () => <p>conteudo conexoes</p> },
  { key: 'equipe', label: 'Equipe', render: () => <p>conteudo equipe</p> },
  { key: 'secreta', label: 'Secreta', visible: false, render: () => <p>conteudo secreta</p> },
];

function Where() {
  const l = useLocation();
  return (
    <>
      <span data-testid="where">{l.pathname}</span>
      <span data-testid="search">{l.search}</span>
    </>
  );
}

function renderAt(path: string, sections = SECTIONS) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route
          path="/configuracoes/*"
          element={<><SectionTabsPage basePath="/configuracoes/" title="Configurações" description="Ajustes" sections={sections} /><Where /></>}
        />
      </Routes>
    </MemoryRouter>,
  );
}

describe('SectionTabsPage', () => {
  it('opens the section named by the URL and renders only that one', () => {
    renderAt('/configuracoes/equipe');
    expect(screen.getByText('conteudo equipe')).toBeInTheDocument();
    expect(screen.queryByText('conteudo conexoes')).toBeNull();
    expect(screen.getByRole('heading', { name: 'Configurações' })).toBeInTheDocument();
    expect(screen.getByText('Ajustes')).toBeInTheDocument();
  });

  it('redirects the bare base path and an unknown segment to the first section', () => {
    renderAt('/configuracoes');
    expect(screen.getByTestId('where')).toHaveTextContent('/configuracoes/conexoes');
    expect(screen.getByText('conteudo conexoes')).toBeInTheDocument();
  });

  it('keeps the query string and hash when redirecting to the first section', () => {
    renderAt('/configuracoes?calendar=connected#x');
    expect(screen.getByTestId('where')).toHaveTextContent('/configuracoes/conexoes');
    expect(screen.getByTestId('search')).toHaveTextContent('?calendar=connected');
  });

  it('redirects an unknown segment and a hidden section to the first visible one', () => {
    renderAt('/configuracoes/secreta');
    expect(screen.getByTestId('where')).toHaveTextContent('/configuracoes/conexoes');
    expect(screen.queryByText('conteudo secreta')).toBeNull();
    expect(screen.queryByTestId('section-tab-secreta')).toBeNull();
  });

  it('clicking a tab navigates to its sub-route', () => {
    renderAt('/configuracoes/conexoes');
    fireEvent.mouseDown(screen.getByTestId('section-tab-equipe'));
    fireEvent.click(screen.getByTestId('section-tab-equipe'));
    expect(screen.getByTestId('where')).toHaveTextContent('/configuracoes/equipe');
    expect(screen.getByText('conteudo equipe')).toBeInTheDocument();
  });

  it('renders nothing when every section is hidden', () => {
    const { container } = renderAt('/configuracoes/conexoes', SECTIONS.map((s) => ({ ...s, visible: false })));
    expect(container.querySelector('[data-testid="section-tabs-page"]')).toBeNull();
  });

  it('a caller header replaces the title block, a dynamic base keeps its own segment, and a tab can carry a badge', () => {
    render(
      <MemoryRouter initialEntries={['/casos/abc/b']}>
        <Routes>
          <Route
            path="/casos/:id/*"
            element={
              <SectionTabsPage
                basePath="/casos/abc"
                title="Caso"
                header={<h1>Sobrado 3</h1>}
                density="comfortable"
                sections={[
                  { key: 'a', label: 'Resumo', render: () => <p>aa</p> },
                  { key: 'b', label: 'Recados', badge: <span>2 novos</span>, render: () => <p>bb</p> },
                ]}
              />
            }
          />
        </Routes>
      </MemoryRouter>,
    );
    expect(screen.getByRole('heading', { name: 'Sobrado 3' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Caso' })).toBeNull();
    expect(screen.getByText('2 novos')).toBeInTheDocument();
    expect(screen.getByText('bb')).toBeInTheDocument();
    expect(screen.getByTestId('section-tabs-scroll')).toBeInTheDocument();
  });

  it('variant="underline" draws the same tabs as a row with a line under the active one', () => {
    render(
      <MemoryRouter initialEntries={['/x/b']}>
        <Routes>
          <Route
            path="/x/*"
            element={
              <SectionTabsPage
                basePath="/x"
                title="X"
                variant="underline"
                sections={[
                  { key: 'a', label: 'Um', render: () => <p>aa</p> },
                  { key: 'b', label: 'Dois', render: () => <p>bb</p> },
                ]}
              />
            }
          />
        </Routes>
      </MemoryRouter>,
    );
    const ativa = screen.getByRole('tab', { name: 'Dois' });
    expect(ativa).toHaveAttribute('aria-selected', 'true');
    expect(ativa.className).toContain('border-b-[3px]');
    expect(screen.getByRole('tablist').className).not.toContain('bg-muted');
  });
});
