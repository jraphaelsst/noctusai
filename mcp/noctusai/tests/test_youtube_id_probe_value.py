"""The imovel_video_youtube id-format probe must insert an id the CHECK actually rejects.

Regression (2026-12-03): the probe inserted 'nao-e-um-id' — exactly 11 chars of [A-Za-z0-9_-], i.e. a VALID
YouTube id — so the correct prod constraint accepted it and predeploy_check social-wiring went red with
"the guard did not fire". A probe whose forbidden value is legal judges the probe, not the guard."""
from __future__ import annotations

import re

from tools.noctus.dev.verify_db_guards import _SW_371_PROBES

# The guard as migration 371 declares it (imovel_video_youtube_id_check).
YOUTUBE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def test_id_format_probe_inserts_an_id_the_check_rejects():
    probe = next(p for p in _SW_371_PROBES if p.id == "imovel_video_youtube.id_formato")
    literal = re.search(r"VALUES \(v_org, v_codigo, '([^']*)'", probe.sql)
    assert literal, probe.sql
    assert not YOUTUBE_ID.match(literal.group(1)), f"{literal.group(1)!r} is a valid YouTube id"
