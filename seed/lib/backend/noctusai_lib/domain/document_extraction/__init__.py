"""Document extraction organ -- the MECHANISM around "read a stored document and record the outcome".

The seed already has the readers (`noctusai_lib.integrations.documents`: ladder, per-type extractors, Fake + Real + factory).
This organ is everything around them that every product with stored documents needs, so a second consumer plugs in without
copying the first one's plumbing:

- `states`    the lifecycle (pendente -> processando -> concluida | falhou | descartada) + the outcome enum;
- `registry`  the `tipo_documento -> extractor` seam (`ExtratorRegistry`);
- `fonte`     the `Fonte` catalog shape a product fills with its own rows;
- `trigger`   enqueue-on-upload contract (Protocol / Fake / BackgroundTasks);
- `sweep`     the recovery sweep, generic over a target (`AlvoVarredura`);
- `events`    the append-only extraction event log (ids + enums + cost + duration; never document text);
- `budget`    the per-org monthly extraction budget (limit, thresholds, once-per-month owner notices; spend read from
              `public.ai_usage`);
- `runner`    one run under the budget (refuses paid reads only when the spend cannot be read);
- `sql`       the migration (3 tables, tier:org).

What stays in the product: the apply step (field provenance, conflict review), the storage layout, the Fonte rows, the
queries that find candidates. KB § PATTERNS/backend/document-extraction-organ.md.
"""
from __future__ import annotations

from .budget import (
    ALERTS_TABLE,
    CONFIG_TABLE,
    FEATURE_EXTRACAO,
    LIMIARES,
    ORCAMENTO_MAXIMO_BRL,
    ORCAMENTO_PADRAO_BRL,
    InMemoryAlertStore,
    InMemoryConfigStore,
    InMemorySpendReader,
    LedgerSpendReader,
    OrcamentoExtracao,
    OwnerLineNotifier,
    RecordingNotifier,
    TableAlertStore,
    TableConfigStore,
    VereditoOrcamento,
    mensagem_alerta,
)
from .events import (
    EVENTS_TABLE,
    EventLog,
    ExtractionEvent,
    InMemoryEventLog,
    TableEventLog,
    make_event_log,
)
from .fonte import Fonte, catalogo_por_tipo, tipos_extraiveis, tipos_leitura_integral
from .guards import document_extraction_guard_probes
from .registry import ExtratorDocumento, ExtratorRegistry, TipoNaoExtraivel
from .runner import executar_sob_orcamento
from .sql import MIGRATION_HEADER, document_extraction_migration
from .states import MAQUINA, VOCABULARIO_PADRAO, Estado, Resultado, VocabularioStatus
from .sweep import AlvoVarredura, PoliticaVarredura, mesclar_candidatos, varrer
from .trigger import (
    BackgroundTasksEnqueuer,
    Enqueuer,
    FakeEnqueuer,
    TrabalhoExtracao,
    disparar_apos_upload,
    make_enqueuer,
)

__all__ = [
    "ALERTS_TABLE",
    "AlvoVarredura",
    "BackgroundTasksEnqueuer",
    "CONFIG_TABLE",
    "EVENTS_TABLE",
    "Enqueuer",
    "Estado",
    "EventLog",
    "ExtractionEvent",
    "ExtratorDocumento",
    "ExtratorRegistry",
    "FEATURE_EXTRACAO",
    "FakeEnqueuer",
    "Fonte",
    "InMemoryAlertStore",
    "InMemoryConfigStore",
    "InMemoryEventLog",
    "InMemorySpendReader",
    "LIMIARES",
    "LedgerSpendReader",
    "MAQUINA",
    "MIGRATION_HEADER",
    "ORCAMENTO_MAXIMO_BRL",
    "ORCAMENTO_PADRAO_BRL",
    "OrcamentoExtracao",
    "OwnerLineNotifier",
    "PoliticaVarredura",
    "RecordingNotifier",
    "Resultado",
    "TableAlertStore",
    "TableConfigStore",
    "TableEventLog",
    "TipoNaoExtraivel",
    "TrabalhoExtracao",
    "VOCABULARIO_PADRAO",
    "VereditoOrcamento",
    "VocabularioStatus",
    "catalogo_por_tipo",
    "disparar_apos_upload",
    "document_extraction_guard_probes",
    "document_extraction_migration",
    "executar_sob_orcamento",
    "make_enqueuer",
    "make_event_log",
    "mensagem_alerta",
    "mesclar_candidatos",
    "tipos_extraiveis",
    "tipos_leitura_integral",
    "varrer",
]
