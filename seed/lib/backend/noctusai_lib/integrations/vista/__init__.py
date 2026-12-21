"""Vista CRM integration — typed HTTP client + normalizers + showcase DTOs.

Single canonical home for Vista API access across the platform. Both the
ERP showcase (`products/erp-imobiliario/backend/app/routers/vista_showcase.py`
+ service) and the in-repo MCP server (`mcp/vista/`) import from here.

**FORMALIZED 2026-05-03** from two parallel ports
(`products/erp-imobiliario/backend/app/integrations/vista/` +
`mcp/vista/`) at N=2 → triage time. The `_detect_unavailable_field` bug
(silent JSON-escaped-body match failure) had been fixed in both copies
the same day, surfacing the real cost of the duplication. See
`KB § PATTERNS/accept-with-rationale.md § Vista client formalization`
for the historical entry, and `KB § INTEGRATIONS/vista.md § 5` for the
full Vista contract this module implements.

**Fake + factory added 2026-05-16** (`social-wiring-absorption` Wave 1)
to complete the canonical Protocol+Fake+Real+factory IO-module shape —
previously only the Real client (`VistaClient`) shipped, forcing every
network-free consumer to hand-roll a stub. The Real client's behavior
was verified unchanged against the validated workspace usage (live
`/imoveis/detalhes?imovel=ONE10121`, showcase normalizers) — no
functional reconcile was needed; the gap was solely the missing
Fake + factory.

Public surface:

- `VistaClient` — async typed Real client + 8-class error hierarchy
- `FakeVistaClient` — deterministic in-memory dev/test stand-in
- `make_vista_client(...)` — Fake/Real factory (the single seam)
- `extract_items` — normalize Vista's dict-keyed-by-id envelope
- `VistaCallResult` — successful-request carrier
- 4 mappers: `vista_imovel_to_showcase`, `vista_imovel_detalhes_to_showcase`,
  `vista_usuario_to_showcase`, `vista_agencia_to_showcase`
- 4 showcase DTOs: `ShowcaseImovel`, `ShowcaseImovelDetalhes`,
  `ShowcaseUsuario`, `ShowcaseAgencia`
- Constants: `DEFAULT_TIMEOUT_SECONDS`, `DEFAULT_PAGE_SIZE`, `PAGINATION_KEYS`
"""
from noctusai_lib.domain.real_estate import PropertyData

from .adapter_factory import VistaOrgCredentials, get_vista_adapter, get_vista_adapter_for_org
from .calibration import (
    CANDIDATE_AGENCIA_FIELDS,
    CANDIDATE_CONTEUDO_FIELDS,
    CANDIDATE_IMOVEL_DETAIL_FIELDS,
    CANDIDATE_IMOVEL_LIST_FIELDS,
    CANDIDATE_USUARIO_FIELDS,
    FLOOR_FIELDS,
    CalibrationResult,
    Calibrator,
    calibrator,
)
from .client import (
    DEFAULT_PAGE_SIZE,
    DEFAULT_TIMEOUT_SECONDS,
    ENDPOINT_ABSENT,
    ENDPOINT_LIVE,
    ENDPOINT_PERMISSION_GATED,
    ENDPOINT_WRITE_ONLY,
    KEY_REDACTION_PLACEHOLDER,
    PAGINATION_KEYS,
    VISTA_ENDPOINT_BASELINE,
    VISTA_PROBE_PATHS,
    VISTA_WRITE_PERMISSION_BASELINE,
    WRITE_ABSENT,
    WRITE_DENIED,
    WRITE_PERMITTED,
    WRITE_UNKNOWN,
    VistaCallResult,
    VistaClient,
    VistaConfigError,
    VistaError,
    VistaFieldNotAvailable,
    VistaMissingParameter,
    VistaNotFound,
    VistaPermissionDenied,
    VistaRateLimited,
    VistaRecordUnpublished,
    VistaWriteNotApplied,
    VistaTimeout,
    VistaUpstreamError,
    VISTA_LISTARCAMPOS_FAMILIES,
    extract_corretores_items,
    extract_items,
    extract_relation,
    redact_api_key,
    unwrap_keyed_record,
    validate_listarcampos_family,
    validate_negocios_scope,
)
from .clientes import ClienteVista, RegistroHistorico, final_do_telefone
from .escritas import ClienteCriado, FotosCadastradas, LeadEnviado
from .factory import make_vista_client
from .fake import FakeVistaClient
from .fake_adapter import FakeVistaAdapter
from .normalizers import (
    vista_agencia_to_showcase,
    vista_cliente_detalhes_to_showcase,
    vista_cliente_to_showcase,
    vista_imovel_detalhes_to_showcase,
    vista_imovel_to_showcase,
    vista_usuario_to_showcase,
)
from .projections import (
    CLIENTE_IDENTITY_PII_FIELDS,
    DEFAULT_AGENDA_FIELDS,
    DEFAULT_CONTRATO_FIELDS,
    DEFAULT_HISTORICO_CLIENTE_FIELDS,
    DEFAULT_NEGOCIO_FIELDS,
    DEFAULT_PRONTUARIO_FIELDS,
    DEFAULT_PROPRIETARIO_FIELDS,
    project_contrato,
    resolve_fields,
)
from .protocol import VistaCRMAdapter
from .real import VistaNotConfigured, VistaRESTAdapter
from .types import (
    ShowcaseAgencia,
    ShowcaseCliente,
    ShowcaseClienteDetalhes,
    ShowcaseImovel,
    ShowcaseImovelDetalhes,
    ShowcaseUsuario,
)

__all__ = [
    # Constants
    "DEFAULT_TIMEOUT_SECONDS",
    "DEFAULT_PAGE_SIZE",
    "PAGINATION_KEYS",
    # Client + result carrier + factory
    "VistaClient",
    "FakeVistaClient",
    "make_vista_client",
    # Write replies (lead / fotos) the outbox handler reads
    "ClienteCriado",
    "FotosCadastradas",
    "LeadEnviado",
    # One client as a typed read (contact, source label, brokers, dated history)
    "ClienteVista",
    "RegistroHistorico",
    "final_do_telefone",
    "VistaCallResult",
    "extract_items",
    # `/corretores/listar`'s `{items, meta}` envelope (2026-10-26) — mapped
    # onto the same {total, paginas, pagina, quantidade} vocabulary.
    "extract_corretores_items",
    "extract_relation",
    "unwrap_keyed_record",
    "validate_negocios_scope",
    "validate_listarcampos_family",
    "VISTA_LISTARCAMPOS_FAMILIES",
    # LGPD-minimal default projections for the families opened 2026-10-26
    # (owners, deals, agenda, contracts, history relations).
    "DEFAULT_PROPRIETARIO_FIELDS",
    "DEFAULT_NEGOCIO_FIELDS",
    "DEFAULT_AGENDA_FIELDS",
    "DEFAULT_PRONTUARIO_FIELDS",
    "DEFAULT_HISTORICO_CLIENTE_FIELDS",
    "DEFAULT_CONTRATO_FIELDS",
    "CLIENTE_IDENTITY_PII_FIELDS",
    "resolve_fields",
    "project_contrato",
    # Credential hygiene — Vista echoes the API key in 4xx bodies + in the
    # URL httpx renders on transport errors (vista.md § 3).
    "redact_api_key",
    "KEY_REDACTION_PLACEHOLDER",
    # Endpoint baseline — canonical for the MCP server AND the ERP showcase
    # service; re-probe updates ONE place (vista.md § 4, § 5.3).
    "VISTA_ENDPOINT_BASELINE",
    "VISTA_PROBE_PATHS",
    # Write-permission baseline + verdicts (vista.md § 4.7) — empty-POST
    # probe, non-mutating because Vista authorises before it validates.
    "VISTA_WRITE_PERMISSION_BASELINE",
    "WRITE_PERMITTED",
    "WRITE_DENIED",
    "WRITE_ABSENT",
    "WRITE_UNKNOWN",
    "ENDPOINT_LIVE",
    "ENDPOINT_PERMISSION_GATED",
    "ENDPOINT_WRITE_ONLY",
    "ENDPOINT_ABSENT",
    # Per-tenant field-set calibration (vista.md § 6). Lifted from
    # `mcp/vista/calibration.py` 2026-08-03 so backend consumers can
    # calibrate instead of hardcoding a field list.
    "Calibrator",
    "CalibrationResult",
    "calibrator",
    "FLOOR_FIELDS",
    "CANDIDATE_IMOVEL_LIST_FIELDS",
    "CANDIDATE_IMOVEL_DETAIL_FIELDS",
    "CANDIDATE_USUARIO_FIELDS",
    "CANDIDATE_AGENCIA_FIELDS",
    "CANDIDATE_CONTEUDO_FIELDS",
    # 8-class error hierarchy (catch-order matters — leaves before parent)
    "VistaError",
    "VistaConfigError",
    "VistaUpstreamError",
    "VistaPermissionDenied",
    "VistaMissingParameter",
    "VistaNotFound",
    "VistaFieldNotAvailable",
    "VistaRecordUnpublished",
    "VistaWriteNotApplied",
    "VistaTimeout",
    "VistaRateLimited",
    # Normalizers
    "vista_imovel_to_showcase",
    "vista_cliente_to_showcase",
    "vista_cliente_detalhes_to_showcase",
    "vista_imovel_detalhes_to_showcase",
    "vista_usuario_to_showcase",
    "vista_agencia_to_showcase",
    # Showcase DTOs
    "ShowcaseImovel",
    "ShowcaseImovelDetalhes",
    "ShowcaseCliente",
    "ShowcaseClienteDetalhes",
    "ShowcaseUsuario",
    "ShowcaseAgencia",
    # High-level CRM adapter layer (social-wiring-vista-seed-lift 2026-05-20).
    # Property-by-code adapter on top of the low-level client; returns the
    # cross-CRM domain shape `PropertyData` from `noctusai_lib.domain.real_estate`.
    "VistaCRMAdapter",
    "FakeVistaAdapter",
    "VistaRESTAdapter",
    "VistaOrgCredentials",
    "get_vista_adapter",
    "get_vista_adapter_for_org",
    "VistaNotConfigured",
    # Re-exported for ergonomics — callers building a Fake or asserting on
    # `get_property` results don't need a second import.
    "PropertyData",
]
