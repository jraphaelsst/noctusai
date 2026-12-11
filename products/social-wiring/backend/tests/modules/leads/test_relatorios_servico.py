"""Lead reports as dated facts: generate/freeze/idempotence, config, delivery (WhatsApp implantação, e-mail seam, never a customer),
the two scheduled jobs, reconciliation. Synthetic ids only; the sender / recipients / e-mail are fakes at the real seams."""
from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from uuid import UUID

import pytest

from noctusai_lib.primitives.exceptions import ValidationError_
from noctusai_lib.testing import MockSupabaseClient

from app.modules.leads.relatorios import entrega, scheduler, servico
from app.modules.leads.relatorios.fonte import FiltrosRelatorio, FonteSupabase, aplicar
from app.modules.leads.services import dimensions_service
from app.modules.processos.avisos import DryRunStaffLineSender, FakeStaffLineSender

ORG = UUID("00000000-0000-4000-8000-0000000000a1")
OUTRA = UUID("00000000-0000-4000-8000-0000000000b2")
DE, ATE = date(2026, 11, 1), date(2026, 11, 30)


def _client():
    db = MockSupabaseClient().schema("social_wiring")
    dimensions_service.ensure_default_dimensions(db, ORG)
    return db


def _canais(db):
    return [s["id"] for s in dimensions_service.list_sources(db, ORG)]


def _funil(i, canal, dia="2026-11-10", **kw):
    return {
        "org_id": str(ORG), "lead_id": f"00000000-0000-4000-8000-{i:012d}", "origem_id": canal, "corretor_id": None, "atendente_id": None,
        "tipo_lead": "novo", "transacao": "venda", "temperatura": None, "anuncio_tier": None, "codigo_imovel": f"IM{i}",
        "data_entrada": dia, "visitou": False, "propostas": 0, "vendas": 0, **kw,
    }


def _processo(i, lead_i, valor, canal=None, dia="2026-11-20T12:00:00+00:00"):
    return {
        "org_id": str(ORG), "processo_id": f"00000000-0000-4000-8001-{i:012d}", "caso_id": f"c{i}",
        "lead_id": f"00000000-0000-4000-8000-{lead_i:012d}", "imovel_codigo": f"IM{lead_i}", "valor_centavos": valor,
        "proposta_em": dia, "encerrado_em": dia,
    }


def _mundo():
    db = _client()
    c1, c2 = _canais(db)[:2]
    db.set_table_data("vw_lead_funil", [_funil(1, c1, vendas=1, visitou=True, propostas=1), _funil(2, c1), _funil(3, c2, temperatura="quente"), _funil(4, c1, dia="2026-10-05")])
    db.set_table_data("vw_lead_processo_venda", [_processo(1, 1, 60_000_000)])
    return db, FonteSupabase(db), (c1, c2)


class TestGerar:
    def test_run_is_a_dated_row_with_frozen_payload_and_a_generated_event(self):
        db, fonte, _ = _mundo()
        run, criado = servico.gerar(db, fonte, ORG, "mensal", DE, ATE, origem="agendado")
        assert criado and run["kind"] == "mensal" and run["periodo_inicio"] == "2026-11-01" and run["origem"] == "agendado"
        assert run["payload"]["leads"]["total"] == 3 and run["payload"]["vendas"]["vendas"] == 1
        assert run["payload"]["vendas"]["valor_centavos"] == 60_000_000
        assert run["payload"]["leads"]["anterior"] == 1  # the October lead
        eventos = servico.listar_eventos(db, ORG, run["id"])
        assert [e["event_type"] for e in eventos] == ["relatorio_gerado"]

    def test_frozen_means_a_later_change_of_the_data_does_not_move_the_stored_number(self):
        db, fonte, (c1, _) = _mundo()
        run, _ = servico.gerar(db, fonte, ORG, "personalizado", DE, ATE)
        db.set_table_data("vw_lead_funil", [_funil(9, c1)])  # data changes after the fact
        stored = servico.obter(db, ORG, run["id"])
        assert stored["payload"]["leads"]["total"] == 3

    def test_scheduled_kind_is_idempotent_per_period(self):
        db, fonte, _ = _mundo()
        a, c1 = servico.gerar(db, fonte, ORG, "semanal", date(2026, 11, 2), date(2026, 11, 8), origem="agendado")
        b, c2 = servico.gerar(db, fonte, ORG, "semanal", date(2026, 11, 2), date(2026, 11, 8), origem="agendado")
        assert (c1, c2) == (True, False) and a["id"] == b["id"]
        assert len(db.table("lead_relatorios").select("id").execute().data) == 1

    def test_custom_report_is_always_a_new_run_and_keeps_its_filters(self):
        db, fonte, (c1, _) = _mundo()
        f = FiltrosRelatorio(canal_id=[c1])
        r1, _ = servico.gerar(db, fonte, ORG, "personalizado", DE, ATE, filtros=f, user_id="u1")
        r2, _ = servico.gerar(db, fonte, ORG, "personalizado", DE, ATE, filtros=f, user_id="u1")
        assert r1["id"] != r2["id"] and r1["filtros"] == {"canal_id": [c1]} and r1["gerado_por"] == "u1"
        assert r1["payload"]["leads"]["total"] == 2  # only canal 1 (leads 1 and 2)

    def test_list_omits_the_payload_and_get_returns_it_with_events(self):
        db, fonte, _ = _mundo()
        run, _ = servico.gerar(db, fonte, ORG, "personalizado", DE, ATE)
        rows, total = servico.listar(db, ORG)
        assert total == 1 and "payload" not in rows[0]
        assert servico.obter(db, ORG, run["id"])["eventos"]

    def test_other_org_cannot_read_a_run(self):
        db, fonte, _ = _mundo()
        run, _ = servico.gerar(db, fonte, ORG, "personalizado", DE, ATE)
        assert servico.obter(db, OUTRA, run["id"]) is None

    def test_invalid_period_is_refused_loudly(self):
        db, fonte, _ = _mundo()
        with pytest.raises(ValidationError_):
            servico.gerar(db, fonte, ORG, "personalizado", ATE, DE)
        with pytest.raises(ValidationError_):
            servico.gerar(db, fonte, ORG, "diario", DE, ATE)

    def test_filters_narrow_every_comparison_window(self):
        rows = [_funil(1, "a", transacao="venda"), _funil(2, "a", transacao="locacao"), _funil(3, "b", temperatura="frio")]
        assert [r["lead_id"][-1] for r in aplicar(rows, FiltrosRelatorio(transacao="locacao"), imovel_key="codigo_imovel")] == ["2"]
        assert len(aplicar(rows, FiltrosRelatorio(canal_id=["a"]), imovel_key="codigo_imovel")) == 2
        assert len(aplicar(rows, FiltrosRelatorio(imovel=["im3"]), imovel_key="codigo_imovel")) == 1


class TestFechamentoSources:
    def test_process_sale_is_attributed_to_the_leads_canal_and_the_historic_table_fills_only_the_gaps(self):
        db, fonte, (c1, c2) = _mundo()
        db.set_table_data(
            "lead_vendas",
            [
                # same imóvel as the process sale -> NOT counted twice
                {"id": "v1", "org_id": str(ORG), "lead_id": None, "codigo_imovel": "IM1", "data_venda": "2026-11-20", "valor": 600000.0, "origem_id": c1, "corretor_id": None},
                # a sale that has no process -> the fallback counts it
                {"id": "v2", "org_id": str(ORG), "lead_id": None, "codigo_imovel": "IM77", "data_venda": "2026-11-25", "valor": 100000.0, "origem_id": c2, "corretor_id": None},
            ],
        )
        vendas = fonte.vendas(ORG, DE, ATE, FiltrosRelatorio())
        assert sorted((v["fonte"], v["imovel_codigo"]) for v in vendas) == [("historico", "IM77"), ("processo", "IM1")]
        proc = next(v for v in vendas if v["fonte"] == "processo")
        assert proc["origem_id"] == c1 and proc["valor_centavos"] == 60_000_000
        assert next(v for v in vendas if v["fonte"] == "historico")["valor_centavos"] == 10_000_000


class TestConfig:
    def test_ships_off_and_records_what_changed_not_the_addresses(self):
        db = _client()
        assert servico.ler_config(db, ORG)["semanal_ativo"] is False and servico.ler_config(db, ORG)["configurado"] is False
        cfg = servico.gravar_config(db, ORG, "u1", {"semanal_ativo": True, "entregar_email": True, "emails": ["Dono@Example.com", "dono@example.com"]})
        assert cfg["emails"] == ["dono@example.com"] and cfg["semanal_ativo"] is True and cfg["configurado"] is True
        evt = db.table("lead_relatorio_eventos").select("*").eq("event_type", "config_alterada").execute().data[0]
        assert "dono@example.com" not in str(evt) and evt["data"]["emails"] == 1

    def test_email_on_requires_a_recipient_and_valid_addresses(self):
        db = _client()
        with pytest.raises(ValidationError_):
            servico.gravar_config(db, ORG, "u1", {"entregar_email": True})
        with pytest.raises(ValidationError_):
            servico.gravar_config(db, ORG, "u1", {"emails": ["not-an-email"]})

    def test_partial_update_keeps_the_other_switches(self):
        db = _client()
        servico.gravar_config(db, ORG, "u1", {"mensal_ativo": True})
        cfg = servico.gravar_config(db, ORG, "u1", {"semanal_ativo": True})
        assert cfg["mensal_ativo"] is True and cfg["semanal_ativo"] is True


class _Destinatarios:
    def __init__(self, pessoas, implantacao=False):
        self.pessoas, self.implantacao = pessoas, implantacao

    def whatsapp(self, org_id):
        return self.pessoas, self.implantacao


class _Email:
    def __init__(self, falha=False):
        self.enviados, self.falha = [], falha

    async def send(self, mail):
        if self.falha:
            raise RuntimeError("boom")
        self.enviados.append(mail)


def _deps(sender, pessoas, implantacao=False, email=None):
    return entrega.EntregaDeps(staff_sender=sender, destinatarios=_Destinatarios(pessoas, implantacao), email_sender_factory=lambda: email)


def _run_pronto():
    db, fonte, _ = _mundo()
    run, _ = servico.gerar(db, fonte, ORG, "mensal", DE, ATE, origem="agendado")
    return db, run


def _eventos(db, run):
    return [(e["event_type"], e.get("canal"), e.get("resultado")) for e in servico.listar_eventos(db, ORG, run["id"])]


class TestEntrega:
    def test_whatsapp_goes_to_the_owner_with_summary_and_link_only(self):
        db, run = _run_pronto()
        sender = FakeStaffLineSender()
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_whatsapp": True}, _deps(sender, [{"user_id": "o", "telefone": "5511900000001"}])))
        (org, tel, texto), = sender.enviados
        assert tel == "5511900000001" and run["id"] in texto and "Leads:" in texto and "Vendas:" in texto
        assert not texto.startswith(entrega.PREFIXO_IMPLANTACAO)
        assert ("entrega_whatsapp", "whatsapp", "enviado") in _eventos(db, run)

    def test_implantacao_mode_sends_only_to_the_grant_holders_with_the_prefix(self):
        db, run = _run_pronto()
        sender = FakeStaffLineSender()
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_whatsapp": True}, _deps(sender, [{"user_id": "t", "telefone": "5511900000002"}], implantacao=True)))
        (_, tel, texto), = sender.enviados
        assert tel == "5511900000002" and texto.startswith(entrega.PREFIXO_IMPLANTACAO)

    def test_dry_run_sender_records_simulated_and_sends_nothing(self):
        db, run = _run_pronto()
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_whatsapp": True}, _deps(DryRunStaffLineSender(), [{"user_id": "o", "telefone": "5511900000001"}])))
        assert ("entrega_whatsapp", "whatsapp", "simulado") in _eventos(db, run)

    def test_failures_and_missing_data_are_events_never_exceptions(self):
        db, run = _run_pronto()
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_whatsapp": True}, _deps(FakeStaffLineSender(falha="linha_off"), [{"user_id": "o", "telefone": "5511900000001"}])))
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_whatsapp": True}, _deps(FakeStaffLineSender(), [{"user_id": "o", "telefone": None}])))
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_whatsapp": True}, _deps(FakeStaffLineSender(), [])))
        resultados = [r for t, _, r in _eventos(db, run)]
        assert "linha_off" in resultados and "sem_telefone" in resultados and "sem_destinatario" in resultados

    def test_email_not_configured_is_a_named_seam_not_a_fake_success(self):
        db, run = _run_pronto()
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_email": True, "emails": ["a@example.com"]}, _deps(FakeStaffLineSender(), [], email=None)))
        assert ("entrega_ignorada", "email", "nao_configurado") in _eventos(db, run)

    def test_email_goes_to_the_configured_list_only(self):
        db, run = _run_pronto()
        mail = _Email()
        asyncio.run(entrega.entregar(db, ORG, run, {"entregar_email": True, "emails": ["a@example.com", "b@example.com"]}, _deps(FakeStaffLineSender(), [], email=mail)))
        assert [m.to for m in mail.enviados] == [["a@example.com"], ["b@example.com"]]
        assert ("entrega_email", "email", "enviado") in _eventos(db, run)

    def test_one_channel_failing_does_not_stop_the_other(self):
        db, run = _run_pronto()
        sender = FakeStaffLineSender()
        cfg = {"entregar_whatsapp": True, "entregar_email": True, "emails": ["a@example.com"]}
        asyncio.run(entrega.entregar(db, ORG, run, cfg, _deps(sender, [{"user_id": "o", "telefone": "5511900000001"}], email=_Email(falha=True))))
        assert len(sender.enviados) == 1 and ("entrega_falhou", "email", "excecao: RuntimeError") in _eventos(db, run)

    def test_nothing_is_sent_when_no_channel_is_on(self):
        db, run = _run_pronto()
        sender = FakeStaffLineSender()
        asyncio.run(entrega.entregar(db, ORG, run, {}, _deps(sender, [{"user_id": "o", "telefone": "5511900000001"}])))
        assert sender.enviados == []


class _Sched:
    def __init__(self):
        self.jobs = {}

    def register(self, job, fn, *, cron, misfire_grace_time):
        self.jobs[job] = (fn, cron, misfire_grace_time)


class TestScheduler:
    def test_both_jobs_are_registered_on_the_expected_crons(self):
        s = _Sched()
        scheduler.configure(scheduler=s)
        assert s.jobs[scheduler.JOB_SEMANAL][1] == "0 7 * * 1" and s.jobs[scheduler.JOB_MENSAL][1] == "0 7 1 * *"

    def _on(self, db, **flags):
        servico.gravar_config(db, ORG, "u", flags)

    def _deps_factory(self, sender):
        return lambda: _deps(sender, [{"user_id": "o", "telefone": "5511900000001"}])

    def test_monday_job_generates_the_previous_week_and_delivers_once(self):
        db, _, _ = _mundo()
        self._on(db, semanal_ativo=True)
        sender = FakeStaffLineSender()
        agora = datetime(2026, 11, 16, 10, 0, tzinfo=timezone.utc)  # a Monday
        out1 = asyncio.run(scheduler.executar("semanal", client=db, agora=agora, deps_factory=self._deps_factory(sender)))
        out2 = asyncio.run(scheduler.executar("semanal", client=db, agora=agora, deps_factory=self._deps_factory(sender)))
        assert out1 == {str(ORG): "gerado"} and out2 == {str(ORG): "ja_existia"}
        run = db.table("lead_relatorios").select("*").execute().data[0]
        assert (run["periodo_inicio"], run["periodo_fim"], run["origem"]) == ("2026-11-09", "2026-11-15", "agendado")
        assert len(sender.enviados) == 1  # a re-fired job never delivers twice

    def test_day_one_job_generates_the_previous_month(self):
        db, _, _ = _mundo()
        self._on(db, mensal_ativo=True)
        asyncio.run(scheduler.executar("mensal", client=db, agora=datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc), deps_factory=self._deps_factory(FakeStaffLineSender())))
        run = db.table("lead_relatorios").select("*").execute().data[0]
        assert (run["kind"], run["periodo_inicio"], run["periodo_fim"]) == ("mensal", "2026-11-01", "2026-11-30")

    def test_orgs_that_did_not_switch_it_on_get_nothing(self):
        db, _, _ = _mundo()
        assert asyncio.run(scheduler.executar("mensal", client=db, agora=datetime(2026, 12, 1, tzinfo=timezone.utc))) == {}
        assert db.table("lead_relatorios").select("id").execute().data == []

    def test_one_org_failing_does_not_stop_the_job(self):
        db, _, _ = _mundo()
        self._on(db, mensal_ativo=True)

        def quebrada(_client):
            raise RuntimeError("boom")

        out = asyncio.run(scheduler.executar("mensal", client=db, agora=datetime(2026, 12, 1, tzinfo=timezone.utc), fonte_factory=quebrada))
        assert out == {str(ORG): "erro"}


class TestReconciliacao:
    def test_computed_closing_vs_the_sheets_figures_per_month_and_canal(self):
        db, fonte, (c1, c2) = _mundo()
        nome1 = next(s["label"] for s in dimensions_service.list_sources(db, ORG) if s["id"] == c1)
        db.set_table_data(
            "lead_fechamento_referencia",
            [
                {"org_id": str(ORG), "ano": 2026, "mes": 11, "tipo": "leads", "origem_id": c1, "origem_raw": nome1, "quantidade": 2},
                {"org_id": str(ORG), "ano": 2026, "mes": 11, "tipo": "vendas", "origem_id": c1, "origem_raw": nome1, "quantidade": 2},
            ],
        )
        res = servico.reconciliar(fonte, ORG, [(2026, 11)])
        linhas = {(l["tipo"], l["canal"]): l for l in res["linhas"]}
        assert linhas[("leads", nome1)]["calculado"] == 2 and linhas[("leads", nome1)]["diferenca"] == 0
        assert linhas[("vendas", nome1)]["calculado"] == 1 and linhas[("vendas", nome1)]["diferenca"] == -1
        assert res["resumo"]["iguais"] == 1 and res["resumo"]["diferentes"] == 1
