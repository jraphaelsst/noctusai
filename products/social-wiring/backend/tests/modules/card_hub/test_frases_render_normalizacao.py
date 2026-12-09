"""Render-time normalisers found by comparing a generated contract with its
signed counterpart (2026-10-13):

- a foreign party's RNE prints "RNE nº <n>" — never the issuing body;
- an RG órgão without its UF prints as stored AND readiness warns;
- a profissão outside the vocabulary ("aposentanda") is a readiness `falta`,
  never silently rewritten;
- logradouro/bairro/cidade print in title case (particles lower-case);
- the SP "Certidão Única de Débitos" (Resolução Conjunta SFP/PGE nº 1/2026)
  prints ONE clause-3 line in place of the two legacy SP lines, judged by
  its printed validity or emission + 90 days.

Every name, CPF and number here is synthetic.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

import pytest

from noctusai_lib.integrations.docx_render import get_docx_render_adapter

from app.modules.card_hub.contrato_gerador import derivacao, documento, frases, profissoes
from app.modules.card_hub.contrato_gerador.dados import Certidao, Endereco
from tests.modules.card_hub import contrato_gerador_fixtures as fx


def _avaliar(n: int, d):
    pol = fx.politica_variante(n)
    sw = derivacao.derivar_switches(d, pol, fx.REFERENCIA)
    return derivacao.avaliar(d, sw, pol, fx.ASSINATURA, fx.REFERENCIA)


def _texto(n: int, d) -> str:
    pol = fx.politica_variante(n)
    sw = derivacao.derivar_switches(d, pol, fx.REFERENCIA)
    av = derivacao.avaliar(d, sw, pol, fx.ASSINATURA, fx.REFERENCIA)
    assert av.pronto, (av.faltando, av.bloqueios)
    r = documento.renderizar(get_docx_render_adapter(real=True), d, sw, pol, fx.ASSINATURA)
    return "\n".join(r.paragrafos)


def _comprador(d, **campos):
    return replace(d, compradores=[replace(d.compradores[0], **campos), *d.compradores[1:]])


# ─── 1. identidade: RNE / RG órgão ────────────────────────────────────────


class TestIdentidade:
    def _pessoa(self, **campos):
        return replace(fx.variante(1).compradores[0], **campos)

    def test_rne_prints_numero_without_orgao(self):
        p = self._pessoa(nacionalidade="italiana", identidade_tipo="rne", rg="W-573.678-Z", rg_orgao="DIREX")
        assert frases.identidade_texto(p).endswith("da cédula de identidade RNE nº W-573.678-Z")
        assert "DIREX" not in frases.identidade_texto(p)

    def test_rnm_same_shape(self):
        p = self._pessoa(nacionalidade="italiana", identidade_tipo="rnm", rg="V123456-7", rg_orgao="CGPI/DIREX/DPF")
        assert frases.identidade_texto(p).endswith("da cédula de identidade RNM nº V123456-7")

    def test_rg_keeps_orgao_and_uf(self):
        p = self._pessoa(rg="18.568.536", rg_orgao="SSP/SP")
        assert frases.identidade_texto(p).endswith("da cédula de identidade RG 18.568.536-SSP-SP")
        assert frases.rg_orgao_sem_uf(p) is False

    def test_rg_orgao_sem_uf_prints_orgao_alone_never_invents_uf(self):
        p = self._pessoa(rg="19.131.047-5", rg_orgao="SSP")
        assert frases.rg_texto(p) == "19.131.047-5-SSP"
        assert frases.rg_orgao_sem_uf(p) is True

    @pytest.mark.parametrize("orgao", ["DPF", "", None])
    def test_orgao_federal_or_absent_is_not_sem_uf(self, orgao):
        assert frases.rg_orgao_sem_uf(self._pessoa(rg_orgao=orgao)) is False

    def test_rne_orgao_is_never_judged_for_uf(self):
        p = self._pessoa(nacionalidade="italiana", identidade_tipo="rne", rg_orgao="SSP")
        assert frases.rg_orgao_sem_uf(p) is False

    def test_readiness_avisa_uf_ausente(self):
        d = _comprador(fx.variante(1), rg_orgao="SSP")
        av = _avaliar(1, d)
        nome = d.compradores[0].nome
        mensagens = [a["mensagem"] for a in av.avisos if a["codigo"] == "RG_ORGAO_SEM_UF"]
        assert len(mensagens) == 1
        assert mensagens[0].startswith(f"UF do órgão expedidor do RG de {nome} ausente")
        assert av.pronto  # a warning, not a block


# ─── 2. profissão ─────────────────────────────────────────────────────────


class TestProfissao:
    @pytest.mark.parametrize("valor", [
        "aposentada", "Aposentado", "advogada", "engenheiro civil", "analista de sistemas",
        "Médica", "corretora de imóveis", "empresário", "do lar",
    ])
    def test_reconhecidas(self, valor):
        assert profissoes.reconhecida(valor)

    @pytest.mark.parametrize("valor", ["aposentanda", "xpto", "profissao"])
    def test_nao_reconhecidas(self, valor):
        assert not profissoes.reconhecida(valor)

    def test_readiness_falta_and_text_never_rewritten(self):
        d = _comprador(fx.variante(1), profissao="aposentanda")
        av = _avaliar(1, d)
        nome = d.compradores[0].nome
        faltas = [f for f in av.faltando if f["campo"] == "qualificacao.profissao"]
        assert [f["rotulo"] for f in faltas] == [f"Profissão de {nome} não reconhecida: 'aposentanda'"]
        assert not av.pronto
        # The renderer itself prints the stored value as-is (no silent fix).
        assert "aposentanda" in frases.texto_pessoa(d.compradores[0], em_nucleo=False)


# ─── 3. endereço em title case ────────────────────────────────────────────


class TestEnderecoCaixa:
    def test_signed_style(self):
        e = Endereco(logradouro="AL. LIVERPOOL", numero="81", bairro="RESERVA DO VIANNA",
                     cidade="COTIA", uf="sp", cep="06709300")
        assert frases.endereco_texto(e) == "Al. Liverpool, nº 81 - Reserva do Vianna - Cotia/SP – CEP: 06709-300"

    def test_never_expands_abbreviation(self):
        e = Endereco(logradouro="ALAMEDA LIVERPOOL", numero="81", bairro="", cidade="COTIA", uf="SP", cep="06709300")
        assert frases.endereco_texto(e).startswith("Alameda Liverpool, nº 81 - Cotia/SP")

    @pytest.mark.parametrize("bruto, impresso", [
        ("RUA XV DE NOVEMBRO", "Rua XV de Novembro"),
        ("AVENIDA DOM PEDRO II", "Avenida Dom Pedro II"),
        ("SANTANA DE PARNAÍBA", "Santana de Parnaíba"),
        ("SANTA BÁRBARA D'OESTE", "Santa Bárbara D'Oeste"),
        ("JARDIM DAS FLORES E DOS LAGOS", "Jardim das Flores e dos Lagos"),
        ("DO LAGO", "Do Lago"),
        ("rua das palmeiras", "Rua das Palmeiras"),
        ("RUA  CIVIL", "Rua Civil"),
        # A mixed-case value is a deliberate spelling — printed as stored.
        ("Alphaville Residencial dois", "Alphaville Residencial dois"),
    ])
    def test_titulo_lugar(self, bruto, impresso):
        assert frases.titulo_lugar(bruto) == impresso

    def test_uf_and_cep_upper(self):
        e = Endereco(logradouro="rua a", numero="1", bairro="centro", cidade="são paulo", uf="sp", cep="01001-000")
        assert frases.endereco_texto(e).endswith("São Paulo/SP – CEP: 01001-000")


# ─── 4. Certidão Única de Débitos (SP) ────────────────────────────────────


def _unica(**campos) -> Certidao:
    base = dict(
        tipo=frases.CERTIDAO_UNICA_SP, resultado="negativa", numero="ABCD.1234.EF56.7890",
        emitida_em=date(2026, 9, 1), validade_ate=date(2026, 11, 30), consulta_tipo_documento="cpf",
    )
    return Certidao(**{**base, **campos})


def _sem_legadas(certidoes: list[Certidao]) -> list[Certidao]:
    return [
        c for c in certidoes
        if c.tipo not in frases.CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP and c.tipo != frases.CERTIDAO_UNICA_SP
    ]


class TestCertidaoUnica:
    def test_item_line(self):
        assert frases.item_certidao(frases.CERTIDAO_UNICA_SP, _unica()) == (
            "Certidão Única de Débitos do Estado de São Paulo – nº ABCD.1234.EF56.7890 - emitida em 01/09/2026"
        )

    def test_tipos_exigidos_asks_for_the_unica_in_the_place_of_the_two_legacy_lines(self):
        base = derivacao.tipos_exigidos("cpf")
        assert frases.CERTIDAO_UNICA_SP in base
        assert not set(frases.CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP) & set(base)
        # a valid Única on file changes nothing: it is already the required line
        idx = derivacao.indice_certidoes([_unica()], "cpf")
        assert derivacao.tipos_exigidos("cpf", idx) == base

    def test_a_complete_legacy_pair_on_file_keeps_standing_in_the_same_place(self):
        base = derivacao.tipos_exigidos("cpf")
        pos = base.index(frases.CERTIDAO_UNICA_SP)
        idx = {t: _unica(tipo=t) for t in frases.CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP}
        com_par = derivacao.tipos_exigidos("cpf", idx)
        assert com_par[pos:pos + 2] == list(frases.CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP)
        assert frases.CERTIDAO_UNICA_SP not in com_par and len(com_par) == len(base) + 1

    @pytest.mark.parametrize("c", [
        None,
        _unica(resultado=None, numero=None, emitida_em=None, validade_ate=None),  # empty placeholder
        _unica(resultado="nao_emitida"),
    ])
    def test_placeholder_or_nao_emitida_keeps_legacy(self, c):
        assert not derivacao.certidao_unica_sp_vale(c)

    def _com_unica(self, **campos):
        # The SELLER: their certidões are the ones the contract presents.
        d = fx.variante(1)
        v0 = d.vendedores[0]
        return replace(d, vendedores=[replace(v0, certidoes=_sem_legadas(v0.certidoes) + [_unica(**campos)]),
                                      *d.vendedores[1:]])

    def test_clause_3_renders_one_line(self):
        base = _texto(1, fx.variante(1))
        texto = _texto(1, self._com_unica())
        assert "Certidão Única de Débitos do Estado de São Paulo – nº ABCD.1234.EF56.7890 - emitida em 01/09/2026" in texto
        # One Única line per party (the fixtures' parties all hold one); the
        # seller's own carries the ABCD number now, and no legacy line prints.
        assert texto.count("Certidão Única de Débitos") == base.count("Certidão Única de Débitos")
        for legado in ("Não Inscritos na Dívida Ativa do Estado de São Paulo",
                       "Débitos Tributários da Dívida Ativa do Estado de São Paulo"):
            assert texto.count(legado) == 0

    def test_clause_3_keeps_printing_a_complete_legacy_pair_instead(self):
        """A party that still holds BOTH retired certificates (and no Única)
        keeps them in the contract: the pair stands, nothing new is demanded."""
        d = fx.variante(1)
        v0 = d.vendedores[0]
        legadas = [_unica(tipo=t, numero=f"LEG-{i}") for i, t in
                   enumerate(frases.CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP)]
        d = replace(d, vendedores=[replace(v0, certidoes=_sem_legadas(v0.certidoes) + legadas), *d.vendedores[1:]])
        texto = _texto(1, d)
        base = _texto(1, fx.variante(1))
        assert "LEG-0" in texto and "LEG-1" in texto
        assert texto.count("Certidão Única de Débitos") == base.count("Certidão Única de Débitos") - 1
        av = _avaliar(1, d)
        assert "certidao.certidao_unica_sp.numero" not in {f["campo"] for f in av.faltando}

    def test_legacy_pair_not_required_when_unica_present(self):
        av = _avaliar(1, self._com_unica())
        assert not any(f["campo"] in ("certidao.cnd_fazenda_sp", "certidao.divida_ativa_sp") for f in av.faltando)
        assert av.pronto, (av.faltando, av.bloqueios)

    def _codigos(self, **campos) -> set[str]:
        return {b["codigo"] for b in _avaliar(1, self._com_unica(**campos)).bloqueios}

    def test_the_30_day_emission_rule_applies_like_every_other_certidao(self):
        """Owner decision 2026-10-13: NO exemption — a printed validity that
        still covers the signing date does not excuse a 60-day-old emission."""
        codigos = self._codigos(emitida_em=fx.ASSINATURA - timedelta(days=60),
                                validade_ate=fx.ASSINATURA + timedelta(days=30))
        assert "CERTIDAO_EMISSAO_ANTIGA" in codigos
        assert "CERTIDAO_VENCIDA" not in codigos  # the validity check is separate

    def test_a_fresh_emission_with_a_valid_validity_passes_both(self):
        codigos = self._codigos(emitida_em=fx.ASSINATURA - timedelta(days=10),
                                validade_ate=fx.ASSINATURA + timedelta(days=30))
        assert not codigos & {"CERTIDAO_EMISSAO_ANTIGA", "CERTIDAO_VENCIDA"}

    def test_printed_validity_expired_blocks_even_when_the_emission_is_fresh(self):
        codigos = self._codigos(emitida_em=fx.ASSINATURA - timedelta(days=10),
                                validade_ate=fx.ASSINATURA - timedelta(days=1))
        assert "CERTIDAO_VENCIDA" in codigos
        assert "CERTIDAO_EMISSAO_ANTIGA" not in codigos

    def test_without_printed_validity_the_30_day_rule_is_the_binding_one(self):
        ok = self._codigos(emitida_em=fx.ASSINATURA - timedelta(days=29), validade_ate=None)
        assert not ok & {"CERTIDAO_EMISSAO_ANTIGA", "CERTIDAO_VENCIDA"}
        antiga = self._codigos(emitida_em=fx.ASSINATURA - timedelta(days=31), validade_ate=None)
        assert "CERTIDAO_EMISSAO_ANTIGA" in antiga
        assert "CERTIDAO_VENCIDA" not in antiga  # 31 days < the 90-day validity

    def test_the_90_day_validity_is_a_separate_check(self):
        """Its own validity (emission + 90 days) is still enforced — with a
        looser office policy than 30 days the 90-day cap is what binds."""
        from dataclasses import replace as _replace

        d = self._com_unica(emitida_em=fx.ASSINATURA - timedelta(days=91), validade_ate=None)
        pol = _replace(fx.politica_variante(1), certidao_max_dias=365)
        sw = derivacao.derivar_switches(d, pol, fx.REFERENCIA)
        av = derivacao.avaliar(d, sw, pol, fx.ASSINATURA, fx.REFERENCIA)
        assert any(
            b["codigo"] == "CERTIDAO_VENCIDA" and "90 dias da emissão" in b["mensagem"]
            for b in av.bloqueios
        )

    def test_half_filled_unica_names_its_own_gap(self):
        av = _avaliar(1, self._com_unica(numero=None))
        assert "certidao.certidao_unica_sp.numero" in {f["campo"] for f in av.faltando}


# ─── 6. identification under the signature / in the qualification (julia-v3, owner 2026-11-03) ──────


class TestDocumentosDeAssinaturaEQualificacao:
    """CPF and/or RG under the name -- both, only CPF, only RG, neither -- and the qualification never prints a
    dangling RG clause."""

    CPF = "CPF 111.444.777-35"

    def _p(self, **campos):
        base = dict(cpf="11144477735", rg="12.345.678-9", rg_orgao="SSP/SP", identidade_tipo=None)
        base.update(campos)
        return replace(fx.variante(1).compradores[0], **base)

    def test_both_cpf_and_rg(self):
        assert frases.assinante_fisico(self._p())["documento"] == f"{self.CPF} · RG 12.345.678-9 SSP/SP"

    def test_only_cpf(self):
        assert frases.assinante_fisico(self._p(rg=None, rg_orgao=None))["documento"] == self.CPF

    def test_only_rg(self):
        assert frases.assinante_fisico(self._p(cpf=None))["documento"] == "RG 12.345.678-9 SSP/SP"

    def test_neither_prints_nothing(self):
        assert frases.assinante_fisico(self._p(cpf=None, rg=None, rg_orgao=None))["documento"] == ""

    def test_an_rg_without_orgao_has_no_dangling_dash_or_space(self):
        assert frases.assinante_fisico(self._p(rg_orgao=None))["documento"] == f"{self.CPF} · RG 12.345.678-9"

    def test_a_foreign_party_prints_rne_without_the_issuing_body(self):
        p = self._p(identidade_tipo="rne", rg="W-573.678-Z", rg_orgao="DIREX")
        assert frases.assinante_fisico(p)["documento"] == f"{self.CPF} · RNE W-573.678-Z"

    def test_a_witness_is_cpf_only_the_form_and_the_model_carry_no_rg(self):
        assert frases.testemunha_documento_linha("11144477735") == self.CPF
        assert frases.testemunha_documento_linha(None) == ""

    def test_the_qualification_omits_the_rg_clause_when_there_is_no_rg(self):
        for rg, orgao in [(None, None), ("", "SSP/SP"), ("  ", None)]:
            p = self._p(rg=rg, rg_orgao=orgao)
            assert frases.identidade_texto(p) == ""
            texto = frases.texto_pessoa(p, em_nucleo=False)
            assert "RG" not in texto and "cédula" not in texto and "portad" not in texto
            assert " no CPF/MF 111.444.777-35" in texto and ", e " not in texto and " e inscrit" not in texto

    def test_the_qualification_with_an_rg_is_unchanged(self):
        texto = frases.texto_pessoa(self._p(), em_nucleo=False)
        assert "da cédula de identidade RG 12.345.678-9-SSP-SP e " in texto and "no CPF/MF 111.444.777-35" in texto

    def test_readiness_asks_a_party_for_the_cpf_never_the_rg(self):
        """[Owner decision, 2026-11-04] RG is optional for every contract party: readiness asks for the CPF and never
        for the RG / órgão (absent RG => clause omitted, qualification by CPF); a witness needs the CPF alone."""
        from app.modules.card_hub import documento_checklist_service as dc

        campos = set(dc._CAMPOS_QUALIFICACAO_CONTRATO)
        assert "cpf" in campos
        assert not ({"rg", "rg_orgao_expedidor"} & campos)
        d = fx.variante(1)
        t1, t2 = d.testemunhas
        av = _avaliar(1, replace(d, testemunhas=[replace(t1, rg=None), replace(t2, rg=None)]))
        assert av.pronto, (av.faltando, av.bloqueios)
