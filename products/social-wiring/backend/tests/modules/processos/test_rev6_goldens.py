"""rev6 § 2 -- anti-drift proof. The REAL HTTP app (Fakes behind it) is walked through whole sales and EVERY request body and response is
written as a golden to `products/assistant/frontend/src/processos/__goldens__/*.json`; the assistant's vitest renders its screens FROM them
and asserts that the bodies the UI builds deep-equal the golden requests. This suite FAILS when a golden on disk is stale (or missing, or
orphaned): regenerate with `NOC_UPDATE_GOLDENS=1 pytest tests/modules/processos/test_rev6_goldens.py` and commit the files.

Golden = `{"request": {method, path, body}, "response": {status, body}}`; `path` is the BROWSER's (`/api/processos/...`, what the BFF takes).
Names: one per read (`eu`, `catalogo`, `lista_staff`, ...), `ficha_<estado>` / `status_<estado>` per state, `ficha_<etapa>__<subetapa>` per step
state, `cmd_<evento>` per command, `err_<code>` per refusal. Ids and instants are DETERMINISTIC: every uuid / ISO instant is replaced by its
ordinal in the golden (`...0001`, `2026-12-01T12:00:01+00:00`); dates come from a fixed clock; the people are invented."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, JOSI, ORG, ROSTER_A, Mundo, composicao_a_vista, composicao_financiada, proposta
from .jornada import Jornada, fx

#: the files this suite reads live in the assistant: a change there must run it (contract_of.py)
CONTRACT_OF = ("products/assistant/frontend/src/processos/__goldens__/**",)

RAIZ = Path(__file__).resolve().parents[6]
PASTA = RAIZ / "products" / "assistant" / "frontend" / "src" / "processos" / "__goldens__"
CLOCK = datetime(2026, 12, 7, 15, 0, 0, tzinfo=timezone.utc)
#: CLOCK as data beside the goldens: the assistant's vitest pins its "today" to it (processos/testing/relogio.ts), so a golden carrying a
#: date relative to CLOCK (a proposal valid until CLOCK + 10 days) never turns into the past on the real calendar. Not `*.json`: not a golden.
RELOGIO = PASTA / "relogio.txt"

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
    caminho = req.url.path.replace("/api/assistant/processos", "/api/processos") + (f"?{req.url.query.decode()}" if req.url.query else "")
    try:
        resposta = resp.json()
    except ValueError:
        resposta = None
    return {"request": {"method": req.method, "path": caminho, "body": corpo}, "response": {"status": resp.status_code, "body": resposta}}


class Colecao:
    def __init__(self) -> None:
        self.itens: dict[str, dict[str, Any]] = {}

    def cap(self, nome: str, resp: Any, *, sobrescrever: bool = False) -> None:
        if nome not in self.itens or sobrescrever:
            self.itens[nome] = _normalizar(_golden(resp))


def _rev8(c: Colecao) -> None:
    """rev8: a dated world (events rewritten to fixed days) -> the list with status/progresso/facets, the metrics, the refusals. Deterministic."""
    from .test_rev8_metricas import cenario, mundo_com_responsavel_e_prazo

    w = cenario()
    m = w["m"]
    m.repo.permissoes[(ORG, "22222222-2222-4222-8222-222222222222")] = {"minuta.aprovar", "processos.responsavel"}
    c.cap("lista_status_staff", m.get("?situacao=todos&limit=100", GILSON))
    c.cap("lista_status_corretor", m.get("?situacao=todos&limit=100", CORRETOR_A))
    c.cap("lista_filtrada_status", m.get("?situacao=todos&status=nova,concluida", GILSON))
    c.cap("lista_filtrada_pessoa", m.get("?situacao=todos&pessoa=22222222-2222-4222-8222-222222222222", GILSON))
    c.cap("ficha_com_progresso", m.get(f"/{w['ids']['D']}", GILSON))
    c.cap("metricas_30d", m.get("/metricas?periodo=30d", GILSON))
    c.cap("metricas_tudo", m.get("/metricas?periodo=tudo", GILSON))
    c.cap("metricas_12m", m.get("/metricas?periodo=12m", GILSON))
    c.cap("err_metricas_corretor", m.get("/metricas", CORRETOR_A))
    c.cap("err_metricas_periodo", m.get("/metricas?periodo=coisa", GILSON))
    c.cap("err_lista_status_invalido", m.get("?status=nao_existe", GILSON))
    c.cap("err_lista_pessoa_corretor", m.get("?pessoa=22222222-2222-4222-8222-222222222222", CORRETOR_A))
    from .conftest import composicao_financiada
    outro = m.registrar(CORRETOR_A, imovel_codigo="AP008", comprador_nome="Comprador G", composicao=composicao_financiada(banco="outro", banco_texto="Banco Pequeno S.A."))
    c.cap("ficha_banco_outro", m.get(f"/{outro}", GILSON))
    c.cap("status_banco_outro", m.get(f"/{outro}/status", CORRETOR_A))
    c.cap("propostas_banco_outro", m.get(f"/{outro}/propostas", GILSON))
    vazio = mundo_com_responsavel_e_prazo(vazio=True)
    c.cap("metricas_vazio", vazio.get("/metricas?periodo=30d", GILSON))


def _extracao_e_minuta(c: Colecao) -> None:
    """2026-12-11: a document read on confirm, the team's confirmation of what was read, and 'Gerar minuta' answering what is missing."""
    m = Mundo(clock=lambda: CLOCK)
    pid = m.registrar(validade=(CLOCK + timedelta(days=10)).date().isoformat())
    m.aceitar(pid)
    m.abrir_contrato(pid)
    dados = b"%PDF-1.4 identidade"
    c.cap("documentos_coleta", m.get(f"/{pid}/documentos/coleta", GILSON))
    c.cap("err_422_doc_sem_responsavel", m.post(f"/{pid}/documentos/uploads", {"parte": "comprador", "tipo": "pessoal", "nome": "rg.pdf",
                                                "mime": "application/pdf", "tamanho_bytes": len(dados), "categoria": "identidade_comprador"}, GILSON))
    r = m.post(f"/{pid}/documentos/uploads", {"parte": "comprador", "tipo": "pessoal", "nome": "rg.pdf", "mime": "application/pdf",
                                             "tamanho_bytes": len(dados), "categoria": "identidade_comprador",
                                             "responsavel_coleta_tipo": "corretor", "responsavel_coleta_corretor_id": ROSTER_A, "canal": "whatsapp"}, GILSON)
    doc = r.json()["data"]["documento_id"]
    m.chamar("PUT", f"/{pid}/documentos/{doc}/conteudo", GILSON, raw=dados, headers={"Content-Type": "application/pdf"})
    c.cap("doc_confirmar_com_leitura", m.post(f"/{pid}/documentos/{doc}/confirmar", {}, GILSON))
    c.cap("doc_extracao", m.get(f"/{pid}/documentos/{doc}/extracao", GILSON))
    c.cap("documentos_com_leitura", m.get(f"/{pid}/documentos", GILSON))
    ext = m.repo.listar_extracoes(ORG, pid, doc)[0]
    c.cap("partes_dados_confirmar", m.post(f"/{pid}/partes/comprador/dados", {"extracao_id": ext["extracao_id"], "campos": {
        "nome_oficial": "FULANO DE TAL SILVA", "cpf": "11144477735"}}, GILSON))
    c.cap("doc_extracao_confirmada", m.get(f"/{pid}/documentos/{doc}/extracao", GILSON))
    c.cap("partes_dados", m.get(f"/{pid}/partes/dados", GILSON))
    c.cap("minuta_prontidao", m.get(f"/{pid}/minuta/prontidao", GILSON))
    c.cap("err_dados_faltando", m.post(f"/{pid}/minuta/gerar", {"expected_version": m.servico.carregar(ORG, pid).versao}, GILSON))


def _atendimento_da_venda(c: Colecao) -> None:
    """2026-12-14: the sale linked to its card_hub atendimento: what the card answers, what still stops the contract, the difference shown, the
    candidates, and the team taking the link off and making it again."""
    from app.modules.processos.atendimentos import Arquivos, Conferencia
    from tests.modules.card_hub import contrato_gerador_fixtures as gerador

    from .test_vinculo_atendimento import atendimento, confirmar, venda

    m = Mundo(clock=lambda: CLOCK)
    pid = venda(m, documentos=False, leads=())
    ligado = m.servico.carregar(ORG, pid).atendimento["atendimento_id"]
    m.documentar(pid, menos=("identidade_vendedor", "matricula", "iptu", "cnd_condominio"))
    m.atendimentos.guardados[ligado] = Arquivos(clientes={gerador.vendedor().cliente_id: {"cnh": ("d0d0d0d0-0000-4000-8000-000000000001",)}},
                                                imovel={"matricula": ("d0d0d0d0-0000-4000-8000-000000000002",)})
    m.atendimentos.conferencia = Conferencia(a_conferir=("Vendedor — RG",))
    confirmar(m, pid, "vendedor", {"cpf": gerador.vendedor().cpf, "profissao": "Engenheiro"})
    atendimento(m, imoveis=("AP002",), imovel_negociado="AP002")
    c.cap("atendimentos_da_venda", m.get(f"/{pid}/atendimentos", GILSON))
    c.cap("documentos_do_atendimento", m.get(f"/{pid}/documentos-do-atendimento", GILSON))
    c.cap("ficha_com_atendimento", m.get(f"/{pid}", GILSON))
    c.cap("minuta_prontidao_com_atendimento", m.get(f"/{pid}/minuta/prontidao", GILSON))
    c.cap("minuta_prontidao_documentos_faltando", m.get(f"/{pid}/minuta/prontidao", GILSON))   # 2026-12-16: a warning, never a 422
    m.documentar(pid)
    c.cap("minuta_prontidao_pronta", m.get(f"/{pid}/minuta/prontidao", GILSON))
    c.cap("cmd_vinculo_do_atendimento_corrigido", m.comando(pid, "vinculo_do_atendimento_corrigido", {"atendimento_id": None}, GILSON))
    c.cap("atendimentos_sem_vinculo", m.get(f"/{pid}/atendimentos", GILSON))
    c.cap("documentos_do_atendimento_sem_vinculo", m.get(f"/{pid}/documentos-do-atendimento", GILSON))
    c.cap("cmd_atendimento_vinculado", m.comando(pid, "atendimento_vinculado", {"atendimento_id": ligado, "contrato_id": None}, GILSON))


def _certidao_vencida(c: Colecao) -> None:
    """2026-12-16: the sale's certidões were uploaded 30 days ago (issue day = day 1, so today is day 31): every certidão row is `vencida` with
    its dates, on the checklist and in the readiness, and the contract still only warns."""
    from .test_minuta_documentos import venda as venda_simples

    agora = [CLOCK - timedelta(days=30)]
    m = Mundo(clock=lambda: agora[0])
    pid = venda_simples(m)
    m.gerador.hoje = m.servico.hoje
    agora[0] = CLOCK
    c.cap("ficha_certidao_vencida", m.get(f"/{pid}", GILSON))
    c.cap("minuta_prontidao_certidao_vencida", m.get(f"/{pid}/minuta/prontidao", GILSON))


def _conjuge_na_minuta(c: Colecao) -> None:
    """2026-12-17: where each spouse of the contract came from: the card's (no spouse fact on the sale yet, the screen warns), then the sale's."""
    from .test_envolvidos import BRUNO, CARLA, conjuge
    from .test_minuta_qualificacao_venda import carla, venda_casada

    m = Mundo(clock=lambda: CLOCK)
    pid = venda_casada(m)
    c.cap("minuta_prontidao_conjuge_do_atendimento", m.get(f"/{pid}/minuta/prontidao", GILSON))
    m.atendimentos.qualificados[CARLA] = carla()
    conjuge(m, pid, BRUNO, CARLA, data_casamento="2010-02-03")
    c.cap("minuta_prontidao_conjuge_da_venda", m.get(f"/{pid}/minuta/prontidao", GILSON))


def _partes_leads(c: Colecao) -> None:
    """2026-12-16: each party of the sale linked to its Social Wiring person: the proposal's person suggested, the masked dropdown, the link,
    the files SW holds for the seller counting in the checklist, and the team taking a person off."""
    from datetime import date

    from app.modules.card_hub.contrato_gerador.dados import Certidao
    from app.modules.processos.leads_das_partes import DocumentoSW, PessoaSW

    m = Mundo(clock=lambda: CLOCK)
    pid = m.registrar()
    caso = m.lead.carregar(ORG, m.servico.carregar(ORG, pid).caso_id)
    vendedora = "5e5e5e5e-0000-4000-8000-000000000001"
    m.leads_sw.adicionar(ORG, PessoaSW(caso.cliente_id, "Compradora Exemplo", "+5511900001111", "compradora@exemplo.invalid", lead_status="em_atendimento",
                                       corretor="Corretor A", lead_em="2026-12-01T10:00:00+00:00"))
    m.leads_sw.adicionar(ORG, PessoaSW(vendedora, "Vendedora Exemplo", "+5511900002222", "vendedora@exemplo.invalid", "529.982.247-25", "12.345.678-9",
                                       lead_status="captacao", corretor="Corretor B", lead_em="2026-11-20T10:00:00+00:00"),
                         arquivos=[DocumentoSW("cliente", "d0d0d0d0-0000-4000-8000-0000000000c1", vendedora, "cnh", "cnh-vendedora.pdf"),
                                   DocumentoSW("certidao", "d0d0d0d0-0000-4000-8000-0000000000c2", vendedora, "tjsp_esaj", "Certidão TJSP")],
                         certidoes=[Certidao(tipo="tjsp_esaj", resultado="negativa", numero=None, emitida_em=date(2026, 12, 1), validade_ate=None,
                                             consulta_tipo_documento="cpf", resultado_id="d0d0d0d0-0000-4000-8000-0000000000c2")])
    c.cap("partes_leads_vazio", m.get(f"/{pid}/partes/leads", GILSON))
    from app.modules.processos.atendimentos import Atendimento
    from app.modules.processos.leads_das_partes import ConsultaSolta

    m.atendimentos.adicionar(ORG, Atendimento(id="a7a7a7a7-0000-4000-8000-000000000001", cliente_id=vendedora, cliente_nome="Vendedora Exemplo",
                                              imoveis=("AP001",), criado_em="2026-12-01T10:00:00+00:00"))
    m.leads_sw.soltas[ORG] = [ConsultaSolta("c5c5c5c5-0000-4000-8000-000000000001", "VENDEDORA EXEMPLO", "52998224725", "cpf", CLOCK.isoformat(), 12)]
    c.cap("documentos_dos_leads_sem_vinculo", m.get(f"/{pid}/documentos-dos-leads", GILSON))
    c.cap("partes_leads_busca", m.get(f"/{pid}/partes/leads/busca?q=vendedora", GILSON))
    c.cap("cmd_parte_vinculada_ao_lead", m.comando(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": vendedora}, GILSON))
    c.cap("partes_leads", m.get(f"/{pid}/partes/leads", GILSON))
    c.cap("certidoes_soltas", m.get(f"/{pid}/partes/leads/certidoes-soltas", GILSON))
    c.cap("certidao_solta_vinculada", m.post(f"/{pid}/partes/leads/certidoes-soltas/c5c5c5c5-0000-4000-8000-000000000001/vincular", {"cliente_id": vendedora}, GILSON))
    c.cap("partes_leads_cadastro", m.post(f"/{pid}/partes/leads/cadastro", {"nome": "Pessoa Nova Exemplo", "telefone": "(11) 90000-3333"}, GILSON))
    c.cap("err_cadastro_sem_contato", m.post(f"/{pid}/partes/leads/cadastro", {"nome": "Pessoa Nova Exemplo"}, GILSON))
    c.cap("documentos_dos_leads", m.get(f"/{pid}/documentos-dos-leads", GILSON))
    c.cap("err_parte_ja_vinculada", m.comando(pid, "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": vendedora}, GILSON))
    c.cap("cmd_vinculo_da_parte_corrigido", m.comando(pid, "vinculo_da_parte_corrigido", {"lado": "vendedor", "cliente_id": vendedora}, GILSON))


def _envolvidos(c: Colecao) -> None:
    """2026-12-16: everyone of the sale and their role. The qualification (after the accept) asks the estado civil first, then the spouse;
    the spouse is recorded IN THIS SALE; a company is a party (searched / created by CNPJ) with its legal representative."""
    from app.modules.processos.leads_das_partes import EmpresaSW, PessoaSW

    m = Mundo(clock=lambda: CLOCK)
    pid = m.registrar()
    vendedora, conjuge, procurador = ("5e5e5e5e-0000-4000-8000-0000000000e1", "5e5e5e5e-0000-4000-8000-0000000000e2",
                                      "5e5e5e5e-0000-4000-8000-0000000000e3")
    empresa = "e1e1e1e1-0000-4000-8000-000000000001"
    for cid, nome, ec in ((vendedora, "Vendedora Exemplo", "casado"), (conjuge, "Conjuge Exemplo", "casado"), (procurador, "Procurador Exemplo", None)):
        m.leads_sw.adicionar(ORG, PessoaSW(cid, nome, estado_civil=ec))
    m.leads_sw.adicionar_empresa(ORG, EmpresaSW(empresa, "11222333000181", "Empresa Exemplo LTDA"))
    m.comando(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": vendedora}, GILSON)
    c.cap("partes_envolvidos_vazio", m.get(f"/{pid}/partes/envolvidos", GILSON))
    m.aceitar(pid)
    c.cap("partes_envolvidos_qualificacao", m.get(f"/{pid}/partes/envolvidos", GILSON))
    c.cap("cmd_conjuge_vinculado", m.comando(pid, "conjuge_vinculado", {"conjuge_de": vendedora, "cliente_id": conjuge,
                                                                        "regime_de_bens": "comunhao_parcial", "data_casamento": "2015-05-20"}, GILSON))
    c.cap("partes_empresas_busca", m.get(f"/{pid}/partes/empresas/busca?q=exemplo", GILSON))
    c.cap("partes_empresas_cadastro", m.post(f"/{pid}/partes/empresas/cadastro", {"cnpj": "11.444.777/0001-61", "razao_social": "Outra Exemplo LTDA"}, GILSON))
    m.comando(pid, "participante_vinculado", {"papel": "comprador", "tipo": "empresa", "id": empresa}, GILSON)
    m.comando(pid, "participante_vinculado", {"papel": "representante_legal", "tipo": "pessoa", "id": procurador, "de_tipo": "empresa", "de_id": empresa}, GILSON)
    c.cap("partes_envolvidos", m.get(f"/{pid}/partes/envolvidos", GILSON))
    # 2026-12-18: the imóvel's registered owner who is not in the sale yet is OFFERED as seller (never linked by itself)
    m2 = Mundo(clock=lambda: CLOCK)
    pid2 = m2.registrar()
    dono = "5e5e5e5e-0000-4000-8000-0000000000e4"
    m2.leads_sw.adicionar(ORG, PessoaSW(dono, "Proprietaria Exemplo", cpf="52998224725", estado_civil="solteiro"))
    m2.leads_sw.adicionar_dono(ORG, "AP001", "pessoa", dono, origem="matricula")
    c.cap("partes_envolvidos_dono_sugerido", m2.get(f"/{pid2}/partes/envolvidos", GILSON))
    c.cap("err_conjuge_e_a_propria_pessoa", m.comando(pid, "conjuge_vinculado", {"conjuge_de": vendedora, "cliente_id": vendedora}, GILSON))


def _percorrer() -> Colecao:
    c = Colecao()
    relogio = [CLOCK]
    m = Mundo(clock=lambda: relogio[0], regras_itbi={"sao_paulo": 15})
    m.imoveis.append({"org_id": ORG, "codigo": "AP003", "titulo": "Sobrado 3", "bairro": "Vila Nova", "valor_tabela_centavos": 120_000_000, "corretor_principal": None})
    for cod, titulo in (("AP011", "Sobrado 11"), ("AP012", "Cobertura 12"), ("AP013", "Loft 13")):
        m.imoveis.append({"org_id": ORG, "codigo": cod, "titulo": titulo, "bairro": "Vila Nova", "valor_tabela_centavos": 100_000_000, "corretor_principal": None})
    vistos_proc: set[str] = set()
    vistos_trilha: set[tuple[str, str]] = set()

    def estado(j: Jornada, *, trilhas: bool = True) -> None:
        f = j.ficha()
        if f["estado"] not in vistos_proc:
            vistos_proc.add(f["estado"])
            c.cap(f"ficha_{f['estado']}", m.get(f"/{j.pid}", GILSON))
            c.cap(f"status_{f['estado']}", m.get(f"/{j.pid}/status", CORRETOR_A))
        if trilhas:
            for k, t in f["trilhas"].items():
                par = (k, t["subetapa"]["codigo"])
                if par not in vistos_trilha:
                    vistos_trilha.add(par)
                    c.cap(f"ficha_{k}__{par[1]}", m.get(f"/{j.pid}", GILSON))

    def cmd(j: Jornada, comando: str, user: str = GILSON, **kw: Any) -> Any:
        r = j.enviar(comando, user, **kw)
        assert r.status_code == 200, f"{comando}: {r.status_code} {r.text}"
        c.cap(f"cmd_{comando}", r)
        estado(j)
        return r

    def cmd_direto(j: Jornada, comando: str, corpo: dict[str, Any], user: str = GILSON, **kw: Any) -> Any:
        v = m.servico.carregar(ORG, j.pid).versao
        r = m.post(f"/{j.pid}/comandos/{comando}", {"expected_version": v, **corpo}, user, **kw)
        assert r.status_code == 200, f"{comando}: {r.status_code} {r.text}"
        c.cap(f"cmd_{comando}", r)
        estado(j)
        return r

    def registrar(imovel: str, forma: str, user: str = CORRETOR_A, banco: Optional[str] = None) -> Jornada:
        comp = composicao_financiada(**({"banco": banco} if banco else {})) if forma in ("financiado", "fgts") else composicao_a_vista()
        r = m.post("", proposta(imovel_codigo=imovel, forma=forma, validade=fx(10), composicao=comp, comprador_nome="Helena Vasconcelos Teste"), user)
        assert r.status_code == 201, r.text
        c.cap("cmd_proposta_registrada", r)
        j = Jornada(m, r.json()["data"]["processo_id"], forma)
        estado(j)
        return j

    from app.modules.processos.passos import CAMINHO_FELIZ, SEM_VERSAO

    def fim(j: Jornada) -> None:
        """Every likeliest step until the sale is closed (each taken step is one the list offered)."""
        for _ in range(150):
            itens = j.passos(GILSON)
            escolha: Optional[dict[str, Any]] = None
            for it in itens:
                if it["comando"] == "processo_encerrado" and it["bloqueado"] is None:
                    escolha = it
                    break
                if it["trilha"] and it["comando"] in CAMINHO_FELIZ.get(it["trilha"], ()) and it["bloqueado"] in (None, SEM_VERSAO):
                    escolha = it
                    break
            assert escolha is not None, [i["comando"] for i in itens]
            if escolha["bloqueado"] == SEM_VERSAO:
                j.enviar_arquivo_do_contrato(nome="contrato-final.pdf")
                continue
            cmd(j, escolha["comando"], trilha=escolha["trilha"])
            if escolha["comando"] == "processo_encerrado":
                return
        raise AssertionError("a venda nao chegou ao fim")

    def ate(j: Jornada, trilha: str, alvo: str) -> None:
        """Walk the happy path (this track first) and take `alvo` the moment the list offers it, unblocked: reaches the detours."""
        for _ in range(150):
            itens = j.passos(GILSON)
            for it in itens:
                if it["comando"] == alvo and it["trilha"] == trilha and it["bloqueado"] is None:
                    cmd(j, alvo, trilha=trilha)
                    return
            feliz = [it for it in itens if it["trilha"] and it["comando"] in CAMINHO_FELIZ.get(it["trilha"], ()) and it["bloqueado"] in (None, SEM_VERSAO)]
            feliz.sort(key=lambda it: it["trilha"] != trilha)
            assert feliz, f"{alvo}: sem passo para avancar ({[i['comando'] for i in itens]})"
            if feliz[0]["bloqueado"] == SEM_VERSAO:
                j.enviar_arquivo_do_contrato(nome="contrato-detour.pdf")
                continue
            cmd(j, feliz[0]["comando"], trilha=feliz[0]["trilha"])
        raise AssertionError(f"{alvo} nunca ficou disponivel")

    c.cap("eu", m.get("/eu", GILSON))
    c.cap("eu_corretor", m.get("/eu", CORRETOR_A))
    c.cap("catalogo", m.get("/catalogo", GILSON))
    c.cap("catalogo_corretor", m.get("/catalogo", CORRETOR_A))
    c.cap("equipe", m.get("/equipe", GILSON))
    c.cap("imoveis", m.get("/imoveis?q=ap", GILSON))
    c.cap("avisos_preferencias", m.get("/avisos/preferencias", GILSON))

    # ---- P1: financed, a long negotiation, then every step to closed
    j = registrar("AP001", "financiado")
    cmd(j, "proposta_avaliacao_iniciada")
    cmd(j, "proposta_devolvida_ao_corretor")
    cmd(j, "proposta_reenviada", CORRETOR_A)
    cmd(j, "proposta_avaliacao_iniciada")
    cmd(j, "proposta_avaliada")
    cmd(j, "contraproposta_do_vendedor_registrada")
    cmd_direto(j, "contraproposta_do_comprador_registrada",
               {"composicao": composicao_financiada(valor_proposto_centavos=97_000_000, saldo={"valor_centavos": 72_000_000, "via": "financiamento_bancario"})}, CORRETOR_A)
    cmd(j, "proposta_expirada")
    cmd(j, "proposta_renovada")
    cmd(j, "proposta_avaliacao_iniciada")
    cmd(j, "proposta_aceita")
    c.cap("propostas", m.get(f"/{j.pid}/propostas", GILSON))
    m.post(f"/{j.pid}/comandos/comentario_adicionado", {"trilha": "contrato", "texto": "Cliente pediu o contrato revisado pela manhã.", "visibilidade": "equipe"}, JOSI)
    r = m.post(f"/{j.pid}/comandos/comentario_adicionado", {"texto": "O contrato está em preparo.", "visibilidade": "status", "expected_version": m.servico.carregar(ORG, j.pid).versao}, JOSI)
    assert r.status_code == 200, r.text
    c.cap("cmd_comentario_adicionado", r)
    c.cap("comentarios", m.get(f"/{j.pid}/comentarios", GILSON))
    r = m.post(f"/{j.pid}/comandos/acesso_concedido", {"user_id": CORRETOR_B, "expected_version": m.servico.carregar(ORG, j.pid).versao}, GILSON)
    assert r.status_code == 200, r.text
    c.cap("cmd_acesso_concedido", r)
    c.cap("participantes", m.get(f"/{j.pid}/participantes", GILSON))
    r = m.post(f"/{j.pid}/comandos/acesso_revogado", {"user_id": CORRETOR_B, "expected_version": m.servico.carregar(ORG, j.pid).versao}, GILSON)
    assert r.status_code == 200, r.text
    c.cap("cmd_acesso_revogado", r)
    m.ok(j.pid, "certidoes_do_contrato_emitidas", {"trilha": "contrato"})      # rev10: the contract opens on its certidoes
    m.ok(j.pid, "certidoes_do_contrato_aprovadas", {"trilha": "contrato"})
    estado(j)      # the contract in drafting, its file not sent yet (the step "Enviar contrato" is blocked only by the file)
    # the contract is files
    v = j.enviar_arquivo_do_contrato(nome="contrato-v1.pdf", cap=c.cap)
    c.cap("minuta", m.get(f"/{j.pid}/minuta", GILSON))
    c.cap("documentos", m.get(f"/{j.pid}/documentos", GILSON))
    m.chamar("PUT", "/financeiro/aliquota", GILSON, {"aliquota_bps": 1000})
    r = m.chamar("PUT", f"/{j.pid}/financeiro", GILSON, {"expected_version": 0, "comissao_venda_centavos": 5_000_000})
    assert r.status_code == 200, r.text
    c.cap("financeiro_gravado", r)
    c.cap("financeiro", m.get(f"/{j.pid}/financeiro", GILSON))
    assert v["versao_n"] == 1
    fim(j)
    assert j.ficha()["estado"] == "encerrado"
    c.cap("historico", m.get(f"/{j.pid}/historico", GILSON))

    # ---- P2: cash, expiry-free, cancelled then reopened
    j2 = registrar("AP002", "a_vista")
    cmd(j2, "proposta_aceita")
    estado(j2)
    cmd_direto(j2, "etapa_movida_manualmente", {"etapa": "escritura"}, JOSI)      # a card dragged forward on the board: it moves only the shown stage
    cmd_direto(j2, "anuncio_retirado", {})          # the owner took the property off the ads by hand ("Feito")
    cmd(j2, "processo_cancelado")
    cmd_direto(j2, "anuncio_reativado", {})         # the deal fell: back on the ads
    cmd(j2, "processo_reaberto")
    # ---- P3 refused, P4 gave up, P5 retired by another acceptance
    j3 = registrar("AP003", "financiado")
    cmd(j3, "proposta_recusada")
    j4 = registrar("AP003", "financiado")
    cmd(j4, "proposta_desistida")
    j5, j6 = registrar("AP003", "financiado"), registrar("AP003", "financiado", CORRETOR_B)
    cmd(j6, "proposta_aceita")
    estado(j5)
    c.cap("status_preterida", m.get(f"/{j5.pid}/status", CORRETOR_A), sobrescrever=True)
    c.cap("lista_staff", m.get("", GILSON))
    c.cap("lista_corretor", m.get("", CORRETOR_A))
    c.cap("lista_encerrados", m.get("?etapa=encerrado", GILSON))
    c.cap("lista_todos_com_encerrados", m.get("?situacao=todos", GILSON))        # rev7 L7: open and closed together
    _rev8(c)
    _extracao_e_minuta(c)
    _atendimento_da_venda(c)
    _partes_leads(c)
    _envolvidos(c)
    _certidao_vencida(c)
    _conjuge_na_minuta(c)

    # ---- P8: the WHOLE cash sale (the escritura track, every state and command), straight to closed
    j8 = registrar("AP011", "a_vista")
    cmd(j8, "proposta_aceita")
    ate(j8, "escritura", "escritura_devolvida_pelo_cartorio")      # rev10: the deed comes back, the buyers are told
    ate(j8, "escritura", "compradores_avisados_da_escritura")
    ate(j8, "encerramento", "notas_fiscais_concluidas")        # many invoices: the step that says there are no more
    fim(j8)
    assert j8.ficha()["estado"] == "encerrado"
    # ---- P9: financed, every detour: partial documents, certificate with a finding, contract returned, credit refused, bank refusal,
    #          registry demand, ITBI overdue
    j9 = registrar("AP012", "financiado")
    cmd(j9, "proposta_aceita")
    ate(j9, "documentos", "documentos_recebidos_parcialmente")
    ate(j9, "contrato", "certidao_positiva_do_contrato_encontrada")      # rev10: the certidoes belong to the contract
    ate(j9, "contrato", "certidao_positiva_do_contrato_analisada")
    ate(j9, "contrato", "minuta_devolvida")
    ate(j9, "financiamento", "credito_reprovado")
    ate(j9, "financiamento", "documentos_do_comprador_pedidos")      # rev10: after a refusal the buyer's papers are asked again
    ate(j9, "financiamento", "contrato_banco_reprovado")
    ate(j9, "financiamento", "itbi_pagamento_aguardado")
    relogio[0] = CLOCK + timedelta(days=90)                      # the term (15 days) passed: the ficha carries the overdue flag
    f = m.get(f"/{j9.pid}", GILSON)
    assert any("itbi_vencido" in (t.get("flags") or []) for t in f.json()["data"]["trilhas"].values()), "o ITBI deveria estar vencido"
    c.cap("ficha_itbi_vencido", f)
    lista = m.get("", GILSON)
    itens = lista.json()["data"]
    assert any("itbi_vencido" in (i.get("flags") or []) for i in itens), "a lista deve mostrar o ITBI vencido"
    assert lista.json()["meta"]["contadores"]["atrasados"] == 0, "venda aceita nao fica atrasada pelo prazo da proposta antiga"
    c.cap("lista_itbi_vencido", lista)
    relogio[0] = CLOCK
    ate(j9, "registro", "registro_exigencia_registrada")
    ate(j9, "registro", "registro_exigencia_cumprida")

    # ---- P10: financed at Itau with the DIGITAL registry: the bank does the ITBI and the registry after the signature
    from app.modules.processos.passos import comandos_oferecidos as _oferecidos      # noqa: F401  (the list below is checked against it)
    j10 = registrar("AP013", "financiado", banco="itau")
    cmd(j10, "proposta_aceita")
    ate(j10, "financiamento", "contrato_banco_aprovado")
    cmd(j10, "assinatura_banco_agendada", trilha="financiamento")
    cmd(j10, "contrato_banco_assinado", trilha="financiamento", corpo_extra={"data": {"registro_via": "digital"}})
    cmd(j10, "itbi_e_registro_com_o_banco", trilha="financiamento")
    ate(j10, "registro", "registro_feito_pelo_banco")

    # ---- refusals, each with its code
    v = m.servico.carregar(ORG, j2.pid).versao
    c.cap("err_versao_desatualizada", m.post(f"/{j2.pid}/comandos/proposta_expirada", {"expected_version": v - 1}, GILSON))
    c.cap("err_campo_invalido", m.post("", {**proposta(validade=fx(10)), "composicao": {**composicao_financiada(), "valor_tabela_centavos": 1}}, CORRETOR_A))
    c.cap("err_composicao_nao_confere", m.post("", proposta(validade=fx(10), composicao=composicao_financiada(fgts_centavos=1)), CORRETOR_A))
    c.cap("err_transicao_invalida", m.post(f"/{j2.pid}/comandos/proposta_avaliada", {"expected_version": v}, GILSON))
    c.cap("err_papel_insuficiente", m.post(f"/{j2.pid}/comandos/processo_cancelado", {"expected_version": v, "motivo": "x"}, CORRETOR_A))
    c.cap("err_sem_acesso", m.get(f"/{j2.pid}/status", CORRETOR_B))
    c.cap("err_org_sem_processos", m.get("/eu", GILSON, org="00000000-0000-4000-8000-0000000000b2"))
    c.cap("err_processo_nao_encontrado", m.get("/00000000-0000-4000-8000-0000000000ff", GILSON))
    j7 = registrar("AP001", "financiado")
    v7 = m.servico.carregar(ORG, j7.pid).versao
    c.cap("err_imovel_ja_com_proposta_aceita", m.post(f"/{j7.pid}/comandos/proposta_aceita", {"expected_version": v7}, GILSON))
    c.cap("err_motivo_obrigatorio", m.post(f"/{j7.pid}/comandos/proposta_recusada", {"expected_version": v7, "motivo": "  "}, GILSON))
    c.cap("err_idempotency_key_obrigatoria", m.post(f"/{j7.pid}/comandos/proposta_avaliacao_iniciada", {"expected_version": v7}, GILSON, chave=None))
    return c


def test_goldens_estao_em_dia():
    gerados = _percorrer().itens
    assert len(gerados) >= 60, f"poucos goldens ({len(gerados)}): o percurso nao cobriu a venda inteira"
    from app.modules.processos.passos import comandos_oferecidos

    # Offered ONLY to a sale opened before rev10 (its tracks started on the old states): a new sale never reaches them, so no golden can be walked
    # to them; the seed replay tests (`test_rev10_*old_streams*`) are their proof.
    so_de_venda_antiga = {"certidoes_emitidas", "certidao_positiva_encontrada", "certidao_positiva_analisada", "documentos_aprovados_pelo_juridico"}
    sem_golden = sorted(f"cmd_{c}" for c in comandos_oferecidos() if f"cmd_{c}" not in gerados and c not in so_de_venda_antiga)
    assert not sem_golden, f"comandos que a lista pode oferecer e nao tem golden: {sem_golden}"
    for nome in ("doc_uploads", "doc_confirmar", "minuta_versoes", "ficha_itbi_vencido", "cmd_minuta_devolvida", "cmd_credito_reprovado"):
        assert nome in gerados, nome
    assert any(n.startswith("ficha_escritura__") for n in gerados) and "ficha_encerramento__nota_fiscal_emitida" in gerados
    if os.environ.get("NOC_UPDATE_GOLDENS") == "1":
        PASTA.mkdir(parents=True, exist_ok=True)
        for f in PASTA.glob("*.json"):
            f.unlink()
        for nome, g in gerados.items():
            (PASTA / f"{nome}.json").write_text(json.dumps(g, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        RELOGIO.write_text(CLOCK.isoformat() + "\n", encoding="utf-8")
        return
    em_disco = {f.stem: f for f in PASTA.glob("*.json")} if PASTA.is_dir() else {}
    dica = "regenere: NOC_UPDATE_GOLDENS=1 pytest tests/modules/processos/test_rev6_goldens.py (e faca commit dos arquivos)"
    assert set(em_disco) == set(gerados), f"goldens fora de sincronia: faltam {sorted(set(gerados) - set(em_disco))}, sobram {sorted(set(em_disco) - set(gerados))}. {dica}"
    velhos = [n for n, g in gerados.items() if json.loads(em_disco[n].read_text(encoding="utf-8")) != g]
    assert not velhos, f"goldens velhos: {velhos[:10]}. {dica}"
    relogio = RELOGIO.read_text(encoding="utf-8").strip() if RELOGIO.is_file() else None
    assert relogio == CLOCK.isoformat(), f"relogio dos goldens ({relogio}) != CLOCK ({CLOCK.isoformat()}). {dica}"


def test_goldens_sao_deterministicos():
    a, b = _percorrer().itens, _percorrer().itens
    assert a == b
