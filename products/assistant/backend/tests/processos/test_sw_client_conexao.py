"""The pooled SW client survives what a pool meets in production: SW closing a kept-alive socket between two calls (a deploy, a restart, an idle
cut), a rotated credential, a different event loop and the shutdown. Real sockets: a tiny HTTP/1.1 server that kills the reused connection."""
from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import HTTPException

from app.processos import client as mod
from app.processos.assertion import AssertionSigner
from app.processos.client import HttpSwClient, SwCall, close_sw_clients


def _pem() -> str:
    return Ed25519PrivateKey.generate().private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


class SwQueMorre:
    """HTTP/1.1 keep-alive server. A connection that already answered once is KILLED on its next request (the request is read, nothing is
    answered): exactly what a client sees when it writes into a socket the server has just closed. A fresh connection answers normally."""

    def __init__(self, *, kill_reused: bool = True) -> None:
        self.kill_reused = kill_reused
        self.conexoes = 0
        self.pedidos: list[dict[str, str]] = []          # headers of every request that reached the handler (answered or not)
        self.respondidos = 0
        self._server: asyncio.AbstractServer | None = None
        self.url = ""

    async def __aenter__(self) -> "SwQueMorre":
        self._server = await asyncio.start_server(self._conexao, "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{self._server.sockets[0].getsockname()[1]}"
        return self

    async def __aexit__(self, *a: object) -> None:
        self._server.close()
        await self._server.wait_closed()

    async def _conexao(self, r: asyncio.StreamReader, w: asyncio.StreamWriter) -> None:
        self.conexoes += 1
        servidos = 0
        try:
            while True:
                cab = await r.readuntil(b"\r\n\r\n")
                linhas = cab.decode().split("\r\n")
                h = {k.lower(): v for k, v in (l.split(": ", 1) for l in linhas[1:] if ": " in l)}
                h[":request"] = linhas[0]
                if n := int(h.get("content-length", "0")):
                    await r.readexactly(n)
                self.pedidos.append(h)
                if servidos and self.kill_reused:
                    w.transport.abort()                  # no response: the pooled socket was dead
                    return
                corpo = json.dumps({"data": {"ok": True}}).encode()
                w.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(corpo) + corpo)
                await w.drain()
                servidos += 1
                self.respondidos += 1
        except (asyncio.IncompleteReadError, ConnectionError):
            return
        finally:
            w.close()


def _sw(url: str) -> HttpSwClient:
    return HttpSwClient(base_url=url, token="noc_t", signer=AssertionSigner(_pem(), "k"), timeout=5.0)


def _get() -> SwCall:
    return SwCall(user_id="u", org_id="o", method="GET", path="catalogo")


def _post(chave: str | None) -> SwCall:
    return SwCall(user_id="u", org_id="o", method="POST", path="p1/comandos/x", body=b'{"expected_version":1}', idempotency_key=chave)


@pytest.mark.asyncio
async def test_a_get_survives_the_server_killing_the_reused_connection():
    async with SwQueMorre() as srv:
        sw = _sw(srv.url)
        assert (await sw.call(_get())).status == 200
        assert (await sw.call(_get())).status == 200          # reuses the pooled socket, which is dead: repeated once on a fresh one
        await sw.aclose()
    assert srv.conexoes == 2 and srv.respondidos == 2


@pytest.mark.asyncio
async def test_a_command_post_with_an_idempotency_key_survives_and_each_attempt_carries_its_own_assertion():
    async with SwQueMorre() as srv:
        sw = _sw(srv.url)
        assert (await sw.call(_post("k-1"))).status == 200
        assert (await sw.call(_post("k-2"))).status == 200
        await sw.aclose()
    segunda = [h for h in srv.pedidos if h.get("idempotency-key") == "k-2"]
    assert len(segunda) == 2                                       # the dead attempt and the repeat, same key
    assert segunda[0]["x-noctus-user-assertion"] != segunda[1]["x-noctus-user-assertion"]       # the jti is single-use at SW: re-signed


@pytest.mark.asyncio
async def test_a_post_without_an_idempotency_key_is_never_repeated_after_the_socket_died():
    async with SwQueMorre() as srv:
        sw = _sw(srv.url)
        assert (await sw.call(_post(None))).status == 200
        with pytest.raises(HTTPException) as exc:
            await sw.call(_post(None))
        await sw.aclose()
    assert exc.value.status_code == 503 and exc.value.detail["code"] == "servico_indisponivel"
    assert len(srv.pedidos) == 2                                   # the second reached SW once: nothing was sent again


@pytest.mark.asyncio
async def test_a_connection_that_cannot_be_made_is_repeated_once_even_for_a_post_without_a_key():
    """Nothing left the client, so repeating cannot do anything twice."""
    intentos: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        intentos.append(1)
        if len(intentos) == 1:
            raise httpx.ConnectError("refused")
        return httpx.Response(200, json={"data": {}})

    sw = HttpSwClient(base_url="http://sw", token="noc_t", signer=AssertionSigner(_pem(), "k"), transport=httpx.MockTransport(handler))
    assert (await sw.call(_post(None))).status == 200 and len(intentos) == 2


@pytest.mark.asyncio
async def test_a_read_timeout_is_not_repeated():
    intentos: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        intentos.append(1)
        raise httpx.ReadTimeout("slow")

    sw = HttpSwClient(base_url="http://sw", token="noc_t", signer=AssertionSigner(_pem(), "k"), transport=httpx.MockTransport(handler))
    with pytest.raises(HTTPException):
        await sw.call(_post("k-1"))
    assert len(intentos) == 1


def test_the_pool_expires_idle_sockets_before_sw_closes_them():
    from app.processos.client import KEEPALIVE_EXPIRY_S
    assert KEEPALIVE_EXPIRY_S < 5.0                                # uvicorn's default idle keep-alive timeout


def test_changed_credentials_get_a_new_client_and_the_old_one_is_not_kept_reachable():
    mod._CLIENTS.clear()
    pem = _pem()
    a = mod._http_client("http://sw", "noc_1", pem, "k1")
    assert mod._http_client("http://sw", "noc_1", pem, "k1") is a
    b = mod._http_client("http://sw", "noc_2", pem, "k1")           # rotated token
    assert b is not a and list(mod._CLIENTS.values()) == [b]
    mod._CLIENTS.clear()


def test_a_second_event_loop_gets_its_own_pool():
    """A test client or a lifespan restart runs the same client under another loop: the old pool (bound to a closed loop) is never reused."""
    sw = HttpSwClient(base_url="http://sw", token="noc_t", signer=AssertionSigner(_pem(), "k"),
                      transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"data": {}})))
    pools = []

    async def uma_chamada() -> None:
        assert (await sw.call(_get())).status == 200
        pools.append(sw._http)

    asyncio.run(uma_chamada())
    asyncio.run(uma_chamada())
    assert pools[0] is not pools[1]


@pytest.mark.asyncio
async def test_shutdown_closes_the_shared_pool_and_forgets_it():
    mod._CLIENTS.clear()
    sw = mod._http_client("http://sw", "noc_t", _pem(), "k1")
    sw._transport = httpx.MockTransport(lambda r: httpx.Response(200, json={"data": {}}))
    await sw.call(_get())
    pool = sw._http
    await close_sw_clients()
    assert pool.is_closed and sw._http is None and not mod._CLIENTS
    await close_sw_clients()                                       # twice is fine
