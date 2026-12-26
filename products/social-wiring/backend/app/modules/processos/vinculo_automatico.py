"""The links a sale makes BY ITSELF (owner 2026-12-26: "os links devem ser feitos ... tudo linkado à negociação, que tem os links com as pessoas e
imóveis envolvidos"): the card_hub atendimento of the negotiation, and the people who sign on each side.

Two rules, both pure here; the service records them as facts in the same append as the command that made them possible, and a sweep
(`vincular_pendentes`, a seed-scheduler job) records them for the open sales nobody touched since (the sales born before the rule).

1. **Which atendimento** (`escolher_atendimento`): the ONE open atendimento of the sale's lead about its property. When the lead has no open
   atendimento at all (or the sale has no lead: the older sales), the ONE open atendimento about the property. Zero or several: nothing, the
   team picks (`GET /{pid}/atendimentos`). A lead whose person has open atendimentos, none about this property, is not given another
   person's card: its buyer is someone the card hub knows, and that card is not this one.
2. **Who signs** (`eventos_das_partes`): once the sale is linked, each side with nobody on it (and never decided by the team) takes the card's
   signing people of that side (`parte_vinculada_ao_lead{como: automatico}`), when what the sale knows of that side (the confirmed data, the
   buyer typed on the proposal) points at one of them: CPF first, then the exact name (case, accents and spaces ignored). The sale knows
   nothing of the side: the card is the record, its people are linked. Knows something that matches nobody, or a name two people share:
   nothing is linked (two people are never glued into one), the reason is logged by code and counted by the sweep.

Facts carry ids and enums only (LGPD). Nothing here is recomputed on a read: a link exists only as an event.
"""
from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Optional, Sequence

from noctusai_lib.domain.event_store import NewEvent
from noctusai_lib.primitives.accents import fold_accents

from . import domain
from .atendimentos import Atendimento, PessoaDoCard, escolher_automatico

logger = logging.getLogger(__name__)

LADOS = ("comprador", "vendedor")
COMO = "automatico"
#: open sales one sweep pass looks at per org (the index is read stalest first)
TETO_POR_ORG = 200


def _digitos(v: Any) -> str:
    return re.sub(r"\D", "", str(v or ""))


def _dobrado(v: Any) -> str:
    return " ".join(fold_accents(str(v or "")).casefold().split())


@dataclass(frozen=True)
class Identidade:
    """What the sale itself knows of one side's person: a CPF and/or a name (never stored, only compared)."""

    cpf: Optional[str] = None
    nome: Optional[str] = None


def escolher_atendimento(do_lead: Sequence[Atendimento], do_imovel: Callable[[], Sequence[Atendimento]], codigo: Optional[str]) -> Optional[Atendimento]:
    """Rule 1. `do_imovel` is only called when the lead has no open atendimento."""
    abertos = [a for a in do_lead if a.aberto]
    if abertos:
        return escolher_automatico(abertos, codigo)
    return escolher_automatico(do_imovel(), codigo)


def quem_assina(identidade: Optional[Identidade], do_card: Sequence[PessoaDoCard]) -> tuple[list[PessoaDoCard], Optional[str]]:
    """Rule 2 for one side: `(people to link, reason when nobody)`. Reasons: `sem_correspondencia` | `nome_ambiguo`."""
    if not do_card:
        return [], None
    cpf = _digitos(identidade.cpf) if identidade else ""
    cpf = cpf if len(cpf) == 11 else ""
    nome = _dobrado(identidade.nome) if identidade else ""
    if not cpf and not nome:
        return list(do_card), None
    if cpf and any(_digitos(p.cpf) == cpf for p in do_card):
        return list(do_card), None
    sem_outro_cpf = [p for p in do_card if not (cpf and _digitos(p.cpf))]      # two different CPFs are two people, whatever the names say
    if nome:
        iguais = [p for p in sem_outro_cpf if nome in (_dobrado(p.nome), _dobrado(p.nome_cadastro))]
        if len(iguais) == 1:
            return list(do_card), None
        if len(iguais) > 1:
            return [], "nome_ambiguo"
    return [], "sem_correspondencia"


def _lados_decididos(p: domain.Processo) -> set[str]:
    """The sides somebody already put a person on (or took one off): from then on only the team changes them."""
    out = {e.data.get("lado") for e in p.eventos if e.tipo in domain.EVENTOS_DA_PARTE}
    return out | {e["papel"] for e in p.envolvidos if e["papel"] in LADOS}


def eventos_das_partes(p: domain.Processo, do_card: Mapping[str, Sequence[PessoaDoCard]], identidades: Mapping[str, Identidade],
                       pessoas_sw: Optional[Callable[[list[str]], Mapping[str, Any]]] = None) -> tuple[list[tuple[str, dict[str, Any]]], dict[str, str]]:
    """Rule 2 for both sides: the `parte_vinculada_ao_lead` facts, and `{lado: reason}` for each side left as it was."""
    from .leads_das_partes import MAX_POR_LADO

    decididos, eventos, motivos = _lados_decididos(p), [], {}
    usados = {e["id"] for e in p.envolvidos}
    for lado in LADOS:
        if lado in decididos or not do_card.get(lado):
            continue
        escolhidos, motivo = quem_assina(identidades.get(lado), do_card[lado])
        if motivo:
            motivos[lado] = motivo
            continue
        ids = [x.cliente_id for x in escolhidos if x.cliente_id not in usados][:MAX_POR_LADO]
        achados = pessoas_sw(ids) if (pessoas_sw is not None and ids) else None
        for cid in ids:
            pessoa = achados.get(cid) if achados is not None else None
            if achados is not None and (pessoa is None or getattr(pessoa, "unificado_para", None)):
                motivos[lado] = "pessoa_fora_da_org" if pessoa is None else "pessoa_unificada"
                continue
            usados.add(cid)
            eventos.append((domain.PARTE_VINCULADA, {"lado": lado, "cliente_id": cid, "lead_id": getattr(pessoa, "lead_id", None), "como": COMO}))
    return eventos, motivos


def repetidos(refeito: domain.Processo) -> list[tuple[str, dict[str, Any]]]:
    """The automatic links a previous attempt of the SAME create wrote (its answer was lost): repeated as they were."""
    v = refeito.atendimento
    if not v:
        return []
    return [domain.evento_do_vinculo(domain.ATENDIMENTO_VINCULADO, v["atendimento_id"], v["contrato_id"], v["como"], None),
            *[(domain.PARTE_VINCULADA, {"lado": e["papel"], "cliente_id": e["id"], "lead_id": e.get("lead_id"), "como": COMO})
              for e in refeito.envolvidos if e.get("como") == COMO and e["papel"] in LADOS and e["tipo"] == "pessoa"]]


def vincular_pendentes(servico: Any, org_ids: Optional[Iterable[str]] = None) -> dict[str, int]:
    """The sweep: every OPEN sale of these orgs (default: every org with one) that has no atendimento decided gets rule 1 (and rule 2 when it
    links); a linked sale with an undecided side gets rule 2. One append per sale, version-checked, event ids derived from the sale and its
    version (a repeated pass writes nothing twice). Never raises on one sale: it is counted and logged."""
    tally = {"vendas": 0, "atendimentos": 0, "partes": 0, "sem_mudanca": 0, "falhas": 0}
    if servico.atendimentos is None:
        return tally
    for org in (list(org_ids) if org_ids is not None else servico.repo.orgs_com_processos_abertos()):
        try:
            linhas, _ = servico.repo.listar_indice_abertos(org, teto=TETO_POR_ORG)
            vendas = servico.carregar_varios(org, [r["processo_id"] for r in linhas])
        except Exception:  # noqa: BLE001 -- one org's read failing never stops the others; the next pass tries again
            logger.exception("processos: automatic links not looked at (org %s)", org)
            tally["falhas"] += 1
            continue
        for p in vendas:
            if not p.existe or p.arquivado or p.terminal:
                continue
            tally["vendas"] += 1
            try:
                eventos = servico.vinculos_automaticos(p)
                if not eventos:
                    tally["sem_mudanca"] += 1
                    continue
                novos = [NewEvent(t, d, event_id=str(uuid.uuid5(uuid.UUID(p.id), f"automatico:v{p.versao}:{i}")),
                                  metadata={"actor_kind": "system", "correlation_id": str(uuid.uuid5(uuid.UUID(p.id), f"automatico:v{p.versao}"))})
                         for i, (t, d) in enumerate(eventos)]
                out = servico.store.append(org, domain_stream(), p.id, novos, expected_version=p.versao)
                if out.status not in ("ok", "replayed"):
                    logger.warning("processos: automatic links of processo %s not recorded (org %s): %s", p.id, org, out.status)
                    tally["falhas"] += 1
                    continue
                tally["atendimentos"] += sum(1 for t, _ in eventos if t == domain.ATENDIMENTO_VINCULADO)
                tally["partes"] += sum(1 for t, _ in eventos if t == domain.PARTE_VINCULADA)
                servico.guardar_nas_caixas(org, p.id, None, movido=True)          # an owner may be known now
            except Exception:  # noqa: BLE001 -- same: logged, the next pass tries again
                logger.exception("processos: automatic links of processo %s failed (org %s)", p.id, org)
                tally["falhas"] += 1
    return tally


def domain_stream() -> str:
    from .service import STREAM

    return STREAM


__all__ = ["COMO", "Identidade", "escolher_atendimento", "eventos_das_partes", "quem_assina", "repetidos", "vincular_pendentes"]
