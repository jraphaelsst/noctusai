"""Access-fronts HTTP bodies -- `StrictHttpModel` (`extra="forbid"`)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field

from noctusai_lib.api.schemas import StrictHttpModel

from .types import KEY_PATTERN, LABEL_MAX


class ProfileBody(StrictHttpModel):
    key: str = Field(pattern=KEY_PATTERN)
    label: str = Field(min_length=1, max_length=LABEL_MAX)


class GrantBody(StrictHttpModel):
    nivel: Literal["read", "write"]


class PrincipalBody(StrictHttpModel):
    profile_key: str = Field(pattern=KEY_PATTERN)


class FrontPatch(StrictHttpModel):
    label: Optional[str] = Field(None, min_length=1, max_length=LABEL_MAX)
    ativo: Optional[bool] = None


class ConfigBody(StrictHttpModel):
    modo: Literal["desligado", "observar", "aplicar"]


__all__ = ["ConfigBody", "FrontPatch", "GrantBody", "PrincipalBody", "ProfileBody"]
