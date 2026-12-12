"""The per-org MONTHLY extraction budget -- a cap on what reading documents with a model may cost one organization.

ONE METER, NOT A SECOND ONE. Spend is read from the central ledger `public.ai_usage` (the same rows the org-wide LLM budget
`integrations.llm.budget` and the spend guard read), filtered to this organ's `feature` (`FEATURE_EXTRACAO`), month to date
in UTC. This module owns only what the ledger cannot say: the LIMIT (a per-org row, default `ORCAMENTO_PADRAO_BRL`), the
thresholds and the once-per-threshold-per-month owner notice.

BEHAVIOUR
- Every extraction run asks `verificar(org_id)` first. Under the limit: nothing changes.
- Notices to the owner (never to a customer) at 80 / 90 / 95 / 100 % of the limit, ONCE per threshold per month: a claim row
  (`org_id, mes, limiar` primary key) is inserted BEFORE sending, so two concurrent runs cannot both announce. A notice that
  could not be delivered releases its claim, so the next run retries it. When spend jumps over several thresholds at once,
  ONE message goes out (the highest) and the lower ones are marked, so they do not fire later.
- At 100 % `verificar` returns `permitido=False`: the runner wraps the run in `sem_leitura_paga()` (free PDF text layer
  only; no vision / LLM call). The upload still succeeds, the document stays `pendente` with the reason
  `orcamento_esgotado`, and the sweep re-runs it when the next month's meter starts, or when the owner raises the limit
  (`definir` invalidates the cache, so the raise takes effect on the next run).
- FAIL-CLOSED ON AN UNKNOWN METER, LOUDLY: when the limit or the spend cannot be read, the last verdict of that org is reused
  while it is fresh (`lkg_max_age_s`); with none, paid reads are refused (`orcamento_indisponivel`) and an ERROR is
  logged. Refusing is safe here because a deferred document is only delayed, never lost.

Seams (Protocol / Fake / Real / factory): `ConfigStore`, `SpendReader`, `AlertStore`, `BudgetNotifier`.
"""
from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Callable, Optional, Protocol

import anyio.to_thread

logger = logging.getLogger(__name__)

__all__ = [
    "ALERTS_TABLE",
    "CONFIG_TABLE",
    "FEATURE_EXTRACAO",
    "InMemoryAlertStore",
    "InMemoryConfigStore",
    "InMemorySpendReader",
    "LIMIARES",
    "LedgerSpendReader",
    "ORCAMENTO_MAXIMO_BRL",
    "ORCAMENTO_PADRAO_BRL",
    "OrcamentoExtracao",
    "OwnerLineNotifier",
    "RecordingNotifier",
    "TableAlertStore",
    "TableConfigStore",
    "VereditoOrcamento",
    "mensagem_alerta",
]

CONFIG_TABLE = "document_extraction_org_config"
ALERTS_TABLE = "document_extraction_budget_alerts"

#: The `ai_usage.feature` every extraction run is attributed to (set by the runner).
FEATURE_EXTRACAO = "documento_extracao"
#: Owner decision (2026-12): one Consultoria starts with R$ 200 a month.
ORCAMENTO_PADRAO_BRL = 200.0
ORCAMENTO_MAXIMO_BRL = 1_000_000.0
#: Percent of the limit at which the owner is told (once each per month). 100 also stops the paid reads.
LIMIARES = (80, 90, 95, 100)

_MOTIVO_ESGOTADO = "orcamento_esgotado"
_MOTIVO_INDISPONIVEL = "orcamento_indisponivel"


@dataclass(frozen=True)
class VereditoOrcamento:
    permitido: bool
    orcamento_brl: float
    gasto_brl: float
    #: spend / limit, 0..n (1.0 == 100 %)
    uso: float
    #: Highest threshold reached (80/90/95/100), None below 80 %.
    limiar: Optional[int] = None
    #: None when allowed; `orcamento_esgotado` / `orcamento_indisponivel` when not.
    motivo: Optional[str] = None


# ── seams ────────────────────────────────────────────────────────────────────────────────────────────────────────


class ConfigStore(Protocol):
    def get(self, org_id: str) -> Optional[float]:
        """The org's monthly limit in BRL, or None when never set (the default applies). Raises on a failed read."""

    def set(self, org_id: str, valor_brl: float, por: Optional[str]) -> None:
        """Upsert the limit. `por` = the acting user's id (an id, never a name)."""


class SpendReader(Protocol):
    def gasto_mes_brl(self, org_id: str, inicio: datetime, fim: datetime) -> float:
        """BRL spent on extraction by the org in [inicio, fim]. Raises on a failed read."""


class AlertStore(Protocol):
    def claim(self, org_id: str, mes: date, limiar: int, gasto_brl: float, orcamento_brl: float) -> bool:
        """True when this call is the FIRST for (org, month, threshold); False when it was already claimed."""

    def release(self, org_id: str, mes: date, limiar: int) -> None:
        """Give a claim back (the notice could not be delivered)."""


class BudgetNotifier(Protocol):
    def notificar(self, org_id: str, limiar: int, gasto_brl: float, orcamento_brl: float) -> bool:
        """Tell the OWNER. True when delivered. Never reaches a customer."""


class InMemoryConfigStore:
    def __init__(self) -> None:
        self.valores: dict[str, float] = {}
        self.fail_with: Optional[Exception] = None
        self.por: dict[str, Optional[str]] = {}

    def get(self, org_id: str) -> Optional[float]:
        if self.fail_with is not None:
            raise self.fail_with
        return self.valores.get(str(org_id))

    def set(self, org_id: str, valor_brl: float, por: Optional[str]) -> None:
        self.valores[str(org_id)] = float(valor_brl)
        self.por[str(org_id)] = por


class InMemorySpendReader:
    def __init__(self) -> None:
        self.gasto: dict[str, float] = {}
        self.fail_with: Optional[Exception] = None
        self.reads = 0

    def gasto_mes_brl(self, org_id: str, inicio: datetime, fim: datetime) -> float:
        self.reads += 1
        if self.fail_with is not None:
            raise self.fail_with
        return self.gasto.get(str(org_id), 0.0)


class InMemoryAlertStore:
    def __init__(self) -> None:
        self.claims: dict[tuple[str, date, int], tuple[float, float]] = {}

    def claim(self, org_id, mes, limiar, gasto_brl, orcamento_brl) -> bool:
        chave = (str(org_id), mes, int(limiar))
        if chave in self.claims:
            return False
        self.claims[chave] = (gasto_brl, orcamento_brl)
        return True

    def release(self, org_id, mes, limiar) -> None:
        self.claims.pop((str(org_id), mes, int(limiar)), None)


class RecordingNotifier:
    """Fake -- records every notice; `entregue=False` simulates a failed delivery."""

    def __init__(self, entregue: bool = True) -> None:
        self.entregue = entregue
        self.enviados: list[tuple[str, int, float, float]] = []

    def notificar(self, org_id, limiar, gasto_brl, orcamento_brl) -> bool:
        self.enviados.append((str(org_id), int(limiar), gasto_brl, orcamento_brl))
        return self.entregue


class TableConfigStore:
    """Real -- `document_extraction_org_config` through the product's client (`table(name)` -> builder)."""

    def __init__(self, table: Callable[[str], Any]) -> None:
        self._table = table

    def get(self, org_id: str) -> Optional[float]:
        rows = self._table(CONFIG_TABLE).select("orcamento_mensal_brl").eq("org_id", str(org_id)).limit(1).execute().data or []
        if not rows or rows[0].get("orcamento_mensal_brl") is None:
            return None
        return float(rows[0]["orcamento_mensal_brl"])

    def set(self, org_id: str, valor_brl: float, por: Optional[str]) -> None:
        self._table(CONFIG_TABLE).upsert(
            {
                "org_id": str(org_id),
                "orcamento_mensal_brl": round(float(valor_brl), 2),
                "atualizado_por": por,
                "atualizado_em": datetime.now(timezone.utc).isoformat(),
            },
            on_conflict="org_id",
        ).execute()


class TableAlertStore:
    """Real -- the claim IS the INSERT: the `(org_id, mes, limiar)` primary key makes the second one fail."""

    def __init__(self, table: Callable[[str], Any]) -> None:
        self._table = table

    def claim(self, org_id, mes, limiar, gasto_brl, orcamento_brl) -> bool:
        try:
            self._table(ALERTS_TABLE).insert(
                {
                    "org_id": str(org_id),
                    "mes": mes.isoformat(),
                    "limiar": int(limiar),
                    "gasto_brl": round(float(gasto_brl), 2),
                    "orcamento_brl": round(float(orcamento_brl), 2),
                }
            ).execute()
        except Exception as exc:  # noqa: BLE001 - only a duplicate key means "already claimed"; anything else re-raised
            texto = str(exc)
            if "23505" in texto or "duplicate key" in texto.lower() or "already exists" in texto.lower():
                return False
            raise
        return True

    def release(self, org_id, mes, limiar) -> None:
        self._table(ALERTS_TABLE).delete().eq("org_id", str(org_id)).eq("mes", mes.isoformat()).eq(
            "limiar", int(limiar)
        ).execute()


def _usd_to_brl() -> float:
    raw = os.environ.get("LLM_USD_TO_BRL")
    try:
        return float(raw) if raw else 5.0
    except ValueError:
        logger.warning("document_extraction.budget: LLM_USD_TO_BRL=%r is not a number; using 5.0", raw)
        return 5.0


class LedgerSpendReader:
    """Real -- month-to-date `cost_brl` of `public.ai_usage` for the org's extraction rows (no second meter).

    `core_client_factory()` returns a `public`-schema service client (the product's `get_core_client`)."""

    def __init__(self, core_client_factory: Callable[[], Any]) -> None:
        self._factory = core_client_factory

    def gasto_mes_brl(self, org_id: str, inicio: datetime, fim: datetime) -> float:
        from noctusai_lib.integrations.llm.ledger_read import read_ai_usage_rows

        rows = read_ai_usage_rows(
            self._factory(), start=inicio, end=fim, org_id=str(org_id), feature=FEATURE_EXTRACAO,
            columns="id,cost_usd,cost_brl",
        )
        taxa = _usd_to_brl()
        total = 0.0
        for r in rows:
            brl = r.get("cost_brl")
            total += float(brl) if brl is not None else float(r.get("cost_usd") or 0) * taxa
        return total


def mensagem_alerta(limiar: int, gasto_brl: float, orcamento_brl: float) -> str:
    """The owner-facing text (pt-BR). Figures and a threshold only -- no document, person or organisation data."""
    base = (
        f"Leitura de documentos: {limiar}% do orçamento mensal usado "
        f"(R$ {gasto_brl:,.2f} de R$ {orcamento_brl:,.2f})."
    ).replace(",", "X").replace(".", ",").replace("X", ".")
    if limiar >= 100:
        return (
            base + " As leituras pagas foram pausadas: os documentos novos ficam pendentes e voltam a ser lidos no próximo mês "
            "ou quando o limite for aumentado. A leitura gratuita do texto do PDF continua."
        )
    return base + " Ao chegar em 100% as leituras pagas são pausadas até o próximo mês ou até o limite ser aumentado."


class OwnerLineNotifier:
    """Real -- the owner's WhatsApp line through the declared-kind gate (`notification_catalog.notify_owner`).

    The product declares the kind (`kind`) in its own `notification_kinds.py`. The recipient list is the platform owner's,
    never a customer's. Delivery = at least one recipient delivered."""

    def __init__(self, product: str, kind: str) -> None:
        self._product = product
        self._kind = kind

    def notificar(self, org_id: str, limiar: int, gasto_brl: float, orcamento_brl: float) -> bool:
        from noctusai_lib.domain.notification_catalog import notify_owner

        resultado = notify_owner(
            self._product, self._kind, mensagem_alerta(limiar, gasto_brl, orcamento_brl), org_id=org_id,
        )
        return getattr(resultado, "delivered", 0) > 0 or getattr(resultado, "status", "") == "suppressed"


# ── the budget ───────────────────────────────────────────────────────────────────────────────────────────────────


def _mes_utc(agora: datetime) -> date:
    return date(agora.year, agora.month, 1)


class OrcamentoExtracao:
    def __init__(
        self,
        *,
        config: ConfigStore,
        spend: SpendReader,
        alerts: AlertStore,
        notifier: BudgetNotifier,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        clock: Callable[[], float] = time.monotonic,
        ttl_s: float = 30.0,
        lkg_max_age_s: float = 900.0,
        padrao_brl: float = ORCAMENTO_PADRAO_BRL,
    ) -> None:
        self._config, self._spend, self._alerts, self._notifier = config, spend, alerts, notifier
        self._now, self._clock = now, clock
        self._ttl, self._lkg_max_age = ttl_s, lkg_max_age_s
        self._padrao = padrao_brl
        #: org -> (monotonic, mes, orcamento, gasto)
        self._cache: dict[str, tuple[float, date, float, float]] = {}
        #: org -> (monotonic, veredito) -- the last SUCCESSFUL one
        self._lkg: dict[str, tuple[float, VereditoOrcamento]] = {}

    def invalidar(self, org_id: Optional[str] = None) -> None:
        if org_id is None:
            self._cache.clear()
        else:
            self._cache.pop(str(org_id), None)

    # -- the verdict ------------------------------------------------------------------------------------------------

    def _ler_sync(self, org_id: str, fresco: bool) -> tuple[date, float, float]:
        agora = self._now()
        mes = _mes_utc(agora)
        quente = self._cache.get(org_id)
        if quente and not fresco and quente[1] == mes and self._clock() - quente[0] < self._ttl:
            return mes, quente[2], quente[3]
        valor = self._config.get(org_id)
        orcamento = float(valor) if valor is not None else self._padrao
        inicio = datetime(mes.year, mes.month, 1, tzinfo=timezone.utc)
        gasto = float(self._spend.gasto_mes_brl(org_id, inicio, agora))
        self._cache[org_id] = (self._clock(), mes, orcamento, gasto)
        return mes, orcamento, gasto

    @staticmethod
    def _veredito(orcamento: float, gasto: float) -> VereditoOrcamento:
        uso = (gasto / orcamento) if orcamento > 0 else float("inf")
        limiar = max((l for l in LIMIARES if uso * 100 >= l), default=None)
        esgotado = limiar == 100
        return VereditoOrcamento(
            permitido=not esgotado, orcamento_brl=orcamento, gasto_brl=gasto, uso=uso, limiar=limiar,
            motivo=_MOTIVO_ESGOTADO if esgotado else None,
        )

    def _avisar_sync(self, org_id: str, mes: date, v: VereditoOrcamento) -> None:
        if v.limiar is None:
            return
        novos: list[int] = []
        for l in LIMIARES:
            if l <= v.limiar and self._alerts.claim(org_id, mes, l, v.gasto_brl, v.orcamento_brl):
                novos.append(l)
        if not novos:
            return
        try:
            entregue = self._notifier.notificar(org_id, max(novos), v.gasto_brl, v.orcamento_brl)
        except Exception:  # noqa: BLE001 - release the claims so the next run retries; the failure is logged
            logger.exception("document_extraction.budget: owner notice failed org=%s limiar=%s", org_id, max(novos))
            entregue = False
        if not entregue:
            logger.warning("document_extraction.budget: owner notice not delivered org=%s limiar=%s; will retry", org_id, max(novos))
            for l in novos:
                self._alerts.release(org_id, mes, l)

    def _verificar_sync(self, org_id: str, fresco: bool) -> VereditoOrcamento:
        try:
            mes, orcamento, gasto = self._ler_sync(org_id, fresco)
        except Exception as exc:  # noqa: BLE001 - never silently open: last-known verdict while fresh, else refuse paid reads
            guardado = self._lkg.get(org_id)
            if guardado and self._clock() - guardado[0] < self._lkg_max_age:
                logger.error("document_extraction.budget: meter unreadable for org=%s (%s); using the last verdict", org_id, exc)
                return guardado[1]
            logger.error("document_extraction.budget: meter unreadable for org=%s (%s); paid reads refused", org_id, exc)
            return VereditoOrcamento(
                permitido=False, orcamento_brl=0.0, gasto_brl=0.0, uso=float("inf"), limiar=None, motivo=_MOTIVO_INDISPONIVEL,
            )
        veredito = self._veredito(orcamento, gasto)
        self._lkg[org_id] = (self._clock(), veredito)
        try:
            self._avisar_sync(org_id, mes, veredito)
        except Exception:  # noqa: BLE001 - a notice problem never changes the verdict; logged, retried next run
            logger.exception("document_extraction.budget: notice bookkeeping failed org=%s", org_id)
        return veredito

    async def verificar(self, org_id: Any, *, fresco: bool = False) -> VereditoOrcamento:
        """The org's verdict now (cached `ttl_s`; `fresco=True` re-reads, used right after a run). Never raises."""
        org = str(org_id)
        return await anyio.to_thread.run_sync(self._verificar_sync, org, fresco)

    # -- the config surface -----------------------------------------------------------------------------------------

    async def estado(self, org_id: Any) -> dict[str, Any]:
        """What a screen shows: limit, spend, percent, the thresholds, and whether the limit is the default."""
        org = str(org_id)

        def _ler() -> dict[str, Any]:
            configurado = self._config.get(org)
            v = self._verificar_sync(org, True)
            return {
                "orcamento_mensal_brl": configurado if configurado is not None else self._padrao,
                "padrao": configurado is None,
                "gasto_mes_brl": round(v.gasto_brl, 2),
                "uso_percentual": round(v.uso * 100, 1) if v.uso != float("inf") else None,
                "limiar_atual": v.limiar,
                "leitura_paga_permitida": v.permitido,
                "limiares": list(LIMIARES),
            }

        return await anyio.to_thread.run_sync(_ler)

    async def definir(self, org_id: Any, valor_brl: float, por: Optional[str] = None) -> None:
        """Set the org's monthly limit. Raises `ValueError` outside (0, ORCAMENTO_MAXIMO_BRL]."""
        valor = float(valor_brl)
        if not (0 < valor <= ORCAMENTO_MAXIMO_BRL):
            raise ValueError(f"orcamento_mensal_brl deve estar entre 0 (exclusivo) e {ORCAMENTO_MAXIMO_BRL:.0f}")
        await anyio.to_thread.run_sync(self._config.set, str(org_id), valor, por)
        self.invalidar(str(org_id))
        self._lkg.pop(str(org_id), None)
