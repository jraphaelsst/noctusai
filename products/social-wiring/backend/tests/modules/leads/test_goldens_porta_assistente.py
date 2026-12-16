"""Anti-drift proof of the assistant leads door: the REAL routers are walked through the screens' questions and every answer is written as a
golden to `products/social-wiring/projects/leads-relatorios-goldens/*.json`; the assistant screens are tested against copies of those files.
This suite FAILS when a golden is stale, missing or orphaned: regenerate with
`NOC_UPDATE_GOLDENS=1 pytest tests/modules/leads/test_goldens_porta_assistente.py` and commit the files (and the assistant's copies).

Every person, phone, property and figure is INVENTED. The fixture ids are fixed (`00000000-0000-4000-8000-...`) so the same canal has the same id
in every golden; generated ids and instants are replaced by their ordinal."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from uuid import UUID

from app.modules.leads.relatorios import servico
from tests.modules.leads.test_porta_assistente import BASE, ORG, _app
from tests.modules.pre_venda.test_goldens import _golden

CONTRACT_OF = ("products/social-wiring/projects/leads-relatorios-goldens/**",)
PASTA = Path(__file__).resolve().parents[6] / "products" / "social-wiring" / "projects" / "leads-relatorios-goldens"

_FIXO = "00000000-0000-4000-8000-"
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
_ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)?$")


def _id(n: int) -> str:
    return f"{_FIXO}{n:012d}"


TRAFEGO, SITE, PORTAL, ANTIGO = _id(11), _id(12), _id(13), _id(14)
ANA, BIA = _id(21), _id(22)
CORRETOR_A, CORRETOR_B = _id(31), _id(32)


def _normalizar(valor: Any) -> Any:
    ids: dict[str, str] = {}
    tempos: dict[str, str] = {}

    def texto(t: str) -> str:
        if _ISO.match(t):
            return tempos.setdefault(t, f"2026-12-01T12:00:{len(tempos):02d}+00:00")
        return _UUID.sub(lambda m: m.group(0) if m.group(0).startswith(_FIXO) else ids.setdefault(m.group(0), f"00000000-0000-4000-9000-{len(ids) + 1:012d}"), t)

    def rec(v: Any) -> Any:
        if isinstance(v, dict):
            return {k: rec(x) for k, x in v.items()}
        if isinstance(v, list):
            return [rec(x) for x in v]
        return texto(v) if isinstance(v, str) else v

    return rec(valor)


def _canal(i: str, slug: str, label: str, ordem: int, **k: Any) -> dict[str, Any]:
    return {"id": i, "org_id": ORG, "slug": slug, "label": label, "categoria": "portal", "cor": None, "ativo": True, "ordem": ordem,
            "created_at": "2026-01-01T12:00:00+00:00", "updated_at": None, **k}


def _pessoa(i: str, nome: str, **k: Any) -> dict[str, Any]:
    return {"id": i, "org_id": ORG, "nome": nome, "nome_norm": nome.upper(), "cor": None, "ativo": True, "created_at": "2026-01-01T12:00:00+00:00",
            "updated_at": None, **k}


def _lead(n: int, dia: str, cliente: str | None, **k: Any) -> dict[str, Any]:
    return {
        "id": _id(100 + n), "org_id": ORG, "data_entrada": dia, "ano": int(dia[:4]), "mes": int(dia[5:7]), "codigo_imovel": "AP001", "tipo_lead": "novo",
        "cliente_nome": cliente, "contato": f"(11) 90000-00{n:02d}", "contato_tipo": "telefone", "origem_id": TRAFEGO, "origem_raw": None,
        "corretor_id": CORRETOR_A, "atendente_id": None, "atendente_raw": None, "transacao": "venda", "temperatura": None, "anuncio_tier": None,
        "observacoes": None, "needs_review": False, "created_at": f"{dia}T12:00:{n:02d}+00:00", "updated_at": None, "imoveis_oferecidos": [], **k,
    }


def _mundo():
    m = _app()
    m.db.set_table_data("lead_sources", [
        _canal(TRAFEGO, "meta-lead-ads", "Tráfego pago", 1), _canal(SITE, "site", "Site", 2), _canal(PORTAL, "portal", "Portal Exemplo", 3),
        _canal(ANTIGO, "antigo", "Canal antigo", 4, ativo=False),
    ])
    m.db.set_table_data("lead_source_aliases", [
        {"id": _id(41), "org_id": ORG, "alias": "PORTAL EX", "alias_norm": "PORTAL EX", "source_id": PORTAL, "origem": "manual", "created_at": "2026-01-01T12:00:00+00:00"},
    ])
    m.db.set_table_data("lead_atendentes", [_pessoa(ANA, "Ana Teste"), _pessoa(BIA, "Bia Teste")])
    m.db.set_table_data("lead_atendente_aliases", [])
    m.db.set_table_data("lead_corretores", [_pessoa(CORRETOR_A, "Corretor A"), _pessoa(CORRETOR_B, "Corretor B")])
    m.db.set_table_data("imovel_registry", [{"org_id": ORG, "codigo_canonical": c} for c in ("AP001", "AP002")])
    leads = [
        _lead(1, "2026-11-30", "Cliente Um", temperatura="quente", atendente_id=ANA, anuncio_tier="super_destaque", observacoes="Quer visitar no sábado."),
        _lead(2, "2026-11-28", "Cliente Dois", origem_id=SITE, corretor_id=CORRETOR_B, transacao="locacao", temperatura="morno", tipo_lead="retorno"),
        _lead(3, "2026-11-20", None, origem_id=None, origem_raw="PLACA AZUL", corretor_id=None, transacao=None, tipo_lead="desconhecido", needs_review=True, codigo_imovel=None),
        _lead(4, "2026-11-12", "Cliente Quatro", origem_id=PORTAL, atendente_raw="BEATRIZ", codigo_imovel="AP002", temperatura="frio"),
        _lead(5, "2026-11-03", "Cliente Cinco", atendente_raw="beatriz", codigo_imovel="AP002"),
        _lead(6, "2026-10-15", "Cliente Seis"),
    ]
    m.db.set_table_data("leads", leads)
    m.db.set_table_data("vw_lead_funil", [
        {**{k: r[k] for k in ("org_id", "data_entrada", "origem_id", "atendente_id", "corretor_id", "transacao", "tipo_lead", "temperatura", "anuncio_tier", "codigo_imovel")},
         "lead_id": r["id"], "visitou": i < 3, "propostas": 1 if i < 2 else 0, "vendas": 1 if i == 0 else 0}
        for i, r in enumerate(leads)
    ])
    m.db.set_table_data("vw_lead_processo_venda", [
        {"org_id": ORG, "processo_id": _id(201), "lead_id": leads[0]["id"], "encerrado_em": "2026-11-30T18:00:00+00:00", "valor_centavos": 85_000_000, "imovel_codigo": "AP001"},
    ])
    return m


def construir() -> dict[str, dict[str, Any]]:
    m, itens = _mundo(), {}

    def cap(nome: str, metodo: str, caminho: str, corpo: Any = None, status: int = 200, app: Any = None) -> Any:
        r = (app or m).c.request(metodo, f"{BASE}{caminho}", json=corpo)
        assert r.status_code == status, (nome, r.status_code, r.text)
        itens[nome] = _normalizar(_golden(r))
        return r.json()

    cap("opcoes", "GET", "/opcoes")
    cap("tabela_mes", "GET", "?visao=mes&ref=2026-11-30")
    cap("tabela_semana", "GET", "?visao=semana&ref=2026-11-30")
    cap("tabela_filtrada", "GET", f"?visao=livre&de=2026-10-01&ate=2026-11-30&origem_id={TRAFEGO}&corretor_id={CORRETOR_A}&q=Cliente")
    cap("tabela_vazia", "GET", "?visao=mes&ref=2025-01-15")
    cap("lead_editado", "PATCH", f"/{_id(103)}", {"origem_id": SITE, "cliente_nome": "Cliente Três", "temperatura": "morno"})
    cap("err_imovel_desconhecido", "PATCH", f"/{_id(101)}", {"codigo_imovel": "ZZ999"}, 422)
    cap("lead_novo", "POST", "", {
        "data_entrada": "2026-11-30", "codigo_imovel": "AP002", "origem_id": SITE, "atendente_id": BIA, "corretor_id": CORRETOR_B, "cliente_nome": "Cliente Novo",
        "contato": "(11) 90000-0099", "transacao": "venda", "tipo_lead": "novo", "temperatura": "quente", "anuncio_tier": "destaque", "observacoes": "Ligou hoje.",
    }, 201)

    cap("relatorios_vazio", "GET", "/relatorios")
    mensal, _ = servico.gerar(m.db, servico.FonteSupabase(m.db), UUID(ORG), "mensal", *_novembro(), origem="agendado")
    servico.registrar_evento(m.db, UUID(ORG), "entrega_whatsapp", run_id=mensal["id"], canal="whatsapp", resultado="simulado", data={"implantacao": False})
    servico.registrar_evento(m.db, UUID(ORG), "entrega_ignorada", run_id=mensal["id"], canal="email", resultado="nao_configurado")
    servico.registrar_evento(m.db, UUID(ORG), "entrega_falhou", run_id=mensal["id"], canal="whatsapp", resultado="excecao: TimeoutError", data={"implantacao": True})
    cap("relatorio_mensal", "GET", f"/relatorios/{mensal['id']}")
    cap("relatorio_gerado", "POST", "/relatorios", {"de": "2026-11-01", "ate": "2026-11-15", "filtros": {"canal_id": [TRAFEGO], "transacao": "venda"}}, 201)
    cap("relatorios", "GET", "/relatorios")
    cap("err_periodo_invertido", "POST", "/relatorios", {"de": "2026-11-15", "ate": "2026-11-01", "filtros": {}}, 422)

    cap("configuracao_desligada", "GET", "/relatorios/configuracao")
    cap("configuracao_gravada", "PUT", "/relatorios/configuracao",
        {"semanal_ativo": True, "mensal_ativo": False, "entregar_whatsapp": True, "entregar_email": True, "emails": ["dono@example.com"]})
    cap("err_email_invalido", "PUT", "/relatorios/configuracao", {"emails": ["sem-arroba"]}, 422)
    cap("err_403_nao_dono", "GET", "/relatorios/configuracao", status=403, app=_app(papeis=("gerencia",)))

    cap("canais", "GET", "/canais")
    cap("atendentes", "GET", "/atendentes")
    cap("atendente_novo", "POST", "/atendentes", {"nome": "Caio Teste"}, 201)
    cap("err_nome_repetido", "POST", "/atendentes", {"nome": "ana teste"}, 409)
    cap("atendente_desligado", "PATCH", f"/atendentes/{ANA}", {"ativo": False})
    cap("apelido_de_atendente", "POST", "/atendentes/apelidos", {"texto": "BEATRIZ", "item_id": BIA}, 201)
    cap("apelido_de_canal_tirado", "DELETE", f"/canais/apelidos/{_id(41)}")
    return itens


def _novembro():
    from datetime import date

    return date(2026, 11, 1), date(2026, 11, 30)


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
        assert em_disco[nome] == json.loads(json.dumps(atual[nome])), f"golden {nome} is stale (NOC_UPDATE_GOLDENS=1)"


def test_goldens_deterministicos():
    assert construir() == construir()
