"""Agenda fixtures: the contract-fake repo, the Fake NotificationScheduler, a controllable clock."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.modules.agenda.lembretes import FakeNotificationScheduler
from app.modules.agenda.repo import MemoriaAgendaRepo
from app.modules.agenda.service import AgendaService, Ator
from tests.modules.agenda.dados import JOAO, MARIA

class Relogio:
    def __init__(self, agora: datetime) -> None:
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora


@pytest.fixture
def relogio() -> Relogio:
    return Relogio(datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc))


@pytest.fixture
def repo() -> MemoriaAgendaRepo:
    return MemoriaAgendaRepo()


@pytest.fixture
def sched() -> FakeNotificationScheduler:
    return FakeNotificationScheduler()


@pytest.fixture
def svc(repo, sched, relogio) -> AgendaService:
    return AgendaService(repo, sched, relogio=relogio)


@pytest.fixture
def joao() -> Ator:
    return Ator("usuario", JOAO)


@pytest.fixture
def maria() -> Ator:
    return Ator("usuario", MARIA)
