"""Persistence beside the event store: the append-only configuration, role grants, the dossier bodies, the idempotency ledger and the read of the
case projection. Protocol + Fake + Supabase (house shape); the Fake backs every test. Service-role only (migration 407): the API is the only door.
"""
from __future__ import annotations

import copy
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Protocol, Sequence

from app.services import documento_caixas

from . import catalogo as cat

CONFIG, PAPEIS, DOSSIE, IDEMP = "pre_venda_config", "pre_venda_papeis", "pre_venda_dossie", "pre_venda_idempotencia"
DOCS, DOC_ACESSOS = "pre_venda_documentos", "pre_venda_documento_acessos"          # migration 423
LIMITE_LISTA = 2000


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _antes(horas: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat()


def criterios_id(caso_id: str) -> str:
    return str(uuid.uuid5(uuid.UUID(caso_id), "criterios"))


class PreVendaRepo(Protocol):
    def ler_idempotencia(self, org_id: str, user_id: str, chave: str) -> Optional[dict[str, Any]]: ...
    def gravar_idempotencia(self, org_id: str, user_id: str, chave: str, body_hash: str, status: int, resposta: dict[str, Any]) -> None: ...
    def purgar_idempotencia(self, horas: int = 24) -> int: ...
    def ler_config(self, org_id: str) -> Optional[dict[str, Any]]: ...
    def gravar_config(self, org_id: str, versao: int, conteudo: dict[str, Any], por: str) -> bool: ...
    def listar_configs_vigentes(self) -> list[dict[str, Any]]: ...
    def listar_papeis(self, org_id: str) -> dict[str, frozenset[str]]: ...
    def ler_papeis(self, org_id: str, user_id: str) -> frozenset[str]: ...
    def gravar_papeis(self, org_id: str, user_id: str, papeis: Sequence[str], por: str) -> None: ...
    def listar_casos(self, org_id: str, limite: int = LIMITE_LISTA) -> list[dict[str, Any]]: ...
    def caso_aberto_da_pessoa(self, org_id: str, cliente_id: str) -> Optional[dict[str, Any]]: ...
    def ultimo_caso_encerrado_da_pessoa(self, org_id: str, cliente_id: str) -> Optional[dict[str, Any]]: ...
    def casos_abertos(self, org_id: str, limite: int = 500) -> list[dict[str, Any]]: ...
    def caso_do_lead(self, org_id: str, lead_id: str) -> Optional[str]: ...
    def gravar_corpo(self, org_id: str, caso_id: str, tipo: str, corpo_id: str, corpo: dict[str, Any], por: Optional[str]) -> None: ...
    def mesclar_criterios(self, org_id: str, caso_id: str, mudancas: dict[str, Any], por: str) -> dict[str, Any]: ...
    def ler_dossie(self, org_id: str, caso_id: str) -> dict[str, Any]: ...
    def apagar_dossie(self, org_id: str, caso_id: str) -> None: ...
    def ler_corpos(self, org_id: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]: ...
    # documents of a lead (metadata; the bytes are in the private bucket, the fact is `documento_anexado` on the case stream)
    def gravar_documento(self, org_id: str, row: dict[str, Any]) -> None: ...
    def ler_documento(self, org_id: str, caso_id: str, documento_id: str) -> Optional[dict[str, Any]]: ...
    def listar_documentos(self, org_id: str, caso_id: str) -> list[dict[str, Any]]: ...
    def listar_documentos_da_org(self, org_id: str) -> list[dict[str, Any]]:
        """Confirmed lead files of the org, only the columns of the responsibility read (no names): etapa, categoria, responsavel_*, recebido_*."""
    def marcar_documento(self, org_id: str, documento_id: str, estado: str) -> None: ...
    def registrar_acesso_documento(self, org_id: str, caso_id: str, documento_id: str, user_id: str) -> None: ...


def _vigente(rows: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    return max(rows, key=lambda r: r["versao"]) if rows else None


def _dossie(rows: list[dict[str, Any]], caso_id: str) -> dict[str, Any]:
    criterios: dict[str, Any] = {}
    corpos: dict[str, dict[str, Any]] = {}
    for r in rows:
        if r["tipo"] == "criterios":
            criterios = dict(r["corpo"] or {})
        else:
            corpos[str(r["id"])] = dict(r["corpo"] or {})
    return {"criterios": criterios, "corpos": corpos}


class FakePreVendaRepo:
    def __init__(self, event_store: Any = None) -> None:
        self._lock = threading.RLock()
        self.es = event_store
        self.configs: list[dict[str, Any]] = []
        self.papeis: dict[tuple[str, str], set[str]] = {}
        self.dossie: dict[str, dict[str, Any]] = {}
        self.idem: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.docs: dict[str, dict[str, Any]] = {}
        self.doc_acessos: list[dict[str, Any]] = []

    def ler_idempotencia(self, org_id, user_id, chave):
        r = self.idem.get((org_id, user_id, chave))
        return None if r is None or r["criado_em"] <= _antes(24) else dict(r)

    def gravar_idempotencia(self, org_id, user_id, chave, body_hash, status, resposta):
        self.idem.setdefault((org_id, user_id, chave), {"body_hash": body_hash, "status": status, "resposta": copy.deepcopy(resposta), "criado_em": _agora()})

    def purgar_idempotencia(self, horas=24):
        velhos = [k for k, r in self.idem.items() if r["criado_em"] <= _antes(horas)]
        for k in velhos:
            del self.idem[k]
        return len(velhos)

    def ler_config(self, org_id):
        r = _vigente([c for c in self.configs if c["org_id"] == org_id])
        return copy.deepcopy(r)

    def gravar_config(self, org_id, versao, conteudo, por):
        with self._lock:
            if any(c["org_id"] == org_id and c["versao"] == versao for c in self.configs):
                return False
            self.configs.append({"org_id": org_id, "versao": versao, "vigente_desde": _agora(), "conteudo": copy.deepcopy(conteudo), "publicado_por": por})
            return True

    def listar_configs_vigentes(self):
        orgs = {c["org_id"] for c in self.configs}
        return [copy.deepcopy(_vigente([c for c in self.configs if c["org_id"] == o])) for o in sorted(orgs)]

    def listar_papeis(self, org_id):
        return {u: frozenset(p) for (o, u), p in self.papeis.items() if o == org_id and p}

    def ler_papeis(self, org_id, user_id):
        return frozenset(self.papeis.get((org_id, user_id), ()))

    def gravar_papeis(self, org_id, user_id, papeis, por):
        self.papeis[(org_id, user_id)] = set(papeis)

    def _tabela(self, nome: str) -> list[dict[str, Any]]:
        return list((self.es.tables.get(nome) or {}).values()) if self.es is not None else []

    def listar_casos(self, org_id, limite=LIMITE_LISTA):
        out = [dict(r) for r in self._tabela(cat.TABELA_CASOS) if r["org_id"] == org_id]
        return sorted(out, key=lambda r: (str(r["topo_em"]), r["caso_id"]), reverse=True)[:limite]

    def caso_aberto_da_pessoa(self, org_id, cliente_id):
        return next((dict(r) for r in self._tabela(cat.TABELA_CASOS) if r["org_id"] == org_id and r.get("cliente_id") == cliente_id and not r["terminal"]), None)

    def ultimo_caso_encerrado_da_pessoa(self, org_id, cliente_id):
        rows = [r for r in self._tabela(cat.TABELA_CASOS) if r["org_id"] == org_id and r.get("cliente_id") == cliente_id and r["terminal"]]
        return dict(max(rows, key=lambda r: r["topo_em"])) if rows else None

    def casos_abertos(self, org_id, limite=500):
        return [dict(r) for r in self._tabela(cat.TABELA_CASOS) if r["org_id"] == org_id and not r["terminal"]][:limite]

    def caso_do_lead(self, org_id, lead_id):
        r = (self.es.tables.get(cat.TABELA_LEADS) or {}).get((org_id, lead_id)) if self.es is not None else None
        return r["caso_id"] if r else None

    def gravar_corpo(self, org_id, caso_id, tipo, corpo_id, corpo, por):
        with self._lock:
            self.dossie.setdefault(corpo_id, {"id": corpo_id, "org_id": org_id, "caso_id": caso_id, "tipo": tipo, "corpo": copy.deepcopy(corpo), "criado_por": por})

    def mesclar_criterios(self, org_id, caso_id, mudancas, por):
        with self._lock:
            cid = criterios_id(caso_id)
            row = self.dossie.setdefault(cid, {"id": cid, "org_id": org_id, "caso_id": caso_id, "tipo": "criterios", "corpo": {}, "criado_por": por})
            novo = {**row["corpo"], **mudancas}
            row["corpo"] = {k: v for k, v in novo.items() if v is not None}
            return dict(row["corpo"])

    def ler_dossie(self, org_id, caso_id):
        return _dossie([r for r in self.dossie.values() if r["org_id"] == org_id and r["caso_id"] == caso_id], caso_id)

    def ler_corpos(self, org_id, ids):
        quer = {str(i) for i in ids if i}
        return {k: dict(r["corpo"] or {}) for k, r in self.dossie.items() if r["org_id"] == org_id and k in quer}

    def apagar_dossie(self, org_id, caso_id):
        for k in [k for k, r in self.dossie.items() if r["org_id"] == org_id and r["caso_id"] == caso_id]:
            del self.dossie[k]

    def gravar_documento(self, org_id, row):
        with self._lock:
            self.docs[row["documento_id"]] = {**row, "org_id": org_id, "criado_em": self.docs.get(row["documento_id"], {}).get("criado_em") or _agora()}

    def ler_documento(self, org_id, caso_id, documento_id):
        d = self.docs.get(documento_id)
        return dict(d) if d and d["org_id"] == org_id and d["caso_id"] == caso_id else None

    def listar_documentos(self, org_id, caso_id):
        return sorted((dict(d) for d in self.docs.values() if d["org_id"] == org_id and d["caso_id"] == caso_id and d["estado"] != "removido"),
                      key=lambda d: d["criado_em"], reverse=True)

    def listar_documentos_da_org(self, org_id):
        return [dict(d) for d in self.docs.values() if d["org_id"] == org_id and d["estado"] == "confirmado"]

    def marcar_documento(self, org_id, documento_id, estado):
        with self._lock:
            self.docs[documento_id]["estado"] = estado
            if estado == "confirmado":
                self.docs[documento_id]["confirmado_em"] = _agora()

    def registrar_acesso_documento(self, org_id, caso_id, documento_id, user_id):
        self.doc_acessos.append({"org_id": org_id, "caso_id": caso_id, "documento_id": documento_id, "user_id": user_id, "em": _agora()})


class SupabaseRepo:
    """PostgREST over the schema-scoped service client (bare table names, never `client.schema()` on the shared client)."""

    def __init__(self, client: Any) -> None:
        self.c = client

    def _t(self, name: str) -> Any:
        return self.c.table(name)

    def ler_idempotencia(self, org_id, user_id, chave):
        rows = (self._t(IDEMP).select("body_hash,status,resposta").eq("org_id", org_id).eq("user_id", user_id).eq("chave", chave)
                .gt("criado_em", _antes(24)).limit(1).execute().data or [])
        return rows[0] if rows else None

    def gravar_idempotencia(self, org_id, user_id, chave, body_hash, status, resposta):
        self._t(IDEMP).upsert({"org_id": org_id, "user_id": user_id, "chave": chave, "body_hash": body_hash, "status": status, "resposta": resposta},
                              on_conflict="org_id,user_id,chave", ignore_duplicates=True).execute()

    def purgar_idempotencia(self, horas=24):
        return len(self._t(IDEMP).delete().lt("criado_em", _antes(horas)).execute().data or [])

    def ler_config(self, org_id):
        rows = self._t(CONFIG).select("*").eq("org_id", org_id).order("versao", desc=True).limit(1).execute().data or []
        return rows[0] if rows else None

    def gravar_config(self, org_id, versao, conteudo, por):
        try:
            self._t(CONFIG).insert({"org_id": org_id, "versao": versao, "conteudo": conteudo, "publicado_por": por}).execute()
        except Exception as exc:  # noqa: BLE001 -- only the unique (org_id, versao) race means "somebody published first"; anything else is a bug
            if "duplicate" in str(exc).lower() or "23505" in str(exc):
                return False
            raise
        return True

    def listar_configs_vigentes(self):
        return self.c.rpc("pre_venda_config_vigente", {}).execute().data or []

    def listar_papeis(self, org_id):
        rows = self._t(PAPEIS).select("user_id,papel").eq("org_id", org_id).is_("revoked_at", "null").limit(1000).execute().data or []
        out: dict[str, set[str]] = {}
        for r in rows:
            out.setdefault(str(r["user_id"]), set()).add(r["papel"])
        return {u: frozenset(p) for u, p in out.items()}

    def ler_papeis(self, org_id, user_id):
        rows = self._t(PAPEIS).select("papel").eq("org_id", org_id).eq("user_id", user_id).is_("revoked_at", "null").execute().data or []
        return frozenset(r["papel"] for r in rows)

    def gravar_papeis(self, org_id, user_id, papeis, por):
        atuais = self.ler_papeis(org_id, user_id)
        for p in atuais - set(papeis):
            self._t(PAPEIS).update({"revoked_at": _agora()}).eq("org_id", org_id).eq("user_id", user_id).eq("papel", p).is_("revoked_at", "null").execute()
        for p in set(papeis) - atuais:
            self._t(PAPEIS).insert({"org_id": org_id, "user_id": user_id, "papel": p, "granted_by": por}).execute()

    def listar_casos(self, org_id, limite=LIMITE_LISTA):
        return self._t(cat.TABELA_CASOS).select("*").eq("org_id", org_id).order("topo_em", desc=True).limit(limite).execute().data or []

    def caso_aberto_da_pessoa(self, org_id, cliente_id):
        rows = self._t(cat.TABELA_CASOS).select("*").eq("org_id", org_id).eq("cliente_id", cliente_id).eq("terminal", False).limit(1).execute().data or []
        return rows[0] if rows else None

    def ultimo_caso_encerrado_da_pessoa(self, org_id, cliente_id):
        rows = (self._t(cat.TABELA_CASOS).select("*").eq("org_id", org_id).eq("cliente_id", cliente_id).eq("terminal", True)
                .order("topo_em", desc=True).limit(1).execute().data or [])
        return rows[0] if rows else None

    def casos_abertos(self, org_id, limite=500):
        return self._t(cat.TABELA_CASOS).select("*").eq("org_id", org_id).eq("terminal", False).limit(limite).execute().data or []

    def caso_do_lead(self, org_id, lead_id):
        rows = self._t(cat.TABELA_LEADS).select("caso_id").eq("org_id", org_id).eq("lead_id", lead_id).limit(1).execute().data or []
        return str(rows[0]["caso_id"]) if rows else None

    def gravar_corpo(self, org_id, caso_id, tipo, corpo_id, corpo, por):
        self._t(DOSSIE).upsert({"id": corpo_id, "org_id": org_id, "caso_id": caso_id, "tipo": tipo, "corpo": corpo, "criado_por": por},
                               on_conflict="id", ignore_duplicates=True).execute()

    def mesclar_criterios(self, org_id, caso_id, mudancas, por):
        cid = criterios_id(caso_id)
        rows = self._t(DOSSIE).select("corpo").eq("org_id", org_id).eq("id", cid).limit(1).execute().data or []
        novo = {**((rows[0]["corpo"] if rows else None) or {}), **mudancas}
        novo = {k: v for k, v in novo.items() if v is not None}
        self._t(DOSSIE).upsert({"id": cid, "org_id": org_id, "caso_id": caso_id, "tipo": "criterios", "corpo": novo, "criado_por": por,
                                "atualizado_em": _agora()}, on_conflict="id").execute()
        return novo

    def ler_dossie(self, org_id, caso_id):
        rows = self._t(DOSSIE).select("id,tipo,corpo").eq("org_id", org_id).eq("caso_id", caso_id).limit(200).execute().data or []
        return _dossie(rows, caso_id)

    def ler_corpos(self, org_id, ids):
        ids = sorted({str(i) for i in ids if i})
        out: dict[str, dict[str, Any]] = {}
        for i in range(0, len(ids), 100):
            rows = self._t(DOSSIE).select("id,corpo").eq("org_id", org_id).in_("id", ids[i:i + 100]).execute().data or []
            out.update({str(r["id"]): dict(r["corpo"] or {}) for r in rows})
        return out

    def apagar_dossie(self, org_id, caso_id):
        self._t(DOSSIE).delete().eq("org_id", org_id).eq("caso_id", caso_id).execute()

    def gravar_documento(self, org_id, row):
        documento_caixas.gravar_recibo(self.c, DOCS, org_id, row)

    def ler_documento(self, org_id, caso_id, documento_id):
        rows = self._t(DOCS).select("*").eq("org_id", org_id).eq("caso_id", caso_id).eq("documento_id", documento_id).limit(1).execute().data or []
        return rows[0] if rows else None

    def listar_documentos(self, org_id, caso_id):
        return (self._t(DOCS).select("*").eq("org_id", org_id).eq("caso_id", caso_id).neq("estado", "removido").order("criado_em", desc=True)
                .limit(500).execute().data or [])

    def listar_documentos_da_org(self, org_id):
        cols = "estado,etapa,categoria,responsavel_coleta_tipo,responsavel_coleta_corretor_id,recebido_de_corretor_id,canal"
        out: list[dict[str, Any]] = []
        for i in range(0, 20_000, 1000):
            rows = self._t(DOCS).select(cols).eq("org_id", org_id).eq("estado", "confirmado").order("documento_id").range(i, i + 999).execute().data or []
            out.extend(rows)
            if len(rows) < 1000:
                break
        return out

    def marcar_documento(self, org_id, documento_id, estado):
        patch: dict[str, Any] = {"estado": estado}
        if estado == "confirmado":
            patch["confirmado_em"] = _agora()
        self._t(DOCS).update(patch).eq("org_id", org_id).eq("documento_id", documento_id).execute()

    def registrar_acesso_documento(self, org_id, caso_id, documento_id, user_id):
        self._t(DOC_ACESSOS).insert({"org_id": org_id, "caso_id": caso_id, "documento_id": documento_id, "user_id": user_id}).execute()
