"""One Consultoria's ad-name convention, as the CALLER injects it into the seed engine.

The seed `ads_kpis` has no client convention (2026-12-03): a property key is always an injected
`key_of`. These tests exercise One's `ONE<3-6 digits>` code, so they pass it explicitly - exactly
what the social-wiring services and the `noctus.sw.meta_ads_*` MCP tools do.
"""
from __future__ import annotations

import re

from noctusai_lib.integrations.meta.ads_kpis import key_extractor_from_regex

ONE_KEY = key_extractor_from_regex(r"\b(ONE\d{3,6})\b\s*(.*)$", flags=re.IGNORECASE)
