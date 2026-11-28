"""Julia "Vídeos Prontos" -- the org's on/off switch + group choice (Julia > Configurações; owner 2026-11-28 "add the switch").

The row is `social_wiring.julia_videos_prontos_config` (migration 372, one per org, `ativo` FALSE by default). Until this
module the only way to switch an org on was hand SQL; this is the read + upsert behind
`GET|PUT /api/julia/videos-prontos/config`. It never touches the upload path: the webhook entry
(`julia_videos_prontos_service.ingerir_do_webhook`) keeps reading the same row, and its 60 s in-process cache is
cleared on every save so the change lands at once in this process.

  * `ler` -- the config (or `configurado: false`), the org's WhatsApp lines, the GROUP chats each line has stored
    messages from (`WhatsAppChatStore.list_group_chats`; WAHA is never called), and the suggested group (the first one
    whose name reads like "Vídeos Prontos").
  * `salvar` -- validates (the line is the org's; the chat is a `@g.us` group of THAT line; privacy in the closed set),
    upserts on `org_id`, and records ONE `video_pronto_config_alterado` event in `julia_eventos` with the before/after
    of `{ativo, connection_id, chat_id, privacy_status}` + the changed keys + the acting user (EOA). A save that changes
    nothing writes nothing and records nothing.

Collaborators are constructor seams (the scoped service-role client, the line lister, the group lister, the emitter,
the cache reset) -- Fakes in tests, nothing patched.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from noctusai_lib.primitives.accents import fold_accents

SCHEMA = "social_wiring"
T_CONFIG = "julia_videos_prontos_config"

#: migration 372 `julia_videos_prontos_config_privacy_valida`; owner 2026-11-28: public by default.
PRIVACIDADES: tuple[str, ...] = ("public", "unlisted", "private")
PRIVACIDADE_PADRAO = "public"
CAMPOS: tuple[str, ...] = ("ativo", "connection_id", "chat_id", "privacy_status")
EVENTO = "video_pronto_config_alterado"

MOTIVO_CONEXAO_INVALIDA = "conexao_invalida"
MOTIVO_GRUPO_INVALIDO = "grupo_invalido"
MOTIVO_PRIVACIDADE_INVALIDA = "privacidade_invalida"

_SUGESTAO_RE = re.compile(r"\bvideos?\s+prontos?\b")

ListarConexoes = Callable[[Any], list[dict[str, str]]]
ListarGrupos = Callable[[Any, Any], list[dict[str, str]]]
Emitir = Callable[[Any, str, dict], Any]


class ConfigInvalida(ValueError):
    """A refused save: `motivo` is one of the closed `MOTIVO_*` codes."""

    def __init__(self, motivo: str, mensagem: str):
        super().__init__(mensagem)
        self.motivo = motivo
        self.mensagem = mensagem


def parece_videos_prontos(titulo: str) -> bool:
    """"Vídeos Prontos ONE", "videos prontos", "VÍDEO PRONTO" -> True."""
    return bool(_SUGESTAO_RE.search(fold_accents(titulo).lower()))


def _resumo(row: Optional[dict]) -> Optional[dict]:
    if not row:
        return None
    return {
        "ativo": bool(row.get("ativo")),
        "connection_id": str(row["connection_id"]) if row.get("connection_id") else None,
        "chat_id": row.get("chat_id"),
        "privacy_status": row.get("privacy_status") or PRIVACIDADE_PADRAO,
    }


class VideosProntosConfigService:
    def __init__(
        self, *, client: Any, listar_conexoes: ListarConexoes, listar_grupos: ListarGrupos, emitir: Emitir,
        limpar_cache: Callable[[], None], agora: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self.client = client
        self.listar_conexoes = listar_conexoes
        self.listar_grupos = listar_grupos
        self.emitir = emitir
        self.limpar_cache = limpar_cache
        self.agora = agora

    # ── read ───────────────────────────────────────────────────────────────
    def _row(self, org_id: Any) -> Optional[dict]:
        rows = self.client.table(T_CONFIG).select("*").eq("org_id", str(org_id)).limit(1).execute().data or []
        return rows[0] if rows else None

    def ler(self, org_id: Any) -> dict[str, Any]:
        row = self._row(org_id)
        conexoes = self.listar_conexoes(org_id)
        grupos: list[dict[str, str]] = []
        for c in conexoes:
            for g in self.listar_grupos(org_id, c["id"]):
                grupos.append({"connection_id": c["id"], "chat_id": g["chat_id"], "title": g["title"]})
        sugerido = next((g for g in grupos if parece_videos_prontos(g["title"])), None)
        config = None
        if row:
            config = {**_resumo(row), "updated_at": row.get("updated_at")}
        return {
            "configurado": row is not None,
            "config": config,
            "conexoes": conexoes,
            "grupos": grupos,
            "grupo_sugerido": ({"connection_id": sugerido["connection_id"], "chat_id": sugerido["chat_id"]}
                               if sugerido else None),
            "privacidades": list(PRIVACIDADES),
        }

    # ── write ──────────────────────────────────────────────────────────────
    def salvar(
        self, org_id: Any, *, ator_id: str, connection_id: Any, chat_id: str, privacy_status: str, ativo: bool,
    ) -> dict[str, Any]:
        connection_id = str(connection_id)
        chat_id = (chat_id or "").strip()
        if privacy_status not in PRIVACIDADES:
            raise ConfigInvalida(MOTIVO_PRIVACIDADE_INVALIDA, "Privacidade inválida (público, não listado ou privado).")
        if connection_id not in {c["id"] for c in self.listar_conexoes(org_id)}:
            raise ConfigInvalida(MOTIVO_CONEXAO_INVALIDA, "Essa linha de WhatsApp não é desta empresa.")
        if not chat_id.endswith("@g.us"):
            raise ConfigInvalida(MOTIVO_GRUPO_INVALIDO, "Escolha um grupo do WhatsApp (não uma conversa individual).")
        if chat_id not in {g["chat_id"] for g in self.listar_grupos(org_id, connection_id)}:
            raise ConfigInvalida(MOTIVO_GRUPO_INVALIDO, "Esse grupo não foi encontrado nesta linha de WhatsApp.")

        antes = _resumo(self._row(org_id))
        depois = {"ativo": bool(ativo), "connection_id": connection_id, "chat_id": chat_id,
                  "privacy_status": privacy_status}
        chaves = [k for k in CAMPOS if (antes or {}).get(k) != depois[k]] if antes else list(CAMPOS)
        if not chaves:
            return self.ler(org_id)

        self.client.table(T_CONFIG).upsert(
            {"org_id": str(org_id), **depois, "updated_at": self.agora().isoformat()}, on_conflict="org_id",
        ).execute()
        self.emitir(org_id, EVENTO, {"antes": antes, "depois": depois, "chaves": chaves, "ator": ator_id})
        self.limpar_cache()
        return self.ler(org_id)


# ─── production wiring ─────────────────────────────────────────────────────
def build_config_service(*, connection_store: Any) -> VideosProntosConfigService:
    from uuid import UUID

    from app.dependencies import get_admin_client, get_scoped_admin_client
    from app.services import julia_eventos_service, julia_videos_prontos_service
    from app.services.whatsapp_chat_store import WhatsAppChatStore

    scoped = get_scoped_admin_client(SCHEMA)

    def conexoes(org_id: Any) -> list[dict[str, str]]:
        return [{"id": str(c.id), "label": c.label} for c in connection_store.list_connections(org_id=UUID(str(org_id)))]

    def grupos(org_id: Any, connection_id: Any) -> list[dict[str, str]]:
        store = WhatsAppChatStore(admin_supabase=get_admin_client(), org_id=UUID(str(org_id)))
        return store.list_group_chats(connection_id=UUID(str(connection_id)))

    def emitir(org_id: Any, tipo: str, payload: dict) -> Any:
        return julia_eventos_service.emitir(scoped, org_id, tipo, None, payload)

    return VideosProntosConfigService(
        client=scoped, listar_conexoes=conexoes, listar_grupos=grupos, emitir=emitir,
        limpar_cache=julia_videos_prontos_service.limpar_cache_config,
    )


__all__ = [
    "ConfigInvalida", "EVENTO", "PRIVACIDADES", "PRIVACIDADE_PADRAO", "VideosProntosConfigService",
    "build_config_service", "parece_videos_prontos",
]
