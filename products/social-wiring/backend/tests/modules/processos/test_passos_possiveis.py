"""rev6 § 1.5, the centrepiece: `ficha.passos_possiveis` is the ONLY source of buttons, so every listed, non-blocked item must be
ACCEPTED by the real HTTP app when sent with exactly what its `pede` asks. The live defect (rev5) was a screen that offered a step
the API refused, or a step that could not be sent with what was asked.

The walk is coverage-guided and deterministic: from the registered proposal it explores, through the real API (Fakes behind it), every
(estado do processo, etapa, sub-etapa, comando, papel) that is reachable, replaying the path on a fresh world for each new step (a
Fake world cannot be forked). A step already exercised in an equivalent state is not repeated; a state that adds no new
(etapa, sub-etapa) is not expanded further (the cross-track product space is not enumerated, the per-track one is)."""
from __future__ import annotations

from collections import deque
from typing import Any, Optional

import pytest

from app.modules.processos import rotulos
from app.modules.processos.passos import SEM_VERSAO

from .conftest import CORRETOR_A, GILSON, Mundo, composicao_a_vista, proposta
from .jornada import Jornada, corpo_do_item

LIMITE_DE_ESTADOS = 600


def _assinatura(ficha: dict[str, Any]) -> frozenset[tuple[str, str, str]]:
    base = {("processo", ficha["estado"], "-")}
    return frozenset(base | {(k, v["subetapa"]["codigo"], "-") for k, v in ficha["trilhas"].items()})


def _novo(forma: str, regras: dict[str, int]) -> tuple[Mundo, Jornada]:
    m = Mundo(regras_itbi=regras)
    r = m.post("", proposta(forma=forma, **({} if forma in ("financiado", "fgts") else {"composicao": composicao_a_vista()})), CORRETOR_A)
    assert r.status_code == 201, r.text
    return m, Jornada(m, r.json()["data"]["processo_id"], forma)


def _aplicar(j: Jornada, passo: tuple[str, Optional[str], str]) -> None:
    comando, trilha, papel = passo
    if comando == "__versao__":
        j.enviar_arquivo_do_contrato()
        return
    user = GILSON if papel == "staff" else CORRETOR_A
    r = j.enviar(comando, user, trilha=trilha)
    assert r.status_code == 200, f"{comando} ({papel}): {r.status_code} {r.text}"


def comando_novo(passo: tuple[str, Optional[str], str]) -> bool:
    return passo[0] == "__versao__"


def _caminhar(forma: str, regras: dict[str, int]) -> dict[str, Any]:
    verificados: set[tuple] = set()
    vistos: set[tuple[str, str, str]] = set()
    fila: deque[list[tuple[str, Optional[str], str]]] = deque([[]])
    nos = 0
    bloqueados_recusados = 0
    while fila:
        caminho = fila.popleft()
        nos += 1
        assert nos <= LIMITE_DE_ESTADOS, "a exploracao passou do limite: explosao de estados"
        m, j = _novo(forma, regras)
        for passo in caminho:
            _aplicar(j, passo)
        ficha = j.ficha()
        itens = [("staff", i) for i in ficha["passos_possiveis"]]
        itens += [("corretor", i) for i in j.m.get(f"/{j.pid}/status", CORRETOR_A).json()["data"]["passos_possiveis"]]
        contrato = ficha["trilhas"].get("contrato", {}).get("subetapa", {}).get("codigo")
        if contrato in ("em_redacao", "devolvido_para_ajuste") and ficha["estado"] not in ("encerrado", "cancelado"):
            itens.append(("staff", {"comando": "__versao__", "trilha": "contrato", "bloqueado": None, "pede": []}))
        for papel, it in itens:
            if it["bloqueado"] is not None:
                continue
            chave = (ficha["estado"], it["trilha"], (ficha["trilhas"].get(it["trilha"]) or {}).get("subetapa", {}).get("codigo"), it["comando"], papel)
            if chave in verificados:
                continue
            verificados.add(chave)
            m2, j2 = _novo(forma, regras)                     # a fresh world: the step is judged in exactly this state
            for passo in caminho:
                _aplicar(j2, passo)
            passo = (it["comando"], it["trilha"], papel)
            _aplicar(j2, passo)                              # <- the property: ACCEPTED (200 / 201)
            nova = j2.ficha()
            sig = _assinatura(nova)
            if not sig <= vistos or comando_novo(passo):    # sending the contract file changes no label but unlocks the approval steps
                vistos |= sig
                if nova["estado"] not in ("recusada", "desistida", "preterida"):
                    fila.append(caminho + [passo])
        for papel, it in itens:
            if it["bloqueado"] is not None and it["bloqueado"] in rotulos.FALTA.values():
                chave = ("bloqueado", ficha["estado"], it["trilha"], it["comando"])
                if chave in verificados:
                    continue
                verificados.add(chave)
                r = j.m.post(f"/{j.pid}/comandos/{it['comando']}", corpo_do_item(it, ficha["versao"], forma=forma, hoje=j.m.servico.hoje()), GILSON)
                assert r.status_code in (409, 422), f"{it['comando']} bloqueado mas aceito: {r.status_code} {r.text}"
                bloqueados_recusados += 1
    # The deep tail (records, invoice, closing) needs many tracks done together, which a label-novelty search does not reach: walk the
    # likeliest path to the end through the same API, each step taken being one the list offered (ate_encerrar takes ONLY listed items).
    m, j = _novo(forma, regras)
    _aplicar(j, ("proposta_aceita", None, "staff"))
    for feito in j.ate_encerrar():
        verificados.add(("caminho_feliz", "", "", feito, "staff"))
    return {"nos": nos, "verificados": verificados, "bloqueados_recusados": bloqueados_recusados}


@pytest.mark.parametrize("forma", ["financiado", "a_vista"])
@pytest.mark.parametrize("regras", [{"sao_paulo": 15}, {}], ids=["itbi_com_regra", "itbi_sem_regra_override"])
def test_cada_passo_listado_e_aceito_pela_api(forma, regras):
    if forma == "a_vista" and not regras:
        pytest.skip("o ITBI sem regra e o mesmo caminho nas duas formas; cobertura de override ja vem do financiado")
    res = _caminhar(forma, regras)
    comandos = {c[3] for c in res["verificados"] if c[0] != "bloqueado"}
    esperados = {"proposta_avaliacao_iniciada", "proposta_aceita", "contraproposta_do_vendedor_registrada", "proposta_recusada",
                 "contraproposta_do_comprador_registrada", "proposta_avaliada", "proposta_devolvida_ao_corretor", "proposta_reenviada",
                 "processo_cancelado", "sinal_pago", "documentos_solicitados", "minuta_enviada_para_aprovacao", "minuta_aprovada",
                 "ccv_assinado", "certificado_de_assinatura_enviado", "nota_fiscal_emitida", "processo_encerrado"}
    assert esperados <= comandos, f"nunca exercitados: {sorted(esperados - comandos)}"
    if forma == "financiado":
        # rev10: the financing opens approved (no `credito_aprovado` step any more), the bank signs before the ITBI, and the registry is ours
        assert {"itbi_guia_emitida", "contrato_banco_assinado", "credito_reprovado", "registro_protocolado", "registro_concluido",
                "registro_retirado_do_cartorio", "compradores_avisados_do_registro"} <= comandos
    else:
        # cash: the deed returns and the buyers are told; the notary arranges the registry (no registry track)
        assert {"itbi_guia_emitida", "escritura_assinada", "escritura_devolvida_pelo_cartorio", "compradores_avisados_da_escritura"} <= comandos
        assert "registro_protocolado" not in comandos
    assert res["bloqueados_recusados"] > 0                       # a blocked item really is refused by the API
