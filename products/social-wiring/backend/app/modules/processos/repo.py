"""Persistence beside the event store: text bodies, comments, the idempotency ledger, the process index, the OWNER-ONLY financeiro,
notice ledger/preferences and the imovel mirror read. Protocol + Fake + Supabase (house shape); the Fake backs every test.

Everything here is service-role only (migration 397): the API is the only door. Money is integer centavos, ids are uuids.
"""
from __future__ import annotations

import copy
import threading
import uuid
from itertools import islice
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Protocol, Sequence

from noctusai_lib.api.auth._blocking import run_parallel
from noctusai_lib.api.request_memo import memoize_for_request
from noctusai_lib.domain.event_store import LoadedStream, StoredEvent
from noctusai_lib.integrations.persistence.paging import iter_paged_rows

from app.services import documento_caixas

from . import negociacao_imovel

TEXTOS, COMENTARIOS, IDEMP = "processo_textos", "processo_comentarios", "processo_idempotencia"
INDICE, FIN, FIN_HIST, ALIQUOTA = "processo_indice", "processo_financeiro", "processo_financeiro_historico", "financeiro_aliquota_nf"
# `imoveis_catalogo` = the Vista mirror UNION the manual captação (`fonte` vista|manual): a partner sale's hand-registered property is a property here too.
ENVIOS, PREFS, IMOVEIS = "aviso_envios", "aviso_preferencias", "imoveis_catalogo"
_COLUNAS_IMOVEL = "codigo,titulo,bairro,valor_venda,corretores,parceira_id,parceira_nome"   # the two partner columns: migration 420
DOCS, DOC_ACESSOS = "processo_documentos", "processo_documento_acessos"
MINUTAS = "processo_minuta_versoes"
EXTRACOES, CONFIRMADOS = "processo_documento_extracoes", "processo_dados_confirmados"
PERMISSOES = "processo_permissoes"
STREAM_TYPE = "processo_venda"
ABERTOS_TETO = 1000   # open cases one read of `listar_indice_abertos` returns at most (the flag says more existed); 1 000 = one PostgREST page
LOTE = 100          # ids per round trip of a batch read (an IN list / an RPC array stays small; 200 cases = 2 trips, never 200)


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _antes(horas: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat()


def _instante(v: Any) -> datetime:
    return datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def _pg_quote(v: str) -> str:
    """A value inside a PostgREST `or=(...)` grammar: double-quoted, `\\` and `"` escaped -- commas/parens/dots inside stay DATA."""
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


class ProcessoRepo(Protocol):
    def gravar_textos(self, org_id: str, processo_id: str, textos: Sequence[Any], por: Optional[str]) -> None: ...
    def ler_textos(self, org_id: str, ids: Sequence[str]) -> dict[str, str]: ...
    def textos_do_processo(self, org_id: str, processo_id: str, tipos: Sequence[str]) -> dict[str, str]: ...
    def gravar_comentario(self, org_id: str, processo_id: str, row: dict[str, Any]) -> None: ...
    def listar_comentarios(self, org_id: str, processo_id: str) -> list[dict[str, Any]]: ...
    def ler_idempotencia(self, org_id: str, user_id: str, chave: str) -> Optional[dict[str, Any]]: ...
    def gravar_idempotencia(self, org_id: str, user_id: str, chave: str, body_hash: str, status: int, resposta: dict[str, Any]) -> None: ...
    def purgar_idempotencia(self, horas: int = 24) -> int: ...
    def ler_permissoes(self, org_id: str, user_id: str) -> frozenset[str]: ...
    def listar_permissoes(self, org_id: str) -> dict[str, frozenset[str]]: ...
    def definir_titulares(self, org_id: str, permissao: str, user_ids: Sequence[str], por: str) -> int: ...
    def listar_indice(self, org_id: str, *, imovel_codigo: Optional[str] = None, corretor_user_id: Optional[str] = None,
                      limite: int = 200) -> list[dict[str, Any]]: ...
    def listar_indice_abertos(self, org_id: str, *, teto: int = ABERTOS_TETO) -> tuple[list[dict[str, Any]], bool]: ...
    def orgs_com_processos_abertos(self) -> list[str]: ...
    def listar_indice_metricas(self, org_id: str, *, desde: Optional[str], teto: int) -> tuple[list[dict[str, Any]], bool]: ...
    def ids_do_participante(self, org_id: str, user_id: str) -> list[str]: ...
    def processos_do_envolvido(self, org_id: str, tipo: str, envolvido_id: str) -> list[str]: ...
    def ids_arquivados(self, ids: Sequence[str]) -> set[str]: ...
    def imovel_ocupado_por(self, org_id: str, imovel_codigo: str, *, exceto: str) -> Optional[str]: ...
    def silenciar_pendentes(self, org_id: str, processo_id: str) -> int: ...
    def carregar_streams(self, org_id: str, ids: Sequence[str]) -> dict[str, LoadedStream]: ...
    def ler_financeiros(self, org_id: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]: ...
    def ler_imoveis(self, org_id: str, codigos: Sequence[str]) -> dict[str, dict[str, Any]]: ...
    def congelar_aliquota(self, org_id: str, processo_id: str, aliquota_bps: int, por: str) -> None: ...
    def ler_imovel(self, org_id: str, codigo: str) -> Optional[dict[str, Any]]: ...
    def buscar_imoveis(self, org_id: str, q: str, limite: int) -> list[dict[str, Any]]: ...
    def imoveis_em_negociacao(self, org_id: str, codigos: Sequence[str]) -> set[str]: ...
    def ler_financeiro(self, org_id: str, processo_id: str) -> Optional[dict[str, Any]]: ...
    def gravar_financeiro(self, org_id: str, processo_id: str, row: dict[str, Any], *, esperado: Optional[int], por: str) -> Optional[dict[str, Any]]: ...
    def listar_historico_financeiro(self, org_id: str, processo_id: Optional[str], limite: int) -> list[dict[str, Any]]: ...
    def registrar_historico_financeiro(self, org_id: str, processo_id: Optional[str], tipo: str, antes: Any, depois: Any,
                                       versao: Optional[int], quem: str) -> None: ...
    def ler_aliquota(self, org_id: str) -> Optional[dict[str, Any]]: ...
    def gravar_aliquota(self, org_id: str, aliquota_bps: int, competencia: str, por: str) -> None: ...
    def gravar_documento(self, org_id: str, row: dict[str, Any]) -> None: ...
    def ler_documento(self, org_id: str, processo_id: str, documento_id: str) -> Optional[dict[str, Any]]: ...
    def listar_documentos(self, org_id: str, processo_id: str) -> list[dict[str, Any]]: ...
    def marcar_documento(self, org_id: str, documento_id: str, estado: str) -> None: ...
    def registrar_acesso_documento(self, org_id: str, processo_id: str, documento_id: str, user_id: str) -> None: ...
    def listar_acessos_documento(self, org_id: str, documento_id: str) -> list[dict[str, Any]]: ...
    def gravar_minuta_versao(self, org_id: str, processo_id: str, versao_n: int, clausulas: list[dict[str, Any]], por: str) -> None: ...
    def ler_minuta_versao(self, org_id: str, processo_id: str, versao_n: int) -> Optional[dict[str, Any]]: ...
    def gravar_extracao(self, org_id: str, row: dict[str, Any]) -> None: ...
    def listar_extracoes(self, org_id: str, processo_id: str, documento_id: Optional[str] = None) -> list[dict[str, Any]]: ...
    def gravar_confirmacao(self, org_id: str, row: dict[str, Any]) -> None: ...
    def listar_confirmacoes(self, org_id: str, processo_id: str) -> list[dict[str, Any]]: ...
    def ler_preferencias(self, org_id: str, user_id: str) -> list[str]: ...
    def gravar_preferencias(self, org_id: str, user_id: str, silenciados: Sequence[str]) -> None: ...
    def registrar_envio(self, row: dict[str, Any]) -> bool: ...
    def listar_pendentes(self, limite: int) -> list[dict[str, Any]]: ...
    def reivindicar_envio(self, envio_id: str, tentativas: int) -> bool: ...
    def concluir_envio(self, envio_id: str, status: str) -> None: ...
    def listar_envios(self, org_id: str, processo_id: Optional[str] = None) -> list[dict[str, Any]]: ...


# --------------------------------------------------------------------------- Fake


class FakeProcessoRepo:
    """In-memory twin. `event_store` is the FakeEventStore whose `processo_indice` read model the sync projection fills."""

    def __init__(self, event_store: Any = None, imoveis: Optional[list[dict[str, Any]]] = None) -> None:
        self._lock = threading.RLock()
        self.es = event_store
        self.textos: dict[str, dict[str, Any]] = {}
        self.comentarios: list[dict[str, Any]] = []
        self.idem: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.permissoes: dict[tuple[str, str], set[str]] = {}
        self.permissoes_eventos: list[dict[str, Any]] = []
        self.imoveis = imoveis or []
        self.fin: dict[str, dict[str, Any]] = {}
        self.fin_hist: list[dict[str, Any]] = []
        self.aliquota: dict[str, dict[str, Any]] = {}
        self.prefs: dict[tuple[str, str], list[str]] = {}
        self.envios: list[dict[str, Any]] = []
        self.docs: dict[str, dict[str, Any]] = {}
        self.minutas: dict[tuple[str, int], dict[str, Any]] = {}
        self.doc_acessos: list[dict[str, Any]] = []
        self.extracoes: list[dict[str, Any]] = []
        self.confirmacoes: list[dict[str, Any]] = []

    def gravar_textos(self, org_id, processo_id, textos, por):
        with self._lock:
            for t in textos:
                self.textos[t.id] = {"id": t.id, "org_id": org_id, "processo_id": processo_id, "tipo": t.tipo, "texto": t.texto, "criado_por": por}

    def ler_textos(self, org_id, ids):
        return {i: self.textos[i]["texto"] for i in ids if i in self.textos and self.textos[i]["org_id"] == org_id}

    def textos_do_processo(self, org_id, processo_id, tipos):
        return {r["tipo"]: r["texto"] for r in self.textos.values() if r["org_id"] == org_id and r["processo_id"] == processo_id and r["tipo"] in tipos}

    def gravar_comentario(self, org_id, processo_id, row):
        with self._lock:
            if not any(c["comentario_id"] == row["comentario_id"] for c in self.comentarios):
                self.comentarios.append({**row, "org_id": org_id, "processo_id": processo_id, "criado_em": _agora()})

    def listar_comentarios(self, org_id, processo_id):
        return [dict(c) for c in self.comentarios if c["org_id"] == org_id and c["processo_id"] == processo_id]

    def ler_idempotencia(self, org_id, user_id, chave):
        r = self.idem.get((org_id, user_id, chave))
        if r is None or r["criado_em"] <= _antes(24):
            return None                                   # the contract's 24 h window
        return dict(r)

    def gravar_idempotencia(self, org_id, user_id, chave, body_hash, status, resposta):
        self.idem.setdefault((org_id, user_id, chave), {"body_hash": body_hash, "status": status, "resposta": copy.deepcopy(resposta), "criado_em": _agora()})

    def purgar_idempotencia(self, horas=24):
        velhos = [k for k, r in self.idem.items() if r["criado_em"] <= _antes(horas)]
        for k in velhos:
            del self.idem[k]
        return len(velhos)

    def ler_permissoes(self, org_id, user_id):
        return frozenset(self.permissoes.get((org_id, user_id), ()))

    def listar_permissoes(self, org_id):
        out: dict[str, set[str]] = {}
        for (org, user), caps in self.permissoes.items():
            if org == org_id and caps:
                out.setdefault(user, set()).update(caps)
        return {u: frozenset(c) for u, c in out.items()}

    def definir_titulares(self, org_id, permissao, user_ids, por):
        with self._lock:
            alvo = set(map(str, user_ids))
            atuais = {u for (o, u), caps in self.permissoes.items() if o == org_id and permissao in caps}
            for u in sorted(atuais - alvo):
                self.permissoes[(org_id, u)].discard(permissao)
                self.permissoes_eventos.append({"org_id": org_id, "user_id": u, "permissao": permissao, "acao": "permissao_revogada", "quem": por, "quando": _agora()})
            for u in sorted(alvo - atuais):
                self.permissoes.setdefault((org_id, u), set()).add(permissao)
                self.permissoes_eventos.append({"org_id": org_id, "user_id": u, "permissao": permissao, "acao": "permissao_concedida", "quem": por, "quando": _agora()})
            return len(atuais ^ alvo)

    def listar_indice(self, org_id, *, imovel_codigo=None, corretor_user_id=None, limite=200):
        rows = list((self.es.tables.get(INDICE) or {}).values()) if self.es is not None else []
        out = [r for r in rows if r["org_id"] == org_id and not r.get("arquivado") and (imovel_codigo is None or r.get("imovel_codigo") == imovel_codigo)
               and (corretor_user_id is None or r.get("corretor_user_id") == corretor_user_id)]
        return sorted(out, key=lambda r: r["atualizado_em"], reverse=True)[:limite]

    def listar_indice_abertos(self, org_id, *, teto=ABERTOS_TETO):
        """PUBLIC. Every OPEN case of the org (not terminal, not archived), STALEST first, at most `teto`; the flag says more existed.
        Never drops an open case in favour of a newer closed one. Reuse it as the open-cases source (reminders, the sales list)."""
        rows = list((self.es.tables.get(INDICE) or {}).values()) if self.es is not None else []
        out = sorted((r for r in rows if r["org_id"] == org_id and not r.get("arquivado") and not r["terminal"]),
                     key=lambda r: (r["atualizado_em"], r["processo_id"]))
        return out[:teto], len(out) > teto

    def orgs_com_processos_abertos(self):
        rows = list((self.es.tables.get(INDICE) or {}).values()) if self.es is not None else []
        return sorted({r["org_id"] for r in rows if not r.get("arquivado") and not r["terminal"]})

    def listar_indice_metricas(self, org_id, *, desde=None, teto=1000):
        rows = list((self.es.tables.get(INDICE) or {}).values()) if self.es is not None else []
        out = sorted((r for r in rows if r["org_id"] == org_id and not r.get("arquivado") and (desde is None or not r["terminal"] or _instante(r["atualizado_em"]) >= _instante(desde))),
                     key=lambda r: (r["atualizado_em"], r["processo_id"]), reverse=True)
        return out[:teto], len(out) > teto

    def ids_do_participante(self, org_id, user_id):
        rows = (self.es.tables.get("record_access_participantes") or {}).values() if self.es is not None else []
        ids = sorted(r["stream_id"] for r in rows if r["org_id"] == org_id and r["user_id"] == user_id
                     and r["stream_type"] == "processo_venda" and r["revogado_em"] is None)
        arquivados = self.ids_arquivados(ids)
        return [i for i in ids if i not in arquivados]

    def processos_do_envolvido(self, org_id, tipo, envolvido_id):
        rows = (self.es.tables.get("processo_envolvidos") or {}).values() if self.es is not None else []
        return sorted({r["processo_id"] for r in rows if r["org_id"] == org_id
                       and ((r["tipo"] == tipo and r["envolvido_id"] == envolvido_id) or (r["de_tipo"] == tipo and r["de_id"] == envolvido_id))})

    def imovel_ocupado_por(self, org_id, imovel_codigo, *, exceto):
        rows = (self.es.tables.get(INDICE) or {}).values() if self.es is not None else []
        return next((str(r["processo_id"]) for r in sorted(rows, key=lambda r: r["processo_id"]) if r["org_id"] == org_id and r.get("ocupa_imovel")
                     and r.get("imovel_codigo") == imovel_codigo and r["processo_id"] != exceto), None)

    def ids_arquivados(self, ids):
        tabela = (self.es.tables.get(INDICE) or {}) if self.es is not None else {}
        return {i for i in ids if (tabela.get(i) or {}).get("arquivado")}

    def silenciar_pendentes(self, org_id, processo_id):
        with self._lock:
            feitos = [e for e in self.envios if e["org_id"] == org_id and e.get("processo_id") == processo_id and e["status"] == "pendente"]
            for e in feitos:
                e["status"] = "silenciado"
            return len(feitos)

    def carregar_streams(self, org_id, ids):
        return {i: self.es.load(org_id, STREAM_TYPE, i) for i in ids}

    def ler_financeiros(self, org_id, ids):
        return {i: dict(self.fin[i]) for i in ids if i in self.fin and self.fin[i]["org_id"] == org_id}

    def ler_imoveis(self, org_id, codigos):
        return {c: i for c in codigos if (i := self.ler_imovel(org_id, c)) is not None}

    def congelar_aliquota(self, org_id, processo_id, aliquota_bps, por):
        with self._lock:
            atual = self.fin.setdefault(processo_id, {"org_id": org_id, "processo_id": processo_id, "versao_financeiro": 0,
                                                       "atualizado_em": _agora(), "atualizado_por": por})
            atual["aliquota_nf_congelada_bps"] = aliquota_bps

    def ler_imovel(self, org_id, codigo):
        return next((dict(i) for i in self.imoveis if i["org_id"] == org_id and i["codigo"] == codigo), None)

    def imoveis_em_negociacao(self, org_id, codigos):
        rows = (self.es.tables.get(INDICE) or {}).values() if self.es is not None else []
        alvo = set(codigos)
        return {r["imovel_codigo"] for r in rows if r["org_id"] == org_id and r.get("imovel_codigo") in alvo and negociacao_imovel.aberta(r)}

    def buscar_imoveis(self, org_id, q, limite):
        q = q.lower()
        # only properties FOR SALE (`valor_venda > 0`): a rental has no price to propose on (rev6 § 1.11) -- the same filter as the Supabase twin.
        # A blank `q` skips the text filter; the order (by code) is stable either way.
        achados = [dict(i) for i in self.imoveis if i["org_id"] == org_id and (i.get("valor_tabela_centavos") or 0) > 0
                   and (not q or q in str(i.get("codigo", "")).lower() or q in str(i.get("titulo", "")).lower())]
        achados = sorted(achados, key=lambda i: str(i.get("codigo", "")))[:limite]
        em_negociacao = self.imoveis_em_negociacao(org_id, [i["codigo"] for i in achados])
        return [{**i, "em_negociacao": i["codigo"] in em_negociacao} for i in achados]

    def ler_financeiro(self, org_id, processo_id):
        r = self.fin.get(processo_id)
        return dict(r) if r and r["org_id"] == org_id else None

    def gravar_financeiro(self, org_id, processo_id, row, *, esperado, por):
        with self._lock:
            atual = self.fin.get(processo_id)
            versao = atual["versao_financeiro"] if atual else 0
            if (esperado or 0) != versao:
                return None
            novo = {**row, "org_id": org_id, "processo_id": processo_id, "versao_financeiro": versao + 1, "atualizado_em": _agora(), "atualizado_por": por}
            if atual and "aliquota_nf_congelada_bps" not in row:
                novo["aliquota_nf_congelada_bps"] = atual.get("aliquota_nf_congelada_bps")
            self.fin[processo_id] = novo
            return dict(novo)

    def listar_historico_financeiro(self, org_id, processo_id, limite):
        rows = [h for h in self.fin_hist if h["org_id"] == org_id and (processo_id is None or h["processo_id"] == processo_id)]
        return [dict(h) for h in sorted(rows, key=lambda h: h["quando"], reverse=True)[:limite]]

    def registrar_historico_financeiro(self, org_id, processo_id, tipo, antes, depois, versao, quem):
        self.fin_hist.append({"org_id": org_id, "processo_id": processo_id, "tipo": tipo, "antes": copy.deepcopy(antes),
                              "depois": copy.deepcopy(depois), "versao": versao, "quem": quem, "quando": _agora()})

    def ler_aliquota(self, org_id):
        r = self.aliquota.get(org_id)
        return dict(r) if r else None

    def gravar_aliquota(self, org_id, aliquota_bps, competencia, por):
        self.aliquota[org_id] = {"org_id": org_id, "aliquota_bps": aliquota_bps, "competencia": competencia, "atualizado_por": por, "atualizado_em": _agora()}

    def gravar_documento(self, org_id, row):
        self.docs[row["documento_id"]] = {"criado_em": _agora(), **self.docs.get(row["documento_id"], {}), **row, "org_id": org_id}

    def ler_documento(self, org_id, processo_id, documento_id):
        d = self.docs.get(documento_id)
        return dict(d) if d and d["org_id"] == org_id and d["processo_id"] == processo_id else None

    def listar_documentos(self, org_id, processo_id):
        return sorted((dict(d) for d in self.docs.values() if d["org_id"] == org_id and d["processo_id"] == processo_id and d["estado"] != "removido"),
                      key=lambda d: d["criado_em"])

    def marcar_documento(self, org_id, documento_id, estado):
        self.docs[documento_id]["estado"] = estado
        if estado == "confirmado":
            self.docs[documento_id]["confirmado_em"] = _agora()

    def registrar_acesso_documento(self, org_id, processo_id, documento_id, user_id):
        self.doc_acessos.append({"org_id": org_id, "processo_id": processo_id, "documento_id": documento_id, "user_id": user_id, "em": _agora()})

    def listar_acessos_documento(self, org_id, documento_id):
        return [dict(a) for a in self.doc_acessos if a["org_id"] == org_id and a["documento_id"] == documento_id]

    def gravar_minuta_versao(self, org_id, processo_id, versao_n, clausulas, por):
        # overwrite: a row whose event never landed (lost race) is an orphan; the stream decides which versions exist
        self.minutas[(processo_id, versao_n)] = {"org_id": org_id, "processo_id": processo_id, "versao_n": versao_n,
                                                 "clausulas": copy.deepcopy(clausulas), "redigida_por": por, "criada_em": _agora()}

    def ler_minuta_versao(self, org_id, processo_id, versao_n):
        v = self.minutas.get((processo_id, versao_n))
        return copy.deepcopy(v) if v and v["org_id"] == org_id else None

    # append-only (migration 426): an extraction / a confirmation is never updated, the next one is a new row
    def gravar_extracao(self, org_id, row):
        with self._lock:
            if not any(e["extracao_id"] == row["extracao_id"] for e in self.extracoes):
                self.extracoes.append(copy.deepcopy({**row, "org_id": org_id, "criada_em": row.get("criada_em") or _agora()}))

    def listar_extracoes(self, org_id, processo_id, documento_id=None):
        return sorted((copy.deepcopy(e) for e in self.extracoes if e["org_id"] == org_id and e["processo_id"] == processo_id
                       and (documento_id is None or e["documento_id"] == documento_id)), key=lambda e: e["criada_em"])

    def gravar_confirmacao(self, org_id, row):
        with self._lock:
            if not any(c["confirmacao_id"] == row["confirmacao_id"] for c in self.confirmacoes):
                self.confirmacoes.append(copy.deepcopy({**row, "org_id": org_id, "confirmado_em": row.get("confirmado_em") or _agora()}))

    def listar_confirmacoes(self, org_id, processo_id):
        return sorted((copy.deepcopy(c) for c in self.confirmacoes if c["org_id"] == org_id and c["processo_id"] == processo_id),
                      key=lambda c: c["confirmado_em"])

    def ler_preferencias(self, org_id, user_id):
        return list(self.prefs.get((org_id, user_id), []))

    def gravar_preferencias(self, org_id, user_id, silenciados):
        self.prefs[(org_id, user_id)] = sorted(set(silenciados))

    def registrar_envio(self, row):
        with self._lock:
            chave = (row["event_id"], row["chave"], row["destinatario_user_id"], row["canal"])
            if any((e["event_id"], e["chave"], e["destinatario_user_id"], e["canal"]) == chave for e in self.envios):
                return False
            self.envios.append({"id": str(uuid.uuid4()), "tentativas": 0, **row, "criado_em": _agora()})
            return True

    def listar_pendentes(self, limite):
        with self._lock:
            return [dict(e) for e in sorted(self.envios, key=lambda e: e["criado_em"]) if e["status"] == "pendente"][:limite]

    def reivindicar_envio(self, envio_id, tentativas):
        with self._lock:
            for e in self.envios:
                if e["id"] == envio_id and e["status"] == "pendente" and e["tentativas"] == tentativas:
                    e["tentativas"] += 1
                    return True
            return False

    def concluir_envio(self, envio_id, status):
        with self._lock:
            for e in self.envios:
                if e["id"] == envio_id:
                    e["status"] = status

    def listar_envios(self, org_id, processo_id=None):
        return [dict(e) for e in self.envios if e["org_id"] == org_id and (processo_id is None or e.get("processo_id") == processo_id)]


# --------------------------------------------------------------------------- Supabase (schema-scoped service-role client)


class SupabaseProcessoRepo:
    """PostgREST over the schema-scoped service client (bare table names, never `client.schema()` on the shared client)."""

    def __init__(self, client: Any) -> None:
        self.c = client

    def _t(self, name: str) -> Any:
        return self.c.table(name)

    def gravar_textos(self, org_id, processo_id, textos, por):
        rows = [{"id": t.id, "org_id": org_id, "processo_id": processo_id, "tipo": t.tipo, "texto": t.texto, "criado_por": por} for t in textos]
        if rows:
            self._t(TEXTOS).upsert(rows, on_conflict="id").execute()

    def ler_textos(self, org_id, ids):
        out: dict[str, str] = {}
        ids = [i for i in ids if i]
        for i in range(0, len(ids), 100):
            rows = self._t(TEXTOS).select("id,texto").eq("org_id", org_id).in_("id", ids[i:i + 100]).execute().data or []
            out.update({str(r["id"]): r["texto"] for r in rows})
        return out

    def textos_do_processo(self, org_id, processo_id, tipos):
        """`{tipo: texto}` of the case's free texts of these types (one read; a type written twice answers its last row)."""
        rows = (self._t(TEXTOS).select("tipo,texto").eq("org_id", org_id).eq("processo_id", processo_id).in_("tipo", list(tipos))
                .order("id").execute().data) or []
        return {r["tipo"]: r["texto"] for r in rows}

    def gravar_comentario(self, org_id, processo_id, row):
        self._t(COMENTARIOS).upsert({**row, "org_id": org_id, "processo_id": processo_id}, on_conflict="comentario_id").execute()

    def listar_comentarios(self, org_id, processo_id):
        return self._t(COMENTARIOS).select("*").eq("org_id", org_id).eq("processo_id", processo_id).order("criado_em").limit(500).execute().data or []

    def ler_idempotencia(self, org_id, user_id, chave):
        rows = (self._t(IDEMP).select("body_hash,status,resposta").eq("org_id", org_id).eq("user_id", user_id).eq("chave", chave)
                .gt("criado_em", _antes(24)).limit(1).execute().data or [])
        return rows[0] if rows else None

    def gravar_idempotencia(self, org_id, user_id, chave, body_hash, status, resposta):
        self._t(IDEMP).upsert({"org_id": org_id, "user_id": user_id, "chave": chave, "body_hash": body_hash, "status": status, "resposta": resposta},
                              on_conflict="org_id,user_id,chave", ignore_duplicates=True).execute()

    def purgar_idempotencia(self, horas=24):
        return len(self._t(IDEMP).delete().lt("criado_em", _antes(horas)).execute().data or [])

    def ler_permissoes(self, org_id, user_id):
        rows = self._t(PERMISSOES).select("permissao").eq("org_id", org_id).eq("user_id", user_id).execute().data or []
        return frozenset(r["permissao"] for r in rows)

    def listar_permissoes(self, org_id):
        """The org's capability rows, read ONCE per request (request-scoped memo: the next request reads again, so a grant or a revocation is
        effective on the very next call; nothing here writes the table, and a failure is never memoized)."""
        def ler() -> dict[str, frozenset[str]]:
            rows = self._t(PERMISSOES).select("user_id,permissao").eq("org_id", org_id).limit(1000).execute().data or []
            out: dict[str, set[str]] = {}
            for r in rows:
                out.setdefault(str(r["user_id"]), set()).add(r["permissao"])
            return {u: frozenset(c) for u, c in out.items()}
        return dict(memoize_for_request(("processos.permissoes", str(org_id)), ler))

    def definir_titulares(self, org_id, permissao, user_ids, por):
        """Migration 413: the holders of ONE capability become exactly `user_ids`; the state rows and their append-only events
        (`processo_permissoes_eventos`) are written in ONE transaction by the function, never one without the other."""
        n = self.c.rpc("processo_permissoes_definir", {"p_org": org_id, "p_permissao": permissao, "p_users": list(user_ids), "p_por": por}).execute().data
        return int(n or 0)

    def listar_indice(self, org_id, *, imovel_codigo=None, corretor_user_id=None, limite=200):
        q = self._t(INDICE).select("*").eq("org_id", org_id).eq("arquivado", False)       # migration 409: an archived case is in no enumeration
        if imovel_codigo is not None:
            q = q.eq("imovel_codigo", imovel_codigo)
        if corretor_user_id is not None:
            q = q.eq("corretor_user_id", corretor_user_id)
        return q.order("atualizado_em", desc=True).limit(limite).execute().data or []

    def listar_indice_abertos(self, org_id, *, teto=ABERTOS_TETO):
        """PUBLIC. Every OPEN case of the org (`terminal` false, not archived), STALEST first, at most `teto`; the flag says more existed.
        Paged with the seed pager (PostgREST caps one read at 1 000 rows silently): ceil(n/1000) trips, never one per case."""
        def pagina(a: int, b: int) -> Any:
            return (self._t(INDICE).select("*").eq("org_id", org_id).eq("arquivado", False).eq("terminal", False)
                    .order("atualizado_em").order("processo_id").range(a, b).execute().data)
        rows = list(islice(iter_paged_rows(pagina, id_key="processo_id", label=f"processo_indice abertos org_id={org_id}"), teto + 1))
        return rows[:teto], len(rows) > teto

    def orgs_com_processos_abertos(self):
        """PUBLIC (system jobs only). The orgs that have at least one open case, paged with the seed pager over the index (2 columns per row)."""
        def pagina(a: int, b: int) -> Any:
            return (self._t(INDICE).select("processo_id,org_id").eq("arquivado", False).eq("terminal", False)
                    .order("processo_id").range(a, b).execute().data)
        return sorted({str(r["org_id"]) for r in iter_paged_rows(pagina, id_key="processo_id", label="processo_indice abertos (orgs)")})

    def listar_indice_metricas(self, org_id, *, desde=None, teto=1000):
        """Every case the metrics can need, MOST RECENT FIRST, at most `teto`; the flag says more existed (the caller must say so). The open
        cases always; the closed ones only when they moved since `desde` (older closed cases have no event in any window asked for).
        Paged with the seed pager (PostgREST caps one read at 1 000 rows silently)."""
        def pagina(a: int, b: int) -> Any:
            q = self._t(INDICE).select("processo_id,org_id,imovel_codigo,corretor_user_id,terminal,criado_em,atualizado_em").eq("org_id", org_id).eq("arquivado", False)
            if desde is not None:
                q = q.or_(f"terminal.eq.false,atualizado_em.gte.{_pg_quote(desde)}")
            return q.order("atualizado_em", desc=True).order("processo_id", desc=True).range(a, b).execute().data
        rows = list(islice(iter_paged_rows(pagina, id_key="processo_id", label=f"processo_indice metricas org_id={org_id}"), teto + 1))
        return rows[:teto], len(rows) > teto

    def ids_do_participante(self, org_id, user_id):
        rows = (self._t("record_access_participantes").select("stream_id").eq("org_id", org_id).eq("user_id", user_id)
                .eq("stream_type", "processo_venda").is_("revogado_em", "null").limit(1000).execute().data or [])
        ids = [str(r["stream_id"]) for r in rows]
        arquivados = self.ids_arquivados(ids)                  # the grant table knows nothing of archiving: subtract it from the index
        return [i for i in ids if i not in arquivados]

    def processos_do_envolvido(self, org_id, tipo, envolvido_id):
        """The sales this person / company takes part in, by any role (migration 434's `processo_envolvidos`, kept inside `es_append`)."""
        out: set[str] = set()
        for coluna_tipo, coluna_id in (("tipo", "envolvido_id"), ("de_tipo", "de_id")):
            rows = (self._t("processo_envolvidos").select("processo_id").eq("org_id", org_id).eq(coluna_tipo, tipo).eq(coluna_id, envolvido_id)
                    .limit(500).execute().data or [])
            out.update(str(r["processo_id"]) for r in rows)
        return sorted(out)

    def imovel_ocupado_por(self, org_id, imovel_codigo, *, exceto):
        """The ONE indexed read behind a blocked step: who holds the property now (migration 408's partial unique index on `ocupa_imovel`)."""
        rows = (self._t(INDICE).select("processo_id").eq("org_id", org_id).eq("imovel_codigo", imovel_codigo).eq("ocupa_imovel", True)
                .neq("processo_id", exceto).limit(1).execute().data or [])
        return str(rows[0]["processo_id"]) if rows else None

    def ids_arquivados(self, ids):
        out: set[str] = set()
        ids = list(ids)
        for i in range(0, len(ids), LOTE):
            rows = self._t(INDICE).select("processo_id").eq("arquivado", True).in_("processo_id", ids[i:i + LOTE]).execute().data or []
            out.update(str(r["processo_id"]) for r in rows)
        return out

    def silenciar_pendentes(self, org_id, processo_id):
        rows = (self._t(ENVIOS).update({"status": "silenciado", "atualizado_em": _agora()}).eq("org_id", org_id).eq("processo_id", processo_id)
                .eq("status", "pendente").execute().data or [])
        return len(rows)

    def carregar_streams(self, org_id, ids):
        """Many streams in ONE RPC per `LOTE` ids (migration 404 `processo_load_many`): the same events `es_load` returns, org-checked."""
        out: dict[str, LoadedStream] = {}
        ids = list(ids)

        def lote(i: int) -> Any:
            return self.c.rpc("processo_load_many", {"p_org": org_id, "p_stream_type": STREAM_TYPE, "p_ids": ids[i:i + LOTE]}).execute().data or {}
        # The batches are independent reads: a long list costs the slowest trip, not their sum.
        for got in run_parallel(*(lambda i=i: lote(i) for i in range(0, len(ids), LOTE))) if ids else []:
            for sid, v in got.items():
                out[str(sid)] = LoadedStream(int(v["version"]), tuple(StoredEvent.from_payload(e) for e in v["events"]))
        return out

    def ler_financeiros(self, org_id, ids):
        out: dict[str, dict[str, Any]] = {}
        ids = list(ids)
        for i in range(0, len(ids), LOTE):
            rows = self._t(FIN).select("*").eq("org_id", org_id).in_("processo_id", ids[i:i + LOTE]).execute().data or []
            out.update({str(r["processo_id"]): r for r in rows})
        return out

    def ler_imoveis(self, org_id, codigos):
        out: dict[str, dict[str, Any]] = {}
        codigos = sorted(set(codigos))

        def lote(i: int) -> list[dict[str, Any]]:
            return (self._t(IMOVEIS).select(_COLUNAS_IMOVEL).eq("org_id", org_id)
                    .in_("codigo", codigos[i:i + LOTE]).execute().data or [])
        for rows in run_parallel(*(lambda i=i: lote(i) for i in range(0, len(codigos), LOTE))) if codigos else []:
            out.update({str(r["codigo"]): _imovel(r) for r in rows})
        return out

    def congelar_aliquota(self, org_id, processo_id, aliquota_bps, por):
        atual = self.ler_financeiro(org_id, processo_id)
        if atual is None:
            self._t(FIN).insert({"org_id": org_id, "processo_id": processo_id, "versao_financeiro": 0, "atualizado_por": por,
                                 "aliquota_nf_congelada_bps": aliquota_bps}).execute()
        else:
            self._t(FIN).update({"aliquota_nf_congelada_bps": aliquota_bps}).eq("org_id", org_id).eq("processo_id", processo_id).execute()

    def ler_imovel(self, org_id, codigo):
        rows = self._t(IMOVEIS).select(_COLUNAS_IMOVEL).eq("org_id", org_id).eq("codigo", codigo).limit(1).execute().data or []
        return _imovel(rows[0]) if rows else None

    def buscar_imoveis(self, org_id, q, limite):
        consulta = self._t(IMOVEIS).select(_COLUNAS_IMOVEL).eq("org_id", org_id).gt("valor_venda", 0)
        termo = q.replace("%", "").strip()
        if termo:  # a blank term lists the first properties for sale
            alvo = _pg_quote("%" + termo + "%")
            consulta = consulta.or_(f"codigo.ilike.{alvo},titulo.ilike.{alvo}")
        rows = consulta.order("codigo").limit(limite).execute().data or []
        em_negociacao = self.imoveis_em_negociacao(org_id, [str(r["codigo"]) for r in rows])
        return [{**_imovel(r), "em_negociacao": str(r["codigo"]) in em_negociacao} for r in rows]

    def imoveis_em_negociacao(self, org_id, codigos):
        """Of `codigos`, the properties with an open proposal (derived from the case index; see `negociacao_imovel`)."""
        return negociacao_imovel.codigos_em_negociacao(self.c, org_id, codigos)

    def ler_financeiro(self, org_id, processo_id):
        rows = self._t(FIN).select("*").eq("org_id", org_id).eq("processo_id", processo_id).limit(1).execute().data or []
        return rows[0] if rows else None

    def gravar_financeiro(self, org_id, processo_id, row, *, esperado, por):
        atual = self.ler_financeiro(org_id, processo_id)
        versao = atual["versao_financeiro"] if atual else 0
        if (esperado or 0) != versao:
            return None
        novo = {**row, "org_id": org_id, "processo_id": processo_id, "versao_financeiro": versao + 1, "atualizado_em": _agora(), "atualizado_por": por}
        if atual is None:
            self._t(FIN).insert(novo).execute()
        else:
            # compare-and-set on the version: a concurrent writer that got there first leaves 0 rows updated
            res = self._t(FIN).update(novo).eq("org_id", org_id).eq("processo_id", processo_id).eq("versao_financeiro", versao).execute().data or []
            if not res:
                return None
        return novo

    def listar_historico_financeiro(self, org_id, processo_id, limite):
        q = self._t(FIN_HIST).select("*").eq("org_id", org_id)
        if processo_id is not None:
            q = q.eq("processo_id", processo_id)
        return q.order("quando", desc=True).limit(limite).execute().data or []

    def registrar_historico_financeiro(self, org_id, processo_id, tipo, antes, depois, versao, quem):
        self._t(FIN_HIST).insert({"org_id": org_id, "processo_id": processo_id, "tipo": tipo, "antes": antes, "depois": depois,
                                  "versao": versao, "quem": quem}).execute()

    def ler_aliquota(self, org_id):
        rows = self._t(ALIQUOTA).select("*").eq("org_id", org_id).limit(1).execute().data or []
        return rows[0] if rows else None

    def gravar_aliquota(self, org_id, aliquota_bps, competencia, por):
        self._t(ALIQUOTA).upsert({"org_id": org_id, "aliquota_bps": aliquota_bps, "competencia": competencia, "atualizado_por": por,
                                  "atualizado_em": _agora()}, on_conflict="org_id").execute()

    def gravar_documento(self, org_id, row):
        documento_caixas.gravar_recibo(self.c, DOCS, org_id, row)

    def ler_documento(self, org_id, processo_id, documento_id):
        rows = self._t(DOCS).select("*").eq("org_id", org_id).eq("processo_id", processo_id).eq("documento_id", documento_id).limit(1).execute().data or []
        return rows[0] if rows else None

    def listar_documentos(self, org_id, processo_id):
        return (self._t(DOCS).select("*").eq("org_id", org_id).eq("processo_id", processo_id).neq("estado", "removido")
                .order("criado_em").limit(500).execute().data or [])

    def marcar_documento(self, org_id, documento_id, estado):
        patch: dict[str, Any] = {"estado": estado}
        if estado == "confirmado":
            patch["confirmado_em"] = _agora()
        self._t(DOCS).update(patch).eq("org_id", org_id).eq("documento_id", documento_id).execute()

    def registrar_acesso_documento(self, org_id, processo_id, documento_id, user_id):
        self._t(DOC_ACESSOS).insert({"org_id": org_id, "processo_id": processo_id, "documento_id": documento_id, "user_id": user_id}).execute()

    def listar_acessos_documento(self, org_id, documento_id):
        return self._t(DOC_ACESSOS).select("*").eq("org_id", org_id).eq("documento_id", documento_id).order("em", desc=True).limit(200).execute().data or []

    def gravar_minuta_versao(self, org_id, processo_id, versao_n, clausulas, por):
        self._t(MINUTAS).upsert({"org_id": org_id, "processo_id": processo_id, "versao_n": versao_n, "clausulas": clausulas, "redigida_por": por},
                                on_conflict="processo_id,versao_n").execute()

    def ler_minuta_versao(self, org_id, processo_id, versao_n):
        rows = (self._t(MINUTAS).select("*").eq("org_id", org_id).eq("processo_id", processo_id).eq("versao_n", versao_n).limit(1).execute().data or [])
        return rows[0] if rows else None

    def gravar_extracao(self, org_id, row):
        self._t(EXTRACOES).upsert({**row, "org_id": org_id}, on_conflict="extracao_id", ignore_duplicates=True).execute()

    def listar_extracoes(self, org_id, processo_id, documento_id=None):
        q = self._t(EXTRACOES).select("*").eq("org_id", org_id).eq("processo_id", processo_id)
        if documento_id is not None:
            q = q.eq("documento_id", documento_id)
        return q.order("criada_em").limit(500).execute().data or []

    def gravar_confirmacao(self, org_id, row):
        self._t(CONFIRMADOS).upsert({**row, "org_id": org_id}, on_conflict="confirmacao_id", ignore_duplicates=True).execute()

    def listar_confirmacoes(self, org_id, processo_id):
        return (self._t(CONFIRMADOS).select("*").eq("org_id", org_id).eq("processo_id", processo_id)
                .order("confirmado_em").limit(500).execute().data or [])

    def ler_preferencias(self, org_id, user_id):
        rows = self._t(PREFS).select("silenciados").eq("org_id", org_id).eq("user_id", user_id).limit(1).execute().data or []
        return list(rows[0]["silenciados"]) if rows else []

    def gravar_preferencias(self, org_id, user_id, silenciados):
        self._t(PREFS).upsert({"org_id": org_id, "user_id": user_id, "silenciados": sorted(set(silenciados)), "atualizado_em": _agora()},
                              on_conflict="org_id,user_id").execute()

    def registrar_envio(self, row):
        res = self._t(ENVIOS).upsert(row, on_conflict="event_id,chave,destinatario_user_id,canal", ignore_duplicates=True).execute().data or []
        return bool(res)

    def listar_pendentes(self, limite):
        return (self._t(ENVIOS).select("*").eq("status", "pendente").lt("tentativas", 3).order("criado_em").limit(limite).execute().data or [])

    def reivindicar_envio(self, envio_id, tentativas):
        res = (self._t(ENVIOS).update({"tentativas": tentativas + 1, "atualizado_em": _agora()}).eq("id", envio_id).eq("status", "pendente")
               .eq("tentativas", tentativas).execute().data or [])
        return bool(res)

    def concluir_envio(self, envio_id, status):
        self._t(ENVIOS).update({"status": status, "atualizado_em": _agora()}).eq("id", envio_id).execute()

    def listar_envios(self, org_id, processo_id=None):
        q = self._t(ENVIOS).select("*").eq("org_id", org_id)
        if processo_id is not None:
            q = q.eq("processo_id", processo_id)
        return q.order("criado_em", desc=True).limit(500).execute().data or []


def _imovel(r: dict[str, Any]) -> dict[str, Any]:
    valor = r.get("valor_venda")
    return {"codigo": r["codigo"], "titulo": r.get("titulo"), "bairro": r.get("bairro"),
            "parceira": {"id": str(r["parceira_id"]), "nome": r.get("parceira_nome")} if r.get("parceira_id") else None,
            "valor_tabela_centavos": int(round(float(valor) * 100)) if valor is not None else None,
            "corretor_principal": ({"nome": (r.get("corretores") or [{}])[0].get("nome")} if r.get("corretores") else None)}
