"""The inbound SETNX pre-filter is scoped to the line (connection): the same provider message id
reaching two org lines (one WhatsApp group, two lines) must be claimed by BOTH."""
from __future__ import annotations

from uuid import uuid4

from noctusai_lib.integrations.redis import make_fake_redis_client

from app.routers.whatsapp_router import _inbound_dedup


def test_same_message_id_on_two_lines_is_not_a_duplicate():
    redis = make_fake_redis_client()
    line_a, line_b = uuid4(), uuid4()
    assert _inbound_dedup(line_a, redis).claim("3EB0SHAREDGROUPMSG") is True
    assert _inbound_dedup(line_b, redis).claim("3EB0SHAREDGROUPMSG") is True


def test_same_message_id_on_the_same_line_is_still_a_duplicate():
    redis = make_fake_redis_client()
    line = uuid4()
    assert _inbound_dedup(line, redis).claim("3EB0ONE") is True
    assert _inbound_dedup(line, redis).claim("3EB0ONE") is False
