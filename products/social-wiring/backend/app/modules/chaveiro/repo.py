"""Persistence seam for the chaveiro: Protocol + Supabase Real + in-memory Fake (migration 432).

The custody STATE of a key lives in ``chaves.status``; every change of it goes through the seed transition log
(``chave_events``): the status row and its intent-named event are written in ONE transaction by the rendered
RPCs (``chave_create`` / ``chave_transition``), compare-and-set on the current status. Nothing here writes a
status any other way.

Reads (lists, the latest event per key, the partner corretores, the corretores, the signing company) go through
PostgREST, always pinned to ``org_id``. Owners are SW ``clientes``: looked up, matched by CPF and created through the
clientes services (``clientes_service`` / ``compradores_service``) -- the chaveiro never keeps a copy of a person. ``MemoriaChaveiroRepo`` is the same contract in memory: it drives the
seed ``FakeTransitionLog`` (full SQL parity) for the state + events; the migration itself is pinned on a real
Postgres by ``tests/modules/chaveiro/test_chaveiro_migration.py``.
"""
from __future__ import annotations

import copy
import itertools
import uuid
from datetime import datetime, timezone
from typing import Any, Iterable, Optional, Protocol

from noctusai_lib.domain.transition_log import (
    FakeTransitionLog,
    TransitionLogConfig,
    TransitionOutcome,
    make_transition_log,
)

SCHEMA = "social_wiring"
T_CHAVES = "chaves"
T_EVENTOS = "chave_events"
T_PARCEIROS = "chave_corretores_parceiros"
T_CLIENTES = "clientes"
T_REGISTRY = "imovel_registry"
T_CORRETORES = "lead_corretores"
T_IMOBILIARIAS = "org_imobiliarias"

#: Columns of `chaves` the API may write on create (the rest are DEFAULTs / generated).
COLUNAS_CRIACAO = ("codigo_imovel", "tipo", "descricao", "status", "criada_por")
#: Columns of `chave_corretores_parceiros` the API may write.
COLUNAS_PARCEIRO = ("nome", "creci", "telefone", "cpf", "criado_por")


def chave_log_config() -> TransitionLogConfig:
    """The ONE transition-log config of a key (the migration's rendered marker must equal it -- pinned by test)."""
    return TransitionLogConfig(schema=SCHEMA, aggregate="chave", state_table=T_CHAVES, state_column="status",
                               actor_kinds=("user", "system"))


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def referencia_de(numero: int) -> str:
    """The label id the database generates (`'CH-' || lpad(numero::text, 6, '0')`)."""
    return f"CH-{int(numero):06d}"


class ChaveiroRepo(Protocol):
    def imovel_existe(self, org_id: str, codigo: str) -> bool: ...

    def criar_chave(self, org_id: str, row: dict, *, actor_id: Optional[str]) -> TransitionOutcome: ...

    def obter_chave(self, org_id: str, chave_id: str) -> Optional[dict]: ...

    def obter_por_referencia(self, org_id: str, referencia: str) -> Optional[dict]: ...

    def listar_chaves(self, org_id: str, *, status: Optional[str] = None,
                      codigo_imovel: Optional[str] = None) -> list[dict]: ...

    def atualizar_chave(self, org_id: str, chave_id: str, campos: dict) -> Optional[dict]: ...

    def transicionar(self, org_id: str, chave_id: str, *, de: str, para: str, tipo: str, dados: dict,
                     actor_id: Optional[str], event_id: Optional[str] = None) -> TransitionOutcome: ...

    def historico(self, org_id: str, chave_id: str) -> list[dict]: ...

    def ultimos_eventos(self, org_id: str, chave_ids: Iterable[str], tipos: Iterable[str]) -> dict[str, dict]: ...

    def criar_parceiro(self, org_id: str, row: dict) -> dict: ...

    def obter_parceiro(self, org_id: str, parceiro_id: str) -> Optional[dict]: ...

    def parceiro_por_cpf(self, org_id: str, cpf: str) -> Optional[dict]: ...

    def listar_parceiros(self, org_id: str) -> list[dict]: ...

    def obter_cliente(self, org_id: str, cliente_id: str) -> Optional[dict]: ...

    def clientes_por_cpf(self, org_id: str, cpf: str) -> list[dict]: ...

    def criar_cliente(self, org_id: str, *, nome: str, celular: Optional[str], cpf: Optional[str],
                      actor_id: Optional[str]) -> str: ...

    def obter_corretor(self, org_id: str, corretor_id: str) -> Optional[dict]: ...

    def imobiliaria_principal(self, org_id: str) -> Optional[dict]: ...


def _t(client: Any, name: str):
    return client.table(name)


def _primeiro(res: Any) -> Optional[dict]:
    rows = getattr(res, "data", None) or []
    return dict(rows[0]) if rows else None


class SupabaseChaveiroRepo:
    """The real one: the `social_wiring`-scoped service-role client + the seed transition log over it."""

    def __init__(self, client: Any) -> None:
        self.client = client
        self.log = make_transition_log("supabase", cfg=chave_log_config(), client=client)

    def imovel_existe(self, org_id, codigo):
        res = (_t(self.client, T_REGISTRY).select("codigo_canonical").eq("org_id", str(org_id))
               .eq("codigo_canonical", codigo).limit(1).execute())
        return bool(getattr(res, "data", None))

    def criar_chave(self, org_id, row, *, actor_id):
        limpo = {k: v for k, v in row.items() if k in COLUNAS_CRIACAO}
        return self.log.create(str(org_id), limpo, actor_id=actor_id, actor_kind="user")

    def obter_chave(self, org_id, chave_id):
        return _primeiro(_t(self.client, T_CHAVES).select("*").eq("org_id", str(org_id)).eq("id", str(chave_id))
                         .limit(1).execute())

    def obter_por_referencia(self, org_id, referencia):
        return _primeiro(_t(self.client, T_CHAVES).select("*").eq("org_id", str(org_id))
                         .eq("referencia", referencia).limit(1).execute())

    def listar_chaves(self, org_id, *, status=None, codigo_imovel=None):
        q = _t(self.client, T_CHAVES).select("*").eq("org_id", str(org_id))
        if status:
            q = q.eq("status", status)
        if codigo_imovel:
            q = q.eq("codigo_imovel", codigo_imovel)
        return [dict(r) for r in (q.order("numero").execute().data or [])]

    def atualizar_chave(self, org_id, chave_id, campos):
        res = (_t(self.client, T_CHAVES).update(dict(campos)).eq("org_id", str(org_id)).eq("id", str(chave_id))
               .execute())
        return _primeiro(res) or self.obter_chave(org_id, chave_id)

    def transicionar(self, org_id, chave_id, *, de, para, tipo, dados, actor_id, event_id=None):
        return self.log.transition(str(org_id), str(chave_id), from_state=de, to_state=para, event_type=tipo,
                                   data=dados, actor_id=actor_id, actor_kind="user", event_id=event_id)

    def historico(self, org_id, chave_id):
        return self.log.history(str(org_id), str(chave_id))

    def ultimos_eventos(self, org_id, chave_ids, tipos):
        ids = [str(i) for i in chave_ids]
        if not ids:
            return {}
        rows = (_t(self.client, T_EVENTOS).select("*").eq("org_id", str(org_id)).in_("entity_id", ids)
                .in_("event_type", list(tipos)).order("seq", desc=True).execute().data or [])
        out: dict[str, dict] = {}
        for r in rows:
            out.setdefault(str(r["entity_id"]), dict(r))
        return out

    def criar_parceiro(self, org_id, row):
        limpo = {k: v for k, v in row.items() if k in COLUNAS_PARCEIRO}
        res = _t(self.client, T_PARCEIROS).insert({**limpo, "org_id": str(org_id)}).execute()
        criado = _primeiro(res)
        if criado is None:
            raise RuntimeError("chave_corretores_parceiros insert returned no row")
        return criado

    def obter_parceiro(self, org_id, parceiro_id):
        return _primeiro(_t(self.client, T_PARCEIROS).select("*").eq("org_id", str(org_id))
                         .eq("id", str(parceiro_id)).limit(1).execute())

    def parceiro_por_cpf(self, org_id, cpf):
        return _primeiro(_t(self.client, T_PARCEIROS).select("*").eq("org_id", str(org_id)).eq("cpf", cpf)
                         .limit(1).execute())

    def listar_parceiros(self, org_id):
        rows = (_t(self.client, T_PARCEIROS).select("*").eq("org_id", str(org_id)).order("nome").execute().data or [])
        return [dict(r) for r in rows if not r.get("anonimizado_em")]

    def obter_cliente(self, org_id, cliente_id):
        return _primeiro(_t(self.client, T_CLIENTES).select("*").eq("org_id", str(org_id))
                         .eq("id", str(cliente_id)).limit(1).execute())

    def clientes_por_cpf(self, org_id, cpf):
        from app.services import clientes_service  # lazy: the person layer is a heavy import

        return clientes_service.clientes_por_cpf(self.client, uuid.UUID(str(org_id)), [cpf])

    def criar_cliente(self, org_id, *, nome, celular, cpf, actor_id):
        # THE minimal-cliente creation of the person layer (no channel key: they never contacted us) + the
        # manual-CPF path (stamps cpf_origem='manual'), exactly as "Adicionar comprador" does.
        from app.modules.card_hub.compradores_service import criar_cliente_minimo
        from app.services import clientes_service

        org = uuid.UUID(str(org_id))
        cliente_id = criar_cliente_minimo(self.client, org, nome=nome, celular=celular)
        if cpf:
            clientes_service.update_cliente(self.client, org, uuid.UUID(cliente_id), cpf=cpf,
                                            acting_user_id=actor_id)
        return cliente_id

    def obter_corretor(self, org_id, corretor_id):
        return _primeiro(_t(self.client, T_CORRETORES).select("id,nome,ativo").eq("org_id", str(org_id))
                         .eq("id", str(corretor_id)).limit(1).execute())

    def imobiliaria_principal(self, org_id):
        rows = (_t(self.client, T_IMOBILIARIAS).select("razao_social,nome_fantasia,cnpj,excluida_em")
                .eq("org_id", str(org_id)).execute().data or [])
        ativas = [dict(r) for r in rows if not r.get("excluida_em")]
        return ativas[0] if len(ativas) == 1 else None


class MemoriaChaveiroRepo:
    """In memory, same contract. The state + events are the seed ``FakeTransitionLog`` (SQL parity)."""

    def __init__(self, *, imoveis: Iterable[tuple[str, str]] = (), corretores: Iterable[dict] = (),
                 imobiliarias: Optional[dict[str, dict]] = None, clientes: Iterable[dict] = ()) -> None:
        self.log = FakeTransitionLog(chave_log_config())
        self.imoveis = {(str(o), c) for o, c in imoveis}
        self.corretores = [dict(c) for c in corretores]
        self.imobiliarias = dict(imobiliarias or {})
        self._chaves: list[tuple[str, str]] = []  # (org_id, id) in creation order
        self._editados: dict[tuple[str, str], dict] = {}  # non-state columns edited after creation
        self._numero = itertools.count(1)
        self.parceiros: list[dict] = []
        self.clientes = [dict(c) for c in clientes]  # rows of social_wiring.clientes (org_id, id, nome, cpf, celular)

    def imovel_existe(self, org_id, codigo):
        return (str(org_id), codigo) in self.imoveis

    def criar_chave(self, org_id, row, *, actor_id):
        if not self.imovel_existe(org_id, row.get("codigo_imovel")):
            return TransitionOutcome("refused", code="invalid_row", detail="foreign_key_violation")
        numero = next(self._numero)
        limpo = {k: v for k, v in row.items() if k in COLUNAS_CRIACAO}
        full = {"tipo": "outra", "descricao": None, "status": "no_escritorio", "criada_por": None, **limpo,
                "numero": numero, "referencia": referencia_de(numero), "created_at": agora(), "updated_at": agora()}
        out = self.log.create(str(org_id), full, actor_id=actor_id, actor_kind="user")
        if out.ok:
            self._chaves.append((str(org_id), out.event["entity_id"]))
        return out

    def obter_chave(self, org_id, chave_id):
        row = self.log.state_row(str(org_id), str(chave_id))
        return None if row is None else {**row, **self._editados.get((str(org_id), str(chave_id)), {})}

    def obter_por_referencia(self, org_id, referencia):
        return next((c for c in self.listar_chaves(org_id) if c["referencia"] == referencia), None)

    def listar_chaves(self, org_id, *, status=None, codigo_imovel=None):
        out = []
        for org, cid in self._chaves:
            if org != str(org_id):
                continue
            row = self.obter_chave(org, cid)
            if row is None or (status and row["status"] != status) or (codigo_imovel and row["codigo_imovel"] != codigo_imovel):
                continue
            out.append(row)
        return sorted(out, key=lambda r: r["numero"])

    def atualizar_chave(self, org_id, chave_id, campos):
        if self.log.state_row(str(org_id), str(chave_id)) is None:
            return None
        extra = self._editados.setdefault((str(org_id), str(chave_id)), {})
        extra.update(copy.deepcopy(campos))
        extra["updated_at"] = agora()
        return self.obter_chave(org_id, chave_id)

    def transicionar(self, org_id, chave_id, *, de, para, tipo, dados, actor_id, event_id=None):
        return self.log.transition(str(org_id), str(chave_id), from_state=de, to_state=para, event_type=tipo,
                                   data=dados, actor_id=actor_id, actor_kind="user", event_id=event_id)

    def historico(self, org_id, chave_id):
        return self.log.history(str(org_id), str(chave_id))

    def ultimos_eventos(self, org_id, chave_ids, tipos):
        tipos = set(tipos)
        out = {}
        for cid in chave_ids:
            evs = [e for e in self.log.history(str(org_id), str(cid)) if e["event_type"] in tipos]
            if evs:
                out[str(cid)] = evs[-1]
        return out

    def criar_parceiro(self, org_id, row):
        limpo = {k: v for k, v in row.items() if k in COLUNAS_PARCEIRO}
        if limpo.get("cpf") and self.parceiro_por_cpf(org_id, limpo["cpf"]):
            raise ValueError("chave_corretores_parceiros_cpf_uq")
        p = {"id": str(uuid.uuid4()), "org_id": str(org_id), "creci": None, "telefone": None, "cpf": None,
             "anonimizado_em": None, "created_at": agora(), "updated_at": agora(), **limpo}
        self.parceiros.append(p)
        return dict(p)

    def obter_parceiro(self, org_id, parceiro_id):
        return next((dict(p) for p in self.parceiros if p["org_id"] == str(org_id) and p["id"] == str(parceiro_id)), None)

    def parceiro_por_cpf(self, org_id, cpf):
        return next((dict(p) for p in self.parceiros if p["org_id"] == str(org_id) and p["cpf"] == cpf), None)

    def listar_parceiros(self, org_id):
        return sorted((dict(p) for p in self.parceiros if p["org_id"] == str(org_id) and not p["anonimizado_em"]),
                      key=lambda p: p["nome"])

    def obter_cliente(self, org_id, cliente_id):
        return next((dict(c) for c in self.clientes if c["org_id"] == str(org_id) and c["id"] == str(cliente_id)), None)

    def clientes_por_cpf(self, org_id, cpf):
        digitos = "".join(ch for ch in cpf if ch.isdigit())
        return [dict(c) for c in self.clientes if c["org_id"] == str(org_id)
                and "".join(ch for ch in (c.get("cpf") or "") if ch.isdigit()) == digitos]

    def criar_cliente(self, org_id, *, nome, celular, cpf, actor_id):
        c = {"id": str(uuid.uuid4()), "org_id": str(org_id), "nome": nome, "nome_completo": nome, "celular": celular,
             "cpf": cpf, "cpf_origem": "manual" if cpf else None}
        self.clientes.append(c)
        return c["id"]

    def obter_corretor(self, org_id, corretor_id):
        return next((dict(c) for c in self.corretores if c["org_id"] == str(org_id) and c["id"] == str(corretor_id)), None)

    def imobiliaria_principal(self, org_id):
        return self.imobiliarias.get(str(org_id))


__all__ = [
    "COLUNAS_CRIACAO",
    "COLUNAS_PARCEIRO",
    "ChaveiroRepo",
    "MemoriaChaveiroRepo",
    "SupabaseChaveiroRepo",
    "chave_log_config",
    "referencia_de",
]
