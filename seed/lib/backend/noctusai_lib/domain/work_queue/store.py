"""The work-queue store: row reads (`OrgTableStore`) + the atomic `WorkQueueLedger` (Protocol + Fake + Supabase + factory).

Every WRITE is the ledger: the Supabase one calls the per-intent SECURITY DEFINER RPCs (row + event in one transaction, row
locked); the Fake mirrors them over the Fake tables, reading the SAME `types.INTENTS` transition table, so one conformance
suite runs against both (`tests/domain/work_queue/test_ledger_conformance.py` drives the Real one on a real Postgres). Both
answer the RPC shape `{"status": "ok"|"replayed"|"refused", "code"?, "demanda"?, "evento"?}` -- a refusal is data.
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Mapping, Optional, Protocol, Sequence, runtime_checkable

from noctusai_lib.domain._organ_common import OrgTableStore, StoreConflict, TableSpec, UniqueKey, make_org_table_store

from .config import WorkQueueConfig
from .sql import DIARIO_VIEW
from .types import (
    ASSUNTO_TIPOS,
    ATOR_KINDS,
    EVENTO_CRIADA,
    INTENTS,
    ORIGENS,
    PRINCIPAL_AGENT,
    PRINCIPAL_KINDS,
    RPC_CRIAR,
    SITUACAO_ABERTO,
    SOLICITANTE_TIPOS,
)

T_NIVEIS = "niveis"
T_DEMANDAS = "demandas"
T_EVENTS = "events"
T_DIARIO = DIARIO_VIEW

_SLUG = re.compile(r"^[a-z][a-z0-9_]*$")
_NIVEL_TEXT = re.compile(r"^[1-4]$")

_DEMANDA_DEFAULTS = {
    "solicitante_ref": None, "assunto_tipo": "outro", "assunto_ref": None, "proxima_acao": None, "responsavel_kind": None,
    "responsavel_id": None, "prazo": None, "conferir_retorno_em": None, "situacao": SITUACAO_ABERTO, "ultimo_retorno": None,
    "aprovacao_ref": None, "chave_origem": None, "criado_por_kind": None, "criado_por_id": None,
}


def table_specs(cfg: WorkQueueConfig) -> dict[str, TableSpec]:
    """The logical tables with the UNIQUE guard the DDL carries (so the Fake refuses what the database refuses)."""
    return {
        T_NIVEIS: TableSpec(
            cfg.table(T_NIVEIS), unique=(UniqueKey(f"uq_{cfg.table(T_NIVEIS)}_nivel", ("nivel",)),),
            defaults={"prazo_padrao_segundos": None},
        ),
        T_DEMANDAS: TableSpec(
            cfg.table(T_DEMANDAS),
            unique=(UniqueKey(f"uq_{cfg.table(T_DEMANDAS)}_chave_origem", ("chave_origem",)),),
            defaults=_DEMANDA_DEFAULTS,
        ),
        T_EVENTS: TableSpec(cfg.table(T_EVENTS), timestamps=("ocorrido_em",), defaults={"ator_id": None, "dados": {}}),
        T_DIARIO: TableSpec(cfg.table(T_DIARIO), has_id=False, timestamps=()),
    }


@runtime_checkable
class WorkQueueLedger(Protocol):
    """The atomic writes + the diary read. Every write answers the RPC shape (a refusal is `{"status": "refused", "code"}`)."""

    def semear_niveis(self, org_id: str, rows: Sequence[Mapping[str, Any]]) -> dict: ...

    def criar(self, org_id: str, row: Mapping[str, Any], ator_kind: str, ator_id: Optional[str]) -> dict: ...

    def aplicar(
        self, org_id: str, evento: str, demanda_id: str, ator_kind: str, ator_id: Optional[str], args: Mapping[str, Any]
    ) -> dict: ...

    def diario(self, org_id: str, dia: date, inicio: datetime, fim: datetime) -> list[dict]: ...


# ── Fake ──────────────────────────────────────────────────────────────────────────────────────────────────────────


class _Refused(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        out = value
    else:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return out if out.tzinfo else out.replace(tzinfo=timezone.utc)


def _iso(value: Optional[datetime]) -> Optional[str]:
    """UTC ISO text: the Fake compares/sorts timestamps as text, so every stored one carries the same offset."""
    return value.astimezone(timezone.utc).isoformat() if value is not None else None


def _text(value: Any) -> str:
    return str(value if value is not None else "").strip()


class FakeWorkQueueLedger:
    """In-memory ledger over the Fake tables: same checks, same refusals, same events, same replays as the RPCs."""

    def __init__(self, tables: OrgTableStore, cfg: WorkQueueConfig) -> None:
        self._t, self._cfg = tables, cfg
        self._seq = itertools.count(1)

    # -- levels --
    def semear_niveis(self, org_id: str, rows: Sequence[Mapping[str, Any]]) -> dict:
        have = {r["nivel"] for r in self._t.select(T_NIVEIS, org_id)}
        new = [
            {"nivel": int(r["nivel"]), "rotulo": r["rotulo"], "prazo_padrao_segundos": r.get("prazo_padrao_segundos")}
            for r in rows if int(r["nivel"]) not in have
        ]
        if new:
            self._t.insert(T_NIVEIS, org_id, new)
        return {"status": "ok", "inserted": len(new)}

    def _prazo_padrao(self, org_id: str, nivel: int) -> Optional[timedelta]:
        row = next(iter(self._t.select(T_NIVEIS, org_id, eq={"nivel": nivel})), None)
        if row is not None:
            secs = row.get("prazo_padrao_segundos")
            return None if secs is None else timedelta(seconds=int(secs))
        return self._cfg.nivel(nivel).prazo_padrao

    # -- writes --
    def _event(self, org_id: str, demanda_id: str, evento: str, ator_kind: str, ator_id: Optional[str], de: Optional[str],
               para: str, dados: Mapping[str, Any]) -> dict:
        return self._t.insert(T_EVENTS, org_id, [{
            "seq": next(self._seq), "demanda_id": str(demanda_id), "evento": evento, "ator_kind": ator_kind, "ator_id": ator_id,
            "situacao_de": de, "situacao_para": para, "dados": dict(dados), "ocorrido_em": _iso(datetime.now(timezone.utc)),
        }])[0]

    @staticmethod
    def _check_ator(ator_kind: Optional[str]) -> None:
        if ator_kind not in ATOR_KINDS:
            raise _Refused("ator_invalido")

    def _by_chave(self, org_id: str, chave: str) -> Optional[dict]:
        return next(iter(self._t.select(T_DEMANDAS, org_id, eq={"chave_origem": chave})), None)

    def criar(self, org_id: str, row: Mapping[str, Any], ator_kind: str, ator_id: Optional[str]) -> dict:
        try:
            self._check_ator(ator_kind)
            chave = _text(row.get("chave_origem")) or None
            if chave and (existing := self._by_chave(org_id, chave)) is not None:
                return {"status": "replayed", "demanda": existing}
            descricao = _text(row.get("descricao"))
            if not descricao:
                raise _Refused("descricao_invalida")
            frente = _text(row.get("frente"))
            if not _SLUG.match(frente):
                raise _Refused("frente_invalida")
            if not _NIVEL_TEXT.match(str(row.get("nivel") if row.get("nivel") is not None else "")):
                raise _Refused("nivel_invalido")
            nivel = int(row["nivel"])
            if row.get("origem") not in ORIGENS:
                raise _Refused("origem_invalida")
            if row.get("solicitante_tipo") not in SOLICITANTE_TIPOS:
                raise _Refused("solicitante_invalido")
            assunto_tipo = row.get("assunto_tipo") or "outro"
            if assunto_tipo not in ASSUNTO_TIPOS:
                raise _Refused("assunto_invalido")
        except _Refused as exc:
            return {"status": "refused", "code": exc.code}
        entrada = _ts(row.get("entrada_em")) or datetime.now(timezone.utc)
        prazo = _ts(row.get("prazo"))
        if prazo is None and (padrao := self._prazo_padrao(org_id, nivel)) is not None:
            prazo = entrada + padrao
        try:
            saved = self._t.insert(T_DEMANDAS, org_id, [{
                "entrada_em": _iso(entrada), "origem": row["origem"], "solicitante_tipo": row["solicitante_tipo"],
                "solicitante_ref": _text(row.get("solicitante_ref")) or None, "assunto_tipo": assunto_tipo,
                "assunto_ref": _text(row.get("assunto_ref")) or None, "descricao": descricao, "frente": frente, "nivel": nivel,
                "proxima_acao": _text(row.get("proxima_acao")) or None, "prazo": _iso(prazo), "chave_origem": chave,
                "criado_por_kind": ator_kind, "criado_por_id": ator_id, "situacao": SITUACAO_ABERTO,
            }])[0]
        except StoreConflict:
            return {"status": "replayed", "demanda": self._by_chave(org_id, chave or "")}
        ev = self._event(org_id, saved["id"], EVENTO_CRIADA, ator_kind, ator_id, None, saved["situacao"], {
            "origem": saved["origem"], "solicitante_tipo": saved["solicitante_tipo"], "assunto_tipo": saved["assunto_tipo"],
            "frente": frente, "nivel": nivel, "prazo": saved["prazo"], "chave_origem": chave,
        })
        return {"status": "ok", "demanda": saved, "evento": ev}

    def aplicar(
        self, org_id: str, evento: str, demanda_id: str, ator_kind: str, ator_id: Optional[str], args: Mapping[str, Any]
    ) -> dict:
        spec = INTENTS.get(evento)
        if spec is None:
            raise ValueError(f"unknown work_queue intent {evento!r}")
        try:
            self._check_ator(ator_kind)
            row = self._t.get(T_DEMANDAS, org_id, str(demanda_id))
            if row is None:
                raise _Refused("demanda_inexistente")
            args = dict(args or {})
            if row["situacao"] in spec.replay_em:
                return {"status": "replayed", "demanda": row}
            if row["situacao"] not in spec.de:
                raise _Refused("transicao_invalida")
            outcome = getattr(self, f"_{spec.rpc}")(org_id, row, args, ator_kind)
        except _Refused as exc:
            return {"status": "refused", "code": exc.code}
        if outcome is None:
            return {"status": "replayed", "demanda": row}
        patch, dados = outcome
        if spec.para:
            patch["situacao"] = spec.para
        new = self._t.update(T_DEMANDAS, org_id, str(demanda_id), patch) or row
        ev = self._event(org_id, str(demanda_id), evento, ator_kind, ator_id, row["situacao"], new["situacao"], dados)
        return {"status": "ok", "demanda": new, "evento": ev}

    # -- one method per intent: `None` = replayed (nothing changes), else `(patch, dados)`; refusals raise --
    def _arg_ts(self, args: Mapping[str, Any], key: str, current: Any) -> Optional[str]:
        return _iso(_ts(args.get(key))) if key in args else _iso(_ts(current))

    @staticmethod
    def _principal(args: Mapping[str, Any]) -> tuple[str, str, str]:
        kind, pid = _text(args.get("responsavel_kind")), _text(args.get("responsavel_id"))
        if not kind or not pid or kind not in PRINCIPAL_KINDS:
            raise _Refused("responsavel_invalido")
        criterio = str(args.get("criterio") or "")
        return kind, pid, criterio if _SLUG.match(criterio) else "manual"

    def _triar(self, org_id: str, row: dict, args: dict, _ator: str):
        frente = _text(args.get("frente")) or row["frente"]
        if not _SLUG.match(frente):
            raise _Refused("frente_invalida")
        nivel = row["nivel"]
        if "nivel" in args:
            if not _NIVEL_TEXT.match(str(args["nivel"] if args["nivel"] is not None else "")):
                raise _Refused("nivel_invalido")
            nivel = int(args["nivel"])
        assunto_tipo = args.get("assunto_tipo") or row["assunto_tipo"]
        if assunto_tipo not in ASSUNTO_TIPOS:
            raise _Refused("assunto_invalido")
        assunto_ref = (_text(args.get("assunto_ref")) or None) if "assunto_ref" in args else row["assunto_ref"]
        if "prazo" in args:
            prazo = _iso(_ts(args.get("prazo")))
        elif nivel != row["nivel"]:
            padrao = self._prazo_padrao(org_id, nivel)
            prazo = _iso(_ts(row["entrada_em"]) + padrao) if padrao is not None else None
        else:
            prazo = row["prazo"]
        new = {"frente": frente, "nivel": nivel, "assunto_tipo": assunto_tipo, "assunto_ref": assunto_ref, "prazo": prazo}
        campos = [k for k in new if (_ts(new[k]) != _ts(row[k]) if k == "prazo" else new[k] != row[k])]
        if not campos:
            return None
        de = {k: row[k] for k in new}
        return new, {"campos": campos, "de": de, "para": new}

    def _atribuir(self, _org: str, row: dict, args: dict, _ator: str):
        kind, pid, criterio = self._principal(args)
        if row["responsavel_id"] is not None:
            if (row["responsavel_kind"], row["responsavel_id"]) == (kind, pid):
                return None
            raise _Refused("ja_atribuida")
        return {"responsavel_kind": kind, "responsavel_id": pid}, {"para": {"kind": kind, "id": pid}, "criterio": criterio}

    def _reatribuir(self, _org: str, row: dict, args: dict, _ator: str):
        kind, pid, criterio = self._principal(args)
        if row["responsavel_id"] is None:
            raise _Refused("sem_responsavel")
        if (row["responsavel_kind"], row["responsavel_id"]) == (kind, pid):
            return None
        de = {"kind": row["responsavel_kind"], "id": row["responsavel_id"]}
        return {"responsavel_kind": kind, "responsavel_id": pid}, {"de": de, "para": {"kind": kind, "id": pid}, "criterio": criterio}

    def _definir_proxima_acao(self, _org: str, row: dict, args: dict, _ator: str):
        acao = _text(args.get("proxima_acao"))
        if not acao:
            raise _Refused("texto_obrigatorio")
        prazo = self._arg_ts(args, "prazo", row["prazo"])
        if acao == row["proxima_acao"] and _ts(prazo) == _ts(row["prazo"]):
            return None
        dados = {"prazo_de": row["prazo"], "prazo_para": prazo, "tinha_acao": row["proxima_acao"] is not None}
        return {"proxima_acao": acao, "prazo": prazo}, dados

    def _aguardar_terceiro(self, _org: str, row: dict, args: dict, _ator: str):
        conferir = self._arg_ts(args, "conferir_retorno_em", row["conferir_retorno_em"])
        return {"conferir_retorno_em": conferir}, {"conferir_retorno_em": conferir}

    def _registrar_retorno(self, _org: str, row: dict, args: dict, _ator: str):
        retorno = _text(args.get("retorno"))
        if not retorno:
            raise _Refused("texto_obrigatorio")
        return {"ultimo_retorno": retorno, "conferir_retorno_em": None}, {"conferir_retorno_em_era": row["conferir_retorno_em"]}

    def _cobrar_retorno(self, _org: str, row: dict, args: dict, _ator: str):
        conferir = self._arg_ts(args, "conferir_retorno_em", row["conferir_retorno_em"])
        return {"conferir_retorno_em": conferir}, {"conferir_de": row["conferir_retorno_em"], "conferir_para": conferir}

    def _concluir(self, _org: str, _row: dict, _args: dict, _ator: str):
        return {"conferir_retorno_em": None}, {}

    def _reabrir(self, _org: str, _row: dict, _args: dict, _ator: str):
        return {}, {}

    def _cancelar(self, _org: str, _row: dict, _args: dict, _ator: str):
        return {"conferir_retorno_em": None}, {}

    def _propor_agente(self, _org: str, row: dict, args: dict, ator_kind: str):
        if ator_kind != PRINCIPAL_AGENT:
            raise _Refused("ator_invalido")
        ref = _text(args.get("aprovacao_ref"))
        if not ref:
            raise _Refused("aprovacao_obrigatoria")
        if ref == row["aprovacao_ref"]:
            return None
        return {"aprovacao_ref": ref}, {"aprovacao_ref": ref, "de": row["aprovacao_ref"]}

    # -- diary --
    def diario(self, org_id: str, dia: date, inicio: datetime, fim: datetime) -> list[dict]:
        demandas = {d["id"]: d for d in self._t.select(T_DEMANDAS, org_id)}
        out = []
        for ev in self._t.select(T_EVENTS, org_id, order=[("seq", False)]):
            quando = _ts(ev["ocorrido_em"])
            if quando is None or quando.astimezone(self._cfg.tz).date() != dia:
                continue
            d = demandas[ev["demanda_id"]]
            out.append({
                "org_id": org_id, "dia": dia.isoformat(), "evento_id": ev["id"], "seq": ev["seq"], "demanda_id": ev["demanda_id"],
                "evento": ev["evento"], "ator_kind": ev["ator_kind"], "ator_id": ev["ator_id"], "situacao_de": ev["situacao_de"],
                "situacao_para": ev["situacao_para"], "ocorrido_em": ev["ocorrido_em"], "dados": ev["dados"], "frente": d["frente"],
                "nivel": d["nivel"], "descricao": d["descricao"], "responsavel_kind": d["responsavel_kind"],
                "responsavel_id": d["responsavel_id"],
            })
        return out


# ── Real ──────────────────────────────────────────────────────────────────────────────────────────────────────────


def _payload(resp: Any, name: str) -> dict:
    data = getattr(resp, "data", None)
    if isinstance(data, list):
        data = data[0] if data else None
    if not isinstance(data, dict) or "status" not in data:
        raise RuntimeError(f"work_queue RPC {name} answered an unexpected payload: {data!r}")
    return data


class SupabaseWorkQueueLedger:
    """The Real ledger: the per-intent RPCs over a SERVICE-ROLE client (schema-pinned, like the other organs)."""

    def __init__(self, client: Any, cfg: WorkQueueConfig) -> None:
        self._client, self._cfg = client, cfg

    def _rpc(self, name: str, params: dict) -> dict:
        return _payload(self._client.rpc(self._cfg.rpc(name), params).execute(), name)

    def semear_niveis(self, org_id: str, rows: Sequence[Mapping[str, Any]]) -> dict:
        return self._rpc("semear_niveis", {"p_org": str(org_id), "p_rows": [dict(r) for r in rows]})

    def criar(self, org_id: str, row: Mapping[str, Any], ator_kind: str, ator_id: Optional[str]) -> dict:
        return self._rpc(RPC_CRIAR, {"p_org": str(org_id), "p_row": dict(row), "p_ator_kind": ator_kind, "p_ator_id": ator_id})

    def aplicar(
        self, org_id: str, evento: str, demanda_id: str, ator_kind: str, ator_id: Optional[str], args: Mapping[str, Any]
    ) -> dict:
        spec = INTENTS.get(evento)
        if spec is None:
            raise ValueError(f"unknown work_queue intent {evento!r}")
        return self._rpc(spec.rpc, {
            "p_org": str(org_id), "p_id": str(demanda_id), "p_ator_kind": ator_kind, "p_ator_id": ator_id, "p_args": dict(args or {}),
        })

    def diario(self, org_id: str, dia: date, inicio: datetime, fim: datetime) -> list[dict]:
        # `dia` selects the local day; the ocorrido_em range lets Postgres use idx_dem_events_quando instead of a full scan.
        q = (self._client.table(self._cfg.table(T_DIARIO)).select("*").eq("org_id", str(org_id)).eq("dia", dia.isoformat())
             .gte("ocorrido_em", inicio.isoformat()).lt("ocorrido_em", fim.isoformat()).order("seq"))
        return [dict(r) for r in (getattr(q.execute(), "data", None) or [])]


@dataclass(frozen=True)
class WorkQueueStore:
    tables: OrgTableStore
    ledger: WorkQueueLedger


def build_work_queue_store(cfg: WorkQueueConfig, *, use_fake: bool = False, supabase_client: Any = None) -> WorkQueueStore:
    """The Fake store (`use_fake=True`) or the Supabase one. A missing client is a loud error, never a silent Fake."""
    tables = make_org_table_store(table_specs(cfg), use_fake=use_fake, supabase_client=supabase_client)
    if use_fake:
        return WorkQueueStore(tables, FakeWorkQueueLedger(tables, cfg))
    return WorkQueueStore(tables, SupabaseWorkQueueLedger(supabase_client, cfg))


__all__ = [
    "FakeWorkQueueLedger", "SupabaseWorkQueueLedger", "T_DEMANDAS", "T_DIARIO", "T_EVENTS", "T_NIVEIS", "WorkQueueLedger",
    "WorkQueueStore", "build_work_queue_store", "table_specs",
]
