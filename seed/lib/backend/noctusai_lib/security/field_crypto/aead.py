"""AES-256-GCM + HKDF-SHA256 primitives (the `cryptography` library -- no hand-rolled crypto).

Every ciphertext here is ``nonce(12) || ct || tag(16)`` with a random 96-bit nonce and a caller-supplied AAD.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .erros import AberturaFalhou

NONCE_BYTES = 12
KEY_BYTES = 32
WRAP_PREFIX = "wrap:v1:"


def nova_chave() -> bytes:
    """A fresh random 256-bit key (KEK / DEK)."""
    return os.urandom(KEY_BYTES)


def derivar(segredo: bytes, *, info: bytes, salt: bytes | None = None, tamanho: int = KEY_BYTES) -> bytes:
    """HKDF-SHA256: one secret, many independent purpose-bound keys (``info`` names the purpose)."""
    return HKDF(algorithm=hashes.SHA256(), length=tamanho, salt=salt, info=info).derive(segredo)


def cifrar(chave: bytes, dados: bytes, aad: bytes) -> bytes:
    nonce = os.urandom(NONCE_BYTES)
    return nonce + AESGCM(chave).encrypt(nonce, dados, aad)


def decifrar(chave: bytes, blob: bytes, aad: bytes) -> bytes:
    if len(blob) < NONCE_BYTES + 16:
        raise AberturaFalhou("ciphertext too short")
    try:
        return AESGCM(chave).decrypt(blob[:NONCE_BYTES], blob[NONCE_BYTES:], aad)
    except InvalidTag as exc:
        raise AberturaFalhou("authenticated decryption failed (key, ciphertext or AAD differs)") from exc


def b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def b64d(text: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except (ValueError, TypeError) as exc:
        raise AberturaFalhou("malformed base64") from exc


def embrulhar(chave_externa: bytes, chave_interna: bytes, aad: str) -> str:
    """Wrap a key under another one -> TEXT ``wrap:v1:<b64(nonce||ct||tag)>`` (TEXT, never bytea)."""
    return WRAP_PREFIX + b64e(cifrar(chave_externa, chave_interna, aad.encode("utf-8")))


def desembrulhar(chave_externa: bytes, embrulhada: str, aad: str) -> bytes:
    if not embrulhada or not embrulhada.startswith(WRAP_PREFIX):
        raise AberturaFalhou("not a wrapped key")
    return decifrar(chave_externa, b64d(embrulhada[len(WRAP_PREFIX):]), aad.encode("utf-8"))


def hmac_sha256(chave: bytes, dados: bytes) -> bytes:
    return hmac.new(chave, dados, hashlib.sha256).digest()


__all__ = [
    "KEY_BYTES",
    "b64d",
    "b64e",
    "cifrar",
    "decifrar",
    "derivar",
    "desembrulhar",
    "embrulhar",
    "hmac_sha256",
    "nova_chave",
]
