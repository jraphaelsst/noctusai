"""Background workers stamp their LLM usage with `worker:<name>` (default only)."""
from __future__ import annotations

import asyncio

from noctusai_lib.domain.chatbot.worker import ConversationWorker
from noctusai_lib.domain.jobs import FakeJobRepository, Job
from noctusai_lib.domain.jobs.worker import Worker
from noctusai_lib.integrations.llm import llm_usage_context
from noctusai_lib.integrations.llm.attribution import current_attribution


class _Buffer:
    def __init__(self) -> None:
        self.due = ["c1"]
        self.idle = ["c2"]

    def claim_due_conversations(self, limit: int = 25) -> list[str]:
        ids, self.due = self.due, []
        return ids

    def memory_for(self, conversation_id: str) -> list[dict]:
        return [{"text": "oi"}]

    def idle_conversations(self, limit: int = 25) -> list[str]:
        ids, self.idle = self.idle, []
        return ids

    def clear_conversation(self, conversation_id: str) -> None:
        pass


def test_conversation_worker_stamps_due_and_idle() -> None:
    seen: list[str | None] = []

    def proc(_cid, _mem):
        seen.append(current_attribution().feature)

    w = ConversationWorker(buffer_service=_Buffer(), processor=proc, idle_processor=proc)
    w.process_due_once()
    w.sweep_idle_once()
    assert seen == ["worker:conversation", "worker:conversation.idle"]
    assert current_attribution().feature is None


def test_conversation_worker_explicit_scope_wins() -> None:
    seen: list[str | None] = []

    def proc(_cid, _mem):
        with llm_usage_context(feature="julia.reengage"):
            seen.append(current_attribution().feature)

    ConversationWorker(buffer_service=_Buffer(), processor=proc).process_due_once()
    assert seen == ["julia.reengage"]


def test_jobs_worker_stamps_handler_with_job_type() -> None:
    seen: list[str | None] = []

    async def handler(job: Job) -> None:
        seen.append(current_attribution().feature)

    async def go() -> None:
        repo = FakeJobRepository()
        await repo.enqueue(type="classify", payload={})
        await Worker(repo, worker_id="w-1", handlers={"classify": handler}).run_once()

    asyncio.run(go())
    assert seen == ["worker:classify"]
