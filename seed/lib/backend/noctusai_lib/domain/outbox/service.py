"""`OutboxService` -- enqueue a write to an external destination, drain it through the destination's handler, ask where it stands.

The domain change and its `enfileirar` happen together (the consumer calls it in the code path that records the domain event);
the outside world is reached only by `drenar`, from a job. Delivery is at-least-once with an idempotency key per message:

- the destination's SWITCH (`switch(org, destino, operacao) -> bool`, the consumer's per-org setting, e.g. SW's
  `vista_escrita_ativa` + `operacoes_permitidas`) OFF => the message is `retido`, never sent, until `liberar_retidas`;
  no switch wired => everything is `retido` (the safe default: an unconfigured outbox writes nothing);
- an operation the handler does not support => `nao_suportado` at once, and `on_nao_suportado(mensagem)` is called -- the
  consumer turns it into human work (a work-queue demand "lançar no Vista") and returns that demand's ref, recorded as the
  `demanda_criada` event (a callback failure is recorded as `demanda_falhou` and retried by `reprocessar_nao_suportadas`);
- a transient failure => `falhou`, retried with jittered exponential backoff (or the vendor's Retry-After), `morta` after
  `max_tentativas`; a definitive refusal or an UNKNOWN outcome of a non-idempotent write => `morta` at once (never blindly
  retried) and `on_morta(mensagem)` is called; a human may `reenfileirar` it.

Every change is an event in `obx_events` (append-only), written in the same transaction as the state it describes.
"""
from __future__ import annotations

import inspect
import logging
import random
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping, Optional, Sequence

from noctusai_lib.domain.jobs.retry_policy import next_retry_at

from .config import OutboxConfig
from .errors import (
    AUTOR_OBRIGATORIO, DESTINO_DESCONHECIDO, IDEM_KEY_DIVERGENTE, IDEM_KEY_OBRIGATORIA, MOTIVO_OBRIGATORIO,
    TRANSICAO_INVALIDA, IllegalTransition, MessageNotFound, OutboxError, StatusMismatch, conflict, invalid,
)
from .handlers import HandlerRegistry
from .store import T_EVENTS, T_MENSAGENS, OutboxStore
from .types import (
    EVENT_DEMANDA_CRIADA, EVENT_DEMANDA_FALHOU, EVENT_ENTREGUE, EVENT_FALHOU, EVENT_LIBERADA, EVENT_MORTA, EVENT_NAO_SUPORTADA,
    EVENT_REENFILEIRADA, EVENT_RETIDA, RESULTADO_DEFINITIVO, RESULTADO_ENTREGUE, RESULTADO_INCERTO, RESULTADO_NAO_SUPORTADO,
    STATUS_ENTREGUE, STATUS_FALHOU, STATUS_MORTA, STATUS_NAO_SUPORTADO, STATUS_PENDENTE, STATUS_RETIDO, DeliveryResult, Mensagem,
)

logger = logging.getLogger(__name__)

DestinationSwitch = Callable[[str, str, str], bool]
MessageHook = Callable[[Mensagem], Optional[str]]

_DESTINO = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
_OPERACAO = re.compile(r"^[a-z][a-z0-9_]*([.][a-z][a-z0-9_]*)*$")
_MAX_ERRO = 500


@dataclass(frozen=True)
class Enfileirada:
    """`enfileirar`'s answer: the message, and whether THIS call created it (False = an idempotent replay)."""

    mensagem: Mensagem
    criada: bool


@dataclass
class DrainReport:
    """What one `drenar` pass did (counts by outcome; `erros` = messages whose handler raised)."""

    reservadas: int = 0
    entregues: int = 0
    falhas: int = 0
    mortas: int = 0
    retidas: int = 0
    nao_suportadas: int = 0
    conflitos: int = 0
    erros: list[str] = field(default_factory=list)


def _never(_org: str, _destino: str, _operacao: str) -> bool:
    return False


class OutboxService:
    def __init__(
        self,
        store: OutboxStore,
        cfg: OutboxConfig,
        registry: HandlerRegistry,
        *,
        switch: Optional[DestinationSwitch] = None,
        on_nao_suportado: Optional[MessageHook] = None,
        on_morta: Optional[MessageHook] = None,
        clock: Optional[Callable[[], datetime]] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self._s, self._cfg, self._registry = store, cfg, registry
        self._switch = switch or _never
        self._on_nao_suportado = on_nao_suportado
        self._on_morta = on_morta
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._rng = rng

    # -- enqueue -----------------------------------------------------------------------------------------------------
    def enfileirar(
        self, org_id: str, *, destino: str, operacao: str, payload: Mapping[str, Any], idem_key: str, motivo: str, autor: str,
        origem_evento_ref: Optional[str] = None,
    ) -> Enfileirada:
        """Queue one write. Idempotent on `idem_key` (per org): a replay returns the existing message (`criada=False`); a replay
        whose destino/operacao/payload differ is refused (`idem_key_divergente`) -- a key names ONE write.

        Agent-originated writes: enqueue only AFTER the approvals organ says `is_approved` (the consumer's gate, ADR §D)."""
        destino, operacao = (destino or "").strip(), (operacao or "").strip()
        if not _DESTINO.match(destino):
            raise invalid("destino", "Destino inválido.")
        if not _OPERACAO.match(operacao) or len(operacao) > 80:
            raise invalid("operacao", "Operação inválida.")
        handler = self._registry.get(destino)
        if handler is None:
            raise OutboxError(DESTINO_DESCONHECIDO, f"Nenhum integrador registrado para o destino {destino!r}.", 422, field="destino")
        if not (motivo or "").strip():
            raise OutboxError(MOTIVO_OBRIGATORIO, "Informe o motivo da alteração (vira a nota no sistema de destino).", 422, field="motivo")
        if not (autor or "").strip():
            raise OutboxError(AUTOR_OBRIGATORIO, "Informe quem pediu a alteração.", 422, field="autor")
        idem_key = (idem_key or "").strip()
        if not idem_key or len(idem_key) > 200:
            raise OutboxError(IDEM_KEY_OBRIGATORIA, "Informe uma chave de idempotência (até 200 caracteres).", 422, field="idem_key")
        if not isinstance(payload, Mapping):
            raise invalid("payload", "O conteúdo deve ser um objeto.")

        if not handler.suporta(operacao):
            status, erro = STATUS_NAO_SUPORTADO, f"o destino {destino} não suporta {operacao}"
        elif not self._switch(str(org_id), destino, operacao):
            status, erro = STATUS_RETIDO, None
        else:
            status, erro = STATUS_PENDENTE, None
        row = {"destino": destino, "operacao": operacao, "payload": dict(payload), "idem_key": idem_key, "motivo": motivo.strip(),
               "autor": autor.strip(), "origem_evento_ref": origem_evento_ref, "status": status, "ultimo_erro": erro}
        out = self._s.ledger.enfileirar(str(org_id), row)
        mensagem = Mensagem.from_row(out["mensagem"])
        if not out.get("criada") and out.get("divergente"):
            raise conflict(IDEM_KEY_DIVERGENTE, "Esta chave de idempotência já foi usada para outra alteração.",
                           mensagem_id=mensagem.id)
        if mensagem.status == STATUS_NAO_SUPORTADO and not self._has_demanda(mensagem):
            self._abrir_demanda(mensagem)
        return Enfileirada(mensagem, bool(out.get("criada")))

    # -- drain -------------------------------------------------------------------------------------------------------
    async def drenar(self, *, limite: int = 50, destinos: Optional[Sequence[str]] = None) -> DrainReport:
        """Claim up to `limite` due messages (cross-org) and deliver each through its destination's handler. Run from a job."""
        report = DrainReport()
        agora = self._clock()
        for row in self._s.ledger.reservar(agora, limite, self._cfg.lease_s, destinos):
            report.reservadas += 1
            m = Mensagem.from_row(row)
            try:
                await self._entregar_uma(m, report)
            except StatusMismatch:
                report.conflitos += 1  # another drainer (or a human) moved it first: theirs wins, nothing is lost
        return report

    async def _entregar_uma(self, m: Mensagem, report: DrainReport) -> None:
        if not self._switch(m.org_id, m.destino, m.operacao):
            # switched OFF after it was queued: hold it, and give back the attempt the claim consumed
            self._mover(m, STATUS_RETIDO, EVENT_RETIDA, tentativas=max(m.tentativas - 1, 0), proxima_tentativa_em=None)
            report.retidas += 1
            return
        handler = self._registry.get(m.destino)
        if handler is None:
            result = DeliveryResult.definitivo(f"nenhum integrador registrado para o destino {m.destino}")
        elif not handler.suporta(m.operacao):
            result = DeliveryResult.nao_suportado()
        else:
            try:
                result = await handler.entregar(m)
            except Exception as exc:  # noqa: BLE001 - a handler bug is a transient failure: recorded, logged, retried, then dead
                logger.exception("outbox handler %s crashed on %s (%s)", m.destino, m.operacao, m.id)
                result = DeliveryResult.transitorio(f"{type(exc).__name__}: {exc}")
                report.erros.append(m.id)
        self._concluir(m, result, report)

    def _concluir(self, m: Mensagem, result: DeliveryResult, report: DrainReport) -> None:
        erro = (result.erro or "")[:_MAX_ERRO] or None
        if result.resultado == RESULTADO_ENTREGUE:
            self._mover(m, STATUS_ENTREGUE, EVENT_ENTREGUE, resposta=dict(result.resposta or {}), ultimo_erro=None,
                        proxima_tentativa_em=None, detalhe=dict(result.resposta or {}) or None)
            report.entregues += 1
        elif result.resultado == RESULTADO_NAO_SUPORTADO:
            moved = self._mover(m, STATUS_NAO_SUPORTADO, EVENT_NAO_SUPORTADA, ultimo_erro=erro, proxima_tentativa_em=None)
            self._abrir_demanda(moved)
            report.nao_suportadas += 1
        elif result.resultado in (RESULTADO_DEFINITIVO, RESULTADO_INCERTO) or m.tentativas >= self._cfg.max_tentativas:
            if result.resultado == RESULTADO_INCERTO:
                erro = f"resultado_incerto: {erro} -- confira no destino antes de reenfileirar"[:_MAX_ERRO]
            elif result.resultado not in (RESULTADO_DEFINITIVO,):
                erro = f"tentativas_esgotadas ({m.tentativas}): {erro}"[:_MAX_ERRO]
            moved = self._mover(m, STATUS_MORTA, EVENT_MORTA, ultimo_erro=erro, proxima_tentativa_em=None,
                                resposta=dict(result.resposta) if result.resposta else None, detalhe={"resultado": result.resultado})
            report.mortas += 1
            self._chamar(self._on_morta, moved, "on_morta")
        else:
            backoff = next_retry_at(max(m.tentativas - 1, 0), self._cfg.retry, self._clock(), rng=self._rng)
            if result.retry_after_s:
                backoff = max(backoff, self._clock() + timedelta(seconds=float(result.retry_after_s)))
            self._mover(m, STATUS_FALHOU, EVENT_FALHOU, ultimo_erro=erro, proxima_tentativa_em=backoff.isoformat(),
                        detalhe={"retry_after_s": result.retry_after_s} if result.retry_after_s else None)
            report.falhas += 1

    # -- human / switch actions --------------------------------------------------------------------------------------
    def liberar_retidas(self, org_id: str, destino: str, *, autor: str, operacao: Optional[str] = None) -> int:
        """The switch was turned ON: every `retido` message of (org, destino[, operacao]) whose switch now says yes goes back
        to `pendente`. Returns how many moved."""
        eq: dict[str, Any] = {"status": STATUS_RETIDO, "destino": destino}
        if operacao:
            eq["operacao"] = operacao
        moved = 0
        for row in self._s.tables.select(T_MENSAGENS, str(org_id), eq=eq, order=[("created_at", False)]):
            m = Mensagem.from_row(row)
            if not self._switch(m.org_id, m.destino, m.operacao):
                continue
            try:
                self._mover(m, STATUS_PENDENTE, EVENT_LIBERADA, autor=autor, proxima_tentativa_em=None, check_attempt=False)
                moved += 1
            except StatusMismatch:
                continue
        return moved

    def reenfileirar(self, org_id: str, mensagem_id: str, *, autor: str, motivo: str) -> Mensagem:
        """A human re-queues a dead letter (after checking the destination). Attempts restart from 0."""
        if not (motivo or "").strip():
            raise OutboxError(MOTIVO_OBRIGATORIO, "Informe por que a mensagem volta para a fila.", 422, field="motivo")
        m = self.obter(org_id, mensagem_id)
        return self._mover(m, STATUS_PENDENTE, EVENT_REENFILEIRADA, autor=autor, nota=motivo.strip(), tentativas=0,
                           proxima_tentativa_em=None, ultimo_erro=None, check_attempt=False)

    def reprocessar_nao_suportadas(self, org_id: str) -> int:
        """Re-fire `on_nao_suportado` for every `nao_suportado` message with no `demanda_criada` yet. Returns how many opened."""
        opened = 0
        for row in self._s.tables.select(T_MENSAGENS, str(org_id), eq={"status": STATUS_NAO_SUPORTADO}):
            m = Mensagem.from_row(row)
            if not self._has_demanda(m) and self._abrir_demanda(m):
                opened += 1
        return opened

    # -- reads -------------------------------------------------------------------------------------------------------
    def obter(self, org_id: str, mensagem_id: str) -> Mensagem:
        row = self._s.tables.get(T_MENSAGENS, str(org_id), str(mensagem_id))
        if row is None:
            raise OutboxError("nao_encontrada", "Mensagem não encontrada.", 404)
        return Mensagem.from_row(row)

    def listar(self, org_id: str, *, status: Optional[str] = None, destino: Optional[str] = None, limit: int = 100) -> list[Mensagem]:
        eq = {k: v for k, v in (("status", status), ("destino", destino)) if v}
        rows = self._s.tables.select(T_MENSAGENS, str(org_id), eq=eq, order=[("created_at", True)], limit=max(1, min(limit, 500)))
        return [Mensagem.from_row(r) for r in rows]

    def eventos(self, org_id: str, mensagem_id: str) -> list[dict]:
        """The message's audit trail, oldest first."""
        return self._s.tables.select(T_EVENTS, str(org_id), eq={"mensagem_id": str(mensagem_id)}, order=[("created_at", False)])

    # -- internals ---------------------------------------------------------------------------------------------------
    def _mover(self, m: Mensagem, para: Optional[str], evento: str, *, autor: Optional[str] = None, nota: Optional[str] = None,
               detalhe: Optional[Mapping[str, Any]] = None, check_attempt: bool = True, **patch: Any) -> Mensagem:
        row: dict[str, Any] = {"de": m.status, "para": para, "evento": evento, "autor": autor, "nota": nota,
                               "detalhe": dict(detalhe) if detalhe else None, **patch}
        if check_attempt:
            row["tentativa_esperada"] = m.tentativas
        try:
            out = self._s.ledger.transicionar(m.org_id, m.id, row)
        except IllegalTransition as exc:
            raise OutboxError(TRANSICAO_INVALIDA, f"A mensagem está {m.status} e não pode ir para {para}.", 409) from exc
        except MessageNotFound as exc:
            raise OutboxError("nao_encontrada", "Mensagem não encontrada.", 404) from exc
        return Mensagem.from_row(out["mensagem"])

    def _has_demanda(self, m: Mensagem) -> bool:
        return any(e["evento"] == EVENT_DEMANDA_CRIADA for e in self.eventos(m.org_id, m.id))

    def _abrir_demanda(self, m: Mensagem) -> bool:
        """`on_nao_suportado(m)` -> the demand ref, recorded as `demanda_criada`; a failure is recorded as `demanda_falhou`."""
        if self._on_nao_suportado is None:
            return False
        try:
            ref = self._on_nao_suportado(m)
            if inspect.isawaitable(ref):
                raise TypeError("on_nao_suportado must be synchronous (enqueue is called inside the domain transaction path)")
        except Exception as exc:  # noqa: BLE001 - recorded as an event + logged; `reprocessar_nao_suportadas` retries it
            logger.exception("outbox on_nao_suportado failed for %s", m.id)
            self._mover(m, None, EVENT_DEMANDA_FALHOU, nota=f"{type(exc).__name__}: {exc}"[:_MAX_ERRO], check_attempt=False)
            return False
        self._mover(m, None, EVENT_DEMANDA_CRIADA, nota=str(ref) if ref else None, check_attempt=False)
        return True

    @staticmethod
    def _chamar(hook: Optional[MessageHook], m: Mensagem, name: str) -> None:
        if hook is None:
            return
        try:
            hook(m)
        except Exception:  # noqa: BLE001 - the dead letter is already recorded; a failing notifier must not undo it
            logger.exception("outbox %s hook failed for %s", name, m.id)


__all__ = ["DestinationSwitch", "DrainReport", "Enfileirada", "MessageHook", "OutboxService"]
