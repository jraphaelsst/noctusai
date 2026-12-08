"""The SW client behind a factory: Real (httpx, two-hop auth) and Fake (tests / local dev without SW).

``SwClient.call`` is the only seam the router uses; it returns the SW status, JSON body and the few response headers the
browser needs (idempotency replay, retry-after). SW's own 401 means OUR credentials are wrong -- the router turns it into
a 502 so the user's session is never dropped by a server-side misconfiguration.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx
from fastapi import HTTPException

from app.config import settings
from app.processos.assertion import AssertionSigner

SW_BASE_PATH = "/api/assistant/processos"
SW_PRE_VENDA_BASE_PATH = "/api/assistant/pre-venda"
PASS_HEADERS = ("idempotent-replayed", "retry-after")


@dataclass
class SwResponse:
    status: int
    body: Any
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class SwCall:
    user_id: str
    org_id: str
    method: str
    path: str  # relative to SW_BASE_PATH, no leading slash ("" = the collection)
    query: str = ""
    body: bytes = b""
    idempotency_key: str | None = None
    user_jwt: str | None = None  # forwarded ONLY for AAL2 steps (§ 2.4); never stored or logged
    aal: int = 1
    base: str = SW_BASE_PATH  # which SW module: processos (default) or pre-venda; same two-hop door
    content_type: str | None = None  # only the raw file PUT (`documentos/{id}/conteudo`) carries one; everything else is JSON


class SwClient(Protocol):
    async def call(self, call: SwCall) -> SwResponse: ...


def target_of(call: SwCall) -> str:
    path = f"{call.base}/{call.path}"  # the collection is `{base}/` (trailing slash: no 307 on SW)
    return f"{path}?{call.query}" if call.query else path


class HttpSwClient:
    def __init__(self, *, base_url: str, token: str, signer: AssertionSigner,
                 transport: httpx.AsyncBaseTransport | None = None, timeout: float = 20.0) -> None:
        self._base = base_url.rstrip("/")
        self._token = token
        self._signer = signer
        self._transport = transport
        self._timeout = timeout

    async def call(self, call: SwCall) -> SwResponse:
        target = target_of(call)
        assertion = self._signer.sign(
            user_id=call.user_id, org_id=call.org_id, method=call.method, path_with_query=target,
            body=call.body, aal=call.aal,
        )
        headers = {
            "Authorization": f"Bearer {self._token}",
            "X-Noctus-User-Assertion": assertion,
            "Accept": "application/json",
        }
        if call.body:
            headers["Content-Type"] = call.content_type or "application/json"
        if call.idempotency_key:
            headers["Idempotency-Key"] = call.idempotency_key
        if call.user_jwt:
            headers["X-Noctus-User-Jwt"] = call.user_jwt
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as http:
                resp = await http.request(call.method, f"{self._base}{target}", content=call.body or None, headers=headers)
        except httpx.HTTPError:
            raise HTTPException(status_code=503, detail={
                "detail": "Serviço indisponível. Tente novamente.", "code": "servico_indisponivel"}) from None
        try:
            body: Any = resp.json() if resp.content else None
        except json.JSONDecodeError:
            body = None
        passed = {h: v for h, v in resp.headers.items() if h.lower() in PASS_HEADERS}
        return SwResponse(status=resp.status_code, body=body, headers=passed)


class FakeSwClient:
    """Records calls and answers from a script (``responses[(METHOD, path)]``) or a default 200 ``{"data": {}}``."""

    def __init__(self, responses: dict[tuple[str, str], SwResponse] | None = None) -> None:
        self.calls: list[SwCall] = []
        self.responses = responses or {}

    async def call(self, call: SwCall) -> SwResponse:
        self.calls.append(call)
        return self.responses.get((call.method.upper(), call.path), SwResponse(status=200, body={"data": {}}))


def get_sw_client() -> SwClient:
    """FastAPI dependency: the Real client when every credential is configured, else a declared 503 (never a silent Fake)."""
    s = settings
    if not (s.assistant_sw_base_url and s.assistant_sw_processos_token and s.assistant_sw_assertion_private_key
            and s.assistant_sw_assertion_kid):
        raise HTTPException(status_code=503, detail={
            "detail": "Processos de venda ainda não está configurado neste ambiente.", "code": "servico_indisponivel"})
    return HttpSwClient(
        base_url=s.assistant_sw_base_url,
        token=s.assistant_sw_processos_token,
        signer=AssertionSigner(private_key_pem=s.assistant_sw_assertion_private_key, kid=s.assistant_sw_assertion_kid),
    )
