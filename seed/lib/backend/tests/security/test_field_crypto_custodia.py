"""field_crypto escrow: Shamir K-of-N of every master secret over independent locations + recovery + drill + refresh."""
from __future__ import annotations

import itertools
from datetime import datetime, timedelta, timezone

import pytest

from noctusai_lib.security.field_crypto import (
    ArquivoShareStore,
    CampoCtx,
    ChavesMestras,
    Custodia,
    CustodiaErro,
    ExportacaoManualShareStore,
    FakeKeyStore,
    FakeShareStore,
    FieldCrypto,
    Parte,
    RecuperacaoFalhou,
    gerar_arquivo_chaves,
    make_r2_share_store,
    share_stores_do_ambiente,
)
from noctusai_lib.security.field_crypto.partilhas import combinar, dividir

ORG = "11111111-1111-1111-1111-111111111111"
NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _locais(n: int = 3) -> list[FakeShareStore]:
    return [FakeShareStore(f"loc-{i}", provedor=f"prov-{i}") for i in range(n)]


def _setup(k: int = 2, n: int = 3):
    store = FakeKeyStore()
    chaves = ChavesMestras.from_value(gerar_arquivo_chaves(now=NOW - timedelta(days=1)))
    locais = _locais(n)
    custodia = Custodia(store, locais, k=k, n=n, agora=lambda: NOW)
    return store, chaves, locais, custodia


def _mk_versao(chaves: ChavesMestras) -> str:
    return chaves.mk_atual(NOW)[0]


# ── Shamir framing ──────────────────────────────────────────────────


@pytest.mark.parametrize("k,n", [(2, 3), (3, 5)])
def test_any_k_of_n_reconstruct_and_k_minus_1_does_not(k: int, n: int) -> None:
    segredo = "segredo-mestre-de-teste-0123456789-ABCDEFGHIJ"
    partes = dividir(segredo, papel="mk", versao="v1", k=k, n=n, verificador="x")
    assert len({p.indice for p in partes}) == n
    for combo in itertools.combinations(partes, k):
        assert combinar(list(combo)) == segredo
    for combo in itertools.combinations(partes, k - 1):
        assert combinar(list(combo)) != segredo


def test_share_serialization_roundtrip_hides_data() -> None:
    parte = dividir("abc-segredo", papel="mk", versao="v1", k=2, n=3, verificador="f" * 64)[0]
    assert Parte.desserializar(parte.serializar()) == parte
    assert parte.dados.hex() not in repr(parte)


# ── policy ──────────────────────────────────────────────────────────


def test_policy_refuses_supabase_and_concentration() -> None:
    store = FakeKeyStore()
    with pytest.raises(CustodiaErro):
        Custodia(store, [*_locais(2), FakeShareStore("db", provedor="supabase")], k=2, n=3)
    with pytest.raises(CustodiaErro):  # 2 locations for 3 shares -> one holds 2 = K
        Custodia(store, _locais(2), k=2, n=3)
    with pytest.raises(CustodiaErro):
        Custodia(store, _locais(3), k=4, n=3)
    with pytest.raises(CustodiaErro):  # readable locations alone must hold K shares
        Custodia(store, [FakeShareStore("a"), FakeShareStore("b", verificavel=False),
                         FakeShareStore("c", verificavel=False)], k=2, n=3)


def test_no_single_location_holds_k_shares() -> None:
    _, chaves, locais, custodia = _setup()
    custodia.custodiar(chaves, "mk", _mk_versao(chaves))
    assert all(len(loc.partes) == 1 for loc in locais)


# ── recovery ────────────────────────────────────────────────────────


def test_recover_from_any_k_locations() -> None:
    store, chaves, locais, custodia = _setup()
    versao = _mk_versao(chaves)
    custodia.custodiar(chaves, "mk", versao)
    esperado = chaves.segredo("mk", versao)
    for perdido in locais:
        restantes = [loc for loc in locais if loc is not perdido]
        parcial = Custodia(store, [*restantes, FakeShareStore("vazio")], k=2, n=3, agora=lambda: NOW)
        assert parcial.recuperar("mk", versao).segredo == esperado
    assert esperado not in repr(custodia.recuperar("mk", versao))


def test_k_minus_1_shares_fail() -> None:
    store, chaves, locais, custodia = _setup()
    versao = _mk_versao(chaves)
    custodia.custodiar(chaves, "mk", versao)
    locais[0].partes.clear()
    locais[1].partes.clear()
    with pytest.raises(RecuperacaoFalhou):
        custodia.recuperar("mk", versao)


def test_fingerprint_mismatch_detected() -> None:
    store, chaves, locais, custodia = _setup()
    versao = _mk_versao(chaves)
    custodia.custodiar(chaves, "mk", versao)
    # Shares of a DIFFERENT secret relabelled with this version + verifier: they combine, but not to the verifier.
    registro = store.custodia("mk", versao)
    falsas = dividir("outro-segredo-qualquer-0123456789", papel="mk", versao=versao, k=2, n=3,
                     verificador=registro.verificador)
    for loc, parte in zip(locais, falsas):
        loc.partes.clear()
        loc.gravar(parte)
    with pytest.raises(RecuperacaoFalhou):
        custodia.recuperar("mk", versao)
    relatorio = custodia.verificar()
    assert relatorio.alertar and relatorio.versoes[0].combinacoes_ok == 0


def test_owner_typed_share_completes_recovery() -> None:
    store, chaves, locais, custodia = _setup()
    versao = _mk_versao(chaves)
    custodia.custodiar(chaves, "mk", versao)
    guardada = locais[2].partes[("mk", versao, 3)]
    locais[1].partes.clear()
    locais[2].partes.clear()
    rec = custodia.recuperar("mk", versao, partes_extras=[Parte.desserializar(guardada.serializar())])
    assert rec.segredo == chaves.segredo("mk", versao)


def test_recover_whole_keys_file_opens_old_data() -> None:
    store, chaves, locais, custodia = _setup()
    motor = FieldCrypto(store, chaves, agora=lambda: NOW)
    custodia.custodiar_pendentes(chaves)
    cofre = motor.criar_cofre(ORG, "pessoa")
    ctx = CampoCtx(org_id=ORG, coluna="social_wiring.pessoas.cpf_enc", row_id="r1", cofre_id=cofre.id)
    token = motor.selar("12345678909", ctx)
    indice = motor.indice_cego(ORG, "cpf", "12345678909")
    # The keys file is lost; rebuild it from escrow alone.
    recuperado = ChavesMestras.from_value(custodia.recuperar_arquivo_chaves())
    novo = FieldCrypto(store, recuperado, agora=lambda: NOW)
    assert novo.abrir(token, ctx, finalidade="contrato") == "12345678909"
    assert novo.indice_cego(ORG, "cpf", "12345678909") == indice


# ── drill ───────────────────────────────────────────────────────────


def test_drill_ok_then_reports_missing_share() -> None:
    _, chaves, locais, custodia = _setup()
    custodia.custodiar_pendentes(chaves)
    relatorio = custodia.verificar(chaves)
    assert relatorio.ok and not relatorio.alertar
    assert all(v.combinacoes_ok == 3 for v in relatorio.versoes)  # C(3,2)
    locais[1].partes.clear()
    relatorio = custodia.verificar(chaves)
    assert relatorio.alertar
    resumo = relatorio.resumo()
    assert all(v["faltando"] == {"loc-1": [2]} for v in resumo["versoes"])
    assert all(v["reconstruivel"] for v in resumo["versoes"])  # still recoverable, but alert
    assert chaves.segredo("mk", _mk_versao(chaves)) not in repr(resumo)


def test_drill_flags_unescrowed_versions() -> None:
    _, chaves, _, custodia = _setup()
    relatorio = custodia.verificar(chaves)
    assert relatorio.alertar and len(relatorio.sem_custodia) == 2


def test_drill_reports_unverifiable_owner_export(tmp_path) -> None:
    store = FakeKeyStore()
    chaves = ChavesMestras.from_value(gerar_arquivo_chaves(now=NOW - timedelta(days=1)))
    locais = [ArquivoShareStore("vps-a", tmp_path / "a", provedor="vps-a"),
              ArquivoShareStore("vps-b", tmp_path / "b", provedor="vps-b"),
              ExportacaoManualShareStore("proprietario", tmp_path / "owner")]
    custodia = Custodia(store, locais, k=2, n=3, agora=lambda: NOW)
    custodia.custodiar_pendentes(chaves)
    assert (tmp_path / "a").stat().st_mode & 0o777 == 0o700
    share_file = next((tmp_path / "a").iterdir())
    assert share_file.stat().st_mode & 0o777 == 0o600
    assert len(list((tmp_path / "owner").iterdir())) == 2  # one per secret (mk + indice)
    relatorio = custodia.verificar(chaves)
    assert relatorio.ok
    assert all(v["nao_verificaveis"] == ["proprietario"] for v in relatorio.resumo()["versoes"])


# ── MK rotation (refresh) ───────────────────────────────────────────


def test_rotacionar_mk_escrows_rewraps_and_retires(tmp_path) -> None:
    store, chaves, locais, custodia = _setup()
    custodia.custodiar_pendentes(chaves)
    motor = FieldCrypto(store, chaves, agora=lambda: NOW)
    cofre = motor.criar_cofre(ORG, "pessoa")
    ctx = CampoCtx(org_id=ORG, coluna="social_wiring.pessoas.cpf_enc", row_id="r1", cofre_id=cofre.id)
    token = motor.selar("segredo", ctx)
    velha = _mk_versao(chaves)

    destino = tmp_path / "keys"
    res = custodia.rotacionar_mk(motor, ativacao_apos=timedelta(0), destino_arquivo=str(destino))
    assert res.mk_versao_nova != velha
    assert res.relatorio.ok
    assert store.custodia("mk", res.mk_versao_nova) is not None
    assert destino.stat().st_mode & 0o777 == 0o600
    assert res.arquivo_chaves not in repr(res)

    fim = custodia.concluir_rotacao_mk(motor)
    assert fim.keks_reembrulhadas == 1
    assert store.kek_ativa(ORG).mk_versao == res.mk_versao_nova
    assert fim.custodias_aposentadas == (velha,)
    assert fim.partes_removidas == 3
    assert all(("mk", velha) not in {(p, v) for p, v, _ in loc.partes} for loc in locais)

    # A fresh process on the new keys file still opens the old token (the field never changed).
    novo = FieldCrypto(store, ChavesMestras.from_value(destino.read_text()), agora=lambda: NOW + timedelta(days=30))
    assert novo.abrir(token, ctx, finalidade="contrato") == "segredo"
    assert custodia.verificar().ok


def test_concluir_refuses_unescrowed_current_mk() -> None:
    store, chaves, _, custodia = _setup()
    motor = FieldCrypto(store, chaves, agora=lambda: NOW)
    with pytest.raises(CustodiaErro):
        custodia.concluir_rotacao_mk(motor)


# ── adapters / config ───────────────────────────────────────────────


class _FakeS3:
    def __init__(self) -> None:
        self.objs: dict[str, bytes] = {}

    def put_object(self, *, Bucket, Key, Body):  # noqa: N803 - boto3 names
        self.objs[Key] = Body

    def list_objects_v2(self, *, Bucket, Prefix):  # noqa: N803
        return {"Contents": [{"Key": k} for k in self.objs if k.startswith(Prefix)]}

    def get_object(self, *, Bucket, Key):  # noqa: N803
        import io

        return {"Body": io.BytesIO(self.objs[Key])}

    def delete_object(self, *, Bucket, Key):  # noqa: N803
        self.objs.pop(Key, None)


def test_r2_share_store_roundtrip() -> None:
    s3 = _FakeS3()
    r2 = make_r2_share_store("r2", account_id="", bucket="b", access_key_id="", secret_access_key="", client=s3)
    parte = dividir("segredo-r2-teste", papel="mk", versao="abc123", k=2, n=3, verificador="0" * 64)[0]
    r2.gravar(parte)
    assert r2.ler("mk", "abc123") == [parte]
    assert r2.remover("mk", "abc123") == 1 and not s3.objs


def test_r2_requires_config() -> None:
    with pytest.raises(CustodiaErro):
        make_r2_share_store("r2", account_id="", bucket="b", access_key_id="", secret_access_key="")


def test_share_stores_from_env(tmp_path) -> None:
    env = {"NOCTUS_FIELD_CRYPTO_SHARE_DIR_A": str(tmp_path / "a"),
           "NOCTUS_FIELD_CRYPTO_SHARE_DIR_B": str(tmp_path / "b"),
           "NOCTUS_FIELD_CRYPTO_OWNER_EXPORT_DIR": str(tmp_path / "o")}
    assert [s.nome for s in share_stores_do_ambiente(env)] == ["vps-a", "vps-b", "proprietario"]
