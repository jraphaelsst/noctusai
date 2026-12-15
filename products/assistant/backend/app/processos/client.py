"""The SW client behind a factory: Real (httpx, two-hop auth) and Fake (tests / local dev without SW).

``SwClient.call`` is the only seam the router uses; it returns the SW status, JSON body and the few response headers the
browser needs (idempotency replay, retry-after). SW's own 401 means OUR credentials are wrong -- the router turns it into
a 502 so the user's session is never dropped by a server-side misconfiguration.
"""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx
from fastapi import HTTPException

from app.config import settings
from app.processos.assertion import AssertionSigner

SW_BASE_PATH = "/api/assistant/processos"
SW_PRE_VENDA_BASE_PATH = "/api/assistant/pre-venda"
SW_LEADS_BASE_PATH = "/api/assistant/leads"
PASS_HEADERS = ("idempotent-replayed", "retry-after")
FILE_HEADERS = ("content-disposition",)  # only on the answer of a file call


@dataclass
class SwResponse:
    status: int
    body: Any
    headers: dict[str, str] = field(default_factory=dict)
    content: bytes | None = None  # the raw file of a successful `arquivo` call; `body` is then None
    media_type: str | None = None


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
    arquivo: bool = False  # the answer is a file (the report export): its bytes, type and name are kept instead of parsed as JSON


class SwClient(Protocol):
    async def call(self, call: SwCall) -> SwResponse: ...


def target_of(call: SwCall) -> str:
    # the collection is `{base}/` (trailing slash: no 307 on SW), except leads, whose SW router registers it as the bare base
    path = call.base if call.base == SW_LEADS_BASE_PATH and not call.path else f"{call.base}/{call.path}"
    return f"{path}?{call.query}" if call.query else path


# SW's uvicorn closes an idle keep-alive connection after 5 s (its default); we drop ours first, so a socket the server is about to close is
# never reused. A deploy/restart or a proxy cut can still kill a pooled socket mid-flight: `call` retries exactly that, once (see `_retry_ok`).
KEEPALIVE_EXPIRY_S = 4.0
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
#: The request provably never reached SW (no connection was made): a repeat is always safe.
_NEVER_SENT = (httpx.ConnectError, httpx.ConnectTimeout)
#: The socket died around the request (a stale pooled connection answers like this): SW may or may not have run it.
_SOCKET_DIED = (httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError)


def _retry_ok(call: "SwCall", exc: Exception) -> bool:
    """Retry once only on a connection-level failure with no response, and only when the repeat cannot do a thing twice: a read, a request
    that never left, or a write carrying an Idempotency-Key (SW answers the repeat with the stored result)."""
    if isinstance(exc, _NEVER_SENT):
        return True
    if isinstance(exc, _SOCKET_DIED):
        return call.method.upper() in _SAFE_METHODS or bool(call.idempotency_key)
    return False


class HttpSwClient:
    def __init__(self, *, base_url: str, token: str, signer: AssertionSigner,
                 transport: httpx.AsyncBaseTransport | None = None, timeout: float = 20.0) -> None:
        self._base = base_url.rstrip("/")
        self._token = token
        self._signer = signer
        self._transport = transport
        self._timeout = timeout
        self._http: httpx.AsyncClient | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def _client(self) -> httpx.AsyncClient:
        """One pooled client per instance and per event loop (keep-alive to SW). A pool belongs to the loop that opened its sockets: under a
        different loop (a test client, a lifespan restart) the old pool is dropped and a fresh one is built, never reused."""
        loop = asyncio.get_running_loop()
        if self._http is None or self._loop is not loop:
            self._http = httpx.AsyncClient(timeout=self._timeout, transport=self._transport,
                                           limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=KEEPALIVE_EXPIRY_S))
            self._loop = loop
        return self._http

    async def aclose(self) -> None:
        """Close the pool (shutdown). Safe to call twice, and when the pool belongs to another loop (nothing to await there)."""
        http, loop, self._http, self._loop = self._http, self._loop, None, None
        if http is not None and loop is asyncio.get_running_loop():
            await http.aclose()

    def _request_parts(self, call: SwCall) -> tuple[str, dict[str, str]]:
        """The target and the headers of ONE attempt. Signed per attempt: the assertion's `jti` is single-use at SW, so a repeat needs its own."""
        target = target_of(call)
        assertion = self._signer.sign(
            user_id=call.user_id, org_id=call.org_id, method=call.method, path_with_query=target,
            body=call.body, aal=call.aal,
        )
        headers = {
            "Authorization": f"Bearer {self._token}",
            "X-Noctus-User-Assertion": assertion,
            "Accept": "*/*" if call.arquivo else "application/json",
        }
        if call.body:
            headers["Content-Type"] = call.content_type or "application/json"
        if call.idempotency_key:
            headers["Idempotency-Key"] = call.idempotency_key
        if call.user_jwt:
            headers["X-Noctus-User-Jwt"] = call.user_jwt
        return target, headers

    async def call(self, call: SwCall) -> SwResponse:
        resp: httpx.Response | None = None
        for attempt in (1, 2):
            target, headers = self._request_parts(call)
            try:
                resp = await self._client().request(call.method, f"{self._base}{target}", content=call.body or None, headers=headers)
                break
            except httpx.HTTPError as exc:
                if attempt == 1 and _retry_ok(call, exc):
                    continue
                raise HTTPException(status_code=503, detail={
                    "detail": "Serviço indisponível. Tente novamente.", "code": "servico_indisponivel"}) from None
        assert resp is not None
        if call.arquivo and resp.is_success:
            nome = {h: v for h, v in resp.headers.items() if h.lower() in FILE_HEADERS}
            return SwResponse(status=resp.status_code, body=None, headers=nome, content=resp.content, media_type=resp.headers.get("content-type"))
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


_CLIENTS: dict[tuple[str, str, str, str], HttpSwClient] = {}


def _http_client(base_url: str, token: str, private_key: str, kid: str) -> HttpSwClient:
    """The shared client for ONE credential set. Changed credentials (a rotated token or key) get a new client at once; the superseded one is
    dropped from the registry (its pool is closed at shutdown through `close_sw_clients`, or with its last request)."""
    key = (base_url, token, private_key, kid)
    c = _CLIENTS.get(key)
    if c is None:
        _CLIENTS.clear()                                  # one live credential set: a rotation never keeps the old one reachable
        c = _CLIENTS[key] = HttpSwClient(base_url=base_url, token=token, signer=AssertionSigner(private_key_pem=private_key, kid=kid))
    return c


async def close_sw_clients() -> None:
    """Shutdown hook: close the shared pool(s)."""
    clients = list(_CLIENTS.values())
    _CLIENTS.clear()
    for c in clients:
        await c.aclose()


def get_sw_client() -> SwClient:
    """FastAPI dependency: the Real client when every credential is configured, else a declared 503 (never a silent Fake).
    The client is built once per credential set, so its connection pool survives between requests."""
    s = settings
    if not (s.assistant_sw_base_url and s.assistant_sw_processos_token and s.assistant_sw_assertion_private_key
            and s.assistant_sw_assertion_kid):
        raise HTTPException(status_code=503, detail={
            "detail": "Processos de venda ainda não está configurado neste ambiente.", "code": "servico_indisponivel"})
    return _http_client(s.assistant_sw_base_url, s.assistant_sw_processos_token, s.assistant_sw_assertion_private_key,
                        s.assistant_sw_assertion_kid)
