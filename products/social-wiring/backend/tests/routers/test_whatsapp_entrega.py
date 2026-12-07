"""At-least-once intake on the WAHA webhook: a delivery that did not FINISH is processed again by WAHA's own retry, and one that
did is dropped. Driven through the real route with the product's fakes; the faults are injected into the fake collaborators."""
from __future__ import annotations

from tests.routers.test_julia_agente_routing import _julia_scene, _msg, override_settings_factory, rt  # noqa: F401 -- fixtures
from tests.support.julia_world import CONNECTION_ID

KEY = f"whatsapp:msg_seen:{CONNECTION_ID}:wamid.1"


class _SchemaComFalha:
    """The fake DB's schema with the real UNIQUE(provider_message_id), whose first `vezes` inserts into conversation_messages raise
    (the DB is down, then comes back)."""

    def __init__(self, inner, vezes: int = 0) -> None:
        self._inner, self.restam = inner, vezes

    def table(self, nome):
        outer, q = self, self._inner.table(nome)
        if nome != "conversation_messages":
            return q

        class _Q:
            def insert(self, linha):
                if outer.restam > 0:
                    outer.restam -= 1
                    raise RuntimeError("db down")
                if outer._inner.table(nome).select("id").eq("provider_message_id", linha["provider_message_id"]).execute().data:
                    raise RuntimeError("23505 duplicate key value violates unique constraint")
                return q.insert(linha)

            def __getattr__(self, item):
                return getattr(q, item)

        return _Q()

    def __getattr__(self, item):
        return getattr(self._inner, item)


class _RedisForaDoAr:
    def __getattr__(self, item):
        raise ConnectionError("redis down")


def _cena(rt, vezes: int = 0):  # noqa: F811
    _julia_scene(rt)
    rt.w.admin._scoped["social_wiring"] = _SchemaComFalha(rt.w.sw, vezes)


def test_a_store_failure_asks_waha_to_retry_and_the_retry_is_not_dropped(rt):  # noqa: F811
    _cena(rt, 1)
    primeira = rt.post(_msg(), signed=True)
    assert primeira.status_code == 503 and int(primeira.headers["retry-after"]) > 0
    assert rt.w.messages() == [] and rt.lead_memory() == []

    assert rt.post(_msg(), signed=True).status_code == 200
    assert len(rt.w.messages()) == 1 and len(rt.lead_memory()) == 1


def test_the_process_died_before_the_save_the_retry_stores_and_routes(rt):  # noqa: F811
    _cena(rt)
    rt.w.redis.set(KEY, "token-of-a-dead-process", ex=15)
    assert rt.post(_msg(), signed=True).status_code == 503  # may still be running: come back later
    rt.w.redis.delete(KEY)  # nobody renewed it: it expired
    assert rt.post(_msg(), signed=True).status_code == 200
    assert len(rt.w.messages()) == 1 and len(rt.lead_memory()) == 1


def test_a_failure_after_the_save_the_retry_still_reaches_julia_without_a_second_row(rt):  # noqa: F811
    _cena(rt)
    bom, rt.module.buffer.redis = rt.module.buffer.redis, _RedisForaDoAr()  # the hand-over to Julia fails AFTER the row is stored
    assert rt.post(_msg(), signed=True).status_code == 503
    rt.module.buffer.redis = bom
    assert len(rt.w.messages()) == 1 and rt.lead_memory() == []

    assert rt.post(_msg(), signed=True).status_code == 200
    assert len(rt.w.messages()) == 1 and len(rt.lead_memory()) == 1


def test_a_finished_message_is_dropped_on_redelivery(rt):  # noqa: F811
    _cena(rt)
    for evento in ("message", "message.any", "message"):
        assert rt.post(_msg(event=evento), signed=True).status_code == 200
    assert len(rt.w.messages()) == 1 and len(rt.lead_memory()) == 1


def test_a_row_of_another_line_is_never_resumed(rt):  # noqa: F811
    """A group message has the same id on every line that sits in the group: another line's row is not ours to route."""
    _cena(rt)
    rt.w.sw.table("conversation_messages").insert({
        "id": "00000000-0000-4000-8000-0000000000ab", "org_id": "00000000-0000-4000-8000-0000000000f1", "session_id": "x",
        "direction": "inbound", "body": "oi", "provider_message_id": "wamid.1", "authorized": True,
        "connection_id": "00000000-0000-4000-8000-0000000000f3", "chat_id": "x"}).execute()
    assert rt.post(_msg(), signed=True).status_code == 200
    assert rt.lead_memory() == []
