"""rev10 replay: a sale that was already CLOSED before the new steps existed stays closed.

Several track states used to be final (contract `assinado`, registry `registro_concluido`, cash `escritura_assinada`) and now have a next step.
The sale's own `processo_encerrado` is what closes it, so such a sale must still read as closed: every stage done, no pending task, no deadline,
never late, and the only thing on offer is to reopen it.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.modules.processos import domain as dom

from .conftest import GILSON, ORG
from .jornada import Jornada

# the events rev10 added AFTER what used to be the last state of a track: an old stream never had them
NOVOS_DEPOIS_DO_FIM_ANTIGO = {"certificado_de_assinatura_enviado", "registro_retirado_do_cartorio", "compradores_avisados_do_registro",
                              "escritura_devolvida_pelo_cartorio", "compradores_avisados_da_escritura", "notas_fiscais_concluidas",
                              "contrato_devolvido_ao_banco",
                              # 2026-12-12 the property's ad: an old closed sale never recorded one, so it owes nothing
                              "anuncio_pendencia_definida", "anuncio_retirado", "anuncio_reativado"}


def _como_antes_do_rev10(mundo, pid: str) -> int:
    """Take the rev10-only events out of the closed sale's stream: what remains is the shape an old closed sale has."""
    antes = len(mundo.es._events)
    mundo.es._events[:] = [e for e in mundo.es._events if not (e.stream_id == pid and e.event_type in NOVOS_DEPOIS_DO_FIM_ANTIGO)]
    return antes - len(mundo.es._events)


@pytest.mark.parametrize("forma", ["financiado", "a_vista"])
def test_a_sale_closed_before_rev10_stays_closed_with_nothing_pending(mundo, forma):
    pid = mundo.processo_em_andamento(forma)
    Jornada(mundo, pid, forma).ate_encerrar()
    assert mundo.servico.carregar(ORG, pid).estado == "encerrado"
    # the walker reaches the new last steps when they are the only way to close; if none was taken the stream already looks old, which is fine
    _como_antes_do_rev10(mundo, pid)
    p = mundo.servico.carregar(ORG, pid)
    assert p.estado == "encerrado" and p.terminal

    ficha = mundo.get(f"/{pid}", GILSON).json()["data"]
    assert ficha["fase"] == "encerrado"
    assert [i["comando"] for i in ficha["passos_possiveis"]] == ["processo_reaberto"]            # no new pending step
    assert all(r["estado"] == "concluida" for r in ficha["regua"]), ficha["regua"]               # every stage still done
    assert ficha["progresso"]["feitas"] == ficha["progresso"]["total"]
    for t in ficha["trilhas"].values():
        assert t["estado"] == "concluida" and t["proxima_acao"] is None and t["prazo_situacao"] == "sem_prazo"
    assert ficha["agora"]["prazo"] is None

    # never late, in any calendar: a deadline far in the future or in the past changes nothing for a closed sale
    for hoje in (date(2027, 12, 31), date(2030, 1, 1)):
        assert dom.caso_atrasado(p, hoje) is False
        assert dom.acoes_do_caso(p) == [] and dom.proxima_acao_mais_urgente(p) is None


def test_the_closed_sale_is_not_counted_late_in_the_list(mundo):
    pid = mundo.processo_em_andamento("financiado")
    Jornada(mundo, pid, "financiado").ate_encerrar()
    _como_antes_do_rev10(mundo, pid)
    lista = mundo.get("?situacao=todos", GILSON).json()
    assert lista["meta"]["contadores"]["atrasados"] == 0
    linha = next(i for i in lista["data"] if i["processo_id"] == pid)
    assert linha["prazo_situacao"] in ("sem_prazo", None) and not linha.get("proxima_acao")
