"""`WorkQueueService` -- org-scoped reads + thin callers of the atomic, event-writing ledger.

The ledger (RPCs / their Fake) is the authority: state change + immutable event in ONE transaction. Python validates shape,
checks what Postgres cannot see -- a responsavel is a REAL principal of the org (`principal_validator`, wired by the host over
org membership for users and the agent registry for agents) -- maps refusals onto HTTP errors, and runs the seams:

* `ResponsavelResolver` -- who gets a NEW demand. Default `ManualResponsavelResolver` (nobody: a human assigns). The
  `AssignmentResponsavelResolver` delegates to the assignment organ (`subject_kind='demanda'`, the org's strategy).
* `on_event(org_id, evento, demanda)` -- called after every event actually written (never on a replay). A side effect: a
  failing hook is logged, never undoes the write (the event is already committed).

The per-frente ACCESS gate is not here: producers (automations, agents' own gated tools) call the service directly; the HTTP
router applies `FrontAccess` on every route.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence, runtime_checkable

from .config import WorkQueueConfig
from .errors import FILTRO_INVALIDO, RESPONSAVEL_INVALIDO, from_refusal, invalid, not_found
from .store import T_DEMANDAS, T_EVENTS, T_NIVEIS, WorkQueueStore
from .types import ABERTAS, ATOR_SISTEMA, INTENTS, PRINCIPAL_KINDS, SITUACOES

logger = logging.getLogger(__name__)

#: `situacao` filter values beyond the four situacoes.
FILTRO_ABERTAS = "abertas"
FILTRO_TODAS = "todas"
MAX_PAGE = 200


@dataclass(frozen=True)
class Principal:
    """Whoever owns or acts on a demand: `kind` user | agent (| `sistema` as an ACTOR only), `id` its stable id/key."""

    kind: str
    id: Optional[str]

    @classmethod
    def sistema(cls, nome: str) -> "Principal":
        return cls(ATOR_SISTEMA, nome)


@runtime_checkable
class ResponsavelResolver(Protocol):
    """Who should own a just-created demand. `None` = nobody yet (a human triages)."""

    def resolver(self, org_id: str, demanda: Mapping[str, Any]) -> Optional[tuple[Principal, str]]: ...


class ManualResponsavelResolver:
    """The default strategy (`manual`): a new demand starts unassigned."""

    def resolver(self, org_id: str, demanda: Mapping[str, Any]) -> Optional[tuple[Principal, str]]:
        return None


class AssignmentResponsavelResolver:
    """Delegates to the assignment organ: `assign(subject_kind='demanda', subject_id=<id>, source=<frente>)` with the org's
    strategy. A pick is a USER principal (the assignment organ distributes people); no candidate = unassigned."""

    SUBJECT_KIND = "demanda"

    def __init__(self, assignment_service: Any) -> None:
        self._svc = assignment_service

    def resolver(self, org_id: str, demanda: Mapping[str, Any]) -> Optional[tuple[Principal, str]]:
        out = self._svc.assign(org_id, subject_kind=self.SUBJECT_KIND, subject_id=str(demanda["id"]), source=demanda.get("frente"))
        if not out.get("assigned"):
            return None
        return Principal("user", str(out["user_id"])), str(out.get("strategy") or "assignment")


PrincipalValidator = Callable[[str, Principal], bool]
EventHook = Callable[[str, Mapping[str, Any], Mapping[str, Any]], None]


def _iso(value: Any) -> Any:
    if isinstance(value, datetime):
        return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    return value


def _clean_args(args: Mapping[str, Any]) -> dict:
    return {k: _iso(v) for k, v in args.items()}


class WorkQueueService:
    def __init__(
        self,
        store: WorkQueueStore,
        cfg: WorkQueueConfig,
        *,
        principal_validator: PrincipalValidator,
        resolver: Optional[ResponsavelResolver] = None,
        on_event: Optional[EventHook] = None,
    ) -> None:
        self._s, self._cfg = store, cfg
        self._valid = principal_validator
        self._resolver = resolver or ManualResponsavelResolver()
        self._on_event = on_event

    @property
    def cfg(self) -> WorkQueueConfig:
        return self._cfg

    # -- plumbing ------------------------------------------------------------------------------------------------
    def _done(self, org_id: str, payload: Mapping[str, Any]) -> dict:
        if payload.get("status") == "refused":
            raise from_refusal(dict(payload))
        if payload.get("status") not in ("ok", "replayed") or not isinstance(payload.get("demanda"), Mapping):
            raise RuntimeError(f"work_queue ledger answered an unexpected payload: {payload!r}")
        if payload["status"] == "ok" and self._on_event is not None:
            try:
                self._on_event(org_id, payload["evento"], payload["demanda"])
            except Exception:  # noqa: BLE001 - a side-effect hook never undoes a committed event; it is logged loudly
                logger.exception("work_queue on_event hook failed (org=%s evento=%s)", org_id, payload["evento"].get("evento"))
        return dict(payload["demanda"])

    def _check_principal(self, org_id: str, principal: Principal) -> Principal:
        if principal.kind not in PRINCIPAL_KINDS or not (principal.id or "").strip() or not self._valid(org_id, principal):
            raise invalid("responsavel", "Responsável inválido: informe um usuário ativo da organização ou um agente habilitado.",
                          code=RESPONSAVEL_INVALIDO)
        return principal

    # -- levels --------------------------------------------------------------------------------------------------
    def ensure_niveis(self, org_id: str) -> None:
        """Lazily seed the org's four levels the first time it has none (an org edit is never overwritten)."""
        if self._s.tables.select(T_NIVEIS, org_id, limit=1):
            return
        rows = [{"nivel": n.nivel, "rotulo": n.rotulo, "prazo_padrao_segundos": n.prazo_segundos} for n in self._cfg.niveis]
        self._s.ledger.semear_niveis(org_id, rows)

    def list_niveis(self, org_id: str) -> list[dict]:
        self.ensure_niveis(org_id)
        return self._s.tables.select(T_NIVEIS, org_id, order=[("nivel", False)])

    def definir_nivel(self, org_id: str, nivel: int, *, rotulo: Optional[str] = None, prazo_padrao_segundos: Any = ...) -> dict:
        """Edit one level's label and/or default deadline (`prazo_padrao_segundos=None` = no default)."""
        self.ensure_niveis(org_id)
        row = next(iter(self._s.tables.select(T_NIVEIS, org_id, eq={"nivel": int(nivel)})), None)
        if row is None:
            raise not_found("Nível")
        patch: dict[str, Any] = {}
        if rotulo is not None:
            patch["rotulo"] = rotulo
        if prazo_padrao_segundos is not ...:
            patch["prazo_padrao_segundos"] = prazo_padrao_segundos
        if not patch:
            return row
        return self._s.tables.update(T_NIVEIS, org_id, row["id"], patch) or row

    # -- writes --------------------------------------------------------------------------------------------------
    def criar(self, org_id: str, dados: Mapping[str, Any], *, ator: Principal, responsavel: Optional[Principal] = None) -> dict:
        """Create a demand (`criada`) and, when an owner is known or the resolver picks one, assign it (`atribuida`)."""
        if responsavel is not None:
            self._check_principal(org_id, responsavel)
        row = {k: _iso(v) for k, v in dados.items() if v is not None}
        payload = self._s.ledger.criar(org_id, row, ator.kind, ator.id)
        replayed = payload.get("status") == "replayed"
        demanda = self._done(org_id, payload)
        if replayed or demanda.get("responsavel_id") is not None:
            return demanda  # a replayed producer key never re-runs the assignment
        pick = (responsavel, "manual") if responsavel is not None else self._resolver.resolver(org_id, demanda)
        if pick is None:
            return demanda
        who, criterio = pick
        return self.aplicar(org_id, "atribuida", demanda["id"], ator=ator,
                            args={"responsavel_kind": who.kind, "responsavel_id": who.id, "criterio": criterio})

    def aplicar(self, org_id: str, evento: str, demanda_id: Any, *, ator: Principal, args: Optional[Mapping[str, Any]] = None) -> dict:
        """Run one lifecycle intent (`evento` is a key of `types.INTENTS`)."""
        if evento not in INTENTS:
            raise ValueError(f"unknown work_queue intent {evento!r}")
        args = _clean_args(args or {})
        if evento in ("atribuida", "reatribuida"):
            self._check_principal(org_id, Principal(str(args.get("responsavel_kind") or ""), args.get("responsavel_id")))
        return self._done(org_id, self._s.ledger.aplicar(org_id, evento, str(demanda_id), ator.kind, ator.id, args))

    def triar(self, org_id: str, demanda_id: Any, *, ator: Principal, **campos: Any) -> dict:
        return self.aplicar(org_id, "triada", demanda_id, ator=ator, args=campos)

    def atribuir(self, org_id: str, demanda_id: Any, responsavel: Principal, *, ator: Principal, criterio: str = "manual") -> dict:
        return self.aplicar(org_id, "atribuida", demanda_id, ator=ator,
                            args={"responsavel_kind": responsavel.kind, "responsavel_id": responsavel.id, "criterio": criterio})

    def reatribuir(self, org_id: str, demanda_id: Any, responsavel: Principal, *, ator: Principal, criterio: str = "manual") -> dict:
        return self.aplicar(org_id, "reatribuida", demanda_id, ator=ator,
                            args={"responsavel_kind": responsavel.kind, "responsavel_id": responsavel.id, "criterio": criterio})

    def definir_proxima_acao(self, org_id: str, demanda_id: Any, proxima_acao: str, *, ator: Principal, **extra: Any) -> dict:
        return self.aplicar(org_id, "proxima_acao_definida", demanda_id, ator=ator, args={"proxima_acao": proxima_acao, **extra})

    def aguardar_terceiro(self, org_id: str, demanda_id: Any, *, ator: Principal, **extra: Any) -> dict:
        return self.aplicar(org_id, "aguardando_terceiro", demanda_id, ator=ator, args=extra)

    def registrar_retorno(self, org_id: str, demanda_id: Any, retorno: str, *, ator: Principal) -> dict:
        return self.aplicar(org_id, "retorno_registrado", demanda_id, ator=ator, args={"retorno": retorno})

    def cobrar_retorno(self, org_id: str, demanda_id: Any, *, ator: Principal, **extra: Any) -> dict:
        return self.aplicar(org_id, "retorno_cobrado", demanda_id, ator=ator, args=extra)

    def concluir(self, org_id: str, demanda_id: Any, *, ator: Principal) -> dict:
        return self.aplicar(org_id, "concluida", demanda_id, ator=ator)

    def reabrir(self, org_id: str, demanda_id: Any, *, ator: Principal) -> dict:
        return self.aplicar(org_id, "reaberta", demanda_id, ator=ator)

    def cancelar(self, org_id: str, demanda_id: Any, *, ator: Principal) -> dict:
        return self.aplicar(org_id, "cancelada", demanda_id, ator=ator)

    def propor_agente(self, org_id: str, demanda_id: Any, aprovacao_ref: str, *, ator: Principal) -> dict:
        """An AGENT records that it proposed an action, pending the human approval `aprovacao_ref` (approvals organ)."""
        return self.aplicar(org_id, "proposta_agente", demanda_id, ator=ator, args={"aprovacao_ref": aprovacao_ref})

    # -- reads ---------------------------------------------------------------------------------------------------
    def get(self, org_id: str, demanda_id: Any) -> dict:
        row = self._s.tables.get(T_DEMANDAS, org_id, str(demanda_id))
        if row is None:
            raise not_found("Demanda")
        return row

    def eventos(self, org_id: str, demanda_id: Any) -> list[dict]:
        self.get(org_id, demanda_id)  # 404 for a foreign / missing id before reading its history
        return self._s.tables.select(T_EVENTS, org_id, eq={"demanda_id": str(demanda_id)}, order=[("seq", False)])

    def listar(
        self,
        org_id: str,
        *,
        frentes: Optional[Sequence[str]] = None,
        situacao: str = FILTRO_ABERTAS,
        nivel: Optional[int] = None,
        responsavel: Optional[Principal] = None,
        prazo_ate: Optional[datetime] = None,
        atrasadas: bool = False,
        page: int = 1,
        page_size: int = 50,
        agora: Optional[datetime] = None,
    ) -> tuple[list[dict], bool]:
        """One page of the queue, soonest deadline first. `frentes=None` = every frente; `[]` = none. Returns `(rows, has_more)`."""
        if situacao not in (*SITUACOES, FILTRO_ABERTAS, FILTRO_TODAS):
            raise invalid("situacao", "Situação inválida.", code=FILTRO_INVALIDO)
        if nivel is not None and nivel not in (1, 2, 3, 4):
            raise invalid("nivel", "Nível inválido.", code=FILTRO_INVALIDO)
        if page < 1 or not 1 <= page_size <= MAX_PAGE:
            raise invalid("page", "Paginação inválida.", code=FILTRO_INVALIDO)
        if frentes is not None and not frentes:
            return [], False
        eq: dict[str, Any] = {}
        in_: dict[str, Sequence[Any]] = {}
        lte: dict[str, Any] = {}
        if frentes is not None:
            in_["frente"] = list(frentes)
        if situacao == FILTRO_ABERTAS or atrasadas:
            in_["situacao"] = list(ABERTAS)
        elif situacao != FILTRO_TODAS:
            eq["situacao"] = situacao
        if nivel is not None:
            eq["nivel"] = nivel
        if responsavel is not None:
            eq["responsavel_kind"], eq["responsavel_id"] = responsavel.kind, responsavel.id
        limites = [d for d in (prazo_ate, (agora or datetime.now(timezone.utc)) if atrasadas else None) if d is not None]
        if limites:
            lte["prazo"] = _iso(min(limites))
        rows = self._s.tables.select(
            T_DEMANDAS, org_id, eq=eq, in_=in_, lte=lte, order=[("prazo", False), ("entrada_em", False), ("id", False)],
            limit=page_size + 1, offset=(page - 1) * page_size,
        )
        return rows[:page_size], len(rows) > page_size

    def dia_local(self, quando: datetime) -> date:
        return quando.astimezone(self._cfg.tz).date()

    def diario(self, org_id: str, dia: date, *, frentes: Optional[Sequence[str]] = None) -> list[dict]:
        """The diário de bordo of one LOCAL business day: every event, in order (optionally only some frentes)."""
        inicio = datetime.combine(dia, time.min, tzinfo=self._cfg.tz).astimezone(timezone.utc)
        fim = datetime.combine(dia + timedelta(days=1), time.min, tzinfo=self._cfg.tz).astimezone(timezone.utc)
        rows = self._s.ledger.diario(org_id, dia, inicio, fim)
        if frentes is not None:
            allowed = set(frentes)
            rows = [r for r in rows if r.get("frente") in allowed]
        return rows


__all__ = [
    "AssignmentResponsavelResolver", "EventHook", "FILTRO_ABERTAS", "FILTRO_TODAS", "MAX_PAGE", "ManualResponsavelResolver",
    "Principal", "PrincipalValidator", "ResponsavelResolver", "WorkQueueService",
]
