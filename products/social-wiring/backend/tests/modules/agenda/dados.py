"""Shared agenda test data + lookups (imported by the tests and conftest)."""
from __future__ import annotations

from app.modules.agenda.service import AgendaService, Ator

ORG = "0f0e0d0c-0000-4000-8000-00000000a001"
OUTRA_ORG = "0f0e0d0c-0000-4000-8000-00000000a002"
JOAO = "11111111-1111-4111-8111-111111111111"
MARIA = "22222222-2222-4222-8222-222222222222"



def cal_org(svc: AgendaService, ator: Ator) -> dict:
    return next(c for c in svc.listar_calendarios(ORG, ator) if c["dono_tipo"] == "org" and c["padrao"])


def cal_pessoal(svc: AgendaService, ator: Ator) -> dict:
    return next(c for c in svc.listar_calendarios(ORG, ator) if c["dono_tipo"] == "usuario" and c["padrao"])


def lista_pessoal(svc: AgendaService, ator: Ator) -> dict:
    return next(x for x in svc.listar_listas(ORG, ator) if x["dono_tipo"] == "usuario" and x["padrao"])
