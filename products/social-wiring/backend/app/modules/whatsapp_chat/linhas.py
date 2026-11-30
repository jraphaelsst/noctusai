"""The line resolver: which WhatsApp line a principal's message goes out on.

Order (data per org, `whatsapp_linhas`, migration 378):
  1. the principal's OWN session -- a row for (org, user) that is `ativo`, points at a `whatsapp_connections` row
     (the team container `waha-equipe`, session e.g. `one-juridico`) whose WAHA session is `WORKING`;
  2. otherwise the org's main SDR line (Julia's), through the one line source `julia_linha.linha_da_org`.

The fallback reason is ALWAYS returned (`motivo`) and recorded on the send ledger: `sem_configuracao` (no row),
`inativa` (row switched off), `sem_conexao` (no provisioned connection), `sessao_indisponivel` (the session answered and
is not WORKING), `saude_nao_verificavel` (the probe failed / timed out). Nothing falls back silently.

Health: a `working` probe younger than `SAUDE_TTL_S` is trusted; otherwise the session is probed (`GET /api/sessions/
{session}`) under a short timeout and the result stored (`repository.registrar_saude`; a health change is a transition of the line's seed transition log).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional
from uuid import UUID

import anyio

from app.modules.whatsapp_chat import repository as repo

logger = logging.getLogger(__name__)

SAUDE_TTL_S = 60
SONDA_TIMEOUT_S = 4.0

LINHA_PROPRIA = "propria"
LINHA_SDR = "sdr"


@dataclass(frozen=True)
class LinhaResolvida:
    """The line a send goes out on, decrypted in memory only."""

    tipo: str  # propria | sdr
    motivo: str  # propria | sem_configuracao | inativa | sem_conexao | sessao_indisponivel | saude_nao_verificavel
    connection: Any  # WhatsAppConnectionRecord, `api_key` decrypted
    rotulo: str

    @property
    def connection_id(self) -> UUID:
        return self.connection.id

    @property
    def e_linha_da_julia(self) -> bool:
        """Julia answers on this line: a human send here pauses her in that conversation."""
        return bool(getattr(self.connection, "agente_leads_ativo", False))

    def as_dict(self) -> dict[str, Any]:
        return {
            "tipo": self.tipo, "motivo": self.motivo, "connection_id": str(self.connection_id), "rotulo": self.rotulo,
            "julia": self.e_linha_da_julia,
        }


def _parse(valor: Any) -> Optional[datetime]:
    if not valor:
        return None
    try:
        dt = valor if isinstance(valor, datetime) else datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def saude_recente(linha: dict[str, Any], agora: datetime) -> bool:
    quando = _parse(linha.get("saude_verificada_em"))
    return linha.get("saude") == "working" and quando is not None and agora - quando < timedelta(seconds=SAUDE_TTL_S)


async def _sondar(waha_factory: Callable[..., Any], record: Any, timeout: float) -> Optional[str]:
    """The session's WAHA status (`WORKING`, `SCAN_QR_CODE`, ...). Raises on a failed / timed-out probe."""
    client = waha_factory(base_url=record.base_url or None, api_key=record.api_key, session=record.session_name)
    with anyio.fail_after(timeout):
        payload = await client.get_session()
    return (payload or {}).get("status") if isinstance(payload, dict) else None


async def _propria(
    db: Any, store: Any, log: Any, org: UUID, user_id: str, *, waha_factory: Callable[..., Any], agora: datetime, timeout: float,
) -> tuple[Optional[LinhaResolvida], str]:
    linha = await anyio.to_thread.run_sync(lambda: repo.linha_do_usuario(db, org, user_id))
    if linha is None:
        return None, "sem_configuracao"
    if not linha.get("ativo"):
        return None, "inativa"
    if not linha.get("connection_id"):
        return None, "sem_conexao"
    record = await anyio.to_thread.run_sync(
        lambda: store.get_connection(connection_id=UUID(str(linha["connection_id"])), org_id=org, decrypt=True)
    )
    if record is None:
        return None, "sem_conexao"
    rotulo = linha.get("rotulo") or getattr(record, "label", None) or f"{linha['container']}/{linha['session']}"
    if saude_recente(linha, agora):
        return LinhaResolvida(LINHA_PROPRIA, LINHA_PROPRIA, record, rotulo), LINHA_PROPRIA
    try:
        status = await _sondar(waha_factory, record, timeout)
    except Exception as exc:  # timeout / WAHA down / auth: the line cannot be trusted right now
        logger.warning("whatsapp_chat: line health probe failed linha=%s (%s) -- SDR fallback", linha["id"], type(exc).__name__)
        return None, "saude_nao_verificavel"
    working = status == "WORKING"
    try:
        await anyio.to_thread.run_sync(
            lambda: repo.registrar_saude(db, log, org, linha, saude="working" if working else "indisponivel", status=status)
        )
    except Exception as exc:
        logger.error("whatsapp_chat: line health not stored linha=%s (%s)", linha["id"], type(exc).__name__)
    if not working:
        return None, "sessao_indisponivel"
    return LinhaResolvida(LINHA_PROPRIA, LINHA_PROPRIA, record, rotulo), LINHA_PROPRIA


async def resolver_linha(
    *, db: Any, store: Any, log: Any, org_id: UUID | str, user_id: UUID | str, waha_factory: Callable[..., Any],
    sdr_resolver: Callable[[UUID], Any], agora: Optional[datetime] = None, timeout: float = SONDA_TIMEOUT_S,
) -> LinhaResolvida:
    """The line for `user_id`'s sends. Raises `julia_linha.LinhaIndisponivel` (`SemLinha` / `LinhaAmbigua`) only when
    the principal has no usable own line AND the org has no SDR line. `sdr_resolver(org_id) -> LinhaDaOrg`; `log` = the
    line's transition log (`repository.linha_log`)."""
    org = UUID(str(org_id))
    propria, motivo = await _propria(
        db, store, log, org, str(user_id), waha_factory=waha_factory, agora=agora or datetime.now(timezone.utc), timeout=timeout,
    )
    if propria is not None:
        return propria
    sdr = await anyio.to_thread.run_sync(lambda: sdr_resolver(org))
    rotulo = getattr(sdr.connection, "label", None) or "Linha da Julia (SDR)"
    return LinhaResolvida(LINHA_SDR, motivo, sdr.connection, rotulo)


__all__ = ["LINHA_PROPRIA", "LINHA_SDR", "LinhaResolvida", "SAUDE_TTL_S", "resolver_linha", "saude_recente"]
