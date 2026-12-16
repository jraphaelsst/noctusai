"""DI seams of the chaveiro: the repo, the blob storage of the signed termos, the product's public URL (the QR
on a label opens ``<url>/chaveiro/<referencia>``). Tests override these with `app.dependency_overrides`."""
from __future__ import annotations

import logging
from typing import Any, Callable

from fastapi import Depends

from noctusai_lib.config.product_urls import resolve_product_url
from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.integrations.storage import StorageBackend

from app.modules.chaveiro.repo import ChaveiroRepo, SupabaseChaveiroRepo
from app.modules.imovel_hub.deps import BUCKET, get_imovel_hub_client, get_storage_backend

logger = logging.getLogger(__name__)

#: the signed termos live with the other private imóvel documents (bucket is private: download goes through the API)
TERMO_BUCKET = BUCKET


def get_chaveiro_repo(client: Any = Depends(get_imovel_hub_client)) -> ChaveiroRepo:
    return SupabaseChaveiroRepo(client)


def get_chaveiro_storage() -> StorageBackend:
    return get_storage_backend()


def url_publica() -> str:
    """The product's public origin (the QR on a label opens ``<url>/chaveiro/<referencia>``). Unresolvable is a
    loud 409, never a guessed host: a label printed with a wrong URL would be wrong on paper, forever."""
    try:
        return resolve_product_url("social-wiring")
    except ValueError as exc:
        logger.error("chaveiro: social-wiring public URL unresolvable: %s", exc)
        raise AppException(
            "url_publica_indisponivel",
            "Não foi possível resolver a URL pública do social-wiring (PRODUCT_URL_SOCIAL_WIRING) "
            "para o QR das etiquetas. Fale com o suporte NoctusAI.",
            status_code=409,
        ) from exc


def get_url_publica() -> Callable[[], str]:
    """DI seam: the resolver itself (called inside the route, so a missing configuration is the route's 409, never
    a failure at dependency resolution)."""
    return url_publica
