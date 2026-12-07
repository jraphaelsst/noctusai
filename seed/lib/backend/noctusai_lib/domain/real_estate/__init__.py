"""Real estate domain — pure value objects + helpers.

Public surface:

Value objects:
    `PropertyData`

Functions:
    `build_youtube_metadata`, `imovel_to_property_data`,
    `validate_product_code`, `extract_product_code`, `find_product_codes`

Constants:
    `PRODUCT_CODE_PATTERN` (anchored, for validation),
    `PRODUCT_CODE_SCAN_PATTERN` (word-bounded, for free-text extraction)

Lifted 2026-05-20 from
``products/social-wiring/backend/app/services/crm_service.py``
via ``social-wiring-vista-seed-lift``. The Vista REST transport sits
under ``noctusai_lib.integrations.vista`` (Protocol + Fake + Real +
factory); this module holds the cross-CRM domain shape so other
adapters (other tenants, other CRMs) map to/from the same vocabulary.
"""

from noctusai_lib.domain.real_estate.imovel import (
    CARACTERISTICA_COLLISIONS,
    Corretor,
    Imovel,
    ImovelFoto,
    ImovelPage,
    ImovelVideo,
    caracteristica_slug,
    clean_text,
    derive_finalidades,
    normalize_place_name,
    parse_area,
    parse_caracteristicas,
    parse_corretores,
    parse_count,
    parse_date,
    parse_imovel_fotos,
    parse_imovel_videos,
    parse_money,
    parse_sim_nao,
)
from noctusai_lib.domain.real_estate.matching import (
    SCORE_MINIMO_PADRAO,
    calcular_score_total,
    falta_vetor_bilateral,
    gerar_matches_para_imovel,
    gerar_matches_para_permuta,
)
from noctusai_lib.domain.real_estate.permuta import (
    SCORE_MINIMO_PERMUTA,
    emitir_permuta,
    emitir_permutas,
    pontuar_permuta,
)
from noctusai_lib.domain.real_estate.metadata import (
    build_youtube_metadata,
    imovel_to_property_data,
)
from noctusai_lib.domain.real_estate.parcelamento import dividir_em_parcelas_iguais
from noctusai_lib.domain.real_estate.types import PropertyData
from noctusai_lib.domain.real_estate.validators import (
    PRODUCT_CODE_PATTERN,
    PRODUCT_CODE_SCAN_PATTERN,
    extract_product_code,
    find_product_codes,
    validate_product_code,
)

__all__ = [
    "PRODUCT_CODE_PATTERN",
    "PRODUCT_CODE_SCAN_PATTERN",
    "PropertyData",
    # The canonical property model + its wire-coercion contract.
    # `PropertyData` stays the narrow YouTube-metadata carrier; `Imovel` is
    # the full listing. Both are domain shapes — neither is a Vista shape.
    "CARACTERISTICA_COLLISIONS",
    "Corretor",
    "Imovel",
    "ImovelFoto",
    "ImovelPage",
    "ImovelVideo",
    "caracteristica_slug",
    "clean_text",
    "derive_finalidades",
    "normalize_place_name",
    "parse_area",
    "parse_caracteristicas",
    "parse_corretores",
    "parse_count",
    "parse_date",
    "parse_imovel_fotos",
    "parse_imovel_videos",
    "parse_money",
    "parse_sim_nao",
    # Property-swap scoring. Pure functions over two dicts — the full surface
    # (the individual `calcular_compatibilidade_*` scorers, the gate, the
    # thresholds) lives in `.matching`; only the entry points are re-exported
    # here, because a consumer that needs the internals is testing the scorer
    # rather than using it.
    "SCORE_MINIMO_PADRAO",
    "calcular_score_total",
    "falta_vetor_bilateral",
    "gerar_matches_para_imovel",
    "gerar_matches_para_permuta",
    # Swap-shaped (cross-fit) scoring: does EACH owner get what they asked
    # for? `.matching` answers "how alike are these two properties" — right for
    # "similar listings", wrong for a swap. See `.permuta`'s header for the
    # 2026-10-26 measurement that made this a separate scorer.
    "SCORE_MINIMO_PERMUTA",
    "emitir_permuta",
    "emitir_permutas",
    "pontuar_permuta",
    "build_youtube_metadata",
    "imovel_to_property_data",
    # Even installment split (contract-terms drafting) — Decimal-exact.
    "dividir_em_parcelas_iguais",
    "extract_product_code",
    "find_product_codes",
    "validate_product_code",
    # Processo de venda pack (proposal phase + 5 parallel tracks as state-machine data) -- import the module itself
    # (`noctusai_lib.domain.real_estate.processo_venda`) for the declaration.
]
