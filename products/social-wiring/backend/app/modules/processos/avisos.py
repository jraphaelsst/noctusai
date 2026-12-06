"""Notices of the processo_venda (contract § 9, SPEC §8): server POLICIES fired by events, never endpoints.

Channel WhatsApp = the Julia STAFF LINE (`julia_linha_equipe.enviar_aviso`, the public seam over `julia_relatorio_service`: outbound
gate flow `interno`, pacing, hourly team cap -- no new sender). A recipient with no phone gets `sem_telefone` in the ledger (never a
silent drop); a muted kind is `silenciado`; every attempt is one row of `aviso_envios` (kind, recipient, channel, status -- never
text). Templates carry ONLY `{codigo_imovel, etapa, link}`: no name, CPF, value, party or comment text (snapshot-tested vs a PII regex).

Sending is split in two so the request thread never blocks on WhatsApp: `preparar` (sync: preferences, phones, ledger rows for
what will NOT be sent) -> `enviar` (async: the staff line; ledger rows for what was). In tests the sender is a Fake/dry-run.

NOC-REMEDIATE[avisos-jobs-organ]: a notice is best-effort here (a failure is a `falhou` row + an ERROR log); the must-happen retry
rides the jobs organ (dedupe_key = event_id, SKIP LOCKED, lease) -- 2026-12-19. E-mail channel: NOC-REMEDIATE[avisos-email] same date.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional, Protocol

from .domain import AvisoPedido
from .identidade import Identidade
from .repo import ProcessoRepo

logger = logging.getLogger(__name__)

TEMPLATES: dict[str, str] = {
    "responsavel_mudou": "Você virou responsável por uma etapa do imóvel {codigo_imovel} ({etapa}). Acesse: {link}",
    "prazo_vence": "Há um prazo vencendo ou vencido no imóvel {codigo_imovel}. Acesse: {link}",
    "minuta_enviada": "A minuta do imóvel {codigo_imovel} foi enviada para aprovação. Acesse: {link}",
    "minuta_aprovada": "A minuta do imóvel {codigo_imovel} foi aprovada. Acesse: {link}",
    "proposta_registrada": "Há uma nova movimentação de proposta no imóvel {codigo_imovel}. Acesse: {link}",
    "itbi_vencido": "O ITBI do imóvel {codigo_imovel} está vencido. Acesse: {link}",
    "etapa_mudou": "O processo do imóvel {codigo_imovel} avançou para: {etapa}. Acesse: {link}",
    "resumo_diario": "Seu resumo diário dos processos está pronto. Acesse: {link}",
}


def texto_do_aviso(chave: str, *, codigo_imovel: Optional[str], etapa: Optional[str], link: str) -> str:
    return TEMPLATES[chave].format(codigo_imovel=codigo_imovel or "-", etapa=etapa or "-", link=link)


class StaffLineSender(Protocol):
    async def enviar(self, org_id: str, telefone: str, texto: str) -> Optional[str]:
        """None on success, else an error label (nothing raises)."""


class FakeStaffLineSender:
    """Records what would be sent; never touches WAHA. `falha` makes every send fail (to prove the ledger says `falhou`)."""

    def __init__(self, falha: Optional[str] = None) -> None:
        self.enviados: list[tuple[str, str, str]] = []
        self.falha = falha

    async def enviar(self, org_id, telefone, texto):
        if self.falha:
            return self.falha
        self.enviados.append((org_id, telefone, texto))
        return None


class DryRunStaffLineSender:
    """Production default until `PROCESSOS_AVISOS_MODE=real`: logs the intent (no text), sends nothing; the ledger says `simulado`."""

    async def enviar(self, org_id, telefone, texto):
        logger.info("processos: notice not sent (dry-run) org=%s", org_id)
        return "dry_run"


class JuliaStaffLineSender:
    """THE staff send: `julia_linha_equipe.enviar_aviso` (outbound gate `interno`, org line, pacing, team cap)."""

    def __init__(self, servicos_factory: Any) -> None:
        self._factory = servicos_factory

    async def enviar(self, org_id, telefone, texto):
        from app.services import julia_linha_equipe

        return await julia_linha_equipe.enviar_aviso(self._factory(), org_id, telefone, texto)


@dataclass(frozen=True)
class Pendente:
    org_id: str
    processo_id: str
    event_id: str
    chave: str
    user_id: str
    telefone: str
    texto: str


class AvisoService:
    def __init__(self, repo: ProcessoRepo, identidade: Identidade, sender: StaffLineSender, *, link_base: str = "/processos") -> None:
        self.repo, self.identidade, self.sender, self.link_base = repo, identidade, sender, link_base

    def preparar(self, org_id: str, processo_id: str, event_id: str, pedidos: list[AvisoPedido], *, ator_id: Optional[str]) -> list[Pendente]:
        pendentes: list[Pendente] = []
        link = f"{self.link_base}/{processo_id}"
        for pedido in pedidos:
            destinos = [u for u in dict.fromkeys(pedido.destinatarios) if u and u != ator_id]
            pessoas = self.identidade.pessoas(org_id, destinos)
            for uid in destinos:
                base = {"org_id": org_id, "processo_id": processo_id, "chave": pedido.chave, "destinatario_user_id": uid, "event_id": event_id}
                if pedido.chave in self.repo.ler_preferencias(org_id, uid):
                    self.repo.registrar_envio({**base, "canal": "whatsapp", "status": "silenciado"})
                    continue
                telefone = (pessoas.get(uid) or {}).get("telefone")
                if not telefone:
                    self.repo.registrar_envio({**base, "canal": "whatsapp", "status": "sem_telefone"})
                    continue
                texto = texto_do_aviso(pedido.chave, codigo_imovel=pedido.codigo_imovel, etapa=pedido.etapa, link=link)
                pendentes.append(Pendente(org_id, processo_id, event_id, pedido.chave, uid, telefone, texto))
        return pendentes

    async def enviar(self, pendentes: list[Pendente]) -> None:
        for p in pendentes:
            base = {"org_id": p.org_id, "processo_id": p.processo_id, "chave": p.chave, "destinatario_user_id": p.user_id,
                    "event_id": p.event_id, "canal": "whatsapp"}
            try:
                erro = await self.sender.enviar(p.org_id, p.telefone, p.texto)
            except Exception as exc:  # noqa: BLE001 -- a notice never fails the command that fired it; the ledger records it
                logger.error("processos: notice %s failed org=%s (%s)", p.chave, p.org_id, type(exc).__name__)
                erro = f"excecao: {type(exc).__name__}"
            if erro is None:
                status = "enviado"
            elif erro == "dry_run":
                status = "simulado"
            else:
                status = "falhou"
                logger.error("processos: notice %s not delivered org=%s: %s", p.chave, p.org_id, erro)
            self.repo.registrar_envio({**base, "status": status})
