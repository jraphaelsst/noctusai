"""DI seams of the chaveiro: the repo, the blob storage of the signed termos, the product's public URL (the QR
on a label opens ``<url>/chaveiro/<referencia>``). Tests override these with `app.dependency_overrides`."""
from __future__ import annotations

from typing import Any

from fastapi import Depends, Request

from noctusai_lib.config.product_urls import resolve_product_url
from noctusai_lib.integrations.storage import StorageBackend

from app.modules.chaveiro.repo import ChaveiroRepo, SupabaseChaveiroRepo
from app.modules.imovel_hub.deps import BUCKET, get_imovel_hub_client, get_storage_backend

#: the signed termos live with the other private imóvel documents (bucket is private: download goes through the API)
TERMO_BUCKET = BUCKET


def get_chaveiro_repo(client: Any = Depends(get_imovel_hub_client)) -> ChaveiroRepo:
    return SupabaseChaveiroRepo(client)


def get_chaveiro_storage() -> StorageBackend:
    return get_storage_backend()


def get_url_publica(request: Request) -> str:
    """The product's public origin. One container serves the API AND the SPA (house container model), so when no
    PRODUCT_URL_* is configured the request's own forwarded origin IS the frontend's -- never a guessed host."""
    try:
        return resolve_product_url("social-wiring")
    except ValueError:
        proto = request.headers.get("x-forwarded-proto") or request.url.scheme
        host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
        return f"{proto}://{host}"
