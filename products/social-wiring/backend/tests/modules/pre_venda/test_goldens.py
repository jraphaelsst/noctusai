"""Anti-drift proof for the S1 contract. The REAL HTTP app (Fakes behind it) is walked through a case and every request body and response is
written as a golden to `products/social-wiring/projects/pre-venda-goldens/*.json`. This suite FAILS when a golden on disk is stale, missing or
orphaned: regenerate with `NOC_UPDATE_GOLDENS=1 pytest tests/modules/pre_venda/test_goldens.py` and commit the files.

Golden = `{"request": {method, path, body}, "response": {status, body}}`. Ids and instants are DETERMINISTIC: every uuid / ISO instant is replaced
by its ordinal in the golden; the clock is fixed; the people are invented."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from datetime import date

from .conftest import BR_A, BR_B, BR_INATIVO, COORD, DESDE, DONO, GERENTE, LEITOR, MEMBRO, ORG, Mundo

CONTRACT_OF = ("products/social-wiring/projects/pre-venda-goldens/**",)

RAIZ = Path(__file__).resolve().parents[6]
PASTA = RAIZ / "products" / "social-wiring" / "projects" / "pre-venda-goldens"

_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
_ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)?$")


def _normalizar(valor: Any) -> Any:
    ids: dict[str, str] = {}
    tempos: dict[str, str] = {}

    def s(txt: str) -> str:
        if _ISO.match(txt):
            tempos.setdefault(txt, f"2026-12-01T12:{len(tempos) // 60:02d}:{len(tempos) % 60:02d}+00:00")
            return tempos[txt]
        return _UUID.sub(lambda m: ids.setdefault(m.group(0).lower(), f"00000000-0000-4000-8000-{len(ids) + 1:012d}"), txt)

    def rec(v: Any) -> Any:
        if isinstance(v, dict):
            return {s(k) if isinstance(k, str) else k: rec(x) for k, x in v.items()}
        if isinstance(v, list):
            return [rec(x) for x in v]
        return s(v) if isinstance(v, str) else v

    return rec(valor)


def _golden(resp: Any) -> dict[str, Any]:
    req = resp.request
    corpo = json.loads(req.content) if req.content and "json" in (req.headers.get("content-type") or "") else None
    caminho = req.url.path + (f"?{req.url.query.decode()}" if req.url.query else "")
    try:
        resposta = resp.json()
    except ValueError:
        resposta = None
    return {"request": {"method": req.method, "path": caminho, "body": corpo}, "response": {"status": resp.status_code, "body": resposta}}


class Colecao:
    def __init__(self) -> None:
        self.itens: dict[str, dict[str, Any]] = {}

    def cap(self, nome: str, resp: Any) -> Any:
        assert nome not in self.itens, f"duplicate golden {nome}"
        self.itens[nome] = _normalizar(_golden(resp))
        return resp


def construir() -> dict[str, dict[str, Any]]:
    m = Mundo()
    g = Colecao()
    m.configurar(motivos=[{"chave": "sem_interesse", "rotulo": "Sem interesse"}, {"chave": "comprou_outro", "rotulo": "Comprou com outra pessoa"}, {"chave": "outro", "rotulo": "Outro"}],
                 entrada={"ativo": True, "desde": DESDE.isoformat(), "conferir_ate": "2026-12-07", "fontes": ["meta"], "responsavel_id": BR_A})

    g.cap("eu_coordenacao", m.get("/eu", COORD))
    g.cap("eu_membro_sem_papel", m.get("/eu", MEMBRO))
    g.cap("configuracao", m.get("/configuracao", DONO))
    g.cap("equipe", m.get("/equipe", DONO))
    g.cap("corretores", m.get("/corretores", COORD))
    cid = m.caso(imovel="AP001")
    g.cap("lista_tarefas_coordenacao", m.get("?aba=tarefas", COORD))
    g.cap("lista_tarefas_gerencia_vazia", m.get("?aba=tarefas", GERENTE))
    g.cap("ficha_novo", m.get(f"/{cid}", COORD))

    def cmd(nome: str, corpo: dict, user: str, golden: str | None = None, caso: str = cid) -> None:
        corpo = {**corpo, "expected_version": m.servico.carregar(ORG, caso).versao}
        r = m.chamar("POST", f"/{caso}/comandos/{nome}", user, corpo)
        assert r.status_code == 200, (nome, r.text)
        g.cap(golden or f"cmd_{nome}", r)
        m.relogio.avancar(minutes=7)

    cmd("anotar", {"texto": "Cliente prefere falar de manhã."}, COORD)
    cmd("designar", {"corretor_id": BR_A}, COORD)
    g.cap("lista_tarefas_gerencia_antes_do_prazo", m.get("?aba=tarefas", GERENTE))
    m.relogio.avancar(days=1)
    g.cap("lista_tarefas_gerencia_no_prazo", m.get("?aba=tarefas", GERENTE))
    cmd("designar", {"corretor_id": BR_B}, COORD, "cmd_designar_trocando_o_corretor")
    cmd("marcar_visita", {"data": m.dia(3), "imovel_codigo": "AP001"}, GERENTE)
    g.cap("ficha_visita_marcada", m.get(f"/{cid}", GERENTE))
    cmd("visita_resultado", {"aconteceu": True}, GERENTE)
    cmd("continuar_conversa", {"proximo_passo": "O corretor vai ligar com a simulação", "volta_em": m.dia(4)}, GERENTE)
    g.cap("ficha_conversando", m.get(f"/{cid}", GERENTE))
    cmd("marcar_sem_resposta", {}, GERENTE)
    g.cap("lista_tarefas_gerencia_sem_resposta", m.get("?aba=tarefas", GERENTE))
    cmd("cliente_respondeu", {}, GERENTE)
    cmd("tentar_depois", {"volta_em": m.dia(6)}, GERENTE)
    cmd("salvar_perfil", {"campos": {"operacao": "comprar", "regiao": "Centro", "faixa_valor": "até 500 mil"}}, COORD)
    g.cap("ficha_perfil", m.get(f"/{cid}", DONO))
    cmd("encerrar", {"motivo_chave": "sem_interesse", "motivo": "Disse que desistiu da compra"}, GERENTE)
    g.cap("ficha_encerrado", m.get(f"/{cid}", GERENTE))
    g.cap("lista_encerrados", m.get("?aba=encerrados", GERENTE))
    cmd("reabrir", {}, GERENTE)
    cmd("registrar_proposta", {"processo_id": "00000000-0000-4000-8000-0000000000c3", "forma_pagamento": "a_vista"}, GERENTE)
    g.cap("ficha_proposta", m.get(f"/{cid}", DONO))

    sem_visita = m.caso(imovel="AP002")
    m.ok(sem_visita, "designar", {"corretor_id": BR_A}, COORD)
    m.ok(sem_visita, "marcar_visita", {"data": m.dia(0)}, GERENTE)
    cmd("visita_resultado", {"aconteceu": False}, GERENTE, "cmd_visita_nao_aconteceu", caso=sem_visita)

    # an imported lead (before the cut-over day) opens as "conferir", with the broker the lead already had
    antigo = m.caso(entrada=date(2026, 12, 3), corretor=BR_A, imovel="AP001")
    g.cap("ficha_conferir", m.get(f"/{antigo}", GERENTE))
    g.cap("lista_tarefas_dono", m.get("?aba=tarefas", DONO))
    cmd("conferir", {"situacao": "visita_marcada", "data": m.dia(2), "corretor_id": BR_B}, GERENTE, caso=antigo)

    # the ficha of a campaign lead: the reference apart, the campaign answers, the captador, who it waits under; then the two icons
    versao = lambda c: m.servico.carregar(ORG, c).versao  # noqa: E731
    m.fontes.adicionar_imovel(ORG, "AP004", "Casa de condomínio com piscina", 90000000, dormitorios=3, cidade="Cotia", finalidades=["venda"])
    m.fontes.adicionar_corretor_do_imovel(ORG, "AP004", BR_A, papel="parceiro", vista_codigo="10", nome="Corretor A")
    m.fontes.adicionar_corretor_do_imovel(ORG, "AP004", BR_B, papel="principal", principal_origem="vista", vista_codigo="20", nome="Corretor B")
    campanha = m.caso(imovel="AP004")
    m.fontes.leads[-1]["qualificacao_form"] = {"orcamento_texto": "Até R$ 900 mil", "fase_compra_texto": "Pesquisando",
                                               "regiao_interesse": {"pergunta": "Qual região?", "resposta": "Granja Viana", "confirmou": None}}
    g.cap("imovel_ficha", m.get("/imoveis/AP004", COORD))
    g.cap("ficha_campanha", m.get(f"/{campanha}", COORD))
    m.ok(campanha, "designar", {"corretor_id": BR_B}, COORD)
    m.relogio.avancar(days=1)
    cmd("remarcar", {"volta_em": m.dia(5)}, GERENTE, caso=campanha)
    cmd("definir_passo", {"texto": "Mandar a planta pelo WhatsApp do corretor"}, GERENTE, caso=campanha)
    m.relogio.avancar(days=6)                                                  # the new due day arrived: the row now carries the free wording
    g.cap("lista_tarefas_passo_livre", m.get("?aba=tarefas", GERENTE))
    cmd("definir_passo", {"texto": ""}, GERENTE, "cmd_definir_passo_limpar", caso=campanha)
    g.cap("err_403_remarca_coordenacao", m.chamar("POST", f"/{campanha}/comandos/remarcar", COORD, {"volta_em": m.dia(7), "expected_version": versao(campanha)}))
    g.cap("err_422_remarcar_passado", m.chamar("POST", f"/{campanha}/comandos/remarcar", GERENTE, {"volta_em": m.dia(-1), "expected_version": versao(campanha)}))

    novo = m.caso(imovel="AP003")
    g.cap("lista_todos_filtrada", m.get(f"?aba=todos&corretor={BR_A}&situacao=visita_marcada", LEITOR))
    g.cap("lista_busca", m.get("?aba=todos&q=AP001", DONO))
    g.cap("numeros", m.get("/numeros", DONO))

    # the credit stage: asked (waits in its own column), approved with us, then the proposal; a refused one; already approved in the bank's app
    def visitou(imovel: str) -> str:
        c = m.caso(imovel=imovel)
        m.ok(c, "designar", {"corretor_id": BR_A}, COORD)
        m.ok(c, "marcar_visita", {"data": m.dia(0)}, GERENTE)
        m.ok(c, "visita_resultado", {"aconteceu": True}, GERENTE)
        return c

    cred = visitou("AP001")
    g.cap("err_409_proposta_sem_credito", m.chamar("POST", f"/{cred}/comandos/registrar_proposta", GERENTE,
                                                  {"processo_id": "00000000-0000-4000-8000-0000000000c4", "forma_pagamento": "financiado", "expected_version": versao(cred)}))
    cmd("pedir_credito", {}, GERENTE, caso=cred)
    g.cap("ficha_credito", m.get(f"/{cred}", GERENTE))
    g.cap("err_409_proposta_esperando_credito", m.chamar("POST", f"/{cred}/comandos/registrar_proposta", GERENTE,
                                                        {"processo_id": "00000000-0000-4000-8000-0000000000c4", "expected_version": versao(cred)}))
    cmd("recusar_credito", {"proximo": "tentar_de_novo", "volta_em": m.dia(3)}, GERENTE, caso=cred)
    m.relogio.avancar(days=3)
    g.cap("lista_tarefas_credito", m.get("?aba=tarefas", GERENTE))
    cmd("aprovar_credito", {}, GERENTE, caso=cred)
    g.cap("ficha_credito_aprovado", m.get(f"/{cred}", GERENTE))
    cmd("registrar_proposta", {"processo_id": "00000000-0000-4000-8000-0000000000c4", "forma_pagamento": "financiado"}, GERENTE, "cmd_registrar_proposta_financiada", caso=cred)
    banco = visitou("AP001")
    cmd("credito_ja_aprovado", {}, GERENTE, caso=banco)
    recusado = visitou("AP001")
    m.ok(recusado, "pedir_credito", {}, GERENTE)
    cmd("recusar_credito", {"proximo": "pagar_a_vista"}, GERENTE, "cmd_recusar_credito_a_vista", caso=recusado)

    # documents of a lead: the checklist per stage (what is missing), a staff upload naming who should have collected it, the map of who should
    g.cap("documentos_lead", m.get(f"/{banco}/documentos", GERENTE))
    ini = g.cap("doc_upload_iniciar", m.chamar("POST", f"/{banco}/documentos/uploads", GERENTE, {
        "categoria": "identidade_comprador", "nome": "rg.pdf", "mime": "application/pdf", "tamanho_bytes": 4, "responsavel_coleta_tipo": "corretor",
        "responsavel_coleta_corretor_id": BR_A, "recebido_de_corretor_id": BR_A, "canal": "whatsapp"}))
    doc = ini.json()["data"]["documento_id"]
    url = f"/api/assistant/pre-venda/{banco}/documentos/{doc}/conteudo"
    assert m.client.request("PUT", url, content=b"%PDF", headers={"Authorization": "Bearer tok_ok", "Content-Type": "application/pdf",
                                                                 "X-Noctus-User-Assertion": m.assinar(GERENTE, "PUT", url, b"%PDF")}).status_code == 200
    g.cap("doc_confirmar", m.chamar("POST", f"/{banco}/documentos/{doc}/confirmar", GERENTE))
    g.cap("documentos_lead_com_identidade", m.get(f"/{banco}/documentos", GERENTE))
    g.cap("documentos_responsabilidades", m.get("/documentos/responsabilidades", COORD))
    g.cap("err_422_doc_sem_responsavel", m.chamar("POST", f"/{banco}/documentos/uploads", GERENTE, {
        "categoria": "matricula", "nome": "m.pdf", "mime": "application/pdf", "tamanho_bytes": 4}))

    # the sellers of the lead's imóvel: nothing known yet, brought from Vista, registered / fixed / taken off by hand, and the refusals
    m.com_vendedores()
    vend = f"/{banco}/vendedores"
    g.cap("vendedores_vazio", m.get(vend, GERENTE))
    g.cap("vendedores_admin_so_le", m.get(vend, LEITOR))
    dona = g.cap("vendedores_importar", m.chamar("POST", f"{vend}/importar", GERENTE, {})).json()["data"]["vendedores"][0]["id"]
    g.cap("vendedores", m.get(vend, GERENTE))
    g.cap("vendedor_editar", m.chamar("PUT", f"{vend}/{dona}", GERENTE, {"profissao": "Arquiteta", "conjuge": {"email": "bruno@exemplo.test"}}))
    g.cap("err_422_vendedor_cpf", m.chamar("PUT", f"{vend}/{dona}", GERENTE, {"cpf": "11111111111"}))
    g.cap("err_403_vendedor_admin", m.chamar("POST", vend, LEITOR, {"nome": "Carla Exemplo"}))
    g.cap("vendedor_tirar", m.chamar("POST", f"{vend}/{dona}/desvincular", GERENTE, {}))
    g.cap("vendedor_registrar", m.chamar("POST", vend, GERENTE, {"nome": "Carla Exemplo", "celular": "+5511988880001", "estado_civil": "casado",
                                                                 "conjuge": {"nome": "Davi Exemplo"}}))

    g.cap("put_configuracao", m.chamar("PUT", "/configuracao", DONO, {"versao_base": 1, "conteudo": {"ativo": True, "motivos": [{"chave": "sem_interesse", "rotulo": "Sem interesse"}]}}))
    g.cap("put_equipe", m.chamar("PUT", f"/equipe/{LEITOR}", DONO, {"papeis": ["gerencia"]}))

    # refusals
    versao = lambda c: m.servico.carregar(ORG, c).versao  # noqa: E731
    g.cap("err_401_sem_token", m.chamar("GET", "/eu", DONO, token=None))
    g.cap("err_403_papel", m.chamar("POST", f"/{novo}/comandos/marcar_visita", COORD, {"data": m.dia(1), "expected_version": versao(novo)}))
    g.cap("err_403_leitor_nao_comanda", m.chamar("POST", f"/{novo}/comandos/designar", LEITOR, {"corretor_id": BR_A, "expected_version": versao(novo)}))
    g.cap("err_404_membro_sem_papel", m.get(f"/{novo}", MEMBRO))
    g.cap("err_404_membro_lista", m.get("?aba=todos", MEMBRO))
    g.cap("err_409_versao", m.chamar("POST", f"/{novo}/comandos/designar", COORD, {"corretor_id": BR_A, "expected_version": 99}))
    g.cap("err_409_transicao", m.chamar("POST", f"/{novo}/comandos/cliente_respondeu", GERENTE, {"expected_version": versao(novo)}))
    g.cap("err_422_corretor", m.chamar("POST", f"/{novo}/comandos/designar", COORD, {"corretor_id": BR_INATIVO, "expected_version": versao(novo)}))
    m.ok(novo, "designar", {"corretor_id": BR_B}, COORD)
    g.cap("err_422_motivo", m.chamar("POST", f"/{novo}/comandos/encerrar", GERENTE, {"expected_version": versao(novo)}))
    g.cap("err_422_observacao", m.chamar("POST", f"/{novo}/comandos/encerrar", COORD, {"motivo_chave": "outro", "expected_version": versao(novo)}))
    g.cap("err_422_data_passada", m.chamar("POST", f"/{novo}/comandos/marcar_visita", GERENTE, {"data": m.dia(-400), "expected_version": versao(novo)}))
    g.cap("err_422_volta_hoje", m.chamar("POST", f"/{novo}/comandos/tentar_depois", GERENTE, {"volta_em": m.dia(0), "expected_version": versao(novo)}))
    g.cap("err_422_campo", m.chamar("POST", f"/{novo}/comandos/salvar_perfil", GERENTE, {"campos": {"inexistente": "x"}, "expected_version": versao(novo)}))

    # a lead added by hand: the sources to choose from, the case at once, the same person again (a re-entry), a refused source
    g.cap("origens", m.get("/origens", COORD))
    lead_novo = {"nome": "Cliente Manual", "telefone": "(11) 98888-0202", "origem": "zap", "imovel_codigo": "AP001", "corretor_id": BR_A}
    g.cap("lead_novo", m.chamar("POST", "/leads", COORD, lead_novo))
    g.cap("lead_reentrada", m.chamar("POST", "/leads", GERENTE, {"nome": "Cliente Manual", "telefone": "(11) 98888-0202", "origem": "site"}))
    g.cap("err_422_origem", m.chamar("POST", "/leads", COORD, {**lead_novo, "origem": "nao-existe"}))
    g.cap("err_403_leitor_nao_cria", m.chamar("POST", "/leads", LEITOR, lead_novo))

    # back-filling a late case (owner 2026-12-14): a lead that arrived days ago, its visit booked on a past day and hour, the visit that happened then
    atrasado = m.chamar("POST", "/leads", COORD, {"nome": "Cliente Atrasado", "telefone": "(11) 98888-0303", "origem": "zap", "chegou_em": "2026-11-28T14:20:00-03:00"})
    g.cap("lead_novo_chegou_antes", atrasado)
    tarde = atrasado.json()["data"]["caso_id"]
    m.ok(tarde, "designar", {"corretor_id": BR_A}, COORD)
    cmd("marcar_visita", {"data": "2026-12-02", "hora": "15:00"}, GERENTE, "cmd_marcar_visita_no_passado", caso=tarde)
    cmd("visita_resultado", {"aconteceu": True, "realizada_em": "2026-12-02T15:30:00-03:00"}, GERENTE, "cmd_visita_resultado_no_passado", caso=tarde)
    m.ok(novo, "marcar_visita", {"data": m.dia(0)}, GERENTE)
    g.cap("err_422_visita_no_futuro", m.chamar("POST", f"/{novo}/comandos/visita_resultado", GERENTE,
                                              {"aconteceu": True, "realizada_em": "2027-01-10T10:00:00-03:00", "expected_version": versao(novo)}))

    return g.itens


def test_goldens_em_dia():
    atual = construir()
    if os.environ.get("NOC_UPDATE_GOLDENS") == "1":
        PASTA.mkdir(parents=True, exist_ok=True)
        for velho in PASTA.glob("*.json"):
            velho.unlink()
        for nome, valor in atual.items():
            (PASTA / f"{nome}.json").write_text(json.dumps(valor, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    em_disco = {p.stem: json.loads(p.read_text()) for p in PASTA.glob("*.json")} if PASTA.exists() else {}
    assert set(em_disco) == set(atual), f"orphaned: {sorted(set(em_disco) - set(atual))} missing: {sorted(set(atual) - set(em_disco))}"
    for nome in atual:
        assert em_disco[nome] == json.loads(json.dumps(atual[nome], sort_keys=True)), f"golden {nome} is stale (NOC_UPDATE_GOLDENS=1)"


def test_goldens_deterministicos():
    assert construir() == construir()
