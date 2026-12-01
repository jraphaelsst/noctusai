"""`CatalogoNotificacoes` -- a product's notification kinds as DATA, and their declaration on core's catalog.

Every tipo is also a KIND on core's owner catalog (`domain.notification_catalog`, the "Notificações" admin page): the owner's
global per-kind switch and the send ledger cover these notifications exactly like every other product "warn me". The core
key is the tipo with dots as underscores (`agenda.lembrete` -> `agenda_lembrete`). Audience: always `cliente` -- this organ
delivers to the org's own principals (members/staff), never to NoctusAI ops.
"""
from __future__ import annotations

from typing import Iterable, Mapping, Optional

from noctusai_lib.domain.notification_catalog import AUDIENCIA_CLIENTE, NotificationKind, declare_kinds

from .types import TipoNotificacao


class CatalogoNotificacoes:
    """The closed set of tipos a product's notifications agent may send. Lookup by tipo; declare once on core."""

    def __init__(self, product: str, tipos: Iterable[TipoNotificacao]) -> None:
        if not product:
            raise ValueError("CatalogoNotificacoes needs the product slug")
        self.product = product
        self._tipos: dict[str, TipoNotificacao] = {}
        cores: set[str] = set()
        for t in tipos:
            if t.tipo in self._tipos:
                raise ValueError(f"tipo {t.tipo!r} declared twice in {product}'s catalog")
            if t.core_kind in cores:
                raise ValueError(f"tipo {t.tipo!r} collides with another tipo on core's key {t.core_kind!r}")
            cores.add(t.core_kind)
            self._tipos[t.tipo] = t

    def get(self, tipo: str) -> Optional[TipoNotificacao]:
        return self._tipos.get(tipo)

    def __contains__(self, tipo: object) -> bool:
        return tipo in self._tipos

    def listar(self) -> list[TipoNotificacao]:
        return [self._tipos[k] for k in sorted(self._tipos)]

    def ativos_por_padrao(self) -> Mapping[str, bool]:
        return {k: t.ativo_padrao for k, t in self._tipos.items()}

    def declarar_no_core(self) -> None:
        """Declare every tipo as a kind on core's notification catalog (idempotent; content drift raises)."""
        declare_kinds(self.product, [
            NotificationKind(kind=t.core_kind, titulo=t.titulo, descricao=t.descricao, gatilho=t.gatilho,
                             canais=tuple(t.canais_permitidos), audiencia=AUDIENCIA_CLIENTE)
            for t in self.listar()
        ])


__all__ = ["CatalogoNotificacoes"]
