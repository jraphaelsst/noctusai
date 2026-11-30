"""Persistence seam for the agenda: Protocol + Supabase Real + in-memory Fake.

Reads go through PostgREST (``table().select()``, org-pinned, paged). EVERY write goes through ONE call of
the ``agenda_aplicar(p_org, p_ops)`` RPC — a unit of work: the state rows, the linked task/event, the
push-outbox rows and the ``agenda_eventos`` intent rows commit in the same transaction (EOA) or not at all.

``MemoriaAgendaRepo`` is the contract fake of that RPC (same op vocabulary, same org pin, same
``versao_esperada`` conflict, append-only log); ``tests/modules/agenda/test_migration_agenda.py`` pins the
SQL function to the same contract on a real Postgres (PGlite).
"""
from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from typing import Any, Iterable, Optional, Protocol

TABELAS = (
    "agenda_calendarios",
    "agenda_compromissos",
    "agenda_compromisso_convidados",
    "agenda_listas",
    "agenda_tarefas",
    "agenda_eventos",
    "agenda_google_conexoes",
    "agenda_google_vinculos",
    "agenda_compromisso_google",
    "agenda_sync_pendencias",
)

#: soft-delete column per table (rows with it set are hidden unless ``incluir_excluidos``)
EXCLUIDO = {
    "agenda_compromissos": "excluido_em",
    "agenda_tarefas": "excluida_em",
    "agenda_calendarios": "arquivado_em",
    "agenda_listas": "arquivada_em",
}


class ConflitoVersao(RuntimeError):
    """A ``versao_esperada`` did not match: someone else changed the row first (HTTP 409)."""


class NaoEncontrado(LookupError):
    """An ``atualizar`` targeted a row that does not exist in this org (HTTP 404)."""


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def novo_id() -> str:
    return str(uuid.uuid4())


class AgendaRepo(Protocol):
    def obter(self, tabela: str, org_id: str, id_: str) -> Optional[dict]: ...

    def listar(
        self,
        tabela: str,
        org_id: str,
        filtros: Optional[dict[str, Any]] = None,
        *,
        incluir_excluidos: bool = False,
        ordem: Optional[str] = None,
    ) -> list[dict]: ...

    def compromissos_na_janela(
        self, org_id: str, calendario_ids: list[str], ini: datetime, fim: datetime
    ) -> list[dict]: ...

    def pendencias_vencidas(self, agora_iso: str, limite: int, org_id: Optional[str] = None) -> list[dict]: ...

    def vinculos_ativos(self) -> list[dict]: ...

    def com_lembretes(self, agora_iso: str, hoje_iso: str) -> list[tuple[str, str, str]]:
        """(org_id, 'compromisso'|'tarefa', id) of every live item with reminders that can still fire."""
        ...

    def aplicar(self, org_id: str, ops: list[dict]) -> None: ...


# ── Real ─────────────────────────────────────────────────────────────────────


def _filtrar(q: Any, filtros: dict[str, Any]) -> Any:
    for col, val in filtros.items():
        if val is None:
            q = q.is_(col, "null")
        elif isinstance(val, (list, tuple, set)):
            q = q.in_(col, [str(v) for v in val])
        elif isinstance(val, bool):
            q = q.eq(col, val)
        else:
            q = q.eq(col, str(val))
    return q


class SupabaseAgendaRepo:
    """Real repo over the ``social_wiring``-scoped service-role client."""

    def __init__(self, client: Any) -> None:
        self._c = client

    def _paged(self, build) -> list[dict]:
        from noctusai_lib.integrations.persistence.paging import iter_paged_rows

        return list(iter_paged_rows(lambda s, e: build().order("id").range(s, e).execute().data, label="agenda"))

    def obter(self, tabela, org_id, id_):
        rows = self._c.table(tabela).select("*").eq("org_id", str(org_id)).eq("id", str(id_)).limit(1).execute().data
        return rows[0] if rows else None

    def listar(self, tabela, org_id, filtros=None, *, incluir_excluidos=False, ordem=None):
        def build():
            q = self._c.table(tabela).select("*").eq("org_id", str(org_id))
            q = _filtrar(q, filtros or {})
            if not incluir_excluidos and tabela in EXCLUIDO:
                q = q.is_(EXCLUIDO[tabela], "null")
            return q

        rows = self._paged(build)
        if ordem:
            rows.sort(key=lambda r: (r.get(ordem) is None, r.get(ordem)))
        return rows

    def compromissos_na_janela(self, org_id, calendario_ids, ini, fim):
        if not calendario_ids:
            return []

        def build():
            return (
                self._c.table("agenda_compromissos")
                .select("*")
                .eq("org_id", str(org_id))
                .in_("calendario_id", [str(c) for c in calendario_ids])
                .is_("excluido_em", "null")
                .is_("serie_id", "null")
                .lt("inicio", fim.isoformat())
                .or_(f"termina_em.is.null,termina_em.gte.{ini.isoformat()}")
            )

        series = self._paged(build)
        ids = [r["id"] for r in series if r.get("rrule")]
        overrides: list[dict] = []
        for i in range(0, len(ids), 100):
            lote = ids[i : i + 100]
            overrides += self._paged(
                lambda lote=lote: self._c.table("agenda_compromissos")
                .select("*")
                .eq("org_id", str(org_id))
                .in_("serie_id", lote)
                .is_("excluido_em", "null")
            )
        return series + overrides

    def pendencias_vencidas(self, agora_iso, limite, org_id=None):
        q = self._c.table("agenda_sync_pendencias").select("*")
        if org_id:
            q = q.eq("org_id", str(org_id))
        return (
            q.eq("status", "pendente")
            .lte("proxima_tentativa_em", agora_iso)
            .order("proxima_tentativa_em")
            .limit(limite)
            .execute()
            .data
        )

    def vinculos_ativos(self):
        return self._paged(lambda: self._c.table("agenda_google_vinculos").select("*").eq("ativo", True))

    def com_lembretes(self, agora_iso, hoje_iso):
        cs = self._paged(lambda: self._c.table("agenda_compromissos").select("id,org_id").neq("lembretes", "[]")
                         .is_("excluido_em", "null").is_("serie_id", "null")
                         .or_(f"termina_em.is.null,termina_em.gte.{agora_iso}"))
        ts = self._paged(lambda: self._c.table("agenda_tarefas").select("id,org_id").neq("lembretes", "[]")
                         .is_("excluida_em", "null").is_("concluida_em", "null").gte("data", hoje_iso))
        return [(r["org_id"], "compromisso", r["id"]) for r in cs] + [(r["org_id"], "tarefa", r["id"]) for r in ts]

    def aplicar(self, org_id, ops):
        if not ops:
            return
        try:
            self._c.rpc("agenda_aplicar", {"p_org": str(org_id), "p_ops": ops}).execute()
        except Exception as exc:  # noqa: BLE001 — re-raised typed or as-is, never swallowed
            code = getattr(exc, "code", None) or (exc.args[0].get("code") if exc.args and isinstance(exc.args[0], dict) else None)
            if code == "AG409":
                raise ConflitoVersao(str(exc)) from exc
            if code == "AG404":
                raise NaoEncontrado(str(exc)) from exc
            raise


# ── Fake (contract fake of agenda_aplicar) ───────────────────────────────────


class MemoriaAgendaRepo:
    def __init__(self) -> None:
        self.tabelas: dict[str, dict[str, dict]] = {t: {} for t in TABELAS}
        self.chamadas_aplicar = 0

    def _vivo(self, tabela: str, r: dict, incluir: bool) -> bool:
        col = EXCLUIDO.get(tabela)
        return incluir or not col or not r.get(col)

    def obter(self, tabela, org_id, id_):
        r = self.tabelas[tabela].get(str(id_))
        return copy.deepcopy(r) if r and str(r.get("org_id")) == str(org_id) else None

    def listar(self, tabela, org_id, filtros=None, *, incluir_excluidos=False, ordem=None):
        out = []
        for r in self.tabelas[tabela].values():
            if str(r.get("org_id")) != str(org_id) or not self._vivo(tabela, r, incluir_excluidos):
                continue
            ok = True
            for col, val in (filtros or {}).items():
                got = r.get(col)
                if val is None:
                    ok = got is None
                elif isinstance(val, (list, tuple, set)):
                    ok = str(got) in {str(v) for v in val}
                elif isinstance(val, bool):
                    ok = got is val
                else:
                    ok = str(got) == str(val)
                if not ok:
                    break
            if ok:
                out.append(copy.deepcopy(r))
        if ordem:
            out.sort(key=lambda r: (r.get(ordem) is None, r.get(ordem)))
        return out

    def compromissos_na_janela(self, org_id, calendario_ids, ini, fim):
        from app.modules.agenda.recorrencia import parse_dt

        cals = {str(c) for c in calendario_ids}
        series = []
        for r in self.listar("agenda_compromissos", org_id):
            if str(r["calendario_id"]) not in cals or r.get("serie_id"):
                continue
            te = r.get("termina_em")
            if parse_dt(r["inicio"]) < fim and (te is None or parse_dt(te) >= ini):
                series.append(r)
        ids = {r["id"] for r in series if r.get("rrule")}
        overrides = [r for r in self.listar("agenda_compromissos", org_id) if r.get("serie_id") in ids]
        return series + overrides

    def pendencias_vencidas(self, agora_iso, limite, org_id=None):
        from app.modules.agenda.recorrencia import parse_dt

        rows = [
            copy.deepcopy(r)
            for r in self.tabelas["agenda_sync_pendencias"].values()
            if r.get("status") == "pendente" and (org_id is None or str(r["org_id"]) == str(org_id)) and parse_dt(r["proxima_tentativa_em"]) <= parse_dt(agora_iso)
        ]
        rows.sort(key=lambda r: r["proxima_tentativa_em"])
        return rows[:limite]

    def vinculos_ativos(self):
        return [copy.deepcopy(r) for r in self.tabelas["agenda_google_vinculos"].values() if r.get("ativo", True)]

    def com_lembretes(self, agora_iso, hoje_iso):
        from app.modules.agenda.recorrencia import parse_dt

        out = []
        for r in self.tabelas["agenda_compromissos"].values():
            te = r.get("termina_em")
            if r.get("lembretes") and not r.get("excluido_em") and not r.get("serie_id") and (te is None or parse_dt(te) >= parse_dt(agora_iso)):
                out.append((r["org_id"], "compromisso", r["id"]))
        for r in self.tabelas["agenda_tarefas"].values():
            if r.get("lembretes") and not r.get("excluida_em") and not r.get("concluida_em") and r.get("data") and str(r["data"]) >= hoje_iso:
                out.append((r["org_id"], "tarefa", r["id"]))
        return out

    def eventos(self, intencao: Optional[str] = None) -> list[dict]:
        rows = list(self.tabelas["agenda_eventos"].values())
        return [r for r in rows if intencao is None or r["intencao"] == intencao]

    def aplicar(self, org_id, ops: Iterable[dict]) -> None:
        """All-or-nothing, like the transaction: work on a copy, swap at the end."""
        self.chamadas_aplicar += 1
        tabs = copy.deepcopy(self.tabelas)
        for op in ops:
            tabela, tipo, linha = op.get("tabela"), op.get("op"), copy.deepcopy(op.get("linha"))
            if tabela not in TABELAS:
                raise ValueError(f"tabela {tabela} nao permitida")
            if not isinstance(linha, dict):
                raise ValueError("linha ausente")
            if str(linha.get("org_id")) != str(org_id):
                raise PermissionError("linha de outra org")
            if tabela == "agenda_eventos" and tipo != "inserir":
                raise PermissionError("agenda_eventos e append-only")
            t = tabs[tabela]
            if tipo == "inserir":
                linha.setdefault("id", novo_id())
                if linha["id"] in t:
                    raise ValueError(f"duplicate key {tabela}.{linha['id']}")
                linha.setdefault("created_at", agora())
                linha.setdefault("updated_at", linha["created_at"])
                if tabela in _COM_VERSAO:
                    linha.setdefault("versao", 1)
                if tabela == "agenda_eventos":
                    linha.setdefault("ocorrido_em", agora())
                t[linha["id"]] = linha
            elif tipo == "upsert":
                atual = t.get(linha["id"])
                if atual is not None and str(atual.get("org_id")) != str(org_id):
                    raise PermissionError("linha de outra org")
                if atual is None:
                    linha.setdefault("created_at", agora())
                    t[linha["id"]] = linha
                else:
                    atual.update({k: v for k, v in linha.items() if k not in ("id", "org_id", "created_at")})
            elif tipo == "atualizar":
                atual = t.get(str(linha.get("id")))
                if atual is None or str(atual.get("org_id")) != str(org_id):
                    if "versao_esperada" in op:
                        raise ConflitoVersao(tabela)
                    raise NaoEncontrado(tabela)
                if "versao_esperada" in op and atual.get("versao") != op["versao_esperada"]:
                    raise ConflitoVersao(tabela)
                atual.update({k: v for k, v in linha.items() if k not in ("id", "org_id", "created_at")})
            elif tipo == "excluir":
                atual = t.get(str(linha.get("id")))
                if atual is not None and str(atual.get("org_id")) == str(org_id):
                    del t[str(linha["id"])]
            else:
                raise ValueError(f"op {tipo} desconhecida")
        self.tabelas = tabs


_COM_VERSAO = {"agenda_calendarios", "agenda_compromissos", "agenda_listas", "agenda_tarefas"}

__all__ = [
    "AgendaRepo",
    "ConflitoVersao",
    "MemoriaAgendaRepo",
    "NaoEncontrado",
    "SupabaseAgendaRepo",
    "TABELAS",
    "agora",
    "novo_id",
]
