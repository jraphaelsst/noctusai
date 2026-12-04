"""One Consultoria's ad-name convention for the ``noctus.sw.meta_ads_*`` tools.

The seed Meta Ads engine (``noctusai_lib.integrations.meta.ads_kpis``) has NO client key: a grouping key
is always injected. These tools serve the One Consultoria account (``ONE<3-6 digits>`` in the ad name), so
they pass that convention explicitly. Lazy import: the seed lib is only needed when a tool actually runs.
"""
from __future__ import annotations

import re
from typing import Any

#: One's code token; group 1 = the key, group 2 = the variant (rest of the name).
ONE_KEY_PATTERN = r"\b(ONE\d{3,6})\b\s*(.*)$"
#: How the engine words "ads without a key" for this account.
ONE_KEY_LABEL = "ONE code"


def one_key() -> Any:
    """The injected ``key_of`` for One's convention (case-insensitive, upper-cased key)."""
    from noctusai_lib.integrations.meta.ads_kpis import key_extractor_from_regex

    return key_extractor_from_regex(ONE_KEY_PATTERN, flags=re.IGNORECASE)
