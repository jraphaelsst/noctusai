"""``noctus.sw.documentos_para_caixa`` — move social-wiring documents stored outside their owner box into it.

Owner rule (2026-12-16): every document tipo has ONE owner box -- the PERSON (RG, CPF, estado civil, residência,
renda / financiamento, certidões pessoais), the IMÓVEL (matrícula, IPTU, certidões do imóvel, condomínio, planta) or
the NEGOCIAÇÃO (only what exists because of the deal: ITBI, proposta / contrato do banco). Before it, the funnel card's
financing tab stored the person's own papers on the deal (``atendimento_documentos``). This tool moves each one to the
person (``cliente_documentos``): the same stored file (never copied, never deleted), the deal kept as provenance, the
deal row soft-deleted with a pointer to its destination, one ``documento_movido`` fact -- ONE transaction per document.
Idempotent: a moved row is never moved again. A person who already holds the same file (same tipo and same storage path,
or same tipo, size and sha256) gets the deal row LINKED, not a second copy.

  confirm=False (default)  POST /api/documentos/caixas/mover {…, dry_run: true}   -> rows, targets, duplicates; ZERO writes
  confirm=True             POST {…, dry_run: false}                                -> moves; records the run (its stage)

Scope: ``cliente_ids`` (people) or ``imovel_codigos`` (answered ``sem_regra_de_movimento`` until a writer stores imóvel
papers outside the imóvel box) or ``all=True``. Returns counts and the person ids touched.

ROLLOUT PROCEDURE (owner, 2026-12-16: "um piloto pra validar, outros 2 ou 3 pra testar, e ai só dps de validar fan out")
  1. piloto  -- pick ONE person with financing papers on a deal. Dry run:
                  documentos_para_caixa(cliente_ids=["<uuid>"])
               read the rows/targets/duplicates; then confirm=True. The owner opens that person's card and the deal's
               financing tab and checks every file is there once and opens.
  2. teste   -- 2 or 3 people (cliente_ids=[a, b, c]); dry run, confirm, owner validates the same way.
               Refused (409) until a piloto moved >= 1 document.
  3. geral   -- all=True; dry run first (counts only), then confirm. Refused until a piloto AND a teste moved >= 1
               document each. Every confirmed run is a ``documento_caixa_lotes`` fact (append-only), so the order cannot
               be skipped or rewritten.
Rules: products/social-wiring/backend/app/services/documento_caixas_mover.py.

Config (env, repo-root ``.env``, read by ``tools.noctus.sw._config``): ``NOCTUS_SW_URL`` + ``NOCTUS_SW_SERVICE_KEY``
(platform service key; pass ``org_id``) or ``NOCTUS_SW_TOKEN`` (a platform admin's session). Never logged or returned.
"""
from __future__ import annotations

import uuid
from typing import Any

import httpx

from tools.noctus.dev._http import bounded_client
from tools.noctus.sw._config import sw_config

_PATH = "/api/documentos/caixas/mover"


def _error(codigo: str, mensagem: str, **extra: Any) -> dict[str, Any]:
    return {"error": {"codigo": codigo, "mensagem": mensagem, **extra}}


def _uuid_valido(valor: str) -> bool:
    try:
        return str(uuid.UUID(valor)) == valor.lower()
    except (ValueError, AttributeError, TypeError):
        return False


def documentos_para_caixa(
    cliente_ids: list[str] | None = None, imovel_codigos: list[str] | None = None, all: bool = False,  # noqa: A002
    confirm: bool = False, org_id: str = "", *, _transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    cliente_ids = [c.strip() for c in (cliente_ids or []) if c and c.strip()]
    imovel_codigos = [c.strip() for c in (imovel_codigos or []) if c and c.strip()]
    if all and (cliente_ids or imovel_codigos):
        return _error("escopo_ambiguo", "Use all=true OU cliente_ids/imovel_codigos, nunca os dois.")
    if not all and not cliente_ids and not imovel_codigos:
        return _error("escopo_obrigatorio", "Informe cliente_ids, imovel_codigos ou all=true.")
    invalidos = [c for c in cliente_ids if not _uuid_valido(c)]
    if invalidos:
        return _error("cliente_id_invalido", "cliente_ids precisam ser UUIDs.", invalidos=invalidos[:10])
    if org_id and not _uuid_valido(org_id):
        return _error("org_id_invalido", "org_id precisa ser um UUID.")
    cfg = sw_config("admin da plataforma", servico=True)
    if isinstance(cfg, dict):
        return cfg
    base, token = cfg
    corpo: dict[str, Any] = {"cliente_ids": cliente_ids, "imovel_codigos": imovel_codigos, "todos": bool(all),
                             "dry_run": not confirm}
    if org_id:
        corpo["org_id"] = org_id
    try:
        with bounded_client(base_url=base, headers={"Authorization": f"Bearer {token}"}, transport=_transport,
                            deadline_s=600.0, why="moves deal-stored documents into their owner box",
                            call_site="sw.documentos_para_caixa") as c:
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
                      str(err.get("message") or detalhe or "Falha na chamada ao social-wiring.")[:400],
                      http_status=resp.status_code)
    resultado = dados.get("data") if isinstance(dados, dict) and "data" in dados else dados
    resultado = resultado if isinstance(resultado, dict) else {}
    return {"status": "moved" if confirm else "dry_run", "http_status": resp.status_code,
            "etapa": resultado.get("etapa"), "contagens": resultado.get("contagens"),
            "cliente_ids": resultado.get("cliente_ids"), "lote_id": resultado.get("lote_id"),
            "linhas": resultado.get("linhas"), "imovel": resultado.get("imovel")}


def register(server) -> None:
    @server.tool(
        name="noctus.sw.documentos_para_caixa",
        description=("Move social-wiring documents stored outside their owner box into it (owner rule: every document tipo "
                     "has ONE box - pessoa / imovel / negociacao). Today: the person's own financing papers stored on a deal "
                     "-> the person (same file, deal kept as provenance, deal row soft-deleted, one event; idempotent; a "
                     "duplicate is linked, not copied). Scope cliente_ids=[uuid,...] | imovel_codigos=[...] | all=True. "
                     "confirm=False (default) is a dry run listing rows, targets and duplicates. Staged: piloto (1 person) "
                     "-> teste (2+) -> all, each refused until the previous moved >= 1 document; the owner validates between "
                     "stages. Returns counts + the person ids touched. Needs NOCTUS_SW_URL + NOCTUS_SW_SERVICE_KEY "
                     "(fallback NOCTUS_SW_TOKEN)."),
    )
    def _documentos_para_caixa(cliente_ids: list[str] | None = None, imovel_codigos: list[str] | None = None,
                               all: bool = False, confirm: bool = False, org_id: str = "") -> dict:  # noqa: A002
        return documentos_para_caixa(cliente_ids=cliente_ids, imovel_codigos=imovel_codigos, all=all,
                                     confirm=confirm, org_id=org_id)


__all__ = ["documentos_para_caixa", "register"]
