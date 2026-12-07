"""Hop 2 of the BFF door: the signed USER ASSERTION (contract § 2.2) -- anti confused-deputy.

`X-Noctus-User-Assertion` is a compact JWS (`alg=EdDSA`, Ed25519, `kid` header) the assistant BFF signs and SW verifies with the
public key registered for that `kid` (two live kids = a rotation). Claims, all required: `iss="assistant-bff"`, `aud="social-wiring"`,
`sub` (the user), `org` (must equal the platform token's org), `iat`/`exp` (`exp - iat <= 60 s`, 5 s skew), `jti` (single use inside
its TTL), `req` = hex sha256 of `METHOD "\\n" path-with-query "\\n" sha256(body)` -- the assertion is bound to ONE request, so a
leaked one cannot be replayed on another route or body. `aal` is informational: step-up is proven by the forwarded user JWT (§ 2.4),
never by this claim. The BFF NEVER sends a role -- SW resolves it itself from the trusted rows.

NOC-REMEDIATE[assertion-replay-redis]: the single-use `jti` memory is per process (a bounded dict); with more than one SW worker the
window is per worker. Move it to the redis seam (`noctusai_lib.integrations.redis`) before scaling out -- 2026-12-19.
"""
from __future__ import annotations

import base64
import hashlib
import json
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

import jwt
from jwt import InvalidTokenError
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key

from .errors import DomainError

ISSUER = "assistant-bff"
AUDIENCE = "social-wiring"
MAX_TTL_S = 60
SKEW_S = 5


@dataclass(frozen=True)
class Assertion:
    user_id: str
    org_id: str
    aal: int
    jti: str


def request_hash(method: str, path_with_query: str, body: bytes) -> str:
    """The `req` claim: binds an assertion to exactly one request."""
    return hashlib.sha256(f"{method.upper()}\n{path_with_query}\n{hashlib.sha256(body).hexdigest()}".encode()).hexdigest()


def parse_keys(raw: str) -> dict[str, Ed25519PublicKey]:
    """`{"kid": "<PEM or base64 raw 32-byte Ed25519 public key>"}` as JSON (the product setting)."""
    if not raw or not raw.strip():
        return {}
    out: dict[str, Ed25519PublicKey] = {}
    for kid, value in json.loads(raw).items():
        text = str(value).strip()
        if text.startswith("-----BEGIN"):
            key = load_pem_public_key(text.encode())
            if not isinstance(key, Ed25519PublicKey):
                raise ValueError(f"key {kid!r} is not an Ed25519 public key")
            out[kid] = key
        else:
            out[kid] = Ed25519PublicKey.from_public_bytes(base64.b64decode(text))
    return out


class ReplayGuard:
    """Single-use `jti` memory with a TTL (bounded: expired entries are dropped on every check).

    NOC-REMEDIATE[jti-redis-seam]: the memory is per PROCESS. SW runs ONE uvicorn worker (backend/Dockerfile CMD has no --workers, no
    WEB_CONCURRENCY), so it is exact today; the day a second worker/replica exists it moves to the Redis seam
    (`noctusai_lib.integrations.redis`, SET NX EX) -- 2026-12-19. The assertion's 60 s lifetime + `req` binding bound the damage meanwhile.
    """

    def __init__(self, clock: Callable[[], float] = time.time, cap: int = 50_000) -> None:
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()
        self._clock, self._cap = clock, cap

    def first_use(self, jti: str, ttl_s: float) -> bool:
        now = self._clock()
        with self._lock:
            if len(self._seen) > self._cap // 2:
                self._seen = {k: v for k, v in self._seen.items() if v > now}
            if len(self._seen) >= self._cap:
                raise DomainError(503, "servico_indisponivel")   # fail closed, never forget a jti under pressure
            if self._seen.get(jti, 0) > now:
                return False
            self._seen[jti] = now + ttl_s + 2 * SKEW_S
            return True


class AssertionVerifier:
    def __init__(self, keys: Mapping[str, Ed25519PublicKey], replay: Optional[ReplayGuard] = None, clock: Callable[[], float] = time.time) -> None:
        self.keys, self.replay, self.clock = dict(keys), replay or ReplayGuard(clock), clock

    def verify(self, token: Optional[str], *, method: str, path_with_query: str, body: bytes, org_id: str) -> Assertion:
        if not token or not token.strip():
            raise DomainError(401, "assertion_ausente")
        try:
            kid = jwt.get_unverified_header(token).get("kid")
            key = self.keys.get(kid) if kid else None
            if key is None:
                raise InvalidTokenError("unknown kid")
            claims: dict[str, Any] = jwt.decode(
                token, key, algorithms=["EdDSA"], audience=AUDIENCE, issuer=ISSUER, leeway=SKEW_S,
                options={"require": ["exp", "iat", "sub", "aud", "iss", "jti", "org", "req"]})
        except jwt.ExpiredSignatureError:
            raise DomainError(401, "assertion_expirada") from None
        except InvalidTokenError:
            raise DomainError(401, "assertion_invalida") from None
        except (ValueError, TypeError):
            raise DomainError(401, "assertion_invalida") from None
        if int(claims["exp"]) - int(claims["iat"]) > MAX_TTL_S:
            raise DomainError(401, "assertion_invalida")
        if str(claims["org"]) != str(org_id):
            # A VALID signature for another org than the one this platform token serves: the BFF is fine, the org simply does not use
            # this module (the token serves ONE org). 403 with its own code so the screen can say so, never a generic 401/503.
            raise DomainError(403, "org_sem_processos")
        if claims["req"] != request_hash(method, path_with_query, body):
            raise DomainError(401, "assertion_invalida")
        ttl = max(0.0, float(claims["exp"]) - self.clock())
        if not self.replay.first_use(str(claims["jti"]), ttl):
            raise DomainError(401, "assertion_replay")
        return Assertion(str(claims["sub"]), str(claims["org"]), int(claims.get("aal") or 1), str(claims["jti"]))
