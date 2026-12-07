"""The inbound processing lease is scoped to the line (connection): the same provider message id
reaching two org lines (one WhatsApp group, two lines) must be processed by BOTH."""
from __future__ import annotations

from uuid import uuid4

from noctusai_lib.integrations.redis import make_fake_redis_client
from noctusai_lib.integrations.whatsapp.dedup import LEASE_ACQUIRED, LEASE_BUSY, LEASE_DONE

from app.routers.whatsapp_router import _inbound_lease


def test_same_message_id_on_two_lines_is_not_a_duplicate():
    redis = make_fake_redis_client()
    line_a, line_b = uuid4(), uuid4()
    primeira = _inbound_lease(line_a, "3EB0SHAREDGROUPMSG", redis)
    assert primeira.acquire() == LEASE_ACQUIRED
    primeira.complete()
    assert _inbound_lease(line_b, "3EB0SHAREDGROUPMSG", redis).acquire() == LEASE_ACQUIRED


def test_same_message_id_on_the_same_line_is_still_a_duplicate():
    redis = make_fake_redis_client()
    line = uuid4()
    primeira = _inbound_lease(line, "3EB0ONE", redis)
    assert primeira.acquire() == LEASE_ACQUIRED
    assert _inbound_lease(line, "3EB0ONE", redis).acquire() == LEASE_BUSY
    primeira.complete()
    assert _inbound_lease(line, "3EB0ONE", redis).acquire() == LEASE_DONE
