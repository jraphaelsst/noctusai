"""Certidão Única de Débitos (SP) — Resolução Conjunta SFP/PGE nº 1/2026.

ONE automatic type (`sefaz/sp/certidao-debitos`, GOV.BR login) replaces the
CND Fazenda SP + Dívida Ativa SP pair. These tests pin: the registry shape, the
defensive parser, the SIDEB service window (a call outside it is never made, so
never billed — the row waits `na_fila` and a sweep resumes it), the retired pair
folded into the Única's matriz row, and the contract keeping a still-complete old
pair while asking for the Única otherwise. No live InfoSimples call anywhere:
the response shapes are the documented ones.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from unittest.mock import MagicMock

import pytest
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.testing import MockSupabaseClient

from app.modules.card_hub import certidoes_matriz_service as matriz_svc
from app.modules.card_hub import certidoes_partes_service as partes
from app.modules.card_hub.contrato_gerador import derivacao, frases
from app.modules.certidoes import registry, service
from app.modules.certidoes.registry import (
    CERTIDOES_CONFIG,
    CONFIG_APOSENTADA_BY_TIPO,
    CONFIG_BY_TIPO,
    FUSO_SAO_PAULO,
    MANUAL_TIPOS_CONFIG,
    MATRIZ_LINHAS,
    config_for,
    janela_aberta,
    parse_resultado,
    proxima_abertura,
)
from tests.modules.test_certidoes_service import (
    ORG,
    _consulta_row,
    _db,
    _noop_analyze,
    _noop_extract_text,
    _resultado,
)

UNICA = "certidao_unica_sp"
VELHAS = ("cnd_fazenda_sp", "divida_ativa_sp")


def _sp(ano, mes, dia, hora, minuto=0):
    return datetime(ano, mes, dia, hora, minuto, tzinfo=FUSO_SAO_PAULO)


# 2026-12-09 is a Wednesday.
QUARTA_10H = _sp(2026, 12, 9, 10)
QUARTA_05H59 = _sp(2026, 12, 9, 5, 59)
QUARTA_21H = _sp(2026, 12, 9, 21)
QUARTA_20H59 = _sp(2026, 12, 9, 20, 59)
SABADO_10H = _sp(2026, 12, 12, 10)
DOMINGO_10H = _sp(2026, 12, 13, 10)
SEXTA_22H = _sp(2026, 12, 11, 22)


class TestRegistry:
    def test_one_automatic_type_replaces_the_pair(self):
        tipos = [c["tipo"] for c in CERTIDOES_CONFIG]
        assert UNICA in tipos
        assert not set(VELHAS) & set(tipos)
        assert len(CERTIDOES_CONFIG) == 9

    def test_unica_is_not_a_manual_only_type_any_more(self):
        assert UNICA not in {c["tipo"] for c in MANUAL_TIPOS_CONFIG}

    def test_endpoint_and_credential(self):
        cfg = config_for(UNICA)
        assert cfg["endpoint"] == "sefaz/sp/certidao-debitos"
        assert cfg["params_fn"] == "govbr" and cfg["requer_credencial"] == "govbr"
        assert set(cfg["requer_campos"]) == {"cpf", "cnpj"}

    def test_the_retired_pair_is_never_fetchable_but_stays_readable(self):
        for tipo in VELHAS:
            assert config_for(tipo) is None and tipo not in CONFIG_BY_TIPO
            assert registry.config_para_leitura(tipo) is CONFIG_APOSENTADA_BY_TIPO[tipo]

    def test_matriz_one_row_for_the_unica_and_fgts_stays_5_13(self):
        por_tipo = {l["tipo"]: l for l in MATRIZ_LINHAS}
        assert por_tipo[UNICA]["linha"] == "5.11"
        assert por_tipo[UNICA]["rotulo"] == "Certidão Única de Débitos (SP)"
        assert not set(VELHAS) & set(por_tipo)
        assert por_tipo["fgts_regularidade"]["linha"] == "5.13"
        assert "5.12" not in {l["linha"] for l in MATRIZ_LINHAS}


class TestParser:
    def test_documented_fields_fill_number_dates_and_negative(self):
        resp = {"code": 200, "data": [{
            "certidao_codigo": "1234.5678.9012.3456", "numero": "ignorado",
            "emissao_data": "08/12/2026", "validade_data": "08/03/2027",
            "certidao_negativa": True, "conseguiu_emitir_certidao_negativa": True,
            "validade": "90 dias",
        }]}
        out = parse_resultado(config_for(UNICA), {"raw_response": resp})
        assert out["numero"] == "1234.5678.9012.3456"
        assert out["emitida_em"] == "2026-12-08" and out["validade_ate"] == "2027-03-08"
        assert out["resultado"] == "negativa"

    def test_number_falls_back_to_numero(self):
        out = parse_resultado(config_for(UNICA), {"raw_response": {"code": 200, "data": [{"numero": "ABC"}]}})
        assert out["numero"] == "ABC"

    @pytest.mark.parametrize("item", [
        {"certidao_negativa": False, "conseguiu_emitir_certidao_negativa": False},
        {"certidao_negativa": True, "conseguiu_emitir_certidao_negativa": False},
        {"certidao_negativa": True},
        {"certidao_negativa": "sim", "conseguiu_emitir_certidao_negativa": "sim"},
        {},
    ])
    def test_anything_short_of_both_true_is_not_guessed(self, item):
        out = parse_resultado(config_for(UNICA), {"raw_response": {"code": 200, "data": [item]}})
        assert out.get("resultado") is None

    def test_validity_text_is_not_a_date(self):
        out = parse_resultado(config_for(UNICA), {"raw_response": {"code": 200, "data": [{"validade": "90 dias"}]}})
        assert out.get("validade_ate") is None

    def test_empty_response_does_not_raise(self):
        assert parse_resultado(config_for(UNICA), {"raw_response": {"code": 200, "data": []}}) is not None


class TestJanela:
    @pytest.mark.parametrize("agora,aberta", [
        (QUARTA_10H, True),
        (QUARTA_05H59, False),
        (_sp(2026, 12, 9, 6, 0), True),
        (QUARTA_20H59, True),
        (QUARTA_21H, False),
        (SABADO_10H, False),
        (DOMINGO_10H, False),
        (SEXTA_22H, False),
    ])
    def test_open_only_on_weekdays_06_to_21_sao_paulo(self, agora, aberta):
        assert janela_aberta(config_for(UNICA), agora) is aberta

    def test_utc_instant_is_read_in_sao_paulo(self):
        # 08:30 UTC is 05:30 in São Paulo (UTC-3): still closed.
        assert janela_aberta(config_for(UNICA), datetime(2026, 12, 9, 8, 30, tzinfo=timezone.utc)) is False
        assert janela_aberta(config_for(UNICA), datetime(2026, 12, 9, 9, 0, tzinfo=timezone.utc)) is True

    def test_a_type_without_a_window_is_always_open(self):
        assert janela_aberta(config_for("cnd_federal"), SABADO_10H) is True
        assert proxima_abertura(config_for("cnd_federal"), SABADO_10H) is None

    def test_next_opening(self):
        assert proxima_abertura(config_for(UNICA), QUARTA_10H) is None
        assert proxima_abertura(config_for(UNICA), QUARTA_05H59) == _sp(2026, 12, 9, 6)
        assert proxima_abertura(config_for(UNICA), QUARTA_21H) == _sp(2026, 12, 10, 6)
        assert proxima_abertura(config_for(UNICA), SEXTA_22H) == _sp(2026, 12, 14, 6)  # Monday
        assert proxima_abertura(config_for(UNICA), SABADO_10H) == _sp(2026, 12, 14, 6)

    def test_naive_datetime_is_refused(self):
        with pytest.raises(ValueError):
            janela_aberta(config_for(UNICA), datetime(2026, 12, 9, 10))

    def test_message_names_the_next_opening(self):
        msg = registry.msg_aguardando_janela(config_for(UNICA), SEXTA_22H)
        assert "segunda-feira" in msg and "14/12" in msg and "06h" in msg


class _Http:
    def __init__(self):
        self.posts = []

    async def post(self, url, **kw):
        self.posts.append(url)
        r = MagicMock()
        r.json.return_value = {"code": 606, "code_message": "x"}
        return r

    get = post


def _seed(status="pendente", **over):
    return _db(
        certidao_consultas=[_consulta_row()],
        certidao_resultados=[_resultado(tipo=UNICA, id="r-cu", ordem=9, status=status, **over)],
    )


def _row(db, rid="r-cu"):
    return db.table("certidao_resultados").select("*").eq("id", rid).execute().data[0]


async def _run(db, http, agora):
    await service._process_single_certidao(
        config_for(UNICA), _consulta_row(), "tok", db, "r-cu", http, FakeStorageBackend(),
        analyze=_noop_analyze, extract_text=_noop_extract_text,
        core_db=MockSupabaseClient(schema="public"), agora=agora,
    )


def _com_login(name, org_id=None):
    return {"infosimples_govbr_cpf": "98765432100", "infosimples_govbr_senha": "x"}.get(name)


class TestPipelineJanela:
    @pytest.mark.asyncio
    async def test_outside_the_window_nothing_is_called_and_the_row_waits(self, credenciais):
        credenciais(_com_login)
        db, http = _seed(), _Http()
        await _run(db, http, SABADO_10H)
        assert http.posts == []
        row = _row(db)
        assert row["status"] == "na_fila"
        assert "06h" in row["erro_mensagem"] and "dias úteis" in row["erro_mensagem"]
        assert db.table("certidao_consultas").select("status").execute().data[0]["status"] != "erro"

    @pytest.mark.asyncio
    async def test_without_the_login_the_pendency_wins_over_the_window(self, credenciais):
        credenciais(lambda n, o=None: None)
        db, http = _seed(), _Http()
        await _run(db, http, SABADO_10H)
        row = _row(db)
        assert row["status"] == "pendente" and row["erro_mensagem"] == registry.MSG_REQUER_GOVBR

    @pytest.mark.asyncio
    async def test_inside_the_window_it_calls_the_source(self, credenciais):
        credenciais(_com_login)
        db, http = _seed(), _Http()
        await _run(db, http, QUARTA_10H)
        assert len(http.posts) == 1

    @pytest.mark.asyncio
    async def test_a_human_locked_row_is_not_queued(self, credenciais):
        credenciais(_com_login)
        db, http = _seed(status="sucesso", resultado_origem="manual"), _Http()
        await _run(db, http, SABADO_10H)
        assert _row(db)["status"] == "sucesso" and http.posts == []


class TestRetomadaDaFila:
    @pytest.mark.asyncio
    async def test_a_closed_window_resumes_nothing(self):
        db = _seed(status="na_fila")
        chamados = []

        async def um(*a, **k):
            chamados.append(a)

        assert await service.retomar_fila_janela(db, FakeStorageBackend(), agora=SABADO_10H, process_one=um) == 0
        assert chamados == []

    @pytest.mark.asyncio
    async def test_an_open_window_drains_the_queue(self):
        db = _seed(status="na_fila")
        chamados = []

        async def um(config, consulta, token, db_, rid, *a, **k):
            chamados.append((config["tipo"], rid, token, k.get("agora")))

        n = await service.retomar_fila_janela(
            db, FakeStorageBackend(), agora=QUARTA_10H, process_one=um, token_for=lambda org: "tok",
        )
        assert n == 1 and chamados == [(UNICA, "r-cu", "tok", QUARTA_10H)]

    @pytest.mark.asyncio
    async def test_without_a_token_the_row_fails_loudly_instead_of_waiting_forever(self):
        db = _seed(status="na_fila")

        async def um(*a, **k):  # pragma: no cover - must not be reached
            raise AssertionError("no token, no call")

        n = await service.retomar_fila_janela(
            db, FakeStorageBackend(), agora=QUARTA_10H, process_one=um, token_for=lambda org: None,
        )
        assert n == 0 and _row(db)["status"] == "erro"

    @pytest.mark.asyncio
    async def test_only_queued_rows_of_a_windowed_type_are_touched(self):
        db = _db(
            certidao_consultas=[_consulta_row()],
            certidao_resultados=[
                _resultado(tipo=UNICA, id="r-pend", status="pendente"),
                _resultado(tipo="tjsp_esaj", id="r-tj", status="na_fila"),
            ],
        )

        async def um(*a, **k):  # pragma: no cover - must not be reached
            raise AssertionError("nothing of ours is queued")

        n = await service.retomar_fila_janela(
            db, FakeStorageBackend(), agora=QUARTA_10H, process_one=um, token_for=lambda org: "tok",
        )
        assert n == 0

    @pytest.mark.asyncio
    async def test_the_sweep_schedules_a_resume_only_when_the_window_is_open(self):
        agendados = []

        def agenda(coro, **kw):
            agendados.append(kw.get("name"))
            coro.close()

        db = _seed(status="na_fila")
        assert service.agendar_retomada_janela(db, FakeStorageBackend(), agora=SABADO_10H, schedule=agenda) is False
        assert service.agendar_retomada_janela(db, FakeStorageBackend(), agora=QUARTA_10H, schedule=agenda) is True
        assert agendados == ["certidoes_janela"]

    @pytest.mark.asyncio
    async def test_nothing_queued_nothing_scheduled(self):
        db = _seed(status="pendente")
        assert service.agendar_retomada_janela(
            db, FakeStorageBackend(), agora=QUARTA_10H, schedule=lambda c, **k: pytest.fail("no")
        ) is False


class TestFold:
    def test_a_retired_row_with_nothing_is_dropped_never_shown(self):
        vazia = _resultado(tipo="cnd_fazenda_sp", id="v", status="pendente")
        demais, legado = service.separar_legado_da_unica([vazia])
        assert demais == [] and legado is None
        assert service.e_aposentado_sem_evidencia(vazia)

    def test_the_one_with_an_apontamento_wins_then_the_newest(self):
        a = _resultado(tipo="cnd_fazenda_sp", id="a", status="sucesso", resultado="negativa", emitida_em="2026-10-01")
        b = _resultado(tipo="divida_ativa_sp", id="b", status="sucesso", resultado="positiva", emitida_em="2026-09-01")
        c = _resultado(tipo="cnd_fazenda_sp", id="c", status="sucesso", resultado="negativa", emitida_em="2026-11-01")
        assert service.separar_legado_da_unica([a, b])[1]["id"] == "b"
        assert service.separar_legado_da_unica([a, c])[1]["id"] == "c"

    def test_other_types_pass_through_in_order(self):
        x = _resultado(tipo="cnd_federal", id="x")
        y = _resultado(tipo=UNICA, id="y")
        assert [r["id"] for r in service.separar_legado_da_unica([x, y])[0]] == ["x", "y"]


def _legado(tipo, rid, **over):
    base = dict(tipo=tipo, id=rid, status="sucesso", resultado="negativa", numero="N-1",
                emitida_em="2026-10-01", validade_ate="2027-04-01", arquivo_url="k/a.pdf",
                created_at="2026-10-01T10:00:00+00:00")
    base.update(over)
    return _resultado(**base)


class TestMatrizReaders:
    def test_matriz_shows_the_old_certificate_with_a_document_in_the_unica_row(self):
        por_tipo, _ = matriz_svc._index_resultados([_legado("cnd_fazenda_sp", "old")])
        assert por_tipo[UNICA]["id"] == "old"

    def test_matriz_a_real_unica_beats_the_old_one(self):
        nova = _legado(UNICA, "new", created_at="2026-12-01T10:00:00+00:00")
        por_tipo, _ = matriz_svc._index_resultados([_legado("cnd_fazenda_sp", "old"), nova])
        assert por_tipo[UNICA]["id"] == "new"

    def test_matriz_an_empty_pending_unica_yields_to_the_old_certificate(self):
        vazia = _resultado(tipo=UNICA, id="vazia", status="pendente")
        por_tipo, _ = matriz_svc._index_resultados([_legado("divida_ativa_sp", "old"), vazia])
        assert por_tipo[UNICA]["id"] == "old"

    def test_matriz_a_retired_row_that_never_issued_shows_the_unica_instead(self):
        morta = _resultado(tipo="cnd_fazenda_sp", id="morta", status="pendente")
        vazia = _resultado(tipo=UNICA, id="vazia", status="pendente")
        por_tipo, _ = matriz_svc._index_resultados([morta, vazia])
        assert por_tipo[UNICA]["id"] == "vazia"

    def test_partes_follows_the_same_rule(self):
        por_tipo, _ = partes.indexar_vencedores([_legado("cnd_fazenda_sp", "old")])
        assert por_tipo[UNICA]["id"] == "old"
        por_tipo, _ = partes.indexar_vencedores([_legado("cnd_fazenda_sp", "old"), _legado(UNICA, "new")])
        assert por_tipo[UNICA]["id"] == "new"

    def test_a_legacy_cell_is_labelled_and_never_offered_as_a_live_emission(self):
        row = {**_legado("cnd_fazenda_sp", "old"), "consulta_origem": "automatica"}
        cel = partes.montar_celula(UNICA, row, date(2026, 12, 8), 30)
        assert cel["tipo_legado"] == "cnd_fazenda_sp"
        assert partes._emissao_automatica(UNICA, row) is False

    def test_a_live_unica_cell_is_an_automatic_emission(self):
        row = {**_legado(UNICA, "new"), "consulta_origem": "automatica"}
        assert partes._emissao_automatica(UNICA, row) is True
        assert partes.montar_celula(UNICA, row, date(2026, 12, 8), 30)["tipo_legado"] is None


class TestAgregadosIgnoramAposentadosVazios:
    def test_a_dead_retired_row_does_not_keep_a_consulta_processing(self):
        db = _db(
            certidao_consultas=[_consulta_row(status="processando")],
            certidao_resultados=[
                _resultado(tipo="cnd_federal", id="ok", status="sucesso", resultado="negativa", numero="1",
                           emitida_em="2026-12-01", arquivo_url="k/a.pdf"),
                _resultado(tipo="cnd_fazenda_sp", id="morta", status="pendente"),
                _resultado(tipo="divida_ativa_sp", id="morta2", status="na_fila"),
            ],
        )
        service._atualizar_status_consulta("consulta-001", ORG, db)
        assert db.table("certidao_consultas").select("status").execute().data[0]["status"] != "processando"


def _cert(tipo, emitida=date(2026, 11, 1), validade=None, resultado="negativa"):
    from app.modules.card_hub.contrato_gerador.dados import Certidao  # noqa: PLC0415

    return Certidao(tipo=tipo, numero="N", emitida_em=emitida, validade_ate=validade, resultado=resultado)


class TestContrato:
    def test_the_unica_is_a_required_line_for_cpf_and_cnpj(self):
        assert UNICA in derivacao.tipos_exigidos("cpf", None)
        assert UNICA in derivacao.tipos_exigidos("cnpj", None)
        assert not set(VELHAS) & set(derivacao.tipos_exigidos("cpf", None))

    def test_a_card_with_nothing_is_asked_for_the_unica_not_the_pair(self):
        tipos = derivacao.tipos_exigidos("cpf", {})
        assert UNICA in tipos and not set(VELHAS) & set(tipos)

    def test_a_complete_old_pair_keeps_standing_in_its_place(self):
        idx = {t: _cert(t) for t in VELHAS}
        tipos = derivacao.tipos_exigidos("cpf", idx)
        assert set(VELHAS) <= set(tipos) and UNICA not in tipos
        assert tipos.index("cnd_fazenda_sp") + 1 == tipos.index("divida_ativa_sp")

    def test_half_of_the_old_pair_is_not_enough(self):
        tipos = derivacao.tipos_exigidos("cpf", {"cnd_fazenda_sp": _cert("cnd_fazenda_sp")})
        assert UNICA in tipos and not set(VELHAS) & set(tipos)

    def test_a_valid_unica_replaces_the_pair_even_when_both_are_on_file(self):
        idx = {t: _cert(t) for t in VELHAS}
        idx[UNICA] = _cert(UNICA, emitida=date(2026, 12, 7), validade=date(2027, 3, 7))
        tipos = derivacao.tipos_exigidos("cpf", idx)
        assert UNICA in tipos and not set(VELHAS) & set(tipos)

    def test_the_label_table_marks_the_unica_required_and_the_pair_not(self):
        por_tipo = {t[0]: t for t in frases.CERTIDOES}
        assert por_tipo[UNICA][3:5] == (True, True)
        assert all(por_tipo[t][3:5] == (False, False) for t in VELHAS)
