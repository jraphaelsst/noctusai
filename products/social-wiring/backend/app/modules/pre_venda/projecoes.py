"""Python twins of the SQL sync projections `pre_venda_casos_apply` / `pre_venda_leads_apply` (migration 407). The Fake event store runs THESE; the
real one runs the SQL; `tests/modules/pre_venda/test_cenario_replay.py` records one journey and `mcp/noctusai/tests/test_sw_pre_venda_on_replay.py`
replays it on real Postgres (reference = these functions). Lists read the projection; a command decides on the folded stream.
"""
from __future__ import annotations

from typing import Any, MutableMapping, Sequence

from noctusai_lib.domain.event_store import StoredEvent

from . import catalogo as cat


def _unico_aberto(table: MutableMapping[Any, Any], row: dict[str, Any]) -> None:
    """The partial unique index `(org_id, cliente_id) WHERE NOT terminal`: a violation refuses the append."""
    if row["terminal"] or not row.get("cliente_id"):
        return
    for other in table.values():
        if other is not row and other["org_id"] == row["org_id"] and other.get("cliente_id") == row["cliente_id"] and not other["terminal"]:
            raise ValueError("uq_pre_venda_casos_aberto_por_pessoa")


def _muda(r: dict[str, Any], situacao: str, volta_em: Any, em: str) -> None:
    if r["situacao"] != situacao:
        r["situacao_desde"] = em
    r["situacao"], r["volta_em"] = situacao, volta_em
    r["passo_livre_id"] = None                                  # a standard step completed: back to the standard wording


def apply_casos(events: Sequence[StoredEvent], table: MutableMapping[Any, Any]) -> None:
    for e in events:
        d, t, em = e.data, e.event_type, e.occurred_at
        if t == "lead_recebido":
            row = {"org_id": e.org_id, "caso_id": e.stream_id, "cliente_id": d.get("cliente_id"), "situacao": d.get("situacao_inicial") or "novo",
                   "corretor_id": d.get("corretor_id"), "fonte": d.get("fonte"), "imovel_codigo": d.get("imovel_codigo"),
                   "entrou_em": d.get("entrou_em") or em, "topo_em": d.get("entrou_em") or em, "situacao_desde": em, "volta_em": d.get("volta_em"),
                   "passo_livre_id": None, "credito_aprovado_origem": None, "visitas": 0, "sem_resposta_n": 0, "respondeu_n": 0, "reentradas": 0, "terminal": False, "encerramento": None, "motivo_chave": None,
                   "caso_anterior_id": d.get("caso_anterior_id"), "versao": e.version, "atualizado_em": em}
            table.setdefault(e.stream_id, row)
            _unico_aberto(table, table[e.stream_id])
            continue
        r = table.get(e.stream_id)
        if r is None:
            continue
        r["versao"], r["atualizado_em"] = max(r["versao"], e.version), em
        if t == "reentrada_registrada":
            r["reentradas"] += 1
            r["topo_em"] = em
        elif t == "corretor_designado":
            r["corretor_id"] = d["corretor_id"]
            if d.get("volta_em"):
                _muda(r, "com_corretor", d["volta_em"], em)
        elif t == "visita_marcada":
            _muda(r, "visita_marcada", d["volta_em"], em)
        elif t == "visita_feita":
            r["visitas"] += 1
            _muda(r, "visitou", d["volta_em"], em)
        elif t == "visita_nao_aconteceu":
            _muda(r, "com_corretor", d["volta_em"], em)
        elif t == "conversa_continuada":
            _muda(r, "conversando", d["volta_em"], em)
        elif t == "credito_pedido":
            _muda(r, "credito", d["volta_em"], em)
        elif t == "credito_aprovado":
            r["credito_aprovado_origem"] = d["origem"]
            if d.get("volta_em"):
                r["volta_em"], r["passo_livre_id"] = d["volta_em"], None
        elif t == "credito_recusado":
            if d.get("proximo") == "tentar_de_novo":
                r["volta_em"], r["passo_livre_id"] = d["volta_em"], None
            elif d.get("proximo") == "pagar_a_vista":
                _muda(r, "visitou", d["volta_em"], em)
        elif t == "cliente_sem_resposta":
            r["sem_resposta_n"] += 1
            _muda(r, "sem_resposta", d["volta_em"], em)
        elif t == "cliente_respondeu":
            r["respondeu_n"] += 1
            _muda(r, "com_corretor", d["volta_em"], em)
        elif t == "adiado":
            r["volta_em"], r["passo_livre_id"] = d["volta_em"], None
        elif t == "retorno_remarcado":
            r["volta_em"] = d["volta_em"]
        elif t == "proximo_passo_escrito":
            r["passo_livre_id"] = d.get("passo_id")
        elif t == "proximo_passo_limpo":
            r["passo_livre_id"] = None
        elif t == "situacao_conferida":
            if d["situacao"] == "visitou":
                r["visitas"] += 1
            if d.get("corretor_id"):
                r["corretor_id"] = d["corretor_id"]
            _muda(r, d["situacao"], d.get("volta_em"), em)
        elif t == "caso_encerrado":
            r.update(terminal=True, encerramento="descartado", motivo_chave=d.get("motivo_chave"))
            _muda(r, "encerrado", None, em)
        elif t == "caso_reaberto":
            r.update(terminal=False, encerramento=None, motivo_chave=None)
            _muda(r, d["situacao"], d.get("volta_em"), em)
            _unico_aberto(table, r)
        elif t == "proposta_vinculada":
            _muda(r, "proposta", None, em)
        elif t == "cliente_unificado":
            r["cliente_id"] = d.get("para_cliente_id") or r["cliente_id"]
            if d.get("encerrar"):
                r.update(terminal=True, encerramento="unificado")
                _muda(r, "encerrado", None, em)
            _unico_aberto(table, r)
        elif t == "pessoa_removida":
            r.update(terminal=True, encerramento="pessoa_removida")
            _muda(r, "encerrado", None, em)


def apply_leads(events: Sequence[StoredEvent], table: MutableMapping[Any, Any]) -> None:
    for e in events:
        if e.event_type in ("lead_recebido", "reentrada_registrada") and e.data.get("lead_id"):
            table.setdefault((e.org_id, e.data["lead_id"]), {"org_id": e.org_id, "lead_id": e.data["lead_id"], "caso_id": e.stream_id, "criado_em": e.occurred_at})


def registrar_projecoes_fake(store: Any) -> None:
    """Fake store only: the same two sync projections migration 407 registers on the real one. `record_access` is NOT touched."""
    for tabela, nome, handler in ((cat.TABELA_CASOS, cat.PROJECAO_CASOS, apply_casos), (cat.TABELA_LEADS, cat.PROJECAO_LEADS, apply_leads)):
        store.create_table(tabela)
        err = store.register_projection(nome, handler=handler, target=tabela, stream_types=(cat.STREAM,), mode="sync")
        if err:
            raise RuntimeError(f"{nome} projection refused: {err}")
