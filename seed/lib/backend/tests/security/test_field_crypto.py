"""field_crypto: envelope encryption (MK -> org KEK -> cofre DEK) for sensitive columns + media.

Red-first contract of `noctusai_lib.security.field_crypto` (project one-agentic-ops, slice seed-field-crypto).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from noctusai_lib.security.field_crypto import (
    AberturaFalhou,
    CampoCtx,
    CampoSensivel,
    ChavesIndisponiveis,
    ChavesMestras,
    CofreFragmentado,
    FakeKeyStore,
    FieldCrypto,
    FinalidadeNaoPermitida,
    MidiaCtx,
    PREFIXO_TOKEN,
    RegistroCampos,
    RetencaoLegalAtiva,
    carregar_chaves_mestras,
    field_crypto_migration,
    gerar_arquivo_chaves,
    make_key_store,
    normalizar_para_indice,
)
from noctusai_lib.security.field_crypto import api as fc_api
from noctusai_lib.security.key_ring import KeyRing

ORG_A = "11111111-1111-1111-1111-111111111111"
ORG_B = "22222222-2222-2222-2222-222222222222"
COL = "social_wiring.pessoas.cpf_enc"
NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


class Relogio:
    def __init__(self) -> None:
        self.dt = NOW
        self.mono = 1000.0

    def agora(self) -> datetime:
        return self.dt

    def monotonic(self) -> float:
        return self.mono

    def avancar(self, segundos: float) -> None:
        self.dt += timedelta(seconds=segundos)
        self.mono += segundos


def _chaves(raw: str | None = None) -> ChavesMestras:
    return ChavesMestras.from_value(raw or gerar_arquivo_chaves(now=NOW - timedelta(days=1)))


@pytest.fixture()
def relogio() -> Relogio:
    return Relogio()


@pytest.fixture()
def motor(relogio: Relogio) -> FieldCrypto:
    return FieldCrypto(FakeKeyStore(), _chaves(), agora=relogio.agora, monotonic=relogio.monotonic, cache_ttl_s=30)


def _ctx(motor: FieldCrypto, org: str = ORG_A, row: str = "row-1", tipo: str = "pessoa") -> CampoCtx:
    cofre = motor.criar_cofre(org, tipo)
    return CampoCtx(org_id=org, coluna=COL, row_id=row, cofre_id=cofre.id)


# ── roundtrip + format ──────────────────────────────────────────────────


def test_roundtrip_and_token_format(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    token = motor.selar("123.456.789-09", ctx)
    assert token.startswith(PREFIXO_TOKEN)
    assert token.split(":")[2] == ctx.cofre_id  # kid = the cofre
    # The plaintext never leaks into the token. Check the WHOLE CPF (formatted and bare digits): a 3-char
    # fragment like "123" turns up in random base64 about once in 2,000 runs (CI red 2026-12-26, run 52017575255).
    assert "123.456.789-09" not in token and "12345678909" not in token
    assert motor.abrir(token, ctx, finalidade="contrato") == "123.456.789-09"


def test_nonce_is_random(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    assert motor.selar("x", ctx) != motor.selar("x", ctx)


def test_none_passes_through(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    assert motor.selar(None, ctx) is None
    assert motor.abrir(None, ctx, finalidade="contrato") is None


def test_finalidade_required(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    token = motor.selar("v", ctx)
    with pytest.raises(FinalidadeNaoPermitida):
        motor.abrir(token, ctx, finalidade="")


def test_tampered_ciphertext_fails(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    token = motor.selar("segredo", ctx)
    head, b64 = token.rsplit(":", 1)
    flipped = ("A" if b64[5] != "A" else "B")
    with pytest.raises(AberturaFalhou):
        motor.abrir(f"{head}:{b64[:5]}{flipped}{b64[6:]}", ctx, finalidade="contrato")


# ── AAD binding ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("campo", ["row_id", "coluna"])
def test_aad_swap_fails(motor: FieldCrypto, campo: str) -> None:
    ctx = _ctx(motor)
    token = motor.selar("segredo", ctx)
    outro = {"row_id": "row-2", "coluna": "social_wiring.pessoas.rg_enc"}[campo]
    trocado = CampoCtx(**{**ctx.__dict__, campo: outro})
    with pytest.raises(AberturaFalhou):
        motor.abrir(token, trocado, finalidade="contrato")


def test_token_moved_to_another_cofre_fails(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    outro = _ctx(motor)
    token = motor.selar("segredo", ctx)
    with pytest.raises(AberturaFalhou):
        motor.abrir(token, outro, finalidade="contrato")


def test_wrong_org_fails(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    token = motor.selar("segredo", ctx)
    with pytest.raises((AberturaFalhou,)):
        motor.abrir(token, CampoCtx(org_id=ORG_B, coluna=COL, row_id="row-1", cofre_id=ctx.cofre_id), finalidade="x")


def test_orgs_have_distinct_keks(motor: FieldCrypto) -> None:
    _ctx(motor, ORG_A)
    _ctx(motor, ORG_B)
    store = motor.store
    a, b = store.kek_ativa(ORG_A), store.kek_ativa(ORG_B)
    assert a and b and a.kek_wrapped != b.kek_wrapped


# ── rotation ────────────────────────────────────────────────────────────


def test_mk_rotation_rewraps_keks_and_old_tokens_open(relogio: Relogio) -> None:
    raw = json.loads(gerar_arquivo_chaves(now=NOW - timedelta(days=1)))
    store = FakeKeyStore()
    m1 = FieldCrypto(store, ChavesMestras.from_value(json.dumps(raw)), agora=relogio.agora, monotonic=relogio.monotonic)
    ctx = _ctx(m1)
    token = m1.selar("segredo", ctx)
    old_mk = store.kek_ativa(ORG_A).mk_versao

    ring = KeyRing.from_value(json.dumps(raw["mk"]))
    ring = ring.rotate("novo-segredo-mestre-0123456789abcdef", now=NOW, activation_delay=timedelta(0),
                       retire_after=timedelta(days=7))
    raw["mk"] = json.loads(ring.to_value())
    relogio.avancar(1)
    m2 = FieldCrypto(store, ChavesMestras.from_value(json.dumps(raw)), agora=relogio.agora, monotonic=relogio.monotonic)
    assert m2.rewrap_mk() == 1
    kek = store.kek_ativa(ORG_A)
    assert kek.mk_versao != old_mk
    assert m2.rewrap_mk() == 0  # idempotent

    # After the old MK retires, only the re-wrapped KEK is readable -- and the field token is untouched.
    relogio.avancar(8 * 86400)
    m3 = FieldCrypto(store, ChavesMestras.from_value(json.dumps(raw)), agora=relogio.agora, monotonic=relogio.monotonic)
    assert m3.abrir(token, ctx, finalidade="contrato") == "segredo"


def test_kek_rotation_rewraps_deks(motor: FieldCrypto, relogio: Relogio) -> None:
    ctx = _ctx(motor)
    token = motor.selar("segredo", ctx)
    assert motor.store.cofre(ctx.cofre_id).kek_versao == 1
    assert motor.rotacionar_kek(ORG_A) == 1
    assert motor.store.cofre(ctx.cofre_id).kek_versao == 2
    old = motor.store.kek(ORG_A, 1)
    assert old.aposentada_em is not None
    assert motor.store.kek_ativa(ORG_A).versao == 2
    # A fresh process (empty caches) opens the old token through the new KEK.
    fresh = FieldCrypto(motor.store, motor.chaves, agora=relogio.agora, monotonic=relogio.monotonic)
    assert fresh.abrir(token, ctx, finalidade="contrato") == "segredo"
    # New cofres land on the new KEK.
    assert motor.criar_cofre(ORG_A, "conversa").kek_versao == 2


# ── shred ───────────────────────────────────────────────────────────────


def test_fragmentar_then_abrir_fails(motor: FieldCrypto, relogio: Relogio) -> None:
    ctx = _ctx(motor)
    token = motor.selar("segredo", ctx)
    reg = motor.fragmentar(ctx.cofre_id, "pedido do titular (LGPD art. 18)")
    assert reg.cofre_id == ctx.cofre_id
    assert motor.store.cofre(ctx.cofre_id).dek_wrapped is None
    assert [f.cofre_id for f in motor.store.listar_fragmentacoes()] == [ctx.cofre_id]
    with pytest.raises(CofreFragmentado):
        motor.abrir(token, ctx, finalidade="contrato")
    with pytest.raises(CofreFragmentado):
        motor.selar("novo", ctx)
    # A sibling process that cached the DEK before the shred loses it within the TTL.
    assert motor.fragmentar(ctx.cofre_id, "de novo") == reg  # idempotent


def test_fragmentar_refused_before_legal_retention(motor: FieldCrypto, relogio: Relogio) -> None:
    cofre = motor.criar_cofre(ORG_A, "documento", retencao_legal_ate=NOW + timedelta(days=365))
    with pytest.raises(RetencaoLegalAtiva):
        motor.fragmentar(cofre.id, "pedido do titular")
    relogio.avancar(366 * 86400)
    motor.fragmentar(cofre.id, "fim da retencao")


def test_fragmentar_requires_motivo(motor: FieldCrypto) -> None:
    cofre = motor.criar_cofre(ORG_A, "pessoa")
    with pytest.raises(ValueError):
        motor.fragmentar(cofre.id, "  ")


def test_reaplicar_fragmentacoes_after_restore(motor: FieldCrypto) -> None:
    ctx = _ctx(motor)
    snapshot_cofre = motor.store.cofre(ctx.cofre_id)  # "backup" taken before the shred
    motor.fragmentar(ctx.cofre_id, "pedido do titular")
    ledger = motor.store.listar_fragmentacoes()
    restored = FakeKeyStore()
    for k in motor.store.listar_keks():
        restored.inserir_kek(k)
    restored.inserir_cofre(snapshot_cofre)
    m2 = FieldCrypto(restored, motor.chaves)
    assert m2.reaplicar_fragmentacoes(ledger) == 1
    assert restored.cofre(ctx.cofre_id).dek_wrapped is None
    assert m2.reaplicar_fragmentacoes(ledger) == 0


def test_titulares_linked(motor: FieldCrypto) -> None:
    cofre = motor.criar_cofre(ORG_A, "pessoa", titulares=[("pessoa", "p-1")])
    assert motor.store.cofres_do_titular(ORG_A, "pessoa", "p-1") == [cofre.id]


# ── DEK cache ───────────────────────────────────────────────────────────


def test_dek_cache_ttl(motor: FieldCrypto, relogio: Relogio) -> None:
    ctx = _ctx(motor)
    store = motor.store
    token = motor.selar("a", ctx)
    reads = store.leituras_cofre
    for _ in range(5):
        motor.abrir(token, ctx, finalidade="x")
    assert store.leituras_cofre == reads  # served from the in-process cache
    relogio.avancar(31)
    motor.abrir(token, ctx, finalidade="x")
    assert store.leituras_cofre == reads + 1


# ── blind index ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "tipo,a,b",
    [
        ("cpf", "123.456.789-09", "12345678909"),
        ("cnpj", "12.ABC.345/01DE-35", "12abc34501de35"),
        ("telefone", "(11) 99457-3387", "+5511994573387"),
        ("email", "  Fulano@Exemplo.COM ", "fulano@exemplo.com"),
        ("rg", "12.345.678-x / sp", "12345678X SP"),
    ],
)
def test_blind_index_normalization(motor: FieldCrypto, tipo: str, a: str, b: str) -> None:
    ia, ib = motor.indice_cego(ORG_A, tipo, a), motor.indice_cego(ORG_A, tipo, b)
    assert ia == ib
    assert len(ia) == 32  # 16 bytes hex
    assert motor.indice_cego(ORG_B, tipo, a) != ia  # per-org key


def test_blind_index_rg_requires_uf() -> None:
    with pytest.raises(ValueError):
        normalizar_para_indice("rg", "12345678")
    assert normalizar_para_indice("rg", "12.345.678-9", uf="sp") == "123456789SP"


def test_blind_index_refuses_junk(motor: FieldCrypto) -> None:
    with pytest.raises(ValueError):
        motor.indice_cego(ORG_A, "telefone", "nao informado")
    with pytest.raises(ValueError):
        motor.indice_cego(ORG_A, "desconhecido", "x")


def test_blind_index_independent_of_mk_rotation() -> None:
    raw = json.loads(gerar_arquivo_chaves(now=NOW - timedelta(days=1)))
    a = FieldCrypto(FakeKeyStore(), ChavesMestras.from_value(json.dumps(raw)), agora=lambda: NOW)
    ring = KeyRing.from_value(json.dumps(raw["mk"])).rotate(
        "outro-segredo-mestre-0123456789abcdef", now=NOW, activation_delay=timedelta(0), retire_after=timedelta(days=1)
    )
    raw["mk"] = json.loads(ring.to_value())
    b = FieldCrypto(FakeKeyStore(), ChavesMestras.from_value(json.dumps(raw)), agora=lambda: NOW)
    assert a.indice_cego(ORG_A, "cpf", "12345678909") == b.indice_cego(ORG_A, "cpf", "12345678909")


def test_indices_aceitos_cover_index_key_rotation() -> None:
    raw = json.loads(gerar_arquivo_chaves(now=NOW - timedelta(days=1)))
    antes = FieldCrypto(FakeKeyStore(), ChavesMestras.from_value(json.dumps(raw)), agora=lambda: NOW)
    velho = antes.indice_cego(ORG_A, "cpf", "12345678909")
    ring = KeyRing.from_value(json.dumps(raw["indice"])).rotate(
        "novo-indice-0123456789abcdef0123", now=NOW, activation_delay=timedelta(0), retire_after=timedelta(days=30)
    )
    raw["indice"] = json.loads(ring.to_value())
    depois = FieldCrypto(FakeKeyStore(), ChavesMestras.from_value(json.dumps(raw)), agora=lambda: NOW)
    novo = depois.indice_cego(ORG_A, "cpf", "12345678909")
    assert novo != velho
    assert set(depois.indices_cegos_aceitos(ORG_A, "cpf", "12345678909")) == {novo, velho}


# ── media ───────────────────────────────────────────────────────────────


def test_media_roundtrip_and_path_aad(motor: FieldCrypto) -> None:
    cofre = motor.criar_cofre(ORG_A, "documento")
    ctx = MidiaCtx(org_id=ORG_A, cofre_id=cofre.id, caminho="org/a/rg-frente.jpg")
    blob = motor.selar_bytes(b"\x89PNG...", ctx)
    assert b"PNG" not in blob
    assert motor.abrir_bytes(blob, ctx, finalidade="analise") == b"\x89PNG..."
    with pytest.raises(AberturaFalhou):
        motor.abrir_bytes(blob, MidiaCtx(org_id=ORG_A, cofre_id=cofre.id, caminho="org/a/outro.jpg"), finalidade="x")


# ── registry ────────────────────────────────────────────────────────────


def test_registry_enforces_columns_and_finalidades(relogio: Relogio) -> None:
    reg = RegistroCampos.from_dict(
        {"v": 1, "campos": [{"coluna": COL, "cofre": "pessoa", "indice_cego": "cpf", "finalidades": ["contrato"]}]}
    )
    assert reg.campo(COL) == CampoSensivel(coluna=COL, cofre="pessoa", indice_cego="cpf", finalidades=("contrato",))
    assert [c.coluna for c in reg.por_tabela("social_wiring", "pessoas")] == [COL]
    m = FieldCrypto(FakeKeyStore(), _chaves(), registro=reg, agora=relogio.agora)
    ctx = _ctx(m)
    token = m.selar("v", ctx)
    with pytest.raises(FinalidadeNaoPermitida):
        m.abrir(token, ctx, finalidade="marketing")
    assert m.abrir(token, ctx, finalidade="contrato") == "v"
    with pytest.raises(FinalidadeNaoPermitida):
        m.selar("v", CampoCtx(org_id=ORG_A, coluna="social_wiring.pessoas.nao_registrada", row_id="r", cofre_id=ctx.cofre_id))


def test_registry_refuses_bad_rows() -> None:
    with pytest.raises(ValueError):
        RegistroCampos.from_dict({"v": 1, "campos": [{"coluna": "sem_ponto", "cofre": "pessoa"}]})
    with pytest.raises(ValueError):
        RegistroCampos.from_dict({"v": 1, "campos": [{"coluna": COL, "cofre": "carro"}]})
    with pytest.raises(ValueError):
        RegistroCampos.from_dict({"v": 1, "campos": [{"coluna": COL, "cofre": "pessoa"}] * 2})


# ── key material loading ────────────────────────────────────────────────


def test_missing_secret_file_is_loud(tmp_path) -> None:
    with pytest.raises(ChavesIndisponiveis):
        carregar_chaves_mestras(str(tmp_path / "nao-existe"))


def test_secret_file_loads(tmp_path) -> None:
    p = tmp_path / "keys"
    p.write_text(gerar_arquivo_chaves(now=NOW))
    chaves = carregar_chaves_mestras(str(p))
    assert chaves.mk_atual(NOW + timedelta(seconds=1))[0]


def test_env_points_at_secret_file(tmp_path, monkeypatch) -> None:
    p = tmp_path / "keys"
    p.write_text(gerar_arquivo_chaves(now=NOW))
    monkeypatch.setenv("NOCTUS_FIELD_CRYPTO_KEYS_FILE", str(p))
    assert carregar_chaves_mestras().mk_atual(NOW + timedelta(seconds=1))[0]


def test_keys_file_value_never_in_repr() -> None:
    raw = gerar_arquivo_chaves(now=NOW)
    secret = json.loads(raw)["mk"]["keys"][0]["secret"]
    assert secret not in repr(ChavesMestras.from_value(raw))


# ── factory + module-level API ──────────────────────────────────────────


def test_factory_defaults_to_fake() -> None:
    assert isinstance(make_key_store(), FakeKeyStore)


def test_module_level_api_requires_configuration(relogio: Relogio) -> None:
    fc_api.reset_field_crypto()
    with pytest.raises(ChavesIndisponiveis):
        fc_api.indice_cego(ORG_A, "cpf", "12345678909")
    m = FieldCrypto(FakeKeyStore(), _chaves(), agora=relogio.agora)
    fc_api.configure_field_crypto(m)
    try:
        ctx = _ctx(m)
        assert fc_api.abrir(fc_api.selar("v", ctx), ctx, finalidade="x") == "v"
    finally:
        fc_api.reset_field_crypto()


# ── SQL template ────────────────────────────────────────────────────────


def test_sql_template_shape() -> None:
    sql = field_crypto_migration("social_wiring")
    for table in ("cripto_chaves_org", "cripto_cofres", "cripto_cofre_titulares", "cripto_fragmentacoes"):
        assert f"CREATE TABLE IF NOT EXISTS social_wiring.{table}" in sql
        assert f"COMMENT ON TABLE social_wiring.{table} IS 'tier:service';" in sql
        assert f"REVOKE ALL ON social_wiring.{table} FROM PUBLIC, anon, authenticated;" in sql
    assert "FUNCTION social_wiring.cripto_fragmentar(" in sql
    assert "SECURITY DEFINER" in sql
    assert "REVOKE ALL ON FUNCTION social_wiring.cripto_fragmentar" in sql
    assert "ARRAY[]" not in sql
    assert "bytea" not in sql.lower()
    with pytest.raises(ValueError):
        field_crypto_migration("bad-schema")
