"""Security review F1-F8 + the real `verificar_aal2` parsing. Each proof was written red first."""
from __future__ import annotations

import base64
import json
import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from app.modules.processos import deps
from app.modules.processos.repo import SupabaseProcessoRepo

from .conftest import (
    CORRETOR_A, GILSON, JOSI, MARINA, ORG, OUTRA_ORG, composicao_financiada, proposta,
)


class RecQuery:
    """Records the PostgREST chain a repo method builds (the shared client is a chain, so every call returns itself)."""

    def __init__(self, log, nome, dados):
        self.log, self.nome, self.dados = log, nome, dados

    def __getattr__(self, metodo):
        def chamada(*a, **kw):
            self.log.append((self.nome, metodo, a, kw))
            return self
        return chamada

    def execute(self):
        self.log.append((self.nome, "execute", (), {}))
        return SimpleNamespace(data=self.dados.get(self.nome, []))


class RecClient:
    def __init__(self, dados=None):
        self.log, self.dados = [], dados or {}

    def table(self, nome):
        return RecQuery(self.log, nome, self.dados)

    def chamadas(self, tabela, metodo):
        return [(a, kw) for n, m, a, kw in self.log if n == tabela and m == metodo]


# ---- F1: idempotency is per user

def test_f1_same_key_from_another_user_gets_a_fresh_decision_not_the_first_users_answer(mundo):
    chave = str(uuid.uuid4())
    a = mundo.post("", proposta(), JOSI, chave=chave)                         # staff creates with key K -> a ficha
    assert a.status_code == 201 and a.json()["data"]["visao"] == "ficha"
    b = mundo.post("", proposta(), CORRETOR_A, chave=chave)                   # a corretor sends the SAME body with K
    assert b.status_code == 201 and b.headers.get("Idempotent-Replayed") is None
    assert b.json()["data"]["visao"] == "status" and "ficha" not in b.json()["data"]
    assert b.json()["data"]["processo_id"] != a.json()["data"]["processo_id"]  # event ids derive from (org, user, key)


def test_f1_same_user_same_key_still_replays(mundo):
    chave = str(uuid.uuid4())
    a = mundo.post("", proposta(), JOSI, chave=chave)
    b = mundo.post("", proposta(), JOSI, chave=chave)
    assert b.headers.get("Idempotent-Replayed") == "true" and b.json() == a.json()


def test_f1_ledger_honours_the_24h_window_and_can_be_purged(mundo):
    chave = str(uuid.uuid4())
    mundo.post("", proposta(), JOSI, chave=chave)
    (org, user, efetiva), linha = next(iter(mundo.repo.idem.items()))
    assert (org, user) == (ORG, JOSI) and efetiva != chave                    # the ledger holds the EFFECTIVE key of that user
    assert mundo.repo.ler_idempotencia(ORG, JOSI, efetiva) is not None
    linha["criado_em"] = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    assert mundo.repo.ler_idempotencia(ORG, JOSI, efetiva) is None           # older than 24 h: not a replay any more
    assert mundo.repo.purgar_idempotencia(horas=24) == 1 and mundo.repo.idem == {}


def test_f1_supabase_repo_keys_the_ledger_by_user_and_filters_the_window():
    c = RecClient({"processo_idempotencia": []})
    repo = SupabaseProcessoRepo(c)
    repo.ler_idempotencia(ORG, JOSI, "k")
    eqs = {a[0] for a, _ in c.chamadas("processo_idempotencia", "eq")}
    assert {"org_id", "user_id", "chave"} <= eqs and c.chamadas("processo_idempotencia", "gt")
    repo.gravar_idempotencia(ORG, JOSI, "k", "h", 200, {})
    assert c.chamadas("processo_idempotencia", "upsert")[0][1]["on_conflict"] == "org_id,user_id,chave"


# ---- F2: the approval grant is scoped to the org

def _mundo_com_outra_org(mundo):
    mundo.imoveis.append({"org_id": OUTRA_ORG, "codigo": "AP001", "titulo": "Apt Y", "bairro": "X", "valor_tabela_centavos": 1, "corretor_principal": None})
    mundo.identidade.orgs[OUTRA_ORG] = {JOSI: {"papel": "admin", "nome": "Josi Y"}, MARINA: {"papel": "admin", "nome": "Marina Y"},
                                        GILSON: {"papel": "dono", "nome": "Gilson Y", "telefone": "+5511999990001"}}
    mundo.repo.permissoes[(OUTRA_ORG, MARINA)] = {"processos.responsavel"}       # org Y's own responsible configuration (rev8): NOT the approval grant
    mundo.repo.permissoes[(OUTRA_ORG, GILSON)] = {"processos.pos_venda"}


def test_f2_grant_held_in_org_x_does_not_approve_in_org_y(mundo):
    _mundo_com_outra_org(mundo)
    ky = dict(token="tok_outra_org", org=OUTRA_ORG)
    r = mundo.post("", proposta(caso_id=mundo.caso(org=OUTRA_ORG)), JOSI, **ky)        # the proposal comes from a lead of org Y
    assert r.status_code == 201, r.text
    pid = r.json()["data"]["processo_id"]
    for ev, corpo in (("proposta_avaliacao_iniciada", {}), ("proposta_avaliada", {}),
                      ("proposta_aceita", {"modalidade": "financiado", "composicao": composicao_financiada()})):
        v = mundo.servico.carregar(OUTRA_ORG, pid).versao
        assert mundo.post(f"/{pid}/comandos/{ev}", {**corpo, "expected_version": v}, JOSI, **ky).status_code == 200
    for ev in ("certidoes_do_contrato_emitidas", "certidoes_do_contrato_aprovadas"):
        v = mundo.servico.carregar(OUTRA_ORG, pid).versao
        assert mundo.post(f"/{pid}/comandos/{ev}", {"trilha": "contrato", "expected_version": v}, JOSI, **ky).status_code == 200
    mundo.documentar(pid, org=OUTRA_ORG)
    v = mundo.servico.carregar(OUTRA_ORG, pid).versao
    assert mundo.post(f"/{pid}/minuta/comandos/minuta_redigida", {"clausulas": [{"numero": "1", "texto": "x"}], "expected_version": v}, JOSI, **ky).status_code == 200
    v = mundo.servico.carregar(OUTRA_ORG, pid).versao
    assert mundo.post(f"/{pid}/comandos/minuta_enviada_para_aprovacao", {"trilha": "contrato", "expected_version": v}, JOSI, **ky).status_code == 200
    v = mundo.servico.carregar(OUTRA_ORG, pid).versao
    aprovar = lambda: mundo.post(f"/{pid}/comandos/minuta_aprovada", {"trilha": "contrato", "versao_n": 1, "expected_version": v}, MARINA, **ky)
    r = aprovar()                                                              # Marina holds the grant in ORG only
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    mundo.repo.permissoes[(OUTRA_ORG, MARINA)] = {"minuta.aprovar", "processos.responsavel"}            # control: granted IN org Y it works
    assert aprovar().status_code == 200


def test_f2_supabase_permissions_are_read_by_org_and_user():
    c = RecClient({"processo_permissoes": [{"permissao": "minuta.aprovar"}]})
    assert SupabaseProcessoRepo(c).ler_permissoes(ORG, MARINA) == frozenset({"minuta.aprovar"})
    eqs = {a[0] for a, _ in c.chamadas("processo_permissoes", "eq")}
    assert {"org_id", "user_id"} <= eqs


# ---- F3: search never reaches PostgREST grammar raw

def test_f3_search_term_is_quoted_inside_the_or_filter():
    c = RecClient({"imoveis_catalogo": []})
    SupabaseProcessoRepo(c).buscar_imoveis(ORG, 'a),codigo.eq.1,"x\\y', 5)
    (args, _), = c.chamadas("imoveis_catalogo", "or_")
    assert args[0] == 'codigo.ilike."%a),codigo.eq.1,\\"x\\\\y%",titulo.ilike."%a),codigo.eq.1,\\"x\\\\y%"'


# ---- F5: read vs write scopes

def test_f5_read_token_reads_but_never_writes_and_write_token_never_reads(mundo):
    assert mundo.get("/catalogo", token="tok_read").status_code == 200
    assert mundo.post("", proposta(), JOSI, token="tok_read").json()["code"] == "scope_missing"
    assert mundo.post("", proposta(), JOSI, token="tok_write").status_code == 201
    assert mundo.get("/catalogo", token="tok_write").json()["code"] == "scope_missing"
    assert mundo.get("/catalogo", token="tok_ok").status_code == 200


# ---- F6: an empty key set is loud, once

def test_f6_empty_assistant_keys_log_one_error(caplog):
    deps._AVISO_SEM_CHAVES.clear()
    with caplog.at_level(logging.ERROR):
        deps.construir_verifier("")
        deps.construir_verifier("")
    assert sum("ASSISTANT_BFF_PUBLIC_KEYS" in r.message and r.levelno == logging.ERROR for r in caplog.records) == 1


# ---- F7: financeiro updates are org-scoped

def test_f7_financeiro_updates_carry_the_org_filter():
    c = RecClient({"processo_financeiro": [{"versao_financeiro": 1, "org_id": ORG}]})
    repo = SupabaseProcessoRepo(c)
    repo.congelar_aliquota(ORG, "p", 600, GILSON)
    repo.gravar_financeiro(ORG, "p", {"comissao_venda_centavos": 1}, esperado=1, por=GILSON)
    atualizacoes = [i for i, (n, m, *_r) in enumerate(c.log) if n == "processo_financeiro" and m == "update"]
    assert len(atualizacoes) == 2
    for i in atualizacoes:
        cadeia = []
        for n, m, a, kw in c.log[i:]:
            cadeia.append((m, a))
            if m == "execute":
                break
        assert ("eq", ("org_id", ORG)) in cadeia


# ---- F8: a replayed append notifies nobody

def test_f8_replayed_append_does_not_prepare_notices(mundo):
    chave = str(uuid.uuid4())
    mundo.post("", proposta(), CORRETOR_A, chave=chave)
    assert mundo.avisos.rodadas == 1
    mundo.repo.idem.clear()                                                    # the ledger row was lost: the SAME command arrives again
    r = mundo.post("", proposta(), CORRETOR_A, chave=chave)
    assert r.status_code in (200, 201, 409)
    assert mundo.avisos.rodadas == 1                                           # replayed event -> no second notice round


# ---- real verificar_aal2 (amr parsing), only the auth provider is faked

def _jwt(sub, aal="aal2", amr=None):
    def b64(d):
        return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f"{b64({'alg': 'none'})}.{b64({'sub': sub, 'aal': aal, 'amr': amr if amr is not None else []})}.sig"


def _com_provedor(user_id):
    admin = SimpleNamespace(auth=SimpleNamespace(get_user=lambda token: SimpleNamespace(user=SimpleNamespace(id=user_id))))
    return patch.object(deps, "get_admin_client", lambda: admin)


def test_verificar_aal2_accepts_only_a_fresh_verified_factor_for_the_same_user():
    agora = time.time()
    fresco = [{"method": "totp", "timestamp": int(agora - 60)}]
    with _com_provedor(GILSON):
        assert deps.verificar_aal2(_jwt(GILSON, amr=fresco), GILSON, agora=agora) is True
        assert deps.verificar_aal2(_jwt(GILSON, amr=[{"method": "totp", "timestamp": int(agora - 3600)}]), GILSON, agora=agora) is False   # too old
        assert deps.verificar_aal2(_jwt(GILSON, aal="aal1", amr=fresco), GILSON, agora=agora) is False                                      # not aal2
        assert deps.verificar_aal2(_jwt(GILSON, amr=[{"method": "password", "timestamp": int(agora)}]), GILSON, agora=agora) is False       # no MFA factor
        assert deps.verificar_aal2(_jwt(GILSON, amr=[{"method": "totp"}]), GILSON, agora=agora) is False                                    # no timestamp
        assert deps.verificar_aal2(_jwt(GILSON, amr=[]), GILSON, agora=agora) is False
        assert deps.verificar_aal2(_jwt(GILSON, amr=fresco), MARINA, agora=agora) is False                                                  # another user
        assert deps.verificar_aal2("lixo", GILSON, agora=agora) is False
    with _com_provedor(MARINA):
        assert deps.verificar_aal2(_jwt(GILSON, amr=fresco), GILSON, agora=agora) is False                                                  # provider says another sub
