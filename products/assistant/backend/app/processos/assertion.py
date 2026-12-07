"""Hop 2 of the BFF -> SW call: the signed user assertion (contract § 2.2, anti confused-deputy).

Compact JWS, ``alg=EdDSA`` (Ed25519), ``kid`` header. All claims required; ``exp - iat <= 60 s``; ``jti`` single-use;
``req`` = hex ``sha256(METHOD "\\n" path-with-query "\\n" sha256(body))`` binds the assertion to ONE request, where
``path-with-query`` is the exact request target the BFF sends to SW (``/api/assistant/processos/...?...``).
``aal`` is informational only: SW never trusts it for step-up (the user's own JWT is forwarded for that, § 2.4).
"""
from __future__ import annotations

import hashlib
import time
import uuid
from dataclasses import dataclass

import jwt

ISSUER = "assistant-bff"
AUDIENCE = "social-wiring"
TTL_SECONDS = 30  # the contract caps it at 60


def request_digest(method: str, path_with_query: str, body: bytes) -> str:
    body_hash = hashlib.sha256(body or b"").hexdigest()
    return hashlib.sha256(f"{method.upper()}\n{path_with_query}\n{body_hash}".encode()).hexdigest()


@dataclass(frozen=True)
class AssertionSigner:
    private_key_pem: str
    kid: str

    def sign(self, *, user_id: str, org_id: str, method: str, path_with_query: str, body: bytes, aal: int = 1,
             now: float | None = None) -> str:
        iat = int(now if now is not None else time.time())
        claims = {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "sub": str(user_id),
            "org": str(org_id),
            "iat": iat,
            "exp": iat + TTL_SECONDS,
            "jti": str(uuid.uuid4()),
            "req": request_digest(method, path_with_query, body),
            "aal": 2 if aal == 2 else 1,
        }
        pem = self.private_key_pem.replace("\\n", "\n")
        return jwt.encode(claims, pem, algorithm="EdDSA", headers={"kid": self.kid})
