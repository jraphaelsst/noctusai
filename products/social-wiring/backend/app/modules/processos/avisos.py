"""Notices of the processo_venda (contract § 9, SPEC §8): server POLICIES fired by events, never endpoints.

Channel WhatsApp = the Julia STAFF LINE (`julia_linha_equipe.enviar_aviso`, the public seam over `julia_relatorio_service`: outbound
gate flow `interno`, pacing, hourly team cap -- no new sender). A recipient with no phone gets `sem_telefone` in the ledger (never a
silent drop); a muted kind is `silenciado`; every attempt is one row of `aviso_envios` (kind, recipient, channel, status -- never
text). Templates carry ONLY `{codigo_imovel, etapa, link}`: no name, CPF, value, party or comment text (snapshot-tested vs a PII regex).

OUTBOX: the request path NEVER sends. `preparar` runs in the request, right after the event commit, and only writes ledger rows
(`pendente` for what must go; `silenciado` / `sem_telefone` for what will not) -- idempotent on (event_id, chave, destinatario, canal),
so a retried command cannot double-queue. The consumer `drenar` (a cron job, `scheduler.py`) reads the `pendente` rows, re-checks the
recipient's mute + phone AT SEND TIME (no phone number is ever stored), sends through the staff line and records the outcome; a failed
send is retried up to MAX_TENTATIVAS, then `falhou` (ERROR log). A crash between the send and the status write can repeat ONE notice
(at-least-once; the text is idempotent information, never an action). In tests the sender is a Fake/dry-run.

NOC-REMEDIATE[avisos-email]: the e-mail channel -- 2026-12-19.
"""
from __future__ import annotations

import logging
from typing import Any, Optional, Protocol

from noctusai_lib.api.auth._blocking import run_parallel

from .domain import GRANT_AVISOS_IMPLANTACAO, AvisoPedido
from .identidade import Identidade
from .repo import ProcessoRepo

logger = logging.getLogger(__name__)

TEMPLATES: dict[str, str] = {
    "responsavel_mudou": "Você virou responsável por uma etapa do imóvel {codigo_imovel} ({etapa}). Acesse: {link}",
    "prazo_vence": "Há um prazo vencendo ou vencido no imóvel {codigo_imovel}. Acesse: {link}",
    "minuta_enviada": "O contrato do imóvel {codigo_imovel} foi enviado para aprovação. Acesse: {link}",
    "minuta_aprovada": "O contrato do imóvel {codigo_imovel} foi aprovado. Acesse: {link}",
    "proposta_registrada": "Há uma nova movimentação de proposta no imóvel {codigo_imovel}. Acesse: {link}",
    "itbi_vencido": "O ITBI do imóvel {codigo_imovel} está vencido. Acesse: {link}",
    "etapa_mudou": "O processo do imóvel {codigo_imovel} avançou para: {etapa}. Acesse: {link}",
    "resumo_diario": "Seu resumo diário dos processos está pronto. Acesse: {link}",
    "anuncio_retirar": "Tirar o imóvel {codigo_imovel} do anúncio (Vista: site e portais). Quando terminar, toque em Feito: {link}",
    "anuncio_reativar": "Negociação caiu — reativar o imóvel {codigo_imovel} no anúncio? Quando terminar, toque em Feito: {link}",
}


# Implantacao mode: the ROLE (never the name) of whoever the notice was really for.
PAPEL_DO_DESTINATARIO: dict[str, str] = {
    "responsavel_mudou": "responsável da etapa", "etapa_mudou": "corretor", "minuta_enviada": "aprovador do contrato",
    "minuta_aprovada": "dono", "proposta_registrada": "dono", "anuncio_retirar": "dono", "anuncio_reativar": "dono",
}


def prefixo_implantacao(chave: str, original_user_id: Optional[str]) -> str:
    """`[Implantação · para: <papel>]`; `equipe` when only the person (or several people) is known."""
    papel = PAPEL_DO_DESTINATARIO.get(chave, "equipe") if original_user_id else "equipe"
    return f"[Implantação · para: {papel}] "


def texto_do_aviso(chave: str, *, codigo_imovel: Optional[str], etapa: Optional[str], link: str, original_user_id: Optional[str] = None,
                   implantacao: bool = False) -> str:
    modelo = TEMPLATES[chave]
    if not codigo_imovel:                           # a sale registered with no property yet: the notice names the sale, never a dash
        modelo = modelo.replace("do imóvel {codigo_imovel}", "desta venda").replace("no imóvel {codigo_imovel}", "nesta venda")
    texto = modelo.format(codigo_imovel=codigo_imovel or "-", etapa=etapa or "-", link=link)
    return prefixo_implantacao(chave, original_user_id) + texto if implantacao else texto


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
    """Production default until `PROCESSOS_AVISOS_MODE=real`: logs the intent (no text), sends nothing; the ledger says `simulado`.
    `simulado = True` makes the enqueuer write the row as FINAL (`simulado`) at enqueue time -- a notice born in dry-run is never `pendente`,
    so switching the mode to `real` later can never send it."""

    simulado = True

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


MAX_TENTATIVAS = 3


class AvisoService:
    def __init__(self, repo: ProcessoRepo, identidade: Identidade, sender: StaffLineSender, *, link_base: str = "/processos") -> None:
        self.repo, self.identidade, self.sender, self.link_base = repo, identidade, sender, link_base

    def preparar(self, org_id: str, processo_id: str, event_id: str, pedidos: list[AvisoPedido], *, ator_id: Optional[str]) -> int:
        """Enqueue (ledger rows only). Returns how many rows are `pendente`."""
        n = 0
        # Every READ first, all at once (each person's phone, each recipient's muted notices); then the ledger rows, one after the other in the
        # order the notices were asked for.
        def _sem_ator(pedido: AvisoPedido, us: Any) -> list[str]:      # the actor needs no notice of his own act -- unless it asks HIM to do something
            return [u for u in dict.fromkeys(us) if u and (pedido.inclui_ator or u != ator_id)]

        todos = [_sem_ator(pedido, pedido.destinatarios) for pedido in pedidos]
        if not any(todos):
            return 0
        # Implantacao mode: whoever holds the grant receives EVERY notice (one row per holder per notice, the original recipient recorded).
        titulares = sorted(u for u, g in self.repo.listar_permissoes(org_id).items() if GRANT_AVISOS_IMPLANTACAO in g)
        if titulares:
            redirecionados = [(pedido, titulares, (destinos[0] if len(destinos) == 1 else None)) if destinos else (pedido, [], None)
                              for pedido, destinos in zip(pedidos, todos)]
            redirecionados = [(pd, _sem_ator(pd, t), o) for pd, t, o in redirecionados]
            todos = [t for _, t, _ in redirecionados]
        else:
            redirecionados = [(pedido, destinos, None) for pedido, destinos in zip(pedidos, todos)]
        unicos = list(dict.fromkeys(u for d in todos for u in d))
        if not unicos:
            return 0
        lidos = run_parallel(lambda: self.identidade.pessoas(org_id, unicos), *(lambda u=u: self.repo.ler_preferencias(org_id, u) for u in unicos))
        pessoas_all, prefs = lidos[0], dict(zip(unicos, lidos[1:]))
        for pedido, destinos, original in redirecionados:
            pessoas = pessoas_all
            for uid in destinos:
                base = {"org_id": org_id, "processo_id": processo_id, "chave": pedido.chave, "destinatario_user_id": uid, "event_id": event_id,
                        "canal": "whatsapp", "codigo_imovel": pedido.codigo_imovel, "etapa": pedido.etapa}
                if titulares and not (original == uid):                # the holder was the real recipient: an ordinary notice
                    base["destinatario_original_user_id"], base["redirecionado"] = original, True
                if pedido.chave in prefs[uid]:
                    self.repo.registrar_envio({**base, "status": "silenciado"})
                elif not (pessoas.get(uid) or {}).get("telefone"):
                    self.repo.registrar_envio({**base, "status": "sem_telefone"})
                elif getattr(self.sender, "simulado", False):
                    self.repo.registrar_envio({**base, "status": "simulado"})           # dry-run: final, never goes out later
                else:
                    n += int(self.repo.registrar_envio({**base, "status": "pendente"}))
        return n

    async def drenar(self, limite: int = 50) -> dict[str, int]:
        """The outbox consumer: one pass over the pending rows. Returns a tally by outcome."""
        tally: dict[str, int] = {}
        pendentes = self.repo.listar_pendentes(limite)
        arquivados = self.repo.ids_arquivados({str(r["processo_id"]) for r in pendentes if r.get("processo_id")}) if pendentes else set()
        for row in pendentes:
            if not self.repo.reivindicar_envio(row["id"], row["tentativas"]):
                continue                                                    # another consumer took it
            org, uid = row["org_id"], row["destinatario_user_id"]
            if str(row.get("processo_id")) in arquivados:                   # the case was archived after this was queued: it never goes out
                resultado = "silenciado"
            elif row["chave"] in self.repo.ler_preferencias(org, uid):
                resultado = "silenciado"
            else:
                telefone = (self.identidade.pessoas(org, [uid]).get(uid) or {}).get("telefone")
                if not telefone:
                    resultado = "sem_telefone"
                else:
                    texto = texto_do_aviso(row["chave"], codigo_imovel=row.get("codigo_imovel"), etapa=row.get("etapa"),
                                           link=f"{self.link_base}/{row['processo_id']}",
                                           original_user_id=row.get("destinatario_original_user_id"), implantacao=bool(row.get("redirecionado")))
                    try:
                        erro = await self.sender.enviar(org, telefone, texto)
                    except Exception as exc:  # noqa: BLE001 -- one bad notice never stops the drain; the ledger + log record it
                        logger.error("processos: notice %s raised org=%s (%s)", row["chave"], org, type(exc).__name__)
                        erro = f"excecao: {type(exc).__name__}"
                    if erro is None:
                        resultado = "enviado"
                    elif erro == "dry_run":
                        resultado = "simulado"
                    else:
                        resultado = "falhou" if row["tentativas"] + 1 >= MAX_TENTATIVAS else "pendente"
                        logger.error("processos: notice %s not delivered org=%s try=%s: %s", row["chave"], org, row["tentativas"] + 1, erro)
            if resultado != "pendente":
                self.repo.concluir_envio(row["id"], resultado)
            tally[resultado] = tally.get(resultado, 0) + 1
        return tally
