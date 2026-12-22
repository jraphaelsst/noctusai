"""`ClientSealer` -- what a client writes is stored encrypted under a key of her own.

One vault (cofre) per client, made on her first sealed text. A token opens only on the row and column it was written for,
so a ciphertext copied into another client's row is unreadable, and shredding the vault makes everything she ever wrote
unreadable at once, backups included. Without the master keys every call is refused
(503 `CIFRA_INDISPONIVEL`): there is no plaintext fallback.
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Optional

from noctusai_lib.security.field_crypto import CampoCtx, ChavesIndisponiveis, FieldCrypto
from noctusai_lib.security.field_crypto.contexto import decodificar

from .errors import cifra_indisponivel

logger = logging.getLogger(__name__)
_TITULAR = "client"
#: why a text is opened: shown to the client who wrote it, or to the staff who answer her
FINALIDADE = "atendimento"


class ClientSealer:
    """`crypto_factory`: called per use, so the app boots (and serves everything else) when the keys are missing.
    `key_store`: where the vaults are listed; given, `has_vault` needs no master key (default: the engine's own store)."""

    def __init__(self, crypto_factory: Callable[[], FieldCrypto], schema: str, *, key_store: Optional[Callable[[], Any]] = None) -> None:
        self._make = crypto_factory
        self._key_store = key_store or (lambda: self._crypto().store)
        self._schema = schema

    def _crypto(self) -> FieldCrypto:
        try:
            return self._make()
        except ChavesIndisponiveis as exc:
            logger.exception("client_portal: field_crypto keys unavailable")
            raise cifra_indisponivel() from exc

    @staticmethod
    def _live_vault(store: Any, org_id: str, client_id: str) -> Optional[str]:
        for cofre_id in store.cofres_do_titular(org_id, _TITULAR, client_id):
            cofre = store.cofre(cofre_id)
            if cofre is not None and cofre.fragmentado_em is None:
                return cofre_id
        return None

    def has_vault(self, org_id: str, client_id: str) -> bool:
        """She has a key that was not shredded: something she wrote may still be readable somewhere."""
        return self._live_vault(self._key_store(), org_id, client_id) is not None

    def _vault(self, crypto: FieldCrypto, org_id: str, client_id: str) -> str:
        found = self._live_vault(crypto.store, org_id, client_id)
        if found is not None:
            return found
        # Two first texts at the same instant may make two vaults: both are hers, and each token names its own.
        return crypto.criar_cofre(org_id, "pessoa", titulares=[(_TITULAR, client_id)]).id

    def seal(self, org_id: str, client_id: str, table: str, row_id: str, values: dict[str, Optional[str]]) -> dict[str, Optional[str]]:
        """`{column: token}` for the texts of one row (None stays None)."""
        if all(v is None for v in values.values()):
            return dict(values)
        crypto = self._crypto()
        vault = self._vault(crypto, org_id, client_id)
        return {c: crypto.selar(v, CampoCtx(org_id, f"{self._schema}.{table}.{c}", row_id, vault)) for c, v in values.items()}

    def open(self, org_id: str, table: str, row_id: str, column: str, token: Optional[str]) -> Optional[str]:
        if token is None:
            return None
        vault, _blob = decodificar(token)
        return self._crypto().abrir(token, CampoCtx(org_id, f"{self._schema}.{table}.{column}", row_id, vault), FINALIDADE)

    def shred(self, org_id: str, client_id: str, reason: str) -> None:
        crypto = self._crypto()
        for cofre_id in crypto.store.cofres_do_titular(org_id, _TITULAR, client_id):
            crypto.fragmentar(cofre_id, reason)


__all__ = ["ClientSealer", "FINALIDADE"]
