"""One Consultoria's ad-name convention, injected into the seed Meta Ads engine.

``noctusai_lib.integrations.meta.ads_kpis`` has no client key (2026-12-03): every property / pool / account
grouping takes a ``key_of`` from its caller. social-wiring serves One Consultoria, whose ads carry
``ONE<3-6 digits>`` in the name, so the report services pass it explicitly through this module.
"""
from __future__ import annotations

import re

from noctusai_lib.integrations.meta.ads_kpis import key_extractor_from_regex

#: group 1 = the property code (upper-cased), group 2 = the variant (rest of the name).
ONE_KEY = key_extractor_from_regex(r"\b(ONE\d{3,6})\b\s*(.*)$", flags=re.IGNORECASE)
#: How the engine words "ads without a key" for this org.
ONE_KEY_LABEL = "ONE code"


def property_code(name: object) -> str | None:
    """The ONE code in an ad / object name (``None`` when it carries none)."""
    return ONE_KEY.parse(name if isinstance(name, str) else None)[0]
