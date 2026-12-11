"""The callback client of Bia's read tools: ``POST {ferramentas_url}/{nome}`` to the assistant BFF (CONTRACT §4.1-§4.3).

Bia NEVER calls social-wiring: this is the only door to process data, and the BFF decides what the capability may read.
Seed IO shape: ``Protocol`` + ``Fake`` + ``Real`` + factory. The capability is passed per call and kept out of every
log / error message. The BFF-supplied ``ferramentas_url`` is checked against a host allowlist (https only) before any
request leaves: a URL the BFF could be tricked into naming must not become an SSRF."""
from __future__ import annotations

import logging
from typing import Any, Callable, Protocol
from urllib.parse import urlsplit

import httpx

__all__ = [
    "ClienteFerramentas", "FakeClienteFerramentas", "FerramentaFalhou", "HttpClienteFerramentas", "validar_url_ferramentas",
]

logger = logging.getLogger(__name__)
TIMEOUT_S = 20.0


class FerramentaFalhou(RuntimeError):
    """The read failed. ``codigo`` is the BFF's machine code (never prose, never the capability)."""

    def __init__(self, codigo: str, status: int | None = None) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.status = status


def validar_url_ferramentas(url: str, hosts: str) -> str:
    """The URL when it is https (loopback http allowed when the host is allowlisted), has no userinfo and its host is allowlisted."""
    permitidos = {h.strip().lower() for h in (hosts or "").split(",") if h.strip()}
    try:
        p = urlsplit(url)
    except ValueError as exc:
        raise FerramentaFalhou("url_invalida") from exc
    host = (p.hostname or "").lower()
    if p.username or p.password or not host or host not in permitidos:
        raise FerramentaFalhou("url_nao_permitida")
    if p.scheme != "https" and not (p.scheme == "http" and host in ("localhost", "127.0.0.1")):
        raise FerramentaFalhou("url_nao_permitida")
    return url.rstrip("/")


class ClienteFerramentas(Protocol):
    async def chamar(self, *, url: str, nome: str, args: dict[str, Any], capability: str) -> dict[str, Any]:
        """The BFF's ``{ok, origem_dados, truncado, avisos, dados}``. Raises :class:`FerramentaFalhou`."""
        ...


class FakeClienteFerramentas:
    def __init__(self, respostas: dict[str, Any] | None = None) -> None:
        #: ``nome -> dict`` (or ``Callable[[args], dict]`` / an Exception to raise)
        self.respostas: dict[str, Any] = dict(respostas or {})
        self.chamadas: list[dict[str, Any]] = []

    async def chamar(self, *, url: str, nome: str, args: dict[str, Any], capability: str) -> dict[str, Any]:
        self.chamadas.append({"url": url, "nome": nome, "args": dict(args), "capability": capability})
        r = self.respostas.get(nome, {"ok": True, "origem_dados": "sw", "truncado": False, "avisos": [], "dados": {}})
        if isinstance(r, Exception):
            raise r
        return r(args) if isinstance(r, Callable) else r  # type: ignore[arg-type]


class HttpClienteFerramentas:
    def __init__(self, hosts: str, *, client: httpx.AsyncClient | None = None) -> None:
        self._hosts = hosts
        self._client = client

    async def chamar(self, *, url: str, nome: str, args: dict[str, Any], capability: str) -> dict[str, Any]:
        base = validar_url_ferramentas(url, self._hosts)
        client = self._client or httpx.AsyncClient(timeout=TIMEOUT_S)
        try:
            resp = await client.post(f"{base}/{nome}", json=args, headers={"Authorization": f"Bearer {capability}"})
        except httpx.HTTPError as exc:  # the message may carry the URL: only the class is logged
            logger.warning("agents.bia.ferramenta.transporte nome=%s erro=%s", nome, type(exc).__name__)
            raise FerramentaFalhou("sw_indisponivel") from exc
        finally:
            if self._client is None:
                await client.aclose()
        if resp.status_code == 200:
            try:
                corpo = resp.json()
            except ValueError as exc:
                raise FerramentaFalhou("resposta_invalida", 200) from exc
            if not isinstance(corpo, dict):
                raise FerramentaFalhou("resposta_invalida", 200)
            return corpo
        codigo = "ferramenta_falhou"
        try:
            corpo = resp.json()
            d = corpo.get("code") or (corpo.get("detail") or {}).get("code") if isinstance(corpo, dict) else None
            if isinstance(d, str) and len(d) <= 60:
                codigo = d
        except (ValueError, AttributeError):
            pass
        raise FerramentaFalhou(codigo, resp.status_code)


def get_cliente_ferramentas(settings: Any) -> ClienteFerramentas:
    return HttpClienteFerramentas(getattr(settings, "bia_ferramentas_hosts", "") or "")


