-- status_pagina -- the staff pages of Entre Sessões: the reschedule requests, and who may read what the patients write.
-- The calendar replaces the content of `pacientes_agenda` (019).
-- A nav route without a row is hidden from EVERYONE (KB § PATTERNS/frontend/status-pagina-dev-visibility.md).
-- Forward-only + idempotent.
INSERT INTO nosnolimiar.status_pagina (nome_pagina, status) VALUES
    ('pacientes_remarcacoes', 'producao'),
    ('configuracoes_leitura', 'producao')
ON CONFLICT (nome_pagina) DO NOTHING;
