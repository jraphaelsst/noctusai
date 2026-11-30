"""The sensitive-column registry, as DATA.

Each product declares its sensitive columns in ``products/<slug>/backend/campos_sensiveis.json``::

    {"v": 1, "campos": [
        {"coluna": "social_wiring.pessoas.cpf_enc", "cofre": "pessoa", "indice_cego": "cpf",
         "finalidades": ["contrato", "certidao"]}
    ]}

The engine reads it to refuse sealing/opening an undeclared column and opening for an undeclared purpose; the
fitness keeper (a separate tooling slice) reads the same file through :func:`registro_de_produto` to check that a
registered column is only ever written through ``selar``.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional

from .contexto import validar_coluna
from .indice_cego import TIPOS_INDICE

TIPOS_COFRE = ("pessoa", "conversa", "documento")
#: Path of a product's registry, relative to ``products/<slug>/``.
CAMINHO_REGISTRO_PRODUTO = "backend/campos_sensiveis.json"


@dataclass(frozen=True)
class CampoSensivel:
    coluna: str
    cofre: str
    indice_cego: Optional[str] = None
    #: Empty = any non-empty purpose is accepted (still required at `abrir`).
    finalidades: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        validar_coluna(self.coluna)
        if self.cofre not in TIPOS_COFRE:
            raise ValueError(f"{self.coluna}: cofre must be one of {TIPOS_COFRE}")
        if self.indice_cego is not None and self.indice_cego not in TIPOS_INDICE:
            raise ValueError(f"{self.coluna}: indice_cego must be one of {TIPOS_INDICE}")

    @property
    def schema(self) -> str:
        return self.coluna.split(".")[0]

    @property
    def tabela(self) -> str:
        return self.coluna.split(".")[1]


class RegistroCampos:
    def __init__(self, campos: Iterable[CampoSensivel] = ()) -> None:
        self._campos: dict[str, CampoSensivel] = {}
        for c in campos:
            if c.coluna in self._campos:
                raise ValueError(f"column {c.coluna} registered twice")
            self._campos[c.coluna] = c

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RegistroCampos":
        if not isinstance(data, dict) or data.get("v") != 1 or not isinstance(data.get("campos"), list):
            raise ValueError("campos_sensiveis must be {'v': 1, 'campos': [...]}")
        return cls(
            CampoSensivel(
                coluna=str(row.get("coluna") or ""),
                cofre=str(row.get("cofre") or ""),
                indice_cego=row.get("indice_cego"),
                finalidades=tuple(str(f) for f in row.get("finalidades") or ()),
            )
            for row in data["campos"]
        )

    def campos(self) -> list[CampoSensivel]:
        return list(self._campos.values())

    def campo(self, coluna: str) -> Optional[CampoSensivel]:
        return self._campos.get(coluna)

    def por_tabela(self, schema: str, tabela: str) -> list[CampoSensivel]:
        return [c for c in self._campos.values() if c.schema == schema and c.tabela == tabela]

    def e_sensivel(self, coluna: str) -> bool:
        return coluna in self._campos


def carregar_registro(caminho: str | Path) -> RegistroCampos:
    return RegistroCampos.from_dict(json.loads(Path(caminho).read_text(encoding="utf-8")))


def registro_de_produto(raiz_produto: str | Path) -> Optional[RegistroCampos]:
    """The registry of one product (``None`` when it declares none) -- the keeper's entry point."""
    path = Path(raiz_produto) / CAMINHO_REGISTRO_PRODUTO
    return carregar_registro(path) if path.is_file() else None


__all__ = ["CAMINHO_REGISTRO_PRODUTO", "CampoSensivel", "RegistroCampos", "TIPOS_COFRE", "carregar_registro",
           "registro_de_produto"]
