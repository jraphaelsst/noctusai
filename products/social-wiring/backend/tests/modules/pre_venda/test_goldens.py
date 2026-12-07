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

from .conftest import CORRETOR_A, CORRETOR_B, COORD, DONO, PC, SEM_PAPEL, Mundo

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
    m.configurar(roteiros=[{"chave": "primeiro_contato", "titulo": "Primeiro contato", "quando_usar": "Cliente acabou de chegar", "mensagens": ["Olá {nome}, vi seu interesse no imóvel {imovel}."],
                            "proxima_acao": "Registrar o contato"}],
                 motivos=[{"chave": "sem_interesse", "rotulo": "Sem interesse"}], prazos={"primeiro_contato_horas": 2, "coordenacao_horas": 24, "aceite_horas": 4})
    m.repo.gravar_papeis("00000000-0000-4000-8000-0000000000a1", SEM_PAPEL, [], "t")

    g.cap("eu_contato", m.get("/eu", PC))
    g.cap("configuracao", m.get("/configuracao", DONO))
    g.cap("equipe", m.get("/equipe", COORD))
    cid = m.caso(imovel="AP001")
    g.cap("lista_contato", m.get("?fila=contato", PC))
    g.cap("ficha_novo", m.get(f"/{cid}", PC))

    def cmd(nome: str, corpo: dict, user: str, golden: str | None = None) -> None:
        corpo = {**corpo, "expected_version": m.servico.carregar("00000000-0000-4000-8000-0000000000a1", cid).versao}
        r = m.chamar("POST", f"/{cid}/comandos/{nome}", user, corpo)
        assert r.status_code == 200, (nome, r.text)
        g.cap(golden or f"cmd_{nome}", r)
        m.relogio.avancar(minutes=7)

    cmd("registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
    cmd("classificar_contato", {"tipo_contato": "comprador"}, PC)
    cmd("salvar_perfil", {"campos": {"operacao": "comprar", "regiao": "Centro", "quartos": "3 quartos"}}, PC)
    cmd("definir_etapa", {"para": "perfil_basico"}, PC)
    g.cap("ficha_perfil_basico", m.get(f"/{cid}", PC))
    cmd("encaminhar", {"proximo_passo": "Ligar amanhã cedo", "interesse": "Apartamento de 3 quartos", "temperatura": "quente"}, PC)
    g.cap("lista_coordenacao", m.get("?fila=coordenacao", COORD))
    cmd("registrar_cobranca", {}, COORD)
    g.cap("ficha_cobranca", m.get(f"/{cid}", COORD))
    cmd("designar", {"user_id": CORRETOR_A}, COORD)
    g.cap("ficha_aguardando_aceite", m.get(f"/{cid}", CORRETOR_A))
    cmd("recusar", {"motivo": "Fora da minha região"}, CORRETOR_A)
    cmd("designar", {"user_id": CORRETOR_B}, COORD, "cmd_designar_novamente")
    cmd("aceitar", {}, CORRETOR_B)
    cmd("agendar_visita", {"data": "2026-12-20T10:00:00+00:00"}, CORRETOR_B)
    cmd("visita_resultado", {"resultado": "realizada_com_interesse"}, CORRETOR_B)
    cmd("registrar_proposta", {"processo_id": "00000000-0000-4000-8000-0000000000c3"}, CORRETOR_B)
    g.cap("ficha_proposta", m.get(f"/{cid}", CORRETOR_B))
    cmd("proposta_desfeita", {"processo_id": "00000000-0000-4000-8000-0000000000c3"}, COORD)
    cmd("devolver", {"motivo": "Cliente pediu outra região"}, CORRETOR_B)
    cmd("devolver_ao_contato", {"motivo": "Faltou conversar sobre o prazo"}, COORD)
    cmd("sugerir_descarte", {"motivo_chave": "sem_interesse"}, PC)
    cmd("recusar_descarte", {"motivo": "Vamos tentar mais uma vez"}, COORD)
    cmd("sugerir_descarte", {"motivo": "Sem retorno"}, PC, "cmd_sugerir_descarte_novamente")
    g.cap("ficha_descarte_pendente", m.get(f"/{cid}", COORD))
    cmd("confirmar_descarte", {}, COORD)
    g.cap("ficha_encerrado", m.get(f"/{cid}", COORD))
    g.cap("lista_encerrados", m.get("?situacao=encerrados", COORD))
    cmd("reabrir", {"motivo": "Cliente voltou"}, COORD)
    g.cap("conversa", m.get(f"/{cid}/conversa", DONO))

    outro = m.caso(imovel="AP002")
    m.ok(outro, "classificar_contato", {"tipo_contato": "fornecedor"}, PC)
    r = m.chamar("POST", f"/{outro}/comandos/sugerir_descarte", PC, {"motivo": "Prestador de serviço", "desfecho": "nao_e_lead",
                                                                     "expected_version": m.servico.carregar("00000000-0000-4000-8000-0000000000a1", outro).versao})
    g.cap("cmd_sugerir_descarte_nao_e_lead", r)
    g.cap("lista_outros", m.get("?fila=outros", COORD))

    g.cap("put_configuracao", m.chamar("PUT", "/configuracao", DONO, {"versao_base": 1, "conteudo": {"ativo": True, "motivos": [{"chave": "sem_interesse", "rotulo": "Sem interesse"}]}}))
    g.cap("put_equipe", m.chamar("PUT", f"/equipe/{SEM_PAPEL}", DONO, {"papeis": ["primeiro_contato"]}))

    # refusals
    g.cap("err_401_sem_token", m.chamar("GET", "/eu", DONO, token=None))
    g.cap("err_403_papel", m.chamar("POST", f"/{outro}/comandos/encaminhar", COORD, {"proximo_passo": "x", "expected_version": 1}))
    g.cap("err_404_corretor_nao_designado", m.get(f"/{outro}", CORRETOR_A))
    g.cap("err_409_versao", m.chamar("POST", f"/{outro}/comandos/registrar_contato", PC, {"canal": "whatsapp", "resultado": "respondeu", "expected_version": 1}))
    g.cap("err_409_transicao", m.chamar("POST", f"/{outro}/comandos/aceitar", DONO, {"expected_version": m.servico.carregar("00000000-0000-4000-8000-0000000000a1", outro).versao}))
    g.cap("err_422_resumo", m.chamar("POST", f"/{cid}/comandos/encaminhar", PC, {"expected_version": m.servico.carregar("00000000-0000-4000-8000-0000000000a1", cid).versao}))
    g.cap("err_422_campo", m.chamar("POST", f"/{cid}/comandos/salvar_perfil", PC, {"campos": {"inexistente": "x"}, "expected_version": m.servico.carregar("00000000-0000-4000-8000-0000000000a1", cid).versao}))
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
