"""Shamir K-of-N shares of a master secret + the pluggable `ShareStore` locations that hold them.

Splitting uses pycryptodomex's ``Cryptodome.Protocol.SecretSharing.Shamir`` (the maintained pycryptodome under its own
namespace, never the dead pyCrypto ``Crypto`` package) (GF(2^128), 16-byte blocks) -- no hand-rolled
crypto. A secret (any ring secret, UTF-8, <= 254 bytes) is framed as ``len(1) || utf8 || zero pad`` to a multiple of
16 bytes and split block by block; share ``i`` is the concatenation of every block's share ``i``.

A share alone is useless; so is any K-1 of them (Shamir is information-theoretically hiding below the threshold).
Combining K-1 shares does NOT raise -- it yields garbage -- so every reconstruction is checked against the secret's
verifier (`chaves.verificador`, an HMAC of a constant under the secret).

Locations (`ShareStore`), each holding at most K-1 shares of any secret (enforced by `custodia.Custodia`):

* :class:`ArquivoShareStore` -- a directory of 0600 files (a host directory on VPS A, another on VPS B; a read-only
  docker-secret mount works with ``gravavel=False``);
* :class:`R2ShareStore` -- Cloudflare R2 / any S3-compatible bucket (a different provider than Supabase);
* :class:`ExportacaoManualShareStore` -- a one-shot export for the owner's password manager (write-only: the drill
  reports it as ``nao_verificavel``, never as present or missing);
* :class:`FakeShareStore` -- tests.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Protocol, runtime_checkable

from .aead import b64d, b64e
from .erros import CustodiaErro, RecuperacaoFalhou

logger = logging.getLogger(__name__)

BLOCO = 16
_PREFIXO = "noctus-share:v1:"
_SEG_RE = re.compile(r"^[A-Za-z0-9_-]+$")


@dataclass(frozen=True)
class Parte:
    """One share. ``repr`` never shows ``dados``."""

    papel: str
    versao: str
    k: int
    n: int
    indice: int
    verificador: str
    dados: bytes = field(repr=False)

    def serializar(self) -> str:
        return (f"{_PREFIXO}{self.papel}:{self.versao}:{self.k}:{self.n}:{self.indice}:{self.verificador}:"
                f"{b64e(self.dados)}")

    @classmethod
    def desserializar(cls, texto: str) -> "Parte":
        texto = texto.strip()
        if not texto.startswith(_PREFIXO):
            raise RecuperacaoFalhou("not a noctus share")
        partes = texto[len(_PREFIXO):].split(":")
        if len(partes) != 7:
            raise RecuperacaoFalhou("malformed noctus share")
        papel, versao, k, n, indice, verif, dados = partes
        try:
            return cls(papel=papel, versao=versao, k=int(k), n=int(n), indice=int(indice), verificador=verif,
                       dados=b64d(dados))
        except ValueError as exc:
            raise RecuperacaoFalhou("malformed noctus share") from exc


def _shamir():
    try:
        from Cryptodome.Protocol.SecretSharing import Shamir
    except ImportError as exc:  # pragma: no cover - pinned in pyproject
        raise CustodiaErro("pycryptodomex is required for MK escrow (Cryptodome.Protocol.SecretSharing)") from exc
    return Shamir


def _enquadrar(segredo: str) -> bytes:
    dados = segredo.encode("utf-8")
    if not dados or len(dados) > 254:
        raise CustodiaErro("escrowed secret must be 1..254 bytes")
    bruto = bytes([len(dados)]) + dados
    return bruto + b"\x00" * (-len(bruto) % BLOCO)


def _desenquadrar(bruto: bytes) -> Optional[str]:
    tamanho = bruto[0] if bruto else 0
    if not tamanho or tamanho + 1 > len(bruto) or any(bruto[tamanho + 1:]):
        return None
    try:
        return bruto[1:tamanho + 1].decode("utf-8")
    except UnicodeDecodeError:
        return None


def dividir(segredo: str, *, papel: str, versao: str, k: int, n: int, verificador: str) -> list[Parte]:
    shamir = _shamir()
    bruto = _enquadrar(segredo)
    blocos = [shamir.split(k, n, bruto[i:i + BLOCO]) for i in range(0, len(bruto), BLOCO)]
    out = []
    for pos in range(n):
        indice = blocos[0][pos][0]
        dados = b"".join(b[pos][1] for b in blocos)
        out.append(Parte(papel=papel, versao=versao, k=k, n=n, indice=indice, verificador=verificador, dados=dados))
    return out


def combinar(partes: list[Parte]) -> Optional[str]:
    """Combine exactly the given shares; ``None`` when the result is not a well-framed secret. The caller MUST still
    check the verifier (garbage can be well-framed)."""
    if not partes or len({len(p.dados) for p in partes}) != 1 or len(partes[0].dados) % BLOCO:
        return None
    shamir = _shamir()
    tamanho = len(partes[0].dados)
    bruto = b"".join(
        shamir.combine([(p.indice, p.dados[i:i + BLOCO]) for p in partes]) for i in range(0, tamanho, BLOCO)
    )
    return _desenquadrar(bruto)


# ── locations ─────────────────────────────────────────────────────────


@runtime_checkable
class ShareStore(Protocol):
    #: Unique location name (recorded in `cripto_custodia.locais`).
    nome: str
    #: Who operates the storage ("vps-a", "cloudflare-r2", ...). "supabase" is refused by the escrow policy.
    provedor: str
    #: Can the drill READ it back? (an owner export cannot).
    verificavel: bool
    gravavel: bool

    def gravar(self, parte: Parte) -> None: ...
    def ler(self, papel: str, versao: str) -> list[Parte]: ...
    def remover(self, papel: str, versao: str) -> int: ...


def _seg(valor: str, nome: str) -> str:
    if not _SEG_RE.match(valor or ""):
        raise CustodiaErro(f"{nome} must match {_SEG_RE.pattern}")
    return valor


class FakeShareStore:
    def __init__(self, nome: str, *, provedor: str = "fake", verificavel: bool = True) -> None:
        self.nome, self.provedor, self.verificavel, self.gravavel = nome, provedor, verificavel, True
        self.partes: dict[tuple[str, str, int], Parte] = {}

    def gravar(self, parte: Parte) -> None:
        self.partes[(parte.papel, parte.versao, parte.indice)] = parte

    def ler(self, papel: str, versao: str) -> list[Parte]:
        if not self.verificavel:
            return []
        return [p for (pa, v, _), p in sorted(self.partes.items()) if (pa, v) == (papel, versao)]

    def remover(self, papel: str, versao: str) -> int:
        alvo = [c for c in self.partes if c[:2] == (papel, versao)]
        for c in alvo:
            del self.partes[c]
        return len(alvo)


class ArquivoShareStore:
    """One 0600 file per share in ``diretorio`` (``<papel>-<versao>-<indice>.share``)."""

    def __init__(self, nome: str, diretorio: str | Path, *, provedor: str, gravavel: bool = True) -> None:
        self.nome, self.provedor, self.verificavel, self.gravavel = nome, provedor, True, gravavel
        self.diretorio = Path(diretorio)

    def _path(self, papel: str, versao: str, indice: int) -> Path:
        return self.diretorio / f"{_seg(papel, 'papel')}-{_seg(versao, 'versao')}-{int(indice)}.share"

    def gravar(self, parte: Parte) -> None:
        if not self.gravavel:
            raise CustodiaErro(f"share location {self.nome} is read-only")
        self.diretorio.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = self._path(parte.papel, parte.versao, parte.indice)
        tmp = path.with_suffix(f".tmp-{os.getpid()}")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(parte.serializar())
        os.replace(tmp, path)

    def ler(self, papel: str, versao: str) -> list[Parte]:
        if not self.diretorio.is_dir():
            return []
        out = []
        for path in sorted(self.diretorio.glob(f"{_seg(papel, 'papel')}-{_seg(versao, 'versao')}-*.share")):
            try:
                out.append(Parte.desserializar(path.read_text(encoding="utf-8")))
            except (OSError, RecuperacaoFalhou) as exc:
                logger.warning("field_crypto share unreadable location=%s file=%s: %s", self.nome, path.name, exc)
        return out

    def remover(self, papel: str, versao: str) -> int:
        if not self.gravavel or not self.diretorio.is_dir():
            return 0
        alvo = list(self.diretorio.glob(f"{_seg(papel, 'papel')}-{_seg(versao, 'versao')}-*.share"))
        for path in alvo:
            path.unlink()
        return len(alvo)


class R2ShareStore:
    """Shares as objects in an S3-compatible bucket (Cloudflare R2). ``client`` is a boto3-style S3 client
    (``put_object`` / ``get_object`` / ``list_objects_v2`` / ``delete_object``); build one with
    :func:`make_r2_share_store`."""

    def __init__(self, nome: str, *, client: Any, bucket: str, prefixo: str = "noctus-field-crypto",
                 provedor: str = "cloudflare-r2") -> None:
        self.nome, self.provedor, self.verificavel, self.gravavel = nome, provedor, True, True
        self._c, self._bucket, self._prefixo = client, bucket, prefixo.strip("/")

    def _key(self, papel: str, versao: str, indice: Optional[int] = None) -> str:
        base = f"{self._prefixo}/{_seg(papel, 'papel')}-{_seg(versao, 'versao')}-"
        return base if indice is None else f"{base}{int(indice)}.share"

    def gravar(self, parte: Parte) -> None:
        self._c.put_object(Bucket=self._bucket, Key=self._key(parte.papel, parte.versao, parte.indice),
                           Body=parte.serializar().encode("utf-8"))

    def _chaves(self, papel: str, versao: str) -> list[str]:
        resp = self._c.list_objects_v2(Bucket=self._bucket, Prefix=self._key(papel, versao))
        return sorted(o["Key"] for o in resp.get("Contents") or [] if o["Key"].endswith(".share"))

    def ler(self, papel: str, versao: str) -> list[Parte]:
        out = []
        for key in self._chaves(papel, versao):
            try:
                body = self._c.get_object(Bucket=self._bucket, Key=key)["Body"].read().decode("utf-8")
                out.append(Parte.desserializar(body))
            except RecuperacaoFalhou as exc:
                logger.warning("field_crypto share unreadable location=%s key=%s: %s", self.nome, key, exc)
        return out

    def remover(self, papel: str, versao: str) -> int:
        chaves = self._chaves(papel, versao)
        for key in chaves:
            self._c.delete_object(Bucket=self._bucket, Key=key)
        return len(chaves)


class ExportacaoManualShareStore:
    """Write-only export for the owner's password manager: each share lands as a 0600 text file in ``destino`` to be
    pasted into the manager and then deleted. The drill cannot read it back (``verificavel=False``)."""

    def __init__(self, nome: str, destino: str | Path, *, provedor: str = "gerenciador-de-senhas") -> None:
        self.nome, self.provedor, self.verificavel, self.gravavel = nome, provedor, False, True
        self._arquivo = ArquivoShareStore(nome, destino, provedor=provedor)

    def gravar(self, parte: Parte) -> None:
        self._arquivo.gravar(parte)

    def ler(self, papel: str, versao: str) -> list[Parte]:
        return []

    def remover(self, papel: str, versao: str) -> int:
        return self._arquivo.remover(papel, versao)


# ── config (devops) ───────────────────────────────────────────────────

#: Env names of the share locations (values provisioned by devops; never in git).
ENV_SHARE_DIR_A = "NOCTUS_FIELD_CRYPTO_SHARE_DIR_A"
ENV_SHARE_DIR_B = "NOCTUS_FIELD_CRYPTO_SHARE_DIR_B"
ENV_R2_ACCOUNT_ID = "NOCTUS_FIELD_CRYPTO_R2_ACCOUNT_ID"
ENV_R2_BUCKET = "NOCTUS_FIELD_CRYPTO_R2_BUCKET"
ENV_R2_ACCESS_KEY_ID = "NOCTUS_FIELD_CRYPTO_R2_ACCESS_KEY_ID"
ENV_R2_SECRET_ACCESS_KEY = "NOCTUS_FIELD_CRYPTO_R2_SECRET_ACCESS_KEY"
ENV_R2_PREFIX = "NOCTUS_FIELD_CRYPTO_R2_PREFIX"
ENV_OWNER_EXPORT_DIR = "NOCTUS_FIELD_CRYPTO_OWNER_EXPORT_DIR"
ENV_K = "NOCTUS_FIELD_CRYPTO_ESCROW_K"
ENV_N = "NOCTUS_FIELD_CRYPTO_ESCROW_N"


def make_r2_share_store(nome: str = "r2", *, account_id: str, bucket: str, access_key_id: str,
                        secret_access_key: str, prefixo: str = "noctus-field-crypto",
                        client: Any = None) -> R2ShareStore:
    if client is None:
        missing = [n for n, v in (("account_id", account_id), ("bucket", bucket), ("access_key_id", access_key_id),
                                  ("secret_access_key", secret_access_key)) if not v]
        if missing:
            raise CustodiaErro(f"R2 share store not configured: missing {', '.join(missing)}")
        try:
            import boto3  # optional: only the process that runs escrow needs it
        except ImportError as exc:
            raise CustodiaErro("boto3 is required for the R2 share store") from exc
        client = boto3.client("s3", endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
                              aws_access_key_id=access_key_id, aws_secret_access_key=secret_access_key,
                              region_name="auto")
    return R2ShareStore(nome, client=client, bucket=bucket, prefixo=prefixo)


def share_stores_do_ambiente(env: Optional[dict] = None) -> list[ShareStore]:
    """The locations configured in the environment (each absent one is simply not listed -- the escrow policy then
    refuses if fewer than needed remain, never a silent single-location escrow)."""
    e = env if env is not None else os.environ
    out: list[ShareStore] = []
    if e.get(ENV_SHARE_DIR_A):
        out.append(ArquivoShareStore("vps-a", e[ENV_SHARE_DIR_A], provedor="vps-a"))
    if e.get(ENV_SHARE_DIR_B):
        out.append(ArquivoShareStore("vps-b", e[ENV_SHARE_DIR_B], provedor="vps-b"))
    if e.get(ENV_R2_BUCKET):
        out.append(make_r2_share_store(
            "r2", account_id=e.get(ENV_R2_ACCOUNT_ID, ""), bucket=e[ENV_R2_BUCKET],
            access_key_id=e.get(ENV_R2_ACCESS_KEY_ID, ""), secret_access_key=e.get(ENV_R2_SECRET_ACCESS_KEY, ""),
            prefixo=e.get(ENV_R2_PREFIX) or "noctus-field-crypto",
        ))
    if e.get(ENV_OWNER_EXPORT_DIR):
        out.append(ExportacaoManualShareStore("proprietario", e[ENV_OWNER_EXPORT_DIR]))
    return out


__all__ = [
    "ArquivoShareStore",
    "ENV_K",
    "ENV_N",
    "ENV_OWNER_EXPORT_DIR",
    "ENV_R2_ACCESS_KEY_ID",
    "ENV_R2_ACCOUNT_ID",
    "ENV_R2_BUCKET",
    "ENV_R2_PREFIX",
    "ENV_R2_SECRET_ACCESS_KEY",
    "ENV_SHARE_DIR_A",
    "ENV_SHARE_DIR_B",
    "ExportacaoManualShareStore",
    "FakeShareStore",
    "Parte",
    "R2ShareStore",
    "ShareStore",
    "combinar",
    "dividir",
    "make_r2_share_store",
    "share_stores_do_ambiente",
]
