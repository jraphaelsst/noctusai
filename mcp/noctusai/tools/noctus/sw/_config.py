"""The ONE place the ``noctus.sw.*`` tools read their product URL + credential (env, repo-root ``.env``).

Credential precedence (a tool on a PLATFORM-tier route passes ``servico=True``):
  1. ``NOCTUS_SW_SERVICE_KEY`` — a platform service key (``noc_…``, scope ``platform:admin``, issuer ``noctus-platform``):
     long-lived, revocable, rotatable, works unattended. Issued by the operator with ``noctus.dev.platform_service_key``.
     Accepted by the platform-tier routes that opted in (``require_platform_admin_or_service``: the Vista videos import,
     the Estruturas load). An org-admin route answers 403 to it, so a tool on one (``servico=False``) never sends it.
  2. ``NOCTUS_SW_TOKEN`` — the fallback: a person's Supabase session access token (expires in ~1 h).

``NOCTUS_SW_URL`` must be https (http only to a loopback host): the credential travels in every request. The secret is never
logged or returned. KB § PATTERNS/security/access-tiers.md (row 6b).
"""
from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlsplit

SERVICE_KEY_ENV = "NOCTUS_SW_SERVICE_KEY"
SESSION_TOKEN_ENV = "NOCTUS_SW_TOKEN"
URL_ENV = "NOCTUS_SW_URL"
_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1"})


def _error(codigo: str, mensagem: str) -> dict[str, Any]:
    return {"error": {"codigo": codigo, "mensagem": mensagem}}


def url_segura(url: str) -> bool:
    """``https`` only (``http`` only to loopback), a host, no userinfo (security review F8)."""
    try:
        partes = urlsplit(url)
        host = (partes.hostname or "").lower()
        sem_userinfo = partes.netloc.lower() == (f"{host}:{partes.port}" if partes.port else host)
    except ValueError:
        return False
    if not host or not sem_userinfo:
        return False
    return partes.scheme == "https" or (partes.scheme == "http" and host in _LOOPBACK)


def credencial(servico: bool = True) -> tuple[str, str]:
    """``(secret, source_env)`` — the service key when ``servico`` and set, else the session token; ``("", "")`` when none is."""
    chave = os.environ.get(SERVICE_KEY_ENV, "").strip() if servico else ""
    if chave:
        return chave, SERVICE_KEY_ENV
    token = os.environ.get(SESSION_TOKEN_ENV, "").strip()
    return (token, SESSION_TOKEN_ENV) if token else ("", "")


def sw_config(quem: str = "admin da org", *, servico: bool = False) -> tuple[str, str] | dict[str, Any]:
    """``(base_url, bearer)`` or a structured ``{"error": …}``. ``quem`` names who the session token must belong to;
    ``servico=True`` (platform-tier routes only) prefers ``NOCTUS_SW_SERVICE_KEY``."""
    url = os.environ.get(URL_ENV, "").strip().rstrip("/")
    segredo, _fonte = credencial(servico)
    if not url or not segredo:
        precisa = (f"{SERVICE_KEY_ENV} (chave de serviço da plataforma; ou, na falta dela, {SESSION_TOKEN_ENV} = token de sessão "
                   f"de um {quem})") if servico else f"{SESSION_TOKEN_ENV} (token de sessão de um {quem})"
        return _error("nao_configurado", f"{URL_ENV} e {precisa} precisam estar no .env da raiz.")
    if not url_segura(url):
        return _error("url_insegura", f"{URL_ENV} precisa ser https (http só para localhost): a credencial viaja nessa chamada.")
    return url, segredo


__all__ = ["SERVICE_KEY_ENV", "SESSION_TOKEN_ENV", "URL_ENV", "credencial", "sw_config", "url_segura"]
