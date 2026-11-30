"""Notifications agent settings (`/api/notificacoes/envio`; `/api/notificacoes` itself is the seed in-app inbox).

  GET /api/notificacoes/envio/catalogo       any member: every tipo + whether it is on for the org and for me
  GET /api/notificacoes/envio/preferencias   my own delivery preferences (defaults when none saved)
  PUT /api/notificacoes/envio/preferencias   save mine (WhatsApp normalised to E.164; email checked)
  GET /api/notificacoes/envio/config         org owner/admin: the org's switch (modo + per-tipo overrides)
  PUT /api/notificacoes/envio/config         org owner/admin: save it (logged as config_alterada)

Org-scoped; everything goes through the organ's RPCs (each write appends its event). A non-member is 403.
"""
# No `from __future__ import annotations`: FastAPI body models are resolved from the signature.
from typing import Any, Literal, Optional

from fastapi import Depends
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.domain.notification_dispatch import CANAIS, MODO_PADRAO, MODOS
from noctusai_lib.domain.notification_dispatch.store import T_CONFIG, T_PREFERENCIAS, NotificationStore
from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.primitives.phone import normalize_phone
from noctusai_lib.primitives.roles import ADMIN_ROLES

from app.dependencies import caller_user_id, coerce_org_uuid, get_core_client, get_current_user_org
from app.modules.notificacoes import servico
from app.modules.notificacoes.catalogo import CATALOGO

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/notificacoes/envio", tags=["notificacoes-envio"])

Canal = Literal["whatsapp", "email"]
Modo = Literal["desligado", "somente_dono", "equipe"]
_HORA = r"^([01][0-9]|2[0-3]):[0-5][0-9]$"


def get_notificacoes_store() -> NotificationStore:
    """DI seam (tests override): the organ's store over the service-role client."""
    return servico.get_store()


def get_notificacoes_core() -> Any:
    """DI seam (tests override): core client for the caller's membership."""
    return get_core_client()


class PreferenciasIn(StrictHttpModel):
    canais: list[Canal] = Field(default_factory=lambda: list(CANAIS), max_length=2)
    whatsapp: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=254)
    silencio_inicio: Optional[str] = Field(default=None, pattern=_HORA)
    silencio_fim: Optional[str] = Field(default=None, pattern=_HORA)
    fuso: str = Field(default="America/Sao_Paulo", max_length=64)
    tipos_desligados: list[str] = Field(default_factory=list, max_length=50)
    ativo: bool = True


class ConfigIn(StrictHttpModel):
    modo: Modo
    tipos: dict[str, bool] = Field(default_factory=dict)


def _membro(auth: tuple, core: Any) -> tuple[str, str, str]:
    """(org_id, user_id, org_role) of an ACTIVE member, else 403."""
    org_id = str(coerce_org_uuid(auth[2]))
    user_id = caller_user_id(auth)
    if not user_id:
        raise AppException("usuario_obrigatorio", "Esta área exige um usuário autenticado.", status_code=403)
    from noctusai_lib.domain.org_memberships import get_membership

    m = get_membership(core, org_id, user_id)
    if not m or m.get("status") != "active":
        raise AppException("nao_membro", "Você não é membro ativo desta organização.", status_code=403)
    return org_id, user_id, str(m.get("org_role") or "")


def _admin(auth: tuple, core: Any) -> tuple[str, str]:
    org_id, user_id, role = _membro(auth, core)
    if role not in ADMIN_ROLES:
        raise AppException("restrito_admin_organizacao", "Restrito a administradores da organização.", status_code=403)
    return org_id, user_id


def _config(store: NotificationStore, org_id: str) -> dict:
    rows = store.tables.select(T_CONFIG, org_id, limit=1)
    row = rows[0] if rows else {}
    return {"modo": row.get("modo") or MODO_PADRAO, "tipos": dict(row.get("tipos") or {})}


def _prefs_out(row: Optional[dict]) -> dict:
    row = row or {}
    return {
        "canais": list(row.get("canais") or CANAIS), "whatsapp": row.get("whatsapp_e164"), "email": row.get("email"),
        "silencio_inicio": (str(row["silencio_inicio"])[:5] if row.get("silencio_inicio") else None),
        "silencio_fim": (str(row["silencio_fim"])[:5] if row.get("silencio_fim") else None),
        "fuso": row.get("fuso") or "America/Sao_Paulo", "tipos_desligados": list(row.get("tipos_desligados") or []),
        "ativo": bool(row.get("ativo", True)), "salvas": bool(row),
    }


def _minhas(store: NotificationStore, org_id: str, user_id: str) -> Optional[dict]:
    rows = store.tables.select(T_PREFERENCIAS, org_id, eq={"principal_kind": "user", "principal_id": user_id}, limit=1)
    return rows[0] if rows else None


def _tipos_conhecidos(tipos) -> None:
    desconhecidos = [t for t in tipos if t not in CATALOGO]
    if desconhecidos:
        raise AppException("tipo_desconhecido", f"Tipos desconhecidos: {', '.join(desconhecidos)}.", status_code=422)


@router.get("/catalogo")
def catalogo(auth=Depends(get_current_user_org), store: NotificationStore = Depends(get_notificacoes_store),
             core: Any = Depends(get_notificacoes_core)):
    org_id, user_id, _ = _membro(auth, core)
    cfg = _config(store, org_id)
    desligados = set((_minhas(store, org_id, user_id) or {}).get("tipos_desligados") or [])
    return {"data": {"modo": cfg["modo"], "remetente": servico.CFG.sender_agent_key, "tipos": [
        {**t.as_dict(), "ativo_na_org": bool(cfg["tipos"].get(t.tipo, t.ativo_padrao)), "ativo_para_mim": t.tipo not in desligados}
        for t in CATALOGO.listar()
    ]}}


@router.get("/preferencias")
def ler_preferencias(auth=Depends(get_current_user_org), store: NotificationStore = Depends(get_notificacoes_store),
                     core: Any = Depends(get_notificacoes_core)):
    org_id, user_id, _ = _membro(auth, core)
    return {"data": _prefs_out(_minhas(store, org_id, user_id))}


@router.put("/preferencias")
def salvar_preferencias(body: PreferenciasIn, auth=Depends(get_current_user_org),
                        store: NotificationStore = Depends(get_notificacoes_store), core: Any = Depends(get_notificacoes_core)):
    org_id, user_id, _ = _membro(auth, core)
    numero = None
    if body.whatsapp:
        numero = normalize_phone(body.whatsapp)
        if not numero:
            raise AppException("whatsapp_invalido", "Número de WhatsApp inválido.", status_code=422)
    email = (body.email or "").strip() or None
    if email and ("@" not in email or " " in email):
        raise AppException("email_invalido", "E-mail inválido.", status_code=422)
    _tipos_conhecidos(body.tipos_desligados)
    out = store.ledger.salvar_preferencias(org_id, {
        "principal_kind": "user", "principal_id": user_id, "canais": list(dict.fromkeys(body.canais)),
        "whatsapp_e164": numero, "email": email, "silencio_inicio": body.silencio_inicio, "silencio_fim": body.silencio_fim,
        "fuso": body.fuso, "tipos_desligados": list(dict.fromkeys(body.tipos_desligados)), "ativo": body.ativo,
        "actor_kind": "user", "actor_id": user_id,
    })
    return {"data": _prefs_out(out.get("row"))}


@router.get("/config")
def ler_config(auth=Depends(get_current_user_org), store: NotificationStore = Depends(get_notificacoes_store),
               core: Any = Depends(get_notificacoes_core)):
    org_id, _ = _admin(auth, core)
    return {"data": {**_config(store, org_id), "modos": list(MODOS)}}


@router.put("/config")
def salvar_config(body: ConfigIn, auth=Depends(get_current_user_org), store: NotificationStore = Depends(get_notificacoes_store),
                  core: Any = Depends(get_notificacoes_core)):
    org_id, user_id = _admin(auth, core)
    _tipos_conhecidos(body.tipos)
    out = store.ledger.salvar_config(org_id, {"modo": body.modo, "tipos": dict(body.tipos), "actor_kind": "user",
                                              "actor_id": user_id})
    row = out.get("row") or {}
    return {"data": {"modo": row.get("modo"), "tipos": dict(row.get("tipos") or {}), "modos": list(MODOS)}}
