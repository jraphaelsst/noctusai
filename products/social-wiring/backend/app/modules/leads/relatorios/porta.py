"""What every route of the assistant leads door shares: the org of the caller, who may use it, and the flat `{detail, code, campo}` errors."""
from __future__ import annotations

from typing import Any, Callable
from uuid import UUID

from noctusai_lib.primitives.exceptions import AppException, ConflictError, NotFoundError, ValidationError_

from app.modules.pre_venda.domain import Caller
from app.modules.pre_venda.errors import erro as DomainError


def org_de(caller: Caller) -> UUID:
    return UUID(str(caller.org_id))


def so_equipe(caller: Caller) -> None:
    """The team of the module (owner, admin, coordination, management). The door answers any member of the org, and these routes carry the
    name and phone of EVERY lead: a member with no role is refused, the same people the cases board lets see everything."""
    if not caller.ve_tudo:
        raise DomainError(403, "papel_insuficiente")


def so_dono(caller: Caller) -> None:
    if not caller.is_dono:
        raise DomainError(403, "papel_insuficiente")


def plano(fn: Callable[..., Any], *args: Any, **kw: Any) -> Any:
    """Run a service call; a refusal becomes the BFF's flat error with the field it is about (never the web door's `{error: {...}}`)."""
    try:
        return fn(*args, **kw)
    except ValidationError_ as exc:
        raise DomainError(422, "campo_invalido", exc.message, campo=(exc.details or {}).get("field")) from None
    except ConflictError as exc:
        raise DomainError(409, "ja_existe", exc.message) from None
    except NotFoundError:
        raise DomainError(404, "nao_encontrado", "Não encontrado.") from None
    except AppException as exc:
        if exc.code != "IMOVEL_DESCONHECIDO":
            raise
        raise DomainError(422, "imovel_nao_encontrado", exc.message, campo="codigo_imovel") from None


__all__ = ["DomainError", "org_de", "so_equipe", "so_dono", "plano"]
