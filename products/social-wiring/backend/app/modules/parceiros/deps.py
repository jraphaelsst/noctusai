"""DI seam of the partner corretores: the repo (tests override it with `app.dependency_overrides`)."""
from __future__ import annotations

from typing import Any

from fastapi import Depends

from app.modules.imovel_hub.deps import get_imovel_hub_client
from app.modules.parceiros.repo import ParceirosRepo, SupabaseParceirosRepo


def get_parceiros_repo(client: Any = Depends(get_imovel_hub_client)) -> ParceirosRepo:
    return SupabaseParceirosRepo(client)
