"""The inbox realtime stream keeps message text for at most 24 h (data-retention gap L4)."""
from __future__ import annotations

from app.services.whatsapp_realtime import get_whatsapp_bus


def test_the_inbox_bus_has_a_24h_retention():
    bus = get_whatsapp_bus("")
    assert bus.ttl_seconds == 24 * 60 * 60
