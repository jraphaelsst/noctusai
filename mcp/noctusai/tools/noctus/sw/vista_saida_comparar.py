"""``noctus.sw.vista_saida_comparar`` — are the leads that reached social-wiring also in Vista, and who put them there? READ-ONLY on Vista.

  action="status"    GET  /api/vista-saida             -> the state of the sending switch and the comparison of the last 7 days
  action="comparar"  POST /api/vista-saida/comparacao  -> ONE bounded batch (``limite`` leads of the last ``dias`` days), or ``max_lotes`` of them.

It never turns the sending on and never writes in Vista; it records codes, labels and times in our own append-only log. Safe to repeat: a
lead already found is not asked about again. The routes are the org OWNER's (an admin gets 403), so the token must be the owner's.
Same config as the other ``noctus.sw`` tools (``NOCTUS_SW_URL`` + ``NOCTUS_SW_TOKEN``; never logged or returned).
"""
from __future__ import annotations

from typing import Any

import httpx

from ..dev._http import bounded_client
from ._config import sw_config

MAX_LOTES = 20


def _error(codigo: str, mensagem: str, **extra: Any) -> dict[str, Any]:
    return {"error": {"codigo": codigo, "mensagem": mensagem, **extra}}


def _chamar(client: httpx.Client, metodo: str, caminho: str, corpo: dict | None = None) -> dict[str, Any]:
    try:
        resp = client.request(metodo, caminho, json=corpo)
    except httpx.HTTPError as exc:
        return _error("erro_de_rede", type(exc).__name__)
    try:
        dados = resp.json()
    except ValueError:
        dados = {}
    if resp.status_code >= 400:
        err = dados.get("error") if isinstance(dados, dict) else None
        return _error((err or {}).get("code") or f"http_{resp.status_code}", (err or {}).get("message") or "Falha na chamada ao social-wiring.", http_status=resp.status_code)
    return {"dados": dados.get("data") if isinstance(dados, dict) else None}


def vista_saida_comparar(
    action: str = "status", dias: int = 3, limite: int = 20, max_lotes: int = 1, *, _transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    if action not in ("status", "comparar"):
        return _error("acao_invalida", "action deve ser status ou comparar.")
    if not (1 <= dias <= 30) or not (1 <= limite <= 25) or not (1 <= max_lotes <= MAX_LOTES):
        return _error("parametro_invalido", f"1 ≤ dias ≤ 30; 1 ≤ limite ≤ 25; 1 ≤ max_lotes ≤ {MAX_LOTES}.")
    cfg = sw_config("proprietário da org")
    if isinstance(cfg, dict):
        return cfg
    base, token = cfg
    lotes: list[dict[str, Any]] = []
    with bounded_client(base_url=base, headers={"Authorization": f"Bearer {token}"}, transport=_transport,
                        deadline_s=1800.0, why="read-only comparison of leads with Vista", call_site="sw.vista_saida_comparar") as c:
        for _ in range(max_lotes if action == "comparar" else 0):
            r = _chamar(c, "POST", "/api/vista-saida/comparacao", {"dias": dias, "limite": limite})
            if "error" in r:
                return {**r, "lotes": lotes}
            lotes.append(r["dados"] or {})
            if not lotes[-1].get("restantes") or lotes[-1].get("erros"):
                break
        r = _chamar(c, "GET", "/api/vista-saida")
    if "error" in r:
        return {**r, "lotes": lotes}
    d = r["dados"] or {}
    return {"status": "ok", "modo": d.get("modo"), "lotes": lotes, "comparacao": d.get("comparacao"), "verificacoes": d.get("verificacoes")}


def register(server) -> None:
    @server.tool(
        name="noctus.sw.vista_saida_comparar",
        description=("READ-ONLY comparison of the leads that reached a social-wiring org with what Vista holds for the same person: found or not, who created "
                     "it (Senseys, Laís, other), on which broker, same property or not, how many minutes apart. Works with the sending to Vista off and never "
                     "turns it on nor writes in Vista. action=status = switch + last 7 days; action=comparar = one bounded batch (limite leads of the last "
                     "dias days; max_lotes batches). Counts and codes only. Needs NOCTUS_SW_URL + NOCTUS_SW_TOKEN (the org OWNER's bearer)."),
    )
    def _vista_saida_comparar(action: str = "status", dias: int = 3, limite: int = 20, max_lotes: int = 1) -> dict:
        return vista_saida_comparar(action=action, dias=dias, limite=limite, max_lotes=max_lotes)


__all__ = ["register", "vista_saida_comparar"]
