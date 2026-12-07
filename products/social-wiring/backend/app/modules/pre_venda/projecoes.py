"""Python twins of the SQL sync projections `pre_venda_casos_apply` / `pre_venda_leads_apply` (migration 407). The Fake event store runs THESE; the
real one runs the SQL; `tests/modules/pre_venda/test_projecao_gemea.py` feeds both the same events (reference = these functions).
Lists read the projection; a command decides on the folded stream.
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


def apply_casos(events: Sequence[StoredEvent], table: MutableMapping[Any, Any]) -> None:
    for e in events:
        d, t, em = e.data, e.event_type, e.occurred_at
        if t == "lead_recebido":
            row = {"org_id": e.org_id, "caso_id": e.stream_id, "cliente_id": d.get("cliente_id"), "etapa": "novo", "com_quem": "primeiro_contato",
                   "corretor_user_id": None, "fonte": d.get("fonte"), "imovel_codigo": d.get("imovel_codigo"), "entrou_em": d.get("entrou_em") or em,
                   "topo_em": d.get("entrou_em") or em, "etapa_desde": em, "posse_desde": em, "primeiro_contato_em": None, "tipo_contato": None,
                   "temperatura": None, "reentradas": 0, "cobranca_desde": None, "descarte_pendente": False, "retorno_em": None, "terminal": False,
                   "encerramento": None, "caso_anterior_id": d.get("caso_anterior_id"), "versao": e.version, "atualizado_em": em}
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
        elif t == "contato_registrado":
            r["primeiro_contato_em"] = r["primeiro_contato_em"] or em
            r["cobranca_desde"] = None
            if d.get("resultado") == "respondeu" and r["etapa"] == "novo":
                r["etapa"], r["etapa_desde"] = "em_conversa", em
        elif t == "etapa_definida":
            r["etapa"], r["etapa_desde"], r["retorno_em"] = d["para"], em, d.get("retorno_em")
        elif t == "encaminhado_ao_coordenador":
            r["com_quem"], r["posse_desde"] = "coordenacao", em
            r["temperatura"] = d.get("temperatura") or r["temperatura"]
        elif t == "devolvido_ao_primeiro_contato":
            r["com_quem"], r["posse_desde"] = "primeiro_contato", em
        elif t == "corretor_designado":
            r["com_quem"], r["corretor_user_id"], r["posse_desde"], r["cobranca_desde"] = "corretor_pendente", d["user_id"], em, None
        elif t == "corretor_aceitou":
            r["com_quem"], r["posse_desde"] = "corretor", em
        elif t in ("corretor_recusou", "lead_devolvido"):
            r["com_quem"], r["corretor_user_id"], r["posse_desde"] = "coordenacao", None, em
        elif t == "visita_agendada":
            r["etapa"], r["etapa_desde"] = "visitas", em
        elif t == "descarte_sugerido":
            r["descarte_pendente"] = True
        elif t == "descarte_recusado":
            r["descarte_pendente"] = False
        elif t == "descarte_confirmado":
            r.update(terminal=True, encerramento=d.get("desfecho", "descartado"), etapa="descartado", etapa_desde=em, descarte_pendente=False)
        elif t == "caso_reaberto":
            r.update(terminal=False, encerramento=None, etapa="em_conversa", etapa_desde=em, com_quem="coordenacao", posse_desde=em)
            _unico_aberto(table, r)
        elif t == "proposta_vinculada":
            r["etapa"], r["etapa_desde"] = "proposta", em
        elif t == "proposta_desfeita":
            if r["etapa"] == "proposta" and d.get("ultimo"):
                r["etapa"], r["etapa_desde"] = "visitas", em
        elif t == "contato_classificado":
            r["tipo_contato"] = d["para"]
        elif t == "cliente_cobrou_retorno":
            r["cobranca_desde"] = em
        elif t == "cliente_unificado":
            r["cliente_id"] = d.get("para_cliente_id") or r["cliente_id"]
            if d.get("encerrar"):
                r.update(terminal=True, encerramento="unificado")
            _unico_aberto(table, r)
        elif t == "pessoa_removida":
            r.update(terminal=True, encerramento="pessoa_removida")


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
