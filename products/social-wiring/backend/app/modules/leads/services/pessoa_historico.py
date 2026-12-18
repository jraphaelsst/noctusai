"""One person's history card (owner 2026-12-16): their leads (intention + stage + date), their atendimentos and their negociações, each
negociação with the person's ROLE in it (decided per sale) — the minimum display on the person page; a row opens the full sale.

Where the roles come from (read-only, nothing written):

* comprador — the sale was born from one of the person's pre-sale cases (`proposta_registrada.caso_id` in `pre_venda_casos` of the
  person), or a party link puts them on the buyer side;
* vendedor — a party link puts them on the seller side, or they are a current owner (`imovel_proprietarios`) of the sale's imóvel
  (counts even with no party link);
* every other role (cônjuge IN THAT SALE, procurador, representante legal, anuente, interveniente, and the comprador / vendedor
  links) comes from the sale's ONE participant fold, `processos.envolvidos` (retrofit 2026-12-16: no second reading of the facts
  here). The facts may be ABSENT (older sales): the fold reads whatever is there and never requires them.

The sale's stage is the processos domain's own `etapa_exibida` over the folded stream (the same label the board shows).
`FontesHistorico` is the port: `SupabaseFontesHistorico` reads PostgREST, `FakeFontesHistorico` serves synthetic rows and events.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Optional, Protocol, Sequence

from noctusai_lib.domain.event_store import StoredEvent

from app.modules.leads.services import lead_funil as lf

from app.modules.processos import envolvidos as envolvidos_mod

STREAM_PROCESSO = "processo_venda"
PARTE_VINCULADA, PARTE_CORRIGIDA = envolvidos_mod.PARTE_VINCULADA, envolvidos_mod.PARTE_CORRIGIDA
LADOS = envolvidos_mod.LADOS
PAPEIS = envolvidos_mod.PAPEIS
# the event fields that can name a person in a participant fact (the fake's filter; SQL reads the projection)
_CAMPOS_DE_PESSOA = ("cliente_id", "novo_cliente_id", "id", "novo_id")
LIMITE = 100


class FontesHistorico(Protocol):
    def leads(self, org_id: str, cliente_id: str) -> list[dict[str, Any]]: ...
    def atendimentos(self, org_id: str, cliente_id: str) -> list[dict[str, Any]]: ...
    def casos(self, org_id: str, cliente_id: str) -> list[str]: ...
    def processos_dos_casos(self, org_id: str, caso_ids: Sequence[str]) -> set[str]: ...
    def processos_com_vinculo(self, org_id: str, cliente_id: str) -> set[str]: ...
    def imoveis_do_proprietario(self, org_id: str, cliente_id: str) -> list[str]: ...
    def processos_dos_imoveis(self, org_id: str, codigos: Sequence[str]) -> set[str]: ...
    def eventos(self, org_id: str, processo_ids: Sequence[str]) -> dict[str, list[StoredEvent]]: ...


def papeis_da_pessoa(envolvidos: Iterable[dict[str, Any]], cliente_id: str) -> set[str]:
    """Every role the person has in a sale, read off the sale's folded participants (`Processo.envolvidos`)."""
    return {e["papel"] for e in envolvidos if e["tipo"] == "pessoa" and e["id"] == str(cliente_id)}


def lados_vinculados(eventos: Iterable[StoredEvent], cliente_id: str) -> set[str]:
    """The sides a person is linked to, after every correction (the one fold, `processos.envolvidos`). No such fact = no side."""
    envs: list[dict[str, Any]] = []
    for e in eventos:
        envolvidos_mod.aplicar(envs, e.event_type, e.data or {}, e.occurred_at, None)
    return papeis_da_pessoa(envs, cliente_id) & set(LADOS)


def _negociacao(org_id: str, processo_id: str, eventos: list[StoredEvent], *, cliente_id: str, casos: set[str],
                imoveis: set[str]) -> Optional[dict[str, Any]]:
    from app.modules.processos import domain as proc

    p = proc.fold(org_id, processo_id, eventos)
    papeis = papeis_da_pessoa(p.envolvidos, cliente_id)
    if p.caso_id and str(p.caso_id) in casos:
        papeis.add("comprador")
    if p.imovel_codigo and p.imovel_codigo in imoveis:
        papeis.add("vendedor")
    if not papeis:
        return None
    etapa = proc.etapa_exibida(p)
    return {
        "processo_id": processo_id,
        "papeis": [papel for papel in PAPEIS if papel in papeis],
        "imovel_codigo": p.imovel_codigo,
        "etapa": etapa["rotulo"],
        "estado": p.estado,
        "data": p.atualizado_em or p.criado_em,
    }


def montar(fontes: FontesHistorico, org_id: str, cliente_id: str) -> dict[str, Any]:
    org_id, cliente_id = str(org_id), str(cliente_id)
    leads = []
    for r in fontes.leads(org_id, cliente_id):
        intencao, estagio = lf.separar(r.get("funil"))
        leads.append({
            "lead_id": r["id"], "intencao": intencao, "estagio": estagio, "rotulo_estagio": lf.ROTULOS.get(estagio, estagio),
            "origem": r.get("origem"), "imovel_codigo": r.get("codigo_imovel"), "data": r.get("data_entrada") or r.get("created_at"),
        })
    atendimentos = [
        {"atendimento_id": a["atendimento_id"], "titulo": a.get("titulo"), "etapa": a.get("etapa_label"), "status": a.get("status"),
         "imovel_codigo": a.get("imovel_codigo"), "lado": a.get("lado")}
        for a in fontes.atendimentos(org_id, cliente_id)
    ]
    casos = set(fontes.casos(org_id, cliente_id))
    imoveis = set(fontes.imoveis_do_proprietario(org_id, cliente_id))
    ids = (fontes.processos_dos_casos(org_id, sorted(casos)) if casos else set()) | fontes.processos_com_vinculo(org_id, cliente_id)
    if imoveis:
        ids |= fontes.processos_dos_imoveis(org_id, sorted(imoveis))
    negociacoes = []
    for pid, eventos in fontes.eventos(org_id, sorted(ids)).items():
        n = _negociacao(org_id, pid, list(eventos), cliente_id=cliente_id, casos=casos, imoveis=imoveis)
        if n:
            negociacoes.append(n)
    negociacoes.sort(key=lambda n: n.get("data") or "", reverse=True)
    return {"cliente_id": cliente_id, "leads": leads, "atendimentos": atendimentos, "negociacoes": negociacoes}


# --------------------------------------------------------------------------- adapters


def _rows(q: Any) -> list[dict[str, Any]]:
    return list(q.execute().data or [])


class SupabaseFontesHistorico:
    """PostgREST reads over the product schema (service role, org-scoped by every filter)."""

    def __init__(self, client: Any) -> None:
        self.c = client

    def leads(self, org_id, cliente_id):
        rows = _rows(self.c.table("leads").select("id,data_entrada,created_at,funil,codigo_imovel,origem_id")
                     .eq("org_id", org_id).eq("cliente_id", cliente_id).order("created_at", desc=True).limit(LIMITE))
        origens = {r["origem_id"] for r in rows if r.get("origem_id")}
        rotulos = ({o["id"]: o.get("label") for o in _rows(self.c.table("lead_sources").select("id,label").eq("org_id", org_id)
                                                           .in_("id", sorted(origens)))} if origens else {})
        return [{**r, "origem": rotulos.get(r.get("origem_id"))} for r in rows]

    def atendimentos(self, org_id, cliente_id):
        from uuid import UUID

        from app.services import clientes_service

        return clientes_service.negociacoes_do_cliente(self.c, UUID(org_id), UUID(cliente_id))

    def casos(self, org_id, cliente_id):
        return [r["caso_id"] for r in _rows(self.c.table("pre_venda_casos").select("caso_id").eq("org_id", org_id).eq("cliente_id", cliente_id))]

    def _eventos_ids(self, org_id: str, event_types: Sequence[str], campo: str, valores: Sequence[str]) -> set[str]:
        if not valores:
            return set()
        q = (self.c.table("es_events").select("stream_id").eq("org_id", org_id).eq("stream_type", STREAM_PROCESSO)
             .in_("event_type", list(event_types)).in_(f"data->>{campo}", list(valores)))
        return {str(r["stream_id"]) for r in _rows(q)}

    def processos_dos_casos(self, org_id, caso_ids):
        return self._eventos_ids(org_id, ("proposta_registrada",), "caso_id", caso_ids)

    def processos_com_vinculo(self, org_id, cliente_id):
        """The sales where the person is (or was) a participant: the legacy party-link facts, plus the participant projection
        (`processo_envolvidos`, migration 434) for every other role."""
        tipos = (PARTE_VINCULADA, PARTE_CORRIGIDA)
        ids = self._eventos_ids(org_id, tipos, "cliente_id", [cliente_id]) | self._eventos_ids(org_id, tipos, "novo_cliente_id", [cliente_id])
        return ids | {str(r["processo_id"]) for r in _rows(self.c.table("processo_envolvidos").select("processo_id").eq("org_id", org_id)
                                                             .eq("tipo", "pessoa").eq("envolvido_id", cliente_id).limit(LIMITE))}

    def imoveis_do_proprietario(self, org_id, cliente_id):
        return sorted({r["codigo"] for r in _rows(self.c.table("imovel_proprietarios").select("codigo").eq("org_id", org_id)
                                                   .eq("cliente_id", cliente_id).is_("deleted_at", "null"))})

    def processos_dos_imoveis(self, org_id, codigos):
        return {str(r["processo_id"]) for r in _rows(self.c.table("processo_indice").select("processo_id").eq("org_id", org_id)
                                                     .in_("imovel_codigo", list(codigos)).limit(LIMITE))}

    def eventos(self, org_id, processo_ids):
        if not processo_ids:
            return {}
        from app.modules.processos.repo import SupabaseProcessoRepo

        return {pid: list(s.events) for pid, s in SupabaseProcessoRepo(self.c).carregar_streams(org_id, list(processo_ids)).items()}


@dataclass
class FakeFontesHistorico:
    """Synthetic rows and events for tests: same answers the SQL gives for the same data."""

    leads_rows: list[dict[str, Any]] = field(default_factory=list)
    atendimentos_rows: list[dict[str, Any]] = field(default_factory=list)
    casos_rows: list[dict[str, Any]] = field(default_factory=list)          # {org_id, caso_id, cliente_id}
    proprietarios_rows: list[dict[str, Any]] = field(default_factory=list)  # {org_id, codigo, cliente_id}
    eventos_rows: list[StoredEvent] = field(default_factory=list)

    def leads(self, org_id, cliente_id):
        return [r for r in self.leads_rows if r["org_id"] == org_id and r.get("cliente_id") == cliente_id]

    def atendimentos(self, org_id, cliente_id):
        return [r for r in self.atendimentos_rows if r["org_id"] == org_id and r.get("cliente_id") == cliente_id]

    def casos(self, org_id, cliente_id):
        return [r["caso_id"] for r in self.casos_rows if r["org_id"] == org_id and r["cliente_id"] == cliente_id]

    def _streams(self, org_id: str, tipos: Sequence[str], pred: Any) -> set[str]:
        return {e.stream_id for e in self.eventos_rows
                if e.org_id == org_id and e.stream_type == STREAM_PROCESSO and e.event_type in tipos and pred(e.data or {})}

    def processos_dos_casos(self, org_id, caso_ids):
        return self._streams(org_id, ("proposta_registrada",), lambda d: d.get("caso_id") in set(caso_ids))

    def processos_com_vinculo(self, org_id, cliente_id):
        return self._streams(org_id, envolvidos_mod.EVENTOS, lambda d: cliente_id in tuple(d.get(c) for c in _CAMPOS_DE_PESSOA))

    def imoveis_do_proprietario(self, org_id, cliente_id):
        return sorted({r["codigo"] for r in self.proprietarios_rows if r["org_id"] == org_id and r["cliente_id"] == cliente_id})

    def processos_dos_imoveis(self, org_id, codigos):
        return self._streams(org_id, ("proposta_registrada", "imovel_vinculado"), lambda d: d.get("imovel_codigo") in set(codigos))

    def eventos(self, org_id, processo_ids):
        out: dict[str, list[StoredEvent]] = {}
        for e in sorted(self.eventos_rows, key=lambda e: (e.stream_id, e.version)):
            if e.org_id == org_id and e.stream_id in set(processo_ids):
                out.setdefault(e.stream_id, []).append(e)
        return out


__all__ = ["FakeFontesHistorico", "FontesHistorico", "SupabaseFontesHistorico", "lados_vinculados", "montar", "papeis_da_pessoa"]
