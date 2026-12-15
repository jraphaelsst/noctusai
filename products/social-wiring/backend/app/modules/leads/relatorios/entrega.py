"""Delivering a report: the owner's WhatsApp (short summary + link) and the configured e-mail list. NEVER a customer.

WhatsApp rides the platform's staff line (the same sender the processos notices use: ``StaffLineSender`` — outbound gate ``interno``,
the org's line, pacing, team cap) and the same IMPLANTAÇÃO MODE: while anyone holds the grant ``processos.avisos_implantacao``, the
notice goes ONLY to the grant holders (prefixed with the mode and the intended recipient's ROLE), not to the owner. In dry-run
(``PROCESSOS_AVISOS_MODE`` != ``real``) the sender is the dry-run one: the event says ``simulado`` and nothing leaves.

E-mail goes through the seed ``EmailSender`` to the org's configured list (``lead_relatorio_config.emails``) with the xlsx attached.
When the provider is not configured the event says ``nao_configurado`` — never a Fake that would report it as sent.

Every outcome is one append-only event; one channel failing never blocks the other, and nothing here raises (the scheduler job
must not die).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional, Protocol
from uuid import UUID

from noctusai_lib.config.product_urls import canonical_prod_url, resolve_product_url

from app.modules.leads.relatorios import exportar, servico

logger = logging.getLogger(__name__)

PREFIXO_IMPLANTACAO = "[Implantação · para: dono] "


class Destinatarios(Protocol):
    def whatsapp(self, org_id: str) -> tuple[list[dict[str, Any]], bool]:
        """``([{user_id, telefone}], implantacao)``: who gets the notice; ``implantacao`` True = the grant holders stand in for the owner."""


class EmailSenderLike(Protocol):
    async def send(self, mail: Any) -> Any: ...


@dataclass
class EntregaDeps:
    """Every seam of the delivery; production builds it from the processos service (``entrega_padrao``), tests pass fakes."""

    staff_sender: Any  # processos.avisos.StaffLineSender
    destinatarios: Destinatarios
    email_sender_factory: Callable[[], Optional[EmailSenderLike]]
    link_base: str = "/leads/relatorios"


class DestinatariosProcessos:
    """The owner(s), or the implantação-grant holders when any exist — read through the processos identity + permission stores."""

    def __init__(self, identidade: Any, repo: Any) -> None:
        self.identidade, self.repo = identidade, repo

    def whatsapp(self, org_id: str) -> tuple[list[dict[str, Any]], bool]:
        from app.modules.processos.domain import GRANT_AVISOS_IMPLANTACAO

        titulares = sorted(u for u, g in self.repo.listar_permissoes(org_id).items() if GRANT_AVISOS_IMPLANTACAO in g)
        if titulares:
            ids, implantacao = titulares, True
        else:
            ids, implantacao = sorted(m["user_id"] for m in self.identidade.equipe(org_id) if m.get("papel") == "dono"), False
        pessoas = self.identidade.pessoas(org_id, ids) if ids else {}
        return [{"user_id": u, "telefone": (pessoas.get(u) or {}).get("telefone")} for u in ids], implantacao


def link_dos_relatorios() -> str:
    """The full address of the Relatórios screen (the assistant): a relative path in a WhatsApp message or an e-mail opens nothing."""
    try:
        return f"{resolve_product_url('assistant')}/leads/relatorios"
    except ValueError:
        logger.warning("leads relatorio: the assistant address is not configured (PRODUCT_URL_ASSISTANT / PRODUCT_URL_PATTERN): using the canonical host")
        return f"{canonical_prod_url('assistant')}/leads/relatorios"


def estado_dos_canais(org_id: UUID, deps: EntregaDeps) -> dict[str, Any]:
    """Whether each channel would REALLY send now, read from the same seams the delivery uses (so the config screen cannot disagree with the
    event the run will record): `simulado` = the staff line is in dry run, `nao_configurado` = no e-mail provider. Counts only, no phones."""
    pessoas: Optional[list[dict[str, Any]]] = None
    implantacao: Optional[bool] = None
    try:
        pessoas, implantacao = deps.destinatarios.whatsapp(str(org_id))
    except Exception as exc:  # noqa: BLE001 -- said on the screen as unknown (null), and logged
        logger.error("leads relatorio: recipients lookup failed org=%s (%s)", org_id, type(exc).__name__)
    return {
        "whatsapp": {
            "estado": "simulado" if getattr(deps.staff_sender, "simulado", False) else "real", "implantacao": implantacao,
            "destinatarios": None if pessoas is None else len(pessoas),
            "sem_telefone": None if pessoas is None else sum(1 for p in pessoas if not p.get("telefone")),
        },
        "email": {"estado": "nao_configurado" if deps.email_sender_factory() is None else "configurado"},
    }


def entrega_padrao() -> EntregaDeps:
    """Production wiring: the processos service's sender / identity / permission stores + the Resend sender (None when unconfigured)."""
    from app.config import settings
    from app.modules.email_marketing.services.email_optin import build_confirmation_sender
    from app.modules.processos.deps import get_servico

    svc = get_servico()
    return EntregaDeps(
        staff_sender=svc.avisos.sender,
        destinatarios=DestinatariosProcessos(svc.identidade, svc.repo),
        email_sender_factory=lambda: build_confirmation_sender(settings),
        link_base=link_dos_relatorios(),
    )


async def _whatsapp(client: Any, org_id: UUID, run: dict[str, Any], deps: EntregaDeps) -> None:
    texto = exportar.texto_resumo(run, f"{deps.link_base}/{run['id']}")
    try:
        pessoas, implantacao = deps.destinatarios.whatsapp(str(org_id))
    except Exception as exc:  # noqa: BLE001 -- recorded as an event; the e-mail channel still goes
        logger.error("leads relatorio: recipients lookup failed org=%s (%s)", org_id, type(exc).__name__)
        servico.registrar_evento(client, org_id, "entrega_falhou", run_id=run["id"], canal="whatsapp", resultado="destinatarios_indisponiveis")
        return
    if not pessoas:
        servico.registrar_evento(client, org_id, "entrega_ignorada", run_id=run["id"], canal="whatsapp", resultado="sem_destinatario")
        return
    for p in pessoas:
        if not p.get("telefone"):
            servico.registrar_evento(client, org_id, "entrega_ignorada", run_id=run["id"], canal="whatsapp", resultado="sem_telefone", data={"implantacao": implantacao})
            continue
        try:
            erro = await deps.staff_sender.enviar(str(org_id), p["telefone"], (PREFIXO_IMPLANTACAO if implantacao else "") + texto)
        except Exception as exc:  # noqa: BLE001 -- one bad send never stops the others; the ledger + log record it
            logger.error("leads relatorio: whatsapp raised org=%s (%s)", org_id, type(exc).__name__)
            erro = f"excecao: {type(exc).__name__}"
        if erro is None:
            servico.registrar_evento(client, org_id, "entrega_whatsapp", run_id=run["id"], canal="whatsapp", resultado="enviado", data={"implantacao": implantacao})
        elif erro == "dry_run":
            servico.registrar_evento(client, org_id, "entrega_whatsapp", run_id=run["id"], canal="whatsapp", resultado="simulado", data={"implantacao": implantacao})
        else:
            logger.error("leads relatorio: whatsapp not delivered org=%s: %s", org_id, erro)
            servico.registrar_evento(client, org_id, "entrega_falhou", run_id=run["id"], canal="whatsapp", resultado=str(erro)[:120], data={"implantacao": implantacao})


async def _email(client: Any, org_id: UUID, run: dict[str, Any], config: dict[str, Any], deps: EntregaDeps) -> None:
    from noctusai_lib.integrations.email import OutgoingEmail

    destinos = list(config.get("emails") or [])
    if not destinos:
        servico.registrar_evento(client, org_id, "entrega_ignorada", run_id=run["id"], canal="email", resultado="sem_destinatario")
        return
    sender = deps.email_sender_factory()
    if sender is None:
        logger.warning("leads relatorio: email not configured (Resend) org=%s", org_id)
        servico.registrar_evento(client, org_id, "entrega_ignorada", run_id=run["id"], canal="email", resultado="nao_configurado")
        return
    corpo_html = exportar.para_html(run)
    texto = exportar.texto_resumo(run, f"{deps.link_base}/{run['id']}")
    enviados = 0
    for to in destinos:
        try:
            await sender.send(OutgoingEmail(to=[to], subject=exportar.titulo(run), html=corpo_html, text=texto))
            enviados += 1
        except Exception as exc:  # noqa: BLE001 -- per-recipient: the others still go
            logger.error("leads relatorio: email failed org=%s (%s)", org_id, type(exc).__name__)
            servico.registrar_evento(client, org_id, "entrega_falhou", run_id=run["id"], canal="email", resultado=f"excecao: {type(exc).__name__}")
    if enviados:
        servico.registrar_evento(client, org_id, "entrega_email", run_id=run["id"], canal="email", resultado="enviado", data={"destinatarios": enviados})


async def entregar(client: Any, org_id: UUID, run: dict[str, Any], config: dict[str, Any], deps: EntregaDeps) -> None:
    """Deliver on every channel the org switched on. Never raises."""
    if config.get("entregar_whatsapp"):
        try:
            await _whatsapp(client, org_id, run, deps)
        except Exception:  # noqa: BLE001 -- the job must not die; the failure is logged loud
            logger.exception("leads relatorio: whatsapp delivery crashed org=%s", org_id)
    if config.get("entregar_email"):
        try:
            await _email(client, org_id, run, config, deps)
        except Exception:  # noqa: BLE001
            logger.exception("leads relatorio: email delivery crashed org=%s", org_id)


__all__ = ["EntregaDeps", "DestinatariosProcessos", "entrega_padrao", "estado_dos_canais", "link_dos_relatorios", "entregar", "PREFIXO_IMPLANTACAO"]
