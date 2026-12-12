"""The partner agencies of the sale screens: list them, and add one without leaving the proposal (`imovel_hub.parceiras_service`, migration 420).

Protocol + Fake + Real (house shape), the two-hop door of `imoveis_manuais`. A refusal raises `DomainError`. The Fake backs every test and applies
the same folded-name rule as the real function, so "Casa & Cia" and "CASA E CIA" are one partner in both.
"""
from __future__ import annotations

from uuid import uuid4

from typing import Any, Protocol

from noctusai_lib.primitives.exceptions import AppException

from .errors import DomainError


def recusa_do_servico(exc: AppException) -> DomainError:
    """A validation refusal of the hub services as the processos 422 (`campo_invalido` + `campos`, the shape the screens read); any other as is."""
    campo = (exc.details or {}).get("field") if getattr(exc, "code", "") == "VALIDATION_ERROR" else None
    if campo:
        return DomainError(422, "campo_invalido", exc.message, campos=[{"chave": campo, "mensagem": exc.message}])
    return DomainError(exc.status_code, exc.code, exc.message)


class Parceiras(Protocol):
    def listar(self, org_id: str) -> list[dict[str, Any]]:
        """`[{id, nome}]` by name."""

    def cadastrar(self, org_id: str, nome: Any, *, usuario_id: str) -> dict[str, Any]:
        """Registers (or finds, by folded name) a partner: `{id, nome, criada}`. Raises `DomainError(422, ...)` for an empty / over-long name."""


class FakeParceiras:
    def __init__(self) -> None:
        self.linhas: list[dict[str, Any]] = []          # {org_id, id, nome, nome_norm, criado_por}
        self.eventos: list[dict[str, Any]] = []         # {org_id, parceira_id, evento, por}

    def listar(self, org_id: str) -> list[dict[str, Any]]:
        return sorted(({"id": r["id"], "nome": r["nome"]} for r in self.linhas if r["org_id"] == org_id), key=lambda r: r["nome"])

    def cadastrar(self, org_id: str, nome: Any, *, usuario_id: str) -> dict[str, Any]:
        from app.modules.imovel_hub import parceiras_service as svc

        try:
            limpo = svc.validar_nome(nome)
        except AppException as exc:
            raise recusa_do_servico(exc) from None
        norm = svc.normalizar(limpo)
        achada = next((r for r in self.linhas if r["org_id"] == org_id and r["nome_norm"] == norm), None)
        if achada is not None:
            return {"id": achada["id"], "nome": achada["nome"], "criada": False}
        nova = {"org_id": org_id, "id": str(uuid4()), "nome": limpo, "nome_norm": norm, "criado_por": usuario_id}
        self.linhas.append(nova)
        self.eventos.append({"org_id": org_id, "parceira_id": nova["id"], "evento": "parceira_cadastrada", "por": usuario_id})
        return {"id": nova["id"], "nome": limpo, "criada": True}


class SupabaseParceiras:
    def __init__(self, client: Any) -> None:
        self.client = client

    def listar(self, org_id: str) -> list[dict[str, Any]]:
        from app.modules.imovel_hub import parceiras_service as svc

        return svc.listar(self.client, org_id)

    def cadastrar(self, org_id: str, nome: Any, *, usuario_id: str) -> dict[str, Any]:
        from app.modules.imovel_hub import parceiras_service as svc

        try:
            return svc.cadastrar(self.client, org_id, nome, usuario_id=usuario_id)
        except AppException as exc:
            raise recusa_do_servico(exc) from None
