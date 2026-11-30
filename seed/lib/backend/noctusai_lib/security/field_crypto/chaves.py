"""Master-key material: two versioned rings (MK + blind-index root) read from a docker secret file.

The file lives OUTSIDE the database (a docker secret mounted only into the products that decrypt) and holds::

    {"v": 1, "mk": <KeyRing JSON>, "indice": <KeyRing JSON>}

Both rings reuse `noctusai_lib.security.key_ring` (``active_from`` / ``retire_at`` per key, the version id is the
key's display-safe :func:`~noctusai_lib.security.key_ring.fingerprint`):

* ``mk`` wraps every org KEK. The newest ACTIVE key wraps; every non-retired key unwraps (a staged rotation is
  readable before it signs, the old one until it retires) -- exactly the key_ring contract.
* ``indice`` is the root of the per-org blind-index HMAC keys. It is a SEPARATE ring on purpose: an MK rotation must
  never invalidate every blind index (they would all need a re-index); it rotates on its own schedule and
  :meth:`ChavesMestras.chaves_indice_aceitas` lets a lookup match both generations while a re-index runs.

Losing this file is NOT losing the keys: every secret is escrowed K-of-N (`custodia`).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from noctusai_lib.security.key_ring import KeyRing, RingKey, fingerprint, generate_ring_secret

from .aead import derivar, hmac_sha256
from .erros import ChavesIndisponiveis

#: Env var naming the docker secret file; default is the docker-secrets mount path.
ENV_ARQUIVO_CHAVES = "NOCTUS_FIELD_CRYPTO_KEYS_FILE"
#: The docker secret name devops provisions (mounted only into the decrypting products).
SEGREDO_DOCKER = "noctus_field_crypto_keys"
ARQUIVO_PADRAO = f"/run/secrets/{SEGREDO_DOCKER}"

PAPEIS = ("mk", "indice")
_INFO_MK = b"noctus.field_crypto/v1/mk-wrap"
_INFO_INDICE = b"noctus.field_crypto/v1/indice-cego|"
_VERIFICADOR_CONST = b"noctus.field_crypto/v1/verificador"


def verificador(segredo: str) -> str:
    """HMAC-SHA256 of a constant under the secret: proves a rebuilt secret is THE secret without revealing it."""
    return hmac_sha256(segredo.encode("utf-8"), _VERIFICADOR_CONST).hex()


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class ChavesMestras:
    """The two rings. ``repr`` never shows a secret."""

    def __init__(self, mk: KeyRing, indice: KeyRing) -> None:
        if not mk.keys:
            raise ChavesIndisponiveis("field_crypto keys file has no 'mk' key")
        if not indice.keys:
            raise ChavesIndisponiveis("field_crypto keys file has no 'indice' key")
        self._aneis = {"mk": mk, "indice": indice}

    def __repr__(self) -> str:
        return "ChavesMestras(" + ", ".join(
            f"{p}=[{', '.join(k.fingerprint for k in r.keys)}]" for p, r in self._aneis.items()
        ) + ")"

    # ── decode / encode ──────────────────────────────────────────────

    @classmethod
    def from_value(cls, value: str) -> "ChavesMestras":
        try:
            data = json.loads(value)
        except (TypeError, ValueError) as exc:
            raise ChavesIndisponiveis("field_crypto keys file is not JSON") from exc
        if not isinstance(data, dict) or data.get("v") != 1:
            raise ChavesIndisponiveis("field_crypto keys file must be {'v': 1, 'mk': ..., 'indice': ...}")
        try:
            return cls(KeyRing.from_value(json.dumps(data.get("mk") or {"keys": []})),
                       KeyRing.from_value(json.dumps(data.get("indice") or {"keys": []})))
        except ValueError as exc:
            raise ChavesIndisponiveis(f"field_crypto keys file is malformed: {exc}") from exc

    def to_value(self) -> str:
        return json.dumps({"v": 1, **{p: json.loads(r.to_value()) for p, r in self._aneis.items()}},
                          separators=(",", ":"))

    def anel(self, papel: str) -> KeyRing:
        return self._aneis[papel]

    # ── reads ────────────────────────────────────────────────────────

    def _ativa(self, papel: str, now: datetime) -> RingKey:
        key = self._aneis[papel].signing_key(now)
        if key is None:
            raise ChavesIndisponiveis(f"no active '{papel}' key at {now.isoformat()}")
        return key

    def _aceita(self, papel: str, versao: str, now: datetime) -> RingKey:
        for key in self._aneis[papel].keys:
            if key.fingerprint == versao and not key.is_retired(now):
                return key
        raise ChavesIndisponiveis(f"'{papel}' key version {versao} is unknown or retired")

    def mk_atual(self, now: datetime) -> tuple[str, bytes]:
        """``(mk_versao, wrapping key)`` of the newest active MK."""
        key = self._ativa("mk", now)
        return key.fingerprint, derivar(key.secret.encode("utf-8"), info=_INFO_MK)

    def mk(self, versao: str, now: datetime) -> bytes:
        """Wrapping key of MK ``versao`` (staged or active, never retired)."""
        return derivar(self._aceita("mk", versao, now).secret.encode("utf-8"), info=_INFO_MK)

    def _indice(self, key: RingKey, org_id: str, tipo: str) -> bytes:
        return derivar(key.secret.encode("utf-8"), salt=org_id.encode("utf-8"), info=_INFO_INDICE + tipo.encode())

    def chave_indice(self, org_id: str, tipo: str, now: datetime) -> bytes:
        """Per-(org, tipo) blind-index HMAC key, derived in memory, never stored."""
        return self._indice(self._ativa("indice", now), org_id, tipo)

    def chaves_indice_aceitas(self, org_id: str, tipo: str, now: datetime) -> list[bytes]:
        return [self._indice(k, org_id, tipo) for k in self._aneis["indice"].keys if not k.is_retired(now)]

    def segredo(self, papel: str, versao: str) -> str:
        """The raw secret of one ring key -- ONLY for escrow (custodia). Never log it."""
        for key in self._aneis[papel].keys:
            if key.fingerprint == versao:
                return key.secret
        raise ChavesIndisponiveis(f"'{papel}' key version {versao} is not in the keys file")

    def ativa_desde(self, papel: str, versao: str) -> datetime:
        for key in self._aneis[papel].keys:
            if key.fingerprint == versao:
                return key.active_from
        raise ChavesIndisponiveis(f"'{papel}' key version {versao} is not in the keys file")

    def versoes(self, papel: str, now: datetime) -> list[str]:
        return [k.fingerprint for k in self._aneis[papel].keys if not k.is_retired(now)]

    # ── transitions ──────────────────────────────────────────────────

    def com_rotacao(self, papel: str, novo_segredo: str, *, now: datetime, retire_after: timedelta,
                    activation_delay: timedelta = timedelta(0)) -> "ChavesMestras":
        """A new value with ``novo_segredo`` staged in ``papel`` (it wraps from ``now + activation_delay``; every
        reader accepts it at once) and the previous keys retiring ``retire_after`` after the switch (the window to
        re-wrap every KEK / re-index). Same contract as `KeyRing.rotate`."""
        aneis = dict(self._aneis)
        aneis[papel] = aneis[papel].rotate(novo_segredo, now=now, activation_delay=activation_delay,
                                           retire_after=retire_after)
        return ChavesMestras(aneis["mk"], aneis["indice"])


def gerar_arquivo_chaves(*, now: Optional[datetime] = None) -> str:
    """A fresh keys file (one 256-bit secret per ring). Devops writes it to the docker secret, then escrows it."""
    ts = now or _agora()
    rings = {p: KeyRing((RingKey(secret=generate_ring_secret(), active_from=ts),)) for p in PAPEIS}
    return ChavesMestras(rings["mk"], rings["indice"]).to_value()


def montar_arquivo_chaves(segredos: dict[str, list[tuple[str, datetime]]]) -> str:
    """Rebuild a keys file from recovered secrets: ``{papel: [(segredo, active_from), ...]}`` (newest active signs)."""
    rings = {p: KeyRing(tuple(RingKey(secret=s, active_from=ts) for s, ts in segredos.get(p, []))) for p in PAPEIS}
    return ChavesMestras(rings["mk"], rings["indice"]).to_value()


def carregar_chaves_mestras(caminho: Optional[str] = None, *, env: Optional[dict] = None) -> ChavesMestras:
    """Read the keys file: explicit path, else ``$NOCTUS_FIELD_CRYPTO_KEYS_FILE``, else the docker secret mount.
    Missing/unreadable -> :class:`ChavesIndisponiveis` (never a silent fallback to plaintext)."""
    path = caminho or (env if env is not None else os.environ).get(ENV_ARQUIVO_CHAVES) or ARQUIVO_PADRAO
    try:
        with open(path, encoding="utf-8") as fh:
            value = fh.read()
    except OSError as exc:
        raise ChavesIndisponiveis(f"field_crypto keys file unreadable at {path}: {exc.strerror}") from exc
    return ChavesMestras.from_value(value)


def gravar_arquivo_chaves(caminho: str, valor: str) -> None:
    """Atomic 0600 write of a keys file (tmp + rename) -- the rotation's local hand-off."""
    tmp = f"{caminho}.tmp-{os.getpid()}"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(valor)
    os.replace(tmp, caminho)


__all__ = [
    "ARQUIVO_PADRAO",
    "ChavesMestras",
    "ENV_ARQUIVO_CHAVES",
    "PAPEIS",
    "SEGREDO_DOCKER",
    "carregar_chaves_mestras",
    "fingerprint",
    "gerar_arquivo_chaves",
    "gravar_arquivo_chaves",
    "montar_arquivo_chaves",
    "verificador",
]
