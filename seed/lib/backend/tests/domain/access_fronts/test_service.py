"""The service over BOTH ledgers: every intent writes its state AND its event, refusals write nothing, orgs are isolated."""
from __future__ import annotations

import pytest

from noctusai_lib.domain.access_fronts import AccessFrontsError, Principal
from noctusai_lib.domain.access_fronts.types import (
    EV_FRENTE_CADASTRADA,
    EV_FRENTE_CONCEDIDA,
    EV_FRENTE_REVOGADA,
    EV_MODO_ALTERADO,
    EV_NEGACAO_OBSERVADA,
    EV_PERFIL_CRIADO,
    EV_PRINCIPAL_DESVINCULADO,
    EV_PRINCIPAL_VINCULADO,
)

from .conftest import ADMIN, ORG_A, ORG_B, U1, U2, make_service

ADM = Principal("user", ADMIN, is_admin=True)
USER1 = Principal("user", U1)
USER2 = Principal("user", U2)
JULIA = Principal("agent", "julia")


def kinds(svc, org=ORG_A) -> list[str]:
    return [e["event"] for e in svc.events(org)]


def test_the_default_mode_is_desligado_and_everyone_sees_everything(service):
    assert service.get_modo(ORG_A) == "desligado"
    me = service.me(ORG_A, USER1)
    assert me["modo"] == "desligado" and me["is_admin"] is False
    assert [f["key"] for f in me["frentes"]] == ["leads_followup", "permutas", "juridico"]
    assert {f["nivel"] for f in me["frentes"]} == {"write"}


def test_seeding_the_catalog_is_idempotent_and_recorded_once(service):
    service.seed_catalog(ORG_A, actor=ADM)
    service.seed_catalog(ORG_A, actor=ADM)
    assert [f["key"] for f in service.list_fronts(ORG_A)] == ["juridico", "leads_followup", "permutas"]
    assert kinds(service).count(EV_FRENTE_CADASTRADA) == 3


def test_create_grant_link_writes_state_and_one_event_per_intent(service):
    service.seed_catalog(ORG_A, actor=ADM)
    service.create_profile(ORG_A, "operacoes", "Operações", actor=ADM)
    service.grant(ORG_A, "operacoes", "permutas", "write", actor=ADM)
    service.grant(ORG_A, "operacoes", "permutas", "write", actor=ADM)  # same grant again: a no-op, no event
    service.link_principal(ORG_A, USER1, "operacoes", actor=ADM)
    profiles = service.list_profiles(ORG_A)
    assert profiles == [{"key": "operacoes", "label": "Operações", "frentes": [{"front_key": "permutas", "nivel": "write"}]}]
    assert service.list_principals(ORG_A)[0]["principal_id"] == U1
    evs = [e for e in service.events(ORG_A) if e["event"] != EV_FRENTE_CADASTRADA]
    assert [e["event"] for e in evs] == [EV_PERFIL_CRIADO, EV_FRENTE_CONCEDIDA, EV_PRINCIPAL_VINCULADO]
    assert all(e["actor_id"] == ADMIN and e["actor_kind"] == "user" for e in evs)


def test_aplicar_restricts_users_to_their_profile_and_admins_keep_everything(service):
    service.seed_catalog(ORG_A, actor=ADM)
    service.create_profile(ORG_A, "operacoes", "Operações", actor=ADM)
    service.grant(ORG_A, "operacoes", "permutas", "read", actor=ADM)
    service.link_principal(ORG_A, USER1, "operacoes", actor=ADM)
    service.set_modo(ORG_A, "aplicar", actor=ADM)
    assert service.check(ORG_A, USER1, "permutas", "read").permitido
    assert not service.check(ORG_A, USER1, "permutas", "write").permitido
    assert not service.check(ORG_A, USER1, "juridico", "read").permitido
    assert not service.check(ORG_A, USER2, "permutas", "read").permitido  # no profile at all
    me = service.me(ORG_A, USER1)
    assert me["frentes"] == [{"key": "permutas", "label": "Permutas", "nivel": "read"}]
    assert len(service.me(ORG_A, ADM)["frentes"]) == 3 and service.me(ORG_A, ADM)["is_admin"] is True
    assert service.events(ORG_A)[-1]["event"] == EV_MODO_ALTERADO
    assert (service.events(ORG_A)[-1]["modo_de"], service.events(ORG_A)[-1]["modo_para"]) == ("desligado", "aplicar")


def test_an_agent_with_no_profile_gets_nothing_even_while_the_mode_is_off(service):
    assert service.get_modo(ORG_A) == "desligado"
    assert not service.check(ORG_A, JULIA, "leads_followup", "read").permitido
    assert service.me(ORG_A, JULIA)["frentes"] == []
    service.seed_catalog(ORG_A, actor=ADM)
    service.create_profile(ORG_A, "sdr", "SDR", actor=ADM)
    service.grant(ORG_A, "sdr", "leads_followup", "write", actor=ADM)
    service.link_principal(ORG_A, JULIA, "sdr", actor=ADM)
    assert service.check(ORG_A, JULIA, "leads_followup", "write").permitido
    assert not service.check(ORG_A, JULIA, "juridico", "read").permitido


def test_observar_lets_the_user_through_and_records_the_would_deny(service):
    service.set_modo(ORG_A, "observar", actor=ADM)
    d = service.check(ORG_A, USER1, "juridico", "write")
    assert d.permitido and d.negacao_observada
    last = service.events(ORG_A)[-1]
    assert (last["event"], last["front_key"], last["nivel"], last["principal_id"]) == (EV_NEGACAO_OBSERVADA, "juridico", "write", U1)


def test_revoke_and_unlink_take_the_access_away(service):
    service.seed_catalog(ORG_A, actor=ADM)
    service.create_profile(ORG_A, "op", "Op", actor=ADM)
    service.grant(ORG_A, "op", "permutas", "write", actor=ADM)
    service.link_principal(ORG_A, JULIA, "op", actor=ADM)
    service.revoke(ORG_A, "op", "permutas", actor=ADM)
    assert not service.check(ORG_A, JULIA, "permutas", "read").permitido
    service.grant(ORG_A, "op", "permutas", "write", actor=ADM)
    service.unlink_principal(ORG_A, JULIA, actor=ADM)
    assert not service.check(ORG_A, JULIA, "permutas", "read").permitido
    assert EV_FRENTE_REVOGADA in kinds(service) and EV_PRINCIPAL_DESVINCULADO in kinds(service)


def test_an_inactive_front_grants_nothing_but_admins(service):
    service.seed_catalog(ORG_A, actor=ADM)
    service.create_profile(ORG_A, "op", "Op", actor=ADM)
    service.grant(ORG_A, "op", "permutas", "write", actor=ADM)
    service.link_principal(ORG_A, JULIA, "op", actor=ADM)
    service.update_front(ORG_A, "permutas", ativo=False, actor=ADM)
    assert not service.check(ORG_A, JULIA, "permutas", "read").permitido
    assert service.check(ORG_A, ADM, "permutas", "write").permitido
    assert "permutas" not in [f["key"] for f in service.me(ORG_A, USER1)["frentes"]]


def test_refusals_are_typed_and_record_nothing(service):
    service.seed_catalog(ORG_A, actor=ADM)
    before = len(service.events(ORG_A))
    with pytest.raises(AccessFrontsError) as e:
        service.grant(ORG_A, "nope", "permutas", "read", actor=ADM)
    assert (e.value.code, e.value.status_code) == ("perfil_inexistente", 404)
    service.create_profile(ORG_A, "op", "Op", actor=ADM)
    with pytest.raises(AccessFrontsError) as e:
        service.grant(ORG_A, "op", "nao_existe", "read", actor=ADM)
    assert e.value.code == "frente_inexistente"
    with pytest.raises(AccessFrontsError) as e:
        service.link_principal(ORG_A, USER1, "nope", actor=ADM)
    assert e.value.code == "perfil_inexistente"
    with pytest.raises(AccessFrontsError) as e:
        service.set_modo(ORG_A, "ligado", actor=ADM)
    assert e.value.status_code == 422
    with pytest.raises(AccessFrontsError):
        service.grant(ORG_A, "op", "permutas", "admin", actor=ADM)
    assert len(service.events(ORG_A)) == before + 1  # only the perfil_criado


def test_orgs_are_isolated(service):
    service.seed_catalog(ORG_A, actor=ADM)
    service.create_profile(ORG_A, "op", "Op", actor=ADM)
    service.grant(ORG_A, "op", "permutas", "write", actor=ADM)
    service.link_principal(ORG_A, JULIA, "op", actor=ADM)
    service.set_modo(ORG_A, "aplicar", actor=ADM)
    assert service.get_modo(ORG_B) == "desligado"
    assert not service.check(ORG_B, JULIA, "permutas", "read").permitido
    assert service.list_profiles(ORG_B) == [] and service.events(ORG_B) == []
    with pytest.raises(AccessFrontsError):
        service.link_principal(ORG_B, JULIA, "op", actor=ADM)


def test_the_real_ledger_goes_through_one_rpc_per_intent():
    svc = make_service("real")
    client = svc.store.ledger._client  # the RpcClient of the harness (conftest)
    svc.create_profile(ORG_A, "op", "Op", actor=ADM)
    svc.set_modo(ORG_A, "observar", actor=ADM)
    svc.check(ORG_A, USER1, "permutas", "read")
    assert client.calls == ["af_criar_perfil", "af_alterar_modo", "af_decidir", "af_registrar_negacao"]
