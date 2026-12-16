"""``noctus.sw.imovel_video_youtube_reenviar`` — resend to Vista an imóvel's YouTube video that was set but never reached it.

  confirm=False (default)  POST /api/imoveis/videos-youtube/reenviar-vista {codigo, dry_run: true}   -> what WOULD happen; ZERO writes
  confirm=True             POST {codigo, dry_run: false} -> sends Vista's `VideoDestaque` (+ our dated ObsVenda line) once

The product decides per código by READING Vista (2026-12-16): ``ja_enviado`` only when Vista is in step with the whole contract
(``VideoDestaque`` = the link, it is the featured+shown entry of the ``Video`` relation, no other entry featured or shown);
otherwise ``enviaria`` (dry run, with ``resultado.diferencas`` = what is out of step) / ``enviado`` | ``falhou`` (the contract
re-applied: other links noted in ObsVenda once, hidden; the current one featured). When Vista cannot be read the history decides
and ``resultado.leitura_vista`` says why. Also ``sem_video`` | ``origem_vista``. ``org_id`` targets another org (default: the
credential's org).
Rules: products/social-wiring/backend/app/services/imovel_video_youtube_service.py (``reenviar_ao_vista``).

Config (env, repo-root ``.env``, read by ``tools.noctus.sw._config``): ``NOCTUS_SW_URL`` + ``NOCTUS_SW_SERVICE_KEY`` (platform
service key; pass ``org_id``) or ``NOCTUS_SW_TOKEN`` (a platform admin's session). Platform-tier route; never logged or returned.
"""
from __future__ import annotations

import uuid
from typing import Any

import httpx

from tools.noctus.dev._http import bounded_client
from tools.noctus.sw._config import sw_config

_PATH = "/api/imoveis/videos-youtube/reenviar-vista"


def _error(codigo: str, mensagem: str, **extra: Any) -> dict[str, Any]:
    return {"error": {"codigo": codigo, "mensagem": mensagem, **extra}}


def _uuid_valido(valor: str) -> bool:
    try:
        return str(uuid.UUID(valor)) == valor.lower()
    except ValueError:
        return False


def imovel_video_youtube_reenviar(
    codigo: str, confirm: bool = False, org_id: str = "", *, _transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    codigo = (codigo or "").strip()
    if not codigo:
        return _error("codigo_obrigatorio", "Informe o código do imóvel (ex.: ONE8048).")
    if org_id and not _uuid_valido(org_id):
        return _error("org_id_invalido", "org_id precisa ser um UUID.")
    cfg = sw_config("admin da plataforma", servico=True)
    if isinstance(cfg, dict):
        return cfg
    base, token = cfg
    corpo: dict[str, Any] = {"codigo": codigo, "dry_run": not confirm}
    if org_id:
        corpo["org_id"] = org_id
    try:
        with bounded_client(base_url=base, headers={"Authorization": f"Bearer {token}"}, transport=_transport, deadline_s=60.0,
                            why="resends an imóvel's YouTube video to Vista", call_site="sw.imovel_video_youtube_reenviar") as c:
            resp = c.post(_PATH, json=corpo)
    except httpx.HTTPError as exc:
        return _error("erro_de_rede", type(exc).__name__)  # never the request (it carries the bearer)
    try:
        dados = resp.json()
    except ValueError:
        dados = {}
    if resp.status_code >= 400:
        dados = dados if isinstance(dados, dict) else {}
        err = dados.get("error") if isinstance(dados.get("error"), dict) else {}
        detalhe = dados.get("detail") if isinstance(dados.get("detail"), str) else None
        return _error(str(err.get("code") or dados.get("code") or f"http_{resp.status_code}"),
                      str(err.get("message") or detalhe or "Falha na chamada ao social-wiring.")[:300], http_status=resp.status_code)
    resultado = dados.get("data") if isinstance(dados, dict) and "data" in dados else dados
    return {"status": "sent" if confirm else "dry_run", "http_status": resp.status_code, "resultado": resultado}


def register(server) -> None:
    @server.tool(
        name="noctus.sw.imovel_video_youtube_reenviar",
        description=("Resend to Vista an imóvel's published YouTube video (VideoDestaque + a dated ObsVenda line) that was set in "
                     "social-wiring but never reached Vista. codigo=ONE8048; confirm=False (default) is a dry run reporting what "
                     "would happen (enviaria + resultado.diferencas | ja_enviado | sem_video | origem_vista); 'already sent' is decided by "
                     "READING Vista (VideoDestaque + the featured entry of the Video relation, no other shown); confirm=True "
                     "re-applies the whole contract once (old links noted in ObsVenda and hidden). org_id targets another org. "
                     "Needs NOCTUS_SW_URL + NOCTUS_SW_SERVICE_KEY (platform service key; fallback NOCTUS_SW_TOKEN)."),
    )
    def _imovel_video_youtube_reenviar(codigo: str, confirm: bool = False, org_id: str = "") -> dict:
        return imovel_video_youtube_reenviar(codigo=codigo, confirm=confirm, org_id=org_id)


__all__ = ["imovel_video_youtube_reenviar", "register"]
