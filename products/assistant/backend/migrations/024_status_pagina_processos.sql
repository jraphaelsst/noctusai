-- status_pagina -- the "Processos de venda" nav pages (`/processos`, `/processos/novo`, `/processos/acessos`, `/processos/avisos`).
-- Every nav-listed route needs a matching row, or `filterNavByPageStatus` hides it from EVERYONE
-- (KB § PATTERNS/frontend/status-pagina-dev-visibility.md). Forward-only + idempotent; no new table, so no new tier tag.
INSERT INTO assistant.status_pagina (nome_pagina, status) VALUES
    ('processos', 'producao'),
    ('processos_novo', 'producao'),
    ('processos_acessos', 'producao'),
    ('processos_avisos', 'producao')
ON CONFLICT (nome_pagina) DO NOTHING;
