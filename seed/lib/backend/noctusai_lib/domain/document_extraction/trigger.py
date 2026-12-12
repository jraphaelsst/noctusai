"""The trigger contract: "a document was stored -> its extraction starts AFTER the response".

The upload is committed first and stamped `pendente`; the read (seconds to tens of seconds of vision) must never run inline,
or a successful upload would feel broken and be coupled to an LLM provider being reachable. The consumer calls
`disparar_apos_upload` once the row exists; whether the work rides a FastAPI `BackgroundTasks`, a queue or a test double is
the adapter's business (Protocol / Fake / Real / factory), and whatever it does the document is already `pendente`, so
the recovery sweep catches a trigger that never ran.

`deve_extrair(tipo)` is the product's own rule (`ExtratorRegistry.deve_extrair`): a type with no extractor is never enqueued.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Optional, Protocol

__all__ = [
    "BackgroundTasksEnqueuer",
    "Enqueuer",
    "FakeEnqueuer",
    "TrabalhoExtracao",
    "disparar_apos_upload",
    "make_enqueuer",
]


@dataclass(frozen=True)
class TrabalhoExtracao:
    """What to run: the coroutine function and its arguments (ids + collaborators, never document bytes)."""

    tipo_documento: str
    documento_id: str
    rodar: Callable[..., Awaitable[Any]]
    args: tuple = ()
    kwargs: dict = field(default_factory=dict)


class Enqueuer(Protocol):
    def enqueue(self, trabalho: TrabalhoExtracao) -> None: ...


class FakeEnqueuer:
    """Fake -- collects the jobs; `drenar()` runs them (a test decides when the background work happens)."""

    def __init__(self) -> None:
        self.trabalhos: list[TrabalhoExtracao] = []

    def enqueue(self, trabalho: TrabalhoExtracao) -> None:
        self.trabalhos.append(trabalho)

    async def drenar(self) -> list[Any]:
        feitos, self.trabalhos = self.trabalhos, []
        return [await t.rodar(*t.args, **t.kwargs) for t in feitos]


class BackgroundTasksEnqueuer:
    """Real -- a FastAPI `BackgroundTasks` (runs after the response is sent)."""

    def __init__(self, background: Any) -> None:
        self._background = background

    def enqueue(self, trabalho: TrabalhoExtracao) -> None:
        self._background.add_task(trabalho.rodar, *trabalho.args, **trabalho.kwargs)


def make_enqueuer(kind: str = "background", *, background: Optional[Any] = None) -> Enqueuer:
    if kind == "fake":
        return FakeEnqueuer()
    if kind == "background":
        if background is None:
            raise ValueError("make_enqueuer('background') needs `background`")
        return BackgroundTasksEnqueuer(background)
    raise ValueError(f"unknown enqueuer kind {kind!r}")


def disparar_apos_upload(
    enqueuer: Enqueuer,
    *,
    deve_extrair: Callable[[str], bool],
    tipo_documento: str,
    documento_id: Any,
    rodar: Callable[..., Awaitable[Any]],
    args: tuple = (),
    kwargs: Optional[dict] = None,
) -> bool:
    """Enqueue the extraction when the type has an extractor. Returns whether it was enqueued."""
    if not deve_extrair(tipo_documento):
        return False
    enqueuer.enqueue(
        TrabalhoExtracao(
            tipo_documento=tipo_documento, documento_id=str(documento_id), rodar=rodar, args=args, kwargs=dict(kwargs or {}),
        )
    )
    return True
