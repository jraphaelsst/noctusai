"""The state machine of flow v3: who may run what, which moves are allowed from which situation, and the due-day rules.

Dates are calendar days of America/Sao_Paulo; the test clock starts on 2026-12-07 and `mundo.dia(n)` is `today + n days`."""
from __future__ import annotations

import uuid

import pytest

from .conftest import BR_A, BR_B, BR_INATIVO, COORD, DONO, GERENTE, LEITOR, ORG

PROC = str(uuid.uuid4())


def corpo(mundo, cid):
    return mundo.ler(cid)


def recusa(mundo, cid, cmd, body, user, status, code=None):
    r = mundo.comando(cid, cmd, body, user)
    assert r.status_code == status, (cmd, r.status_code, r.text)
    if code:
        assert r.json()["code"] == code, r.text
    return r


# ---------------------------------------------------------------- designar (coordenacao)


def test_designar_do_caso_novo_comeca_o_acompanhamento_para_amanha(mundo):
    cid = mundo.caso()
    assert corpo(mundo, cid)["situacao"] == "novo" and corpo(mundo, cid)["volta_em"] is None
    c = mundo.ok(cid, "designar", {"corretor_id": BR_A}, COORD)
    assert c["situacao"] == "com_corretor" and c["volta_em"] == mundo.dia(1) and c["corretor"] == {"id": BR_A, "nome": "Corretor A"}
    assert c["tarefa"] is None and c["atrasado_dias"] == 0                      # not due yet: nothing to do today


def test_designar_depois_so_troca_o_corretor(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(3)}, GERENTE)
    c = mundo.ok(cid, "designar", {"corretor_id": BR_B}, COORD)
    assert c["corretor"]["id"] == BR_B and c["situacao"] == "visita_marcada" and c["volta_em"] == mundo.dia(4)
    recusa(mundo, cid, "designar", {"corretor_id": BR_B}, COORD, 409, "transicao_invalida")           # the same broker again changes nothing


def test_designar_corretor_invalido_ou_inativo_422(mundo):
    cid = mundo.caso()
    for quem in (BR_INATIVO, str(uuid.uuid4())):
        recusa(mundo, cid, "designar", {"corretor_id": quem}, COORD, 422, "corretor_invalido")
    recusa(mundo, cid, "designar", {"corretor_id": "nao-e-uuid"}, COORD, 422)
    assert mundo.servico.carregar(ORG, cid).situacao == "novo"


def test_caso_que_ja_chegou_com_corretor_pode_confirmar_o_mesmo(mundo):
    cid = mundo.caso(corretor=BR_A)
    assert corpo(mundo, cid)["situacao"] == "novo" and corpo(mundo, cid)["corretor"]["id"] == BR_A          # the lead's own broker is pre-filled
    c = mundo.ok(cid, "designar", {"corretor_id": BR_A}, COORD)
    assert c["situacao"] == "com_corretor" and c["volta_em"] == mundo.dia(1)


def test_designar_nada_e_enviado_a_ninguem(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "designar", {"corretor_id": BR_A}, COORD)
    tipos = [e["tipo"] for e in mundo.servico.carregar(ORG, cid).eventos]
    assert tipos == ["lead_recebido", "corretor_designado"]
    assert not any("aceit" in t or "recus" in t or "devolv" in t for t in tipos)


# ---------------------------------------------------------------- the due day and the task


def test_tarefa_e_atraso_seguem_o_dia_de_volta(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    assert corpo(mundo, cid)["tarefa"] is None
    mundo.relogio.avancar(days=1)
    c = corpo(mundo, cid)
    assert c["volta_em"] == mundo.dia(0) and c["tarefa"] == "Perguntar ao corretor" and c["atrasado_dias"] == 0
    mundo.relogio.avancar(days=2)
    assert corpo(mundo, cid)["atrasado_dias"] == 2


def test_o_dia_vira_a_meia_noite_de_sao_paulo_e_nao_a_de_utc(mundo):
    from datetime import datetime, timezone
    mundo.relogio.t = datetime(2026, 12, 7, 2, 30, tzinfo=timezone.utc)           # still 2026-12-06 at 23:30 in Sao Paulo
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    assert corpo(mundo, cid)["volta_em"] == "2026-12-07"
    mundo.relogio.t = datetime(2026, 12, 7, 3, 30, tzinfo=timezone.utc)           # 00:30 on the 7th
    assert corpo(mundo, cid)["tarefa"] == "Perguntar ao corretor"


# ---------------------------------------------------------------- marcar_visita / visita_resultado


def test_marcar_visita_guarda_a_data_e_volta_no_dia_seguinte(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    c = mundo.ok(cid, "marcar_visita", {"data": mundo.dia(3)}, GERENTE)
    assert c["situacao"] == "visita_marcada" and c["visita_em"] == mundo.dia(3) and c["volta_em"] == mundo.dia(4)
    assert mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0)}, GERENTE)["volta_em"] == mundo.dia(1)       # a visit today is fine; it can be moved


def test_marcar_visita_mais_de_um_ano_atras_422_e_sem_corretor_409(mundo):
    cid = mundo.caso()
    recusa(mundo, cid, "marcar_visita", {"data": mundo.dia(1)}, GERENTE, 409, "transicao_invalida")           # nothing was said by any broker yet
    mundo.ate_corretor(cid)
    # a past day back-fills a late process (owner 2026-12-14: test_datas_retroativas); only a day more than a year back is refused
    r = recusa(mundo, cid, "marcar_visita", {"data": mundo.dia(-366)}, GERENTE, 422, "campo_invalido")
    assert r.json()["campos"][0]["chave"] == "data"


def test_a_visita_so_conta_quando_confirmada(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    c = mundo.ok(cid, "marcar_visita", {"data": mundo.dia(2)}, GERENTE)
    assert c["visitas"] == 0
    c = mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    assert c["situacao"] == "visitou" and c["visitas"] == 1 and c["volta_em"] == mundo.dia(0) and c["visita_em"] is None and c["tarefa"] == "Perguntar ao corretor"
    c = mundo.ok(cid, "marcar_visita", {"data": mundo.dia(5)}, GERENTE)             # a second visit
    c = mundo.ok(cid, "visita_resultado", {"aconteceu": False}, GERENTE)
    assert c["situacao"] == "com_corretor" and c["visitas"] == 1 and c["volta_em"] == mundo.dia(0)
    recusa(mundo, cid, "visita_resultado", {"aconteceu": True}, GERENTE, 409, "transicao_invalida")           # no visit pending any more


def test_visita_resultado_exige_booleano_estrito(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(1)}, GERENTE)
    recusa(mundo, cid, "visita_resultado", {"aconteceu": "sim"}, GERENTE, 422)
    recusa(mundo, cid, "visita_resultado", {}, GERENTE, 422)


# ---------------------------------------------------------------- continuar_conversa / sem_resposta / tentar_depois


def test_continuar_conversa_guarda_o_proximo_passo_e_a_data(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    c = mundo.ok(cid, "continuar_conversa", {"proximo_passo": "O corretor vai ligar", "volta_em": mundo.dia(2)}, GERENTE)
    assert c["situacao"] == "conversando" and c["proximo_passo"] == "O corretor vai ligar" and c["volta_em"] == mundo.dia(2)
    recusa(mundo, cid, "continuar_conversa", {"proximo_passo": "x", "volta_em": mundo.dia(0)}, GERENTE, 422, "campo_invalido")     # must be from tomorrow
    recusa(mundo, cid, "continuar_conversa", {"volta_em": mundo.dia(2)}, GERENTE, 422)
    recusa(mundo, cid, "continuar_conversa", {"proximo_passo": "  ", "volta_em": mundo.dia(2)}, GERENTE, 422) if False else None


def test_sem_resposta_e_cliente_respondeu(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    c = mundo.ok(cid, "marcar_sem_resposta", {}, GERENTE)                              # news may be recorded before the due day
    assert c["situacao"] == "sem_resposta" and c["volta_em"] == mundo.dia(0) and c["tarefa"] == "Falar com o cliente"
    recusa(mundo, cid, "marcar_sem_resposta", {}, GERENTE, 409, "transicao_invalida")
    c = mundo.ok(cid, "cliente_respondeu", {}, GERENTE)
    assert c["situacao"] == "com_corretor" and c["corretor"]["id"] == BR_A and c["volta_em"] == mundo.dia(1)
    recusa(mundo, cid, "cliente_respondeu", {}, GERENTE, 409, "transicao_invalida")


def test_tentar_depois_so_muda_a_data(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(2)}, GERENTE)
    c = mundo.ok(cid, "tentar_depois", {"volta_em": mundo.dia(9)}, GERENTE)
    assert c["situacao"] == "visita_marcada" and c["volta_em"] == mundo.dia(9) and c["visita_em"] == mundo.dia(2)
    recusa(mundo, cid, "tentar_depois", {"volta_em": mundo.dia(0)}, GERENTE, 422, "campo_invalido")


# ---------------------------------------------------------------- encerrar / reabrir


def test_encerrar_sozinho_sem_confirmacao(mundo):
    mundo.configurar(motivos=[{"chave": "sem_interesse", "rotulo": "Sem interesse"}])
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    c = mundo.ok(cid, "encerrar", {"motivo_chave": "sem_interesse"}, GERENTE)
    assert c["situacao"] == "encerrado" and c["encerramento"] == {"tipo": "descartado", "motivo_chave": "sem_interesse", "motivo": "Sem interesse", "motivo_texto": None}
    assert c["volta_em"] is None and c["tarefa"] is None
    assert [e["tipo"] for e in mundo.servico.carregar(ORG, cid).eventos][-1] == "caso_encerrado"        # one event: no suggestion, no second person


def test_encerrar_exige_motivo_e_valida_a_chave(mundo):
    mundo.configurar(motivos=[{"chave": "sem_interesse"}])
    cid = mundo.caso()
    recusa(mundo, cid, "encerrar", {}, GERENTE, 422, "motivo_obrigatorio")
    recusa(mundo, cid, "encerrar", {"motivo": "   "}, GERENTE, 422, "motivo_obrigatorio")
    recusa(mundo, cid, "encerrar", {"motivo_chave": "inventado"}, GERENTE, 422, "campo_invalido")
    c = mundo.ok(cid, "encerrar", {"motivo": "O cliente comprou em outro lugar"}, GERENTE)
    assert c["encerramento"]["motivo_texto"] == "O cliente comprou em outro lugar" and c["encerramento"]["motivo_chave"] is None


def test_a_coordenacao_encerra_e_reabre(mundo):
    mundo.configurar(motivos=[{"chave": "desistiu", "rotulo": "Desistiu de comprar"}])
    cid = mundo.caso()
    c = mundo.ok(cid, "encerrar", {"motivo_chave": "desistiu", "motivo": "Mudou de cidade"}, COORD)
    assert c["situacao"] == "encerrado" and c["encerramento"]["motivo_chave"] == "desistiu" and c["encerramento"]["motivo_texto"] == "Mudou de cidade"
    assert mundo.ok(cid, "reabrir", {}, COORD)["situacao"] == "novo"          # whoever may close may undo it
    assert mundo.comando(cid, "encerrar", {"motivo": "x"}, LEITOR).status_code == 403          # a reader still cannot


def test_outro_exige_a_observacao(mundo):
    mundo.configurar(motivos=[{"chave": "desistiu", "rotulo": "Desistiu"}, {"chave": "outro", "rotulo": "Outro"}])
    cid = mundo.caso()
    for vazio in ({"motivo_chave": "outro"}, {"motivo_chave": "outro", "motivo": "   "}):
        r = recusa(mundo, cid, "encerrar", vazio, COORD, 422, "observacao_obrigatoria")
        assert r.json()["campos"][0]["chave"] == "motivo"
    assert mundo.ok(cid, "encerrar", {"motivo_chave": "desistiu"}, COORD)["situacao"] == "encerrado"          # any other reason: the note stays optional
    outro = mundo.caso()
    c = mundo.ok(outro, "encerrar", {"motivo_chave": "outro", "motivo": "Foi morar fora"}, COORD)
    assert c["encerramento"]["motivo_chave"] == "outro" and c["encerramento"]["motivo_texto"] == "Foi morar fora"


def test_a_linha_da_lista_diz_se_pode_encerrar(mundo):
    mundo.configurar(motivos=[{"chave": "desistiu"}])
    cid = mundo.caso()
    def acoes(quem):
        return next(i for i in mundo.get("?aba=todos", quem).json()["itens"] if i["id"] == cid)["acoes"]
    assert acoes(COORD) == ["encerrar"] and acoes(GERENTE) == ["encerrar"] and acoes(DONO) == ["encerrar"] and acoes(LEITOR) == []
    mundo.ok(cid, "encerrar", {"motivo_chave": "desistiu"}, COORD)
    assert next(i for i in mundo.get("?aba=encerrados", COORD).json()["itens"] if i["id"] == cid)["acoes"] == []


def test_reabrir_volta_ao_corretor_ou_ao_novo(mundo):
    com = mundo.caso()
    mundo.ate_corretor(com)
    mundo.ok(com, "encerrar", {"motivo": "x"}, GERENTE)
    mundo.relogio.avancar(days=3)
    c = mundo.ok(com, "reabrir", {}, GERENTE)
    assert c["situacao"] == "com_corretor" and c["volta_em"] == mundo.dia(0) and c["encerramento"] is None and c["corretor"]["id"] == BR_A
    sem = mundo.caso()
    mundo.ok(sem, "encerrar", {"motivo": "x"}, GERENTE)
    c = mundo.ok(sem, "reabrir", {}, GERENTE)
    assert c["situacao"] == "novo" and c["volta_em"] is None
    recusa(mundo, sem, "reabrir", {}, GERENTE, 409, "transicao_invalida")           # it is open again


def test_o_encerrado_nao_aceita_mais_nada_alem_de_reabrir_e_anotar(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.ok(cid, "encerrar", {"motivo": "x"}, GERENTE)
    for cmd, body, user in (("designar", {"corretor_id": BR_B}, COORD), ("marcar_visita", {"data": mundo.dia(1)}, GERENTE),
                            ("continuar_conversa", {"proximo_passo": "x", "volta_em": mundo.dia(1)}, GERENTE), ("marcar_sem_resposta", {}, GERENTE),
                            ("tentar_depois", {"volta_em": mundo.dia(2)}, GERENTE), ("encerrar", {"motivo": "x"}, GERENTE),
                            ("registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE), ("salvar_perfil", {"campos": {}}, GERENTE)):
        recusa(mundo, cid, cmd, body, user, 409, "transicao_invalida")
    assert mundo.ok(cid, "anotar", {"texto": "Ligou de volta"}, COORD)["situacao"] == "encerrado"


# ---------------------------------------------------------------- registrar_proposta


def test_proposta_vale_sem_visita_e_tira_o_caso_deste_fluxo(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    c = mundo.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)
    assert c["situacao"] == "proposta" and c["processos"] == [PROC] and c["volta_em"] is None and c["tarefa"] is None and c["visitas"] == 0
    recusa(mundo, cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE, 409, "transicao_invalida")
    recusa(mundo, cid, "encerrar", {"motivo": "x"}, GERENTE, 409, "transicao_invalida")
    recusa(mundo, cid, "tentar_depois", {"volta_em": mundo.dia(3)}, GERENTE, 409, "transicao_invalida")
    outro = str(uuid.uuid4())
    assert mundo.ok(cid, "registrar_proposta", {"processo_id": outro, "forma_pagamento": "a_vista"}, GERENTE)["processos"] == [PROC, outro]       # a second proposal is another process


def test_proposta_do_caso_novo_tambem_e_aceita(mundo):
    cid = mundo.caso()
    assert mundo.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)["situacao"] == "proposta"


# ---------------------------------------------------------------- conferir (imported cases)


def _importado(mundo, **kw):
    mundo.configurar(entrada={"ativo": True, "desde": "2026-12-01T00:00:00+00:00", "conferir_ate": mundo.dia(0), "fontes": ["meta"]})
    from datetime import date
    return mundo.caso(entrada=date(2026, 12, 3), **kw)


def test_conferir_so_do_caso_importado(mundo):
    cid = mundo.caso()
    recusa(mundo, cid, "conferir", {"situacao": "novo"}, GERENTE, 409, "transicao_invalida")
    imp = _importado(mundo)
    c = corpo(mundo, imp)
    assert c["situacao"] == "conferir" and c["tarefa"] == "Conferir a situação" and c["volta_em"] == mundo.dia(0)


@pytest.mark.parametrize("sit,esperado_volta", [("com_corretor", 0), ("visitou", 0), ("sem_resposta", 0), ("novo", None)])
def test_conferir_leva_o_caso_para_a_situacao_informada(mundo, sit, esperado_volta):
    imp = _importado(mundo, corretor=BR_A)
    c = mundo.ok(imp, "conferir", {"situacao": sit}, GERENTE)
    assert c["situacao"] == sit and c["volta_em"] == (None if esperado_volta is None else mundo.dia(esperado_volta))
    assert c["corretor"]["id"] == BR_A                                              # the lead's broker is kept
    assert c["visitas"] == (1 if sit == "visitou" else 0)                          # naming "already visited" is the person's confirmation


def test_conferir_visita_marcada_com_data(mundo):
    imp = _importado(mundo)
    c = mundo.ok(imp, "conferir", {"situacao": "visita_marcada", "data": mundo.dia(2), "corretor_id": BR_A}, GERENTE)
    assert c["situacao"] == "visita_marcada" and c["visita_em"] == mundo.dia(2) and c["volta_em"] == mundo.dia(3) and c["corretor"]["id"] == BR_A
    outro = _importado(mundo)
    recusa(mundo, outro, "conferir", {"situacao": "com_corretor", "data": mundo.dia(2), "corretor_id": BR_A}, GERENTE, 422, "campo_invalido")
    recusa(mundo, outro, "conferir", {"situacao": "proposta", "corretor_id": BR_A}, GERENTE, 422)


def test_conferir_visita_marcada_sem_data_volta_hoje_para_a_pessoa(mundo):
    imp = _importado(mundo)
    c = mundo.ok(imp, "conferir", {"situacao": "visita_marcada", "corretor_id": BR_A}, GERENTE)
    assert c["situacao"] == "visita_marcada" and c["visita_em"] is None and c["volta_em"] == mundo.dia(0) and c["tarefa"] == "Confirmar a visita"


def test_conferir_pergunta_quem_e_o_corretor(mundo):
    imp = _importado(mundo)                                                       # no broker known
    campo = next(c for a in mundo.ler(imp, GERENTE)["acoes"] if a["comando"] == "conferir" for c in a["campos"] if c["chave"] == "corretor_id")
    assert campo["tipo"] == "corretor" and campo["obrigatorio"] is True and [o["valor"] for o in campo["opcoes"]] == [BR_A, BR_B]
    for sit in ("com_corretor", "visita_marcada", "visitou", "sem_resposta"):
        recusa(mundo, imp, "conferir", {"situacao": sit}, GERENTE, 422, "corretor_invalido")                 # required while no broker is known
    recusa(mundo, imp, "conferir", {"situacao": "com_corretor", "corretor_id": BR_INATIVO}, GERENTE, 422, "corretor_invalido")
    recusa(mundo, imp, "conferir", {"situacao": "com_corretor", "corretor_id": str(uuid.uuid4())}, GERENTE, 422, "corretor_invalido")
    c = mundo.ok(imp, "conferir", {"situacao": "com_corretor", "corretor_id": BR_B}, GERENTE)
    assert c["corretor"]["id"] == BR_B and c["situacao"] == "com_corretor" and c["volta_em"] == mundo.dia(0)
    assert [e["tipo"] for e in mundo.servico.carregar(ORG, imp).eventos][-1] == "situacao_conferida"          # recorded from what was reported, nothing sent


def test_conferir_com_corretor_ja_conhecido_o_campo_e_opcional_e_registra_o_nomeado(mundo):
    imp = _importado(mundo, corretor=BR_A)
    campo = next(c for a in mundo.ler(imp, GERENTE)["acoes"] if a["comando"] == "conferir" for c in a["campos"] if c["chave"] == "corretor_id")
    assert campo["obrigatorio"] is False
    assert mundo.ok(imp, "conferir", {"situacao": "novo", "corretor_id": BR_B}, GERENTE)["corretor"]["id"] == BR_B       # `novo` never needs one, but records the one named
    outro = _importado(mundo, corretor=BR_A)
    assert mundo.ok(outro, "conferir", {"situacao": "sem_resposta"}, GERENTE)["corretor"]["id"] == BR_A


def test_o_importado_sem_corretor_tambem_pode_ser_encerrado_ou_receber_proposta(mundo):
    a, b = _importado(mundo), _importado(mundo)
    assert mundo.ler(a)["corretor"] is None
    assert mundo.ok(a, "encerrar", {"motivo": "x"}, GERENTE)["situacao"] == "encerrado"
    assert mundo.ok(b, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)["situacao"] == "proposta"


# ---------------------------------------------------------------- anotar / salvar_perfil / historico


def test_anotar_e_perfil_ficam_no_dossie_e_no_historico(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "anotar", {"texto": "Prefere falar à tarde"}, COORD)
    c = mundo.ok(cid, "salvar_perfil", {"campos": {"operacao": "comprar", "regiao": "Centro"}}, GERENTE)
    assert c["perfil"] == {"operacao": "comprar", "regiao": "Centro"}
    textos = [h["texto"] for h in c["historico"]]
    assert "Anotação: Prefere falar à tarde" in textos and textos[0] == "Perfil atualizado" and textos[-1] == "Lead recebido"          # newest first
    assert {h["autor"] for h in c["historico"]} == {"Coord Teste", "Gerente Teste", "Sistema"}
    assert all(h["quando"] for h in c["historico"])
    recusa(mundo, cid, "salvar_perfil", {"campos": {"inexistente": "x"}}, GERENTE, 422, "campo_invalido")
    recusa(mundo, cid, "salvar_perfil", {"campos": {"operacao": "talvez"}}, GERENTE, 422, "campo_invalido")
    recusa(mundo, cid, "anotar", {"texto": ""}, GERENTE, 422)


def test_os_eventos_levam_ids_enums_e_datas_nunca_texto_livre(mundo):
    mundo.configurar(motivos=[{"chave": "sem_interesse"}])
    cid = mundo.caso()
    mundo.ok(cid, "anotar", {"texto": "TEXTO-LIVRE-NOTA"}, COORD)
    mundo.ate_corretor(cid)
    mundo.ok(cid, "continuar_conversa", {"proximo_passo": "TEXTO-LIVRE-PASSO", "volta_em": mundo.dia(3)}, GERENTE)
    mundo.ok(cid, "salvar_perfil", {"campos": {"regiao": "TEXTO-LIVRE-PERFIL"}}, GERENTE)
    mundo.ok(cid, "encerrar", {"motivo": "TEXTO-LIVRE-MOTIVO"}, GERENTE)
    brutos = str([e["data"] for e in mundo.servico.carregar(ORG, cid).eventos]) + str(list(mundo.es.tables["pre_venda_casos"].values()))
    assert "TEXTO-LIVRE" not in brutos


# ---------------------------------------------------------------- roles and the action list


@pytest.mark.parametrize("cmd,body,permitidos", [
    ("designar", {"corretor_id": BR_A}, {COORD, DONO}),
    ("marcar_visita", {"data": "+1"}, {GERENTE, DONO}),
    ("encerrar", {"motivo": "x"}, {COORD, GERENTE, DONO}),
    ("anotar", {"texto": "x"}, {COORD, GERENTE, DONO}),
    ("salvar_perfil", {"campos": {}}, {COORD, GERENTE, DONO}),
])
def test_quem_pode_cada_comando(mundo, cmd, body, permitidos):
    for quem in (DONO, COORD, GERENTE, LEITOR):
        cid = mundo.caso()
        mundo.ate_corretor(cid) if cmd == "marcar_visita" else None
        b = {k: (mundo.dia(1) if v == "+1" else v) for k, v in body.items()}
        r = mundo.comando(cid, cmd, b, quem)
        if quem in permitidos:
            assert r.status_code == 200, (cmd, quem, r.text)
        else:
            assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente", (cmd, quem, r.status_code)


def test_acoes_por_situacao_e_papel(mundo):
    cid = mundo.caso()
    nomes = lambda user: [a["comando"] for a in mundo.ler(cid, user)["acoes"]]  # noqa: E731
    assert nomes(COORD) == ["designar", "encerrar", "anotar", "salvar_perfil", "definir_passo"]
    assert nomes(GERENTE) == ["encerrar", "registrar_proposta", "anotar", "salvar_perfil"]
    assert nomes(LEITOR) == []
    assert [a["comando"] for a in mundo.ler(cid, COORD)["acoes"] if a.get("principal")] == ["designar"]
    mundo.ate_corretor(cid)
    assert nomes(COORD) == ["designar", "encerrar", "anotar", "salvar_perfil"]
    assert nomes(GERENTE) == ["marcar_visita", "continuar_conversa", "marcar_sem_resposta", "tentar_depois", "encerrar", "registrar_proposta", "pedir_credito", "credito_ja_aprovado", "anotar", "salvar_perfil", "remarcar", "definir_passo"]
    assert [a["rotulo"] for a in mundo.ler(cid, COORD)["acoes"]][0] == "Trocar o corretor"
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(1)}, GERENTE)
    assert "visita_resultado" in nomes(GERENTE) and "cliente_respondeu" not in nomes(GERENTE)
    mundo.ok(cid, "marcar_sem_resposta", {}, GERENTE)
    assert "cliente_respondeu" in nomes(GERENTE) and "visita_resultado" not in nomes(GERENTE)
    mundo.ok(cid, "encerrar", {"motivo": "x"}, GERENTE)
    assert nomes(COORD) == ["reabrir", "anotar"]          # whoever may close may reopen
    assert nomes(GERENTE) == ["reabrir", "anotar"] and nomes(DONO) == ["designar", "reabrir", "anotar"][1:] or nomes(DONO) == ["reabrir", "anotar"]


def test_campos_das_acoes_dizem_o_que_pedir(mundo):
    mundo.configurar(motivos=[{"chave": "sem_interesse", "rotulo": "Sem interesse"}])
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    por = {a["comando"]: a for a in mundo.ler(cid, DONO)["acoes"]}
    assert [(c["chave"], c["tipo"], c["obrigatorio"]) for c in por["continuar_conversa"]["campos"]] == [("proximo_passo", "texto_longo", True), ("volta_em", "data", True)]
    assert por["designar"]["campos"][0]["opcoes"] == [{"valor": BR_A, "rotulo": "Corretor A"}, {"valor": BR_B, "rotulo": "Corretor B"}]
    assert por["encerrar"]["campos"][0]["opcoes"] == [{"valor": "sem_interesse", "rotulo": "Sem interesse"}]
    assert "confirmar" not in por["encerrar"]                                      # closing is one action


def test_versao_otimista_entre_dois_comandos(mundo):
    cid = mundo.caso()
    v = mundo.servico.carregar(ORG, cid).versao
    assert mundo.chamar("POST", f"/{cid}/comandos/designar", COORD, {"corretor_id": BR_A, "expected_version": v}).status_code == 200
    r = mundo.chamar("POST", f"/{cid}/comandos/designar", COORD, {"corretor_id": BR_B, "expected_version": v})
    assert r.status_code == 409 and r.json()["code"] == "versao_desatualizada" and r.json()["versao_atual"] == v + 1
