"""The team notice: once per team message, to the person attending, best effort, no personal data."""
from __future__ import annotations

from uuid import UUID, uuid4

from app.channels.aviso_equipe import KIND_AVISO_EQUIPE, avisar_equipe
from app.stores.conversations import FakeConversationStore
from app.stores.messages import FakeMessageStore

ORG = UUID(int=1)


class Sink:
    def __init__(self, admins=()):
        self.sent, self._admins = [], list(admins)

    def org_admin_ids(self, org_id):
        return self._admins

    def already_sent(self, destino, chave):
        return any(s["destino"] == destino and s["metadata"]["dedup_key"] == chave for s in self.sent)

    def send(self, destino, **kw):
        self.sent.append({"destino": destino, **kw})


def _mundo():
    conv, msgs = FakeConversationStore(), FakeMessageStore()
    t = conv.create_channel(ORG, UUID(int=11), "whatsapp", {"connection_id": "c", "chat_id": "x"}, None)
    return t, msgs


def test_notifies_the_person_who_wrote_last_once_per_team_message():
    t, msgs = _mundo()
    autor, sink = uuid4(), Sink()
    msgs.add(ORG, t.id, "humano", "oi", autor_user_id=autor)
    assert avisar_equipe(sink=sink, messages=msgs, org_id=ORG, thread=t, agent_key="julia") == 1
    assert avisar_equipe(sink=sink, messages=msgs, org_id=ORG, thread=t, agent_key="julia") == 0  # same burst
    assert [s["destino"] for s in sink.sent] == [str(autor)] and sink.sent[0]["kind"] == KIND_AVISO_EQUIPE
    assert "Fulano" not in str(sink.sent) and sink.sent[0]["metadata"]["link"] == "/julia/conversas"
    msgs.add(ORG, t.id, "humano", "de novo", autor_user_id=autor)
    assert avisar_equipe(sink=sink, messages=msgs, org_id=ORG, thread=t, agent_key="julia") == 1  # a NEW team message


def test_without_a_known_author_the_org_admins_are_told():
    t, msgs = _mundo()
    a, b = str(uuid4()), str(uuid4())
    msgs.add(ORG, t.id, "humano", "oi")
    sink = Sink([a, b])
    assert avisar_equipe(sink=sink, messages=msgs, org_id=ORG, thread=t, agent_key="julia") == 2


def test_a_failing_sink_never_raises():
    t, msgs = _mundo()
    msgs.add(ORG, t.id, "humano", "oi", autor_user_id=uuid4())

    class Quebrado(Sink):
        def send(self, *a, **k):
            raise RuntimeError("down")

    assert avisar_equipe(sink=Quebrado(), messages=msgs, org_id=ORG, thread=t, agent_key="julia") == 0
    assert avisar_equipe(sink=None, messages=msgs, org_id=ORG, thread=t, agent_key="julia") == 0
