"""`KeyStore` -- where the WRAPPED keys live. Protocol + Fake + Real (Supabase tables) + factory.

Only wrapped material and metadata are stored: org KEKs wrapped by the MK (``cripto_chaves_org``), cofre DEKs wrapped
by a KEK (``cripto_cofres``), cofre<->titular links, the append-only shred ledger (``cripto_fragmentacoes``) and the
escrow record (``cripto_custodia``: K, N, share placement and the secret's VERIFIER -- never a share). The tables are
rendered by :func:`noctusai_lib.security.field_crypto.sql.field_crypto_migration`; the Real store talks to them with
bare table names through a client pinned to the product schema (service role).

Every compare-and-set write (``esperado_*``) returns whether it applied, so a concurrent rotation never silently
overwrites another one's re-wrap. Shredding is ONE RPC (DEK null + ledger row in one transaction).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Optional, Protocol, runtime_checkable


@dataclass(frozen=True)
class KekRegistro:
    org_id: str
    versao: int
    kek_wrapped: str
    mk_versao: str
    criado_em: Optional[datetime] = None
    aposentada_em: Optional[datetime] = None


@dataclass(frozen=True)
class CofreRegistro:
    id: str
    org_id: str
    tipo: str
    dek_wrapped: Optional[str]
    kek_versao: int
    retencao_legal_ate: Optional[datetime] = None
    fragmentado_em: Optional[datetime] = None
    criado_em: Optional[datetime] = None


@dataclass(frozen=True)
class FragmentacaoRegistro:
    id: str
    cofre_id: str
    org_id: str
    motivo: str
    fragmentado_em: datetime


@dataclass(frozen=True)
class CustodiaRegistro:
    """Escrow record of one secret version: who holds which share. ``locais`` maps share index -> location name."""

    papel: str
    versao: str
    k: int
    n: int
    verificador: str
    locais: dict[int, str] = field(default_factory=dict)
    #: The ring key's ``active_from`` (recovery rebuilds the ring with it).
    ativa_desde: Optional[datetime] = None
    criado_em: Optional[datetime] = None
    aposentada_em: Optional[datetime] = None


class ConflitoChave(Exception):
    """A UNIQUE guard refused an insert (two processes created the same KEK version)."""


@runtime_checkable
class KeyStore(Protocol):
    # KEKs
    def kek_ativa(self, org_id: str) -> Optional[KekRegistro]: ...
    def kek(self, org_id: str, versao: int) -> Optional[KekRegistro]: ...
    def listar_keks(self, org_id: Optional[str] = None) -> list[KekRegistro]: ...
    def inserir_kek(self, registro: KekRegistro) -> KekRegistro: ...
    def atualizar_kek_wrap(self, org_id: str, versao: int, kek_wrapped: str, mk_versao: str, *,
                           esperado_mk_versao: str) -> bool: ...
    def aposentar_kek(self, org_id: str, versao: int, quando: datetime) -> None: ...
    # cofres
    def cofre(self, cofre_id: str) -> Optional[CofreRegistro]: ...
    def inserir_cofre(self, registro: CofreRegistro) -> CofreRegistro: ...
    def listar_cofres(self, org_id: str) -> list[CofreRegistro]: ...
    def atualizar_cofre_dek(self, cofre_id: str, dek_wrapped: str, kek_versao: int, *,
                            esperado_kek_versao: int) -> bool: ...
    def vincular_titular(self, cofre_id: str, org_id: str, titular_tipo: str, titular_id: str) -> None: ...
    def cofres_do_titular(self, org_id: str, titular_tipo: str, titular_id: str) -> list[str]: ...
    # shredding
    def fragmentar(self, entrada: FragmentacaoRegistro, *, reaplicacao: bool = False) -> bool: ...
    def listar_fragmentacoes(self) -> list[FragmentacaoRegistro]: ...
    # escrow
    def custodia(self, papel: str, versao: str) -> Optional[CustodiaRegistro]: ...
    def listar_custodias(self, papel: Optional[str] = None) -> list[CustodiaRegistro]: ...
    def gravar_custodia(self, registro: CustodiaRegistro) -> None: ...
    def aposentar_custodia(self, papel: str, versao: str, quando: datetime) -> None: ...


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class FakeKeyStore:
    """In-memory KeyStore mirroring the DB guards (PK uniqueness, shred is final, ledger append-only)."""

    def __init__(self) -> None:
        self._keks: dict[tuple[str, int], KekRegistro] = {}
        self._cofres: dict[str, CofreRegistro] = {}
        self._titulares: set[tuple[str, str, str, str]] = set()
        self._fragmentacoes: dict[str, FragmentacaoRegistro] = {}
        self._custodias: dict[tuple[str, str], CustodiaRegistro] = {}
        #: Reads of a cofre row (tests assert the DEK cache with it).
        self.leituras_cofre = 0

    def kek_ativa(self, org_id: str) -> Optional[KekRegistro]:
        vivas = [k for (o, _), k in self._keks.items() if o == org_id and k.aposentada_em is None]
        return max(vivas, key=lambda k: k.versao) if vivas else None

    def kek(self, org_id: str, versao: int) -> Optional[KekRegistro]:
        return self._keks.get((org_id, versao))

    def listar_keks(self, org_id: Optional[str] = None) -> list[KekRegistro]:
        return sorted((k for k in self._keks.values() if org_id is None or k.org_id == org_id),
                      key=lambda k: (k.org_id, k.versao))

    def inserir_kek(self, registro: KekRegistro) -> KekRegistro:
        chave = (registro.org_id, registro.versao)
        if chave in self._keks:
            raise ConflitoChave(f"kek {chave} exists")
        self._keks[chave] = replace(registro, criado_em=registro.criado_em or _agora())
        return self._keks[chave]

    def atualizar_kek_wrap(self, org_id: str, versao: int, kek_wrapped: str, mk_versao: str, *,
                           esperado_mk_versao: str) -> bool:
        atual = self._keks.get((org_id, versao))
        if atual is None or atual.mk_versao != esperado_mk_versao:
            return False
        self._keks[(org_id, versao)] = replace(atual, kek_wrapped=kek_wrapped, mk_versao=mk_versao)
        return True

    def aposentar_kek(self, org_id: str, versao: int, quando: datetime) -> None:
        atual = self._keks.get((org_id, versao))
        if atual is not None and atual.aposentada_em is None:
            self._keks[(org_id, versao)] = replace(atual, aposentada_em=quando)

    def cofre(self, cofre_id: str) -> Optional[CofreRegistro]:
        self.leituras_cofre += 1
        return self._cofres.get(cofre_id)

    def inserir_cofre(self, registro: CofreRegistro) -> CofreRegistro:
        if registro.id in self._cofres:
            raise ConflitoChave(f"cofre {registro.id} exists")
        self._cofres[registro.id] = replace(registro, criado_em=registro.criado_em or _agora())
        return self._cofres[registro.id]

    def listar_cofres(self, org_id: str) -> list[CofreRegistro]:
        return [c for c in self._cofres.values() if c.org_id == org_id]

    def atualizar_cofre_dek(self, cofre_id: str, dek_wrapped: str, kek_versao: int, *,
                            esperado_kek_versao: int) -> bool:
        atual = self._cofres.get(cofre_id)
        if atual is None or atual.fragmentado_em is not None or atual.kek_versao != esperado_kek_versao:
            return False
        self._cofres[cofre_id] = replace(atual, dek_wrapped=dek_wrapped, kek_versao=kek_versao)
        return True

    def vincular_titular(self, cofre_id: str, org_id: str, titular_tipo: str, titular_id: str) -> None:
        self._titulares.add((cofre_id, org_id, titular_tipo, titular_id))

    def cofres_do_titular(self, org_id: str, titular_tipo: str, titular_id: str) -> list[str]:
        return sorted(c for c, o, t, i in self._titulares if (o, t, i) == (org_id, titular_tipo, titular_id))

    def fragmentar(self, entrada: FragmentacaoRegistro, *, reaplicacao: bool = False) -> bool:
        # Legal retention is checked by the engine (the Real RPC re-checks it in the same transaction).
        atual = self._cofres.get(entrada.cofre_id)
        if atual is None or atual.org_id != entrada.org_id:
            return False
        aplicou = atual.fragmentado_em is None
        if aplicou:
            self._cofres[entrada.cofre_id] = replace(atual, dek_wrapped=None, fragmentado_em=entrada.fragmentado_em)
        self._fragmentacoes.setdefault(entrada.id, entrada)
        return aplicou

    def listar_fragmentacoes(self) -> list[FragmentacaoRegistro]:
        return sorted(self._fragmentacoes.values(), key=lambda f: f.fragmentado_em)

    def custodia(self, papel: str, versao: str) -> Optional[CustodiaRegistro]:
        return self._custodias.get((papel, versao))

    def listar_custodias(self, papel: Optional[str] = None) -> list[CustodiaRegistro]:
        return [c for c in self._custodias.values() if papel is None or c.papel == papel]

    def gravar_custodia(self, registro: CustodiaRegistro) -> None:
        self._custodias[(registro.papel, registro.versao)] = replace(
            registro, criado_em=registro.criado_em or _agora(), locais=dict(registro.locais)
        )

    def aposentar_custodia(self, papel: str, versao: str, quando: datetime) -> None:
        atual = self._custodias.get((papel, versao))
        if atual is not None and atual.aposentada_em is None:
            self._custodias[(papel, versao)] = replace(atual, aposentada_em=quando)


# ── Real ──────────────────────────────────────────────────────────────


def _ts(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def _kek(row: dict) -> KekRegistro:
    return KekRegistro(org_id=str(row["org_id"]), versao=int(row["versao"]), kek_wrapped=row["kek_wrapped"],
                       mk_versao=row["mk_versao"], criado_em=_ts(row.get("criado_em")),
                       aposentada_em=_ts(row.get("aposentada_em")))


def _cofre(row: dict) -> CofreRegistro:
    return CofreRegistro(id=str(row["id"]), org_id=str(row["org_id"]), tipo=row["tipo"],
                         dek_wrapped=row.get("dek_wrapped"), kek_versao=int(row["kek_versao"]),
                         retencao_legal_ate=_ts(row.get("retencao_legal_ate")),
                         fragmentado_em=_ts(row.get("fragmentado_em")), criado_em=_ts(row.get("criado_em")))


def _custodia(row: dict) -> CustodiaRegistro:
    return CustodiaRegistro(papel=row["papel"], versao=row["versao"], k=int(row["k"]), n=int(row["n"]),
                            verificador=row["verificador"],
                            locais={int(i): str(n) for i, n in (row.get("locais") or {}).items()},
                            ativa_desde=_ts(row.get("ativa_desde")), criado_em=_ts(row.get("criado_em")), aposentada_em=_ts(row.get("aposentada_em")))


_PAGE = 1000


class SupabaseKeyStore:
    """PostgREST adapter. ``client`` = service-role client pinned to the product schema (bare table names)."""

    def __init__(self, client: Any) -> None:
        self._c = client

    def _rows(self, query: Any) -> list[dict]:
        out: list[dict] = []
        start = 0
        while True:
            page = query.range(start, start + _PAGE - 1).execute().data or []
            out.extend(page)
            if len(page) < _PAGE:
                return out
            start += _PAGE

    def kek_ativa(self, org_id: str) -> Optional[KekRegistro]:
        data = (self._c.table("cripto_chaves_org").select("*").eq("org_id", org_id).is_("aposentada_em", "null")
                .order("versao", desc=True).limit(1).execute().data)
        return _kek(data[0]) if data else None

    def kek(self, org_id: str, versao: int) -> Optional[KekRegistro]:
        data = (self._c.table("cripto_chaves_org").select("*").eq("org_id", org_id).eq("versao", versao)
                .limit(1).execute().data)
        return _kek(data[0]) if data else None

    def listar_keks(self, org_id: Optional[str] = None) -> list[KekRegistro]:
        q = self._c.table("cripto_chaves_org").select("*")
        if org_id is not None:
            q = q.eq("org_id", org_id)
        return [_kek(r) for r in self._rows(q.order("org_id").order("versao"))]

    def inserir_kek(self, registro: KekRegistro) -> KekRegistro:
        from noctusai_lib.primitives.postgrest_errors import is_unique_violation

        try:
            data = self._c.table("cripto_chaves_org").insert({
                "org_id": registro.org_id, "versao": registro.versao, "kek_wrapped": registro.kek_wrapped,
                "mk_versao": registro.mk_versao,
            }).execute().data
        except Exception as exc:
            if is_unique_violation(exc):
                raise ConflitoChave(f"kek ({registro.org_id}, {registro.versao}) exists") from exc
            raise
        return _kek(data[0])

    def atualizar_kek_wrap(self, org_id: str, versao: int, kek_wrapped: str, mk_versao: str, *,
                           esperado_mk_versao: str) -> bool:
        data = (self._c.table("cripto_chaves_org").update({"kek_wrapped": kek_wrapped, "mk_versao": mk_versao})
                .eq("org_id", org_id).eq("versao", versao).eq("mk_versao", esperado_mk_versao).execute().data)
        return bool(data)

    def aposentar_kek(self, org_id: str, versao: int, quando: datetime) -> None:
        (self._c.table("cripto_chaves_org").update({"aposentada_em": _iso(quando)}).eq("org_id", org_id)
         .eq("versao", versao).is_("aposentada_em", "null").execute())

    def cofre(self, cofre_id: str) -> Optional[CofreRegistro]:
        data = self._c.table("cripto_cofres").select("*").eq("id", cofre_id).limit(1).execute().data
        return _cofre(data[0]) if data else None

    def inserir_cofre(self, registro: CofreRegistro) -> CofreRegistro:
        data = self._c.table("cripto_cofres").insert({
            "id": registro.id, "org_id": registro.org_id, "tipo": registro.tipo,
            "dek_wrapped": registro.dek_wrapped, "kek_versao": registro.kek_versao,
            "retencao_legal_ate": _iso(registro.retencao_legal_ate),
        }).execute().data
        return _cofre(data[0])

    def listar_cofres(self, org_id: str) -> list[CofreRegistro]:
        return [_cofre(r) for r in self._rows(self._c.table("cripto_cofres").select("*").eq("org_id", org_id)
                                              .order("id"))]

    def atualizar_cofre_dek(self, cofre_id: str, dek_wrapped: str, kek_versao: int, *,
                            esperado_kek_versao: int) -> bool:
        data = (self._c.table("cripto_cofres").update({"dek_wrapped": dek_wrapped, "kek_versao": kek_versao})
                .eq("id", cofre_id).eq("kek_versao", esperado_kek_versao).is_("fragmentado_em", "null")
                .execute().data)
        return bool(data)

    def vincular_titular(self, cofre_id: str, org_id: str, titular_tipo: str, titular_id: str) -> None:
        self._c.table("cripto_cofre_titulares").upsert(
            {"cofre_id": cofre_id, "org_id": org_id, "titular_tipo": titular_tipo, "titular_id": titular_id},
            on_conflict="cofre_id,titular_tipo,titular_id", ignore_duplicates=True,
        ).execute()

    def cofres_do_titular(self, org_id: str, titular_tipo: str, titular_id: str) -> list[str]:
        q = (self._c.table("cripto_cofre_titulares").select("cofre_id").eq("org_id", org_id)
             .eq("titular_tipo", titular_tipo).eq("titular_id", titular_id).order("cofre_id"))
        return [str(r["cofre_id"]) for r in self._rows(q)]

    def fragmentar(self, entrada: FragmentacaoRegistro, *, reaplicacao: bool = False) -> bool:
        from .erros import RetencaoLegalAtiva

        data = self._c.rpc("cripto_fragmentar", {
            "p_id": entrada.id, "p_cofre_id": entrada.cofre_id, "p_org_id": entrada.org_id,
            "p_motivo": entrada.motivo, "p_fragmentado_em": _iso(entrada.fragmentado_em),
            "p_reaplicacao": reaplicacao,
        }).execute().data or {}
        status = data.get("status") if isinstance(data, dict) else None
        if status == "retencao_legal_ativa":
            raise RetencaoLegalAtiva(f"cofre {entrada.cofre_id} is under legal retention")
        if status not in ("fragmentado", "ja_fragmentado", "nao_encontrado"):
            raise RuntimeError(f"cripto_fragmentar answered an unexpected status: {status!r}")
        return status == "fragmentado"

    def listar_fragmentacoes(self) -> list[FragmentacaoRegistro]:
        q = self._c.table("cripto_fragmentacoes").select("*").order("fragmentado_em").order("id")
        return [FragmentacaoRegistro(id=str(r["id"]), cofre_id=str(r["cofre_id"]), org_id=str(r["org_id"]),
                                     motivo=r["motivo"], fragmentado_em=_ts(r["fragmentado_em"]))
                for r in self._rows(q)]

    def custodia(self, papel: str, versao: str) -> Optional[CustodiaRegistro]:
        data = (self._c.table("cripto_custodia").select("*").eq("papel", papel).eq("versao", versao).limit(1)
                .execute().data)
        return _custodia(data[0]) if data else None

    def listar_custodias(self, papel: Optional[str] = None) -> list[CustodiaRegistro]:
        q = self._c.table("cripto_custodia").select("*")
        if papel is not None:
            q = q.eq("papel", papel)
        return [_custodia(r) for r in self._rows(q.order("papel").order("criado_em"))]

    def gravar_custodia(self, registro: CustodiaRegistro) -> None:
        self._c.table("cripto_custodia").upsert({
            "papel": registro.papel, "versao": registro.versao, "k": registro.k, "n": registro.n,
            "verificador": registro.verificador, "locais": {str(i): n for i, n in registro.locais.items()},
            "ativa_desde": _iso(registro.ativa_desde),
        }, on_conflict="papel,versao").execute()

    def aposentar_custodia(self, papel: str, versao: str, quando: datetime) -> None:
        (self._c.table("cripto_custodia").update({"aposentada_em": _iso(quando)}).eq("papel", papel)
         .eq("versao", versao).is_("aposentada_em", "null").execute())


def make_key_store(*, client: Any = None) -> KeyStore:
    """Real when a (service-role, schema-pinned) client is given; else the Fake (tests / FakeMode)."""
    if client is None:
        return FakeKeyStore()
    return SupabaseKeyStore(client)


def novo_id() -> str:
    return str(uuid.uuid4())


__all__ = [
    "CofreRegistro",
    "ConflitoChave",
    "CustodiaRegistro",
    "FakeKeyStore",
    "FragmentacaoRegistro",
    "KekRegistro",
    "KeyStore",
    "SupabaseKeyStore",
    "make_key_store",
    "novo_id",
]
