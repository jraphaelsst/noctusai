"""'Gerar minuta' (owner goal 2026-12-11): the card_hub contract generator run over the processo's OWN data.

The generator's pure pieces are reused unchanged: `derivar_switches` -> `avaliar` (the named pt-BR list of what is missing)
-> `renderizar` -> `lint`. This module only BUILDS the `DadosContrato` from what the processo holds:
- the parties = the team's confirmed data (`extracao.dados_confirmados`; one person per side, `clientes` column names);
- the money = the accepted composição (sinal -> `sinal`, entradas -> `intermediaria`, financed saldo -> `financiamento` with the
  FGTS, saldo by deed -> `saldo`);
- the property = its Vista code (the card's imóvel loader, a DI seam).
Matrícula selection, deal terms, intermediation, the signing company and witnesses have no home in a processo: they are read, at
generation time, from the card_hub atendimento the sale is LINKED to (`atendimento_vinculado`; owner decision 2026-12-14). The card
only fills what the sale lacks and every disagreement is returned (`minuta_atendimento.combinar`). Without a link, or with gaps on the
card too, `avaliar` names what is missing and nothing is generated. Never a half contract.

The DOCUMENTS are the other half (same decision): a contract only exists with every required document of the checklist, up to the `contrato`
stage, in the system (`documentos_etapas.faltando_para_gerar`): uploaded on the sale, or held by the linked card for the people and the property
of THIS sale (`documentos_card`). `documentos_faltando` is the same gate for a contract uploaded or written by hand (`minuta.MinutaServico`).

A generated version is an ordinary version: its clauses go to `processo_minuta_versoes`, the fact is
`contrato_versao_gerada{versao_n, origem: "gerada"}`; it stays editable (`minuta_redigida`) and is approved as today.
"""
from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Any, Callable, Optional

from pydantic import ValidationError

from noctusai_lib.domain.event_store import NewEvent

from . import documentos_card, documentos_etapas, minuta_atendimento, qualificacao_minuta, rotulos, schemas
from .atendimentos import Conferencia
from .domain import Caller, Processo
from .errors import DomainError, conflict, forbidden, invalid, lista_422
from .extracao import dados_confirmados
from .service import STREAM, ProcessoServico, Resultado

logger = logging.getLogger(__name__)

ESTADOS_EDITAVEIS = ("em_redacao", "devolvido_para_ajuste")
PARTES = (("vendedor", "proprietario"), ("comprador", "comprador"))


def _reais(centavos: Any) -> Optional[Decimal]:
    return None if centavos is None else (Decimal(int(centavos)) / Decimal(100))


def _rotulo(codigo: Optional[str]) -> Optional[str]:
    """The plain-words when of a sinal / entrada ("Na assinatura"), the same labels the screens print."""
    return rotulos.OPCOES.get(codigo) if codigo else None


def _data(v: Optional[str]) -> Optional[date]:
    try:
        return date.fromisoformat(v) if v else None
    except ValueError:
        return None


def pessoas(confirmados: dict[str, dict[str, dict[str, Any]]]) -> tuple[list[Any], list[Any]]:
    """`(vendedores, compradores)`: one `Pessoa` per side that has any confirmed field (a side with none is left empty, so the
    generator names it missing). `faltando_qualificacao` is the card's own pure rule over the same column names."""
    from app.modules.card_hub.contrato_gerador.dados import Endereco, Pessoa
    from app.modules.card_hub.documento_checklist_service import _estado_civil_normalizado, _faltantes_qualificacao

    lados: dict[str, list[Any]] = {"vendedor": [], "comprador": []}
    for lado, papel in PARTES:
        campos = {c: v["valor"] for c, v in (confirmados.get(lado) or {}).items()}
        if not campos:
            continue
        lados[lado].append(Pessoa(
            cliente_id=f"processo-{lado}", lado=lado, papel=papel, parte_id=lado,
            nome=campos.get("nome_oficial"), nacionalidade=campos.get("nacionalidade"), genero=campos.get("genero"),
            estado_civil=_estado_civil_normalizado(campos.get("estado_civil")), regime_bens=campos.get("regime_bens"),
            profissao=campos.get("profissao"), cpf=campos.get("cpf"), rg=campos.get("rg"), rg_orgao=campos.get("rg_orgao_expedidor"),
            endereco=Endereco(logradouro=campos.get("endereco_logradouro"), numero=campos.get("endereco_numero"),
                              complemento=campos.get("endereco_complemento"), bairro=campos.get("endereco_bairro"),
                              cidade=campos.get("endereco_cidade"), uf=campos.get("endereco_uf"), cep=campos.get("endereco_cep")),
            data_casamento=_data(campos.get("data_casamento")),
            faltando_qualificacao=_faltantes_qualificacao(campos),
        ))
    return lados["vendedor"], lados["comprador"]


def parcelas(p: Processo) -> list[Any]:
    """The accepted composição as the generator's parcelas (integer centavos -> reais)."""
    from app.modules.card_hub.contrato_gerador.dados import Parcela

    comp = p.composicao_final or {}
    out: list[Any] = []

    def add(tipo: str, valor: Any, *, evento: Optional[str] = None, vencimento: Optional[str] = None, **extra: Any) -> None:
        if valor:
            out.append(Parcela(id=f"processo-{len(out) + 1}", tipo=tipo, valor=_reais(valor), vencimento=_data(vencimento), evento=evento,
                               forma_pagamento=None, favorecido_id=None, confissao_divida=False, ordem=len(out) + 1, **extra))

    sinal = comp.get("sinal") or {}
    add("sinal", sinal.get("valor_centavos"), evento=_rotulo(sinal.get("vencimento")), vencimento=sinal.get("data"))
    for e in comp.get("entradas") or []:
        quando = minuta_atendimento.em_dias(e["dias"], e.get("apos")) if e.get("marco") == "dias_corridos" and e.get("dias") else _rotulo(e.get("marco"))
        add("intermediaria", e.get("valor_centavos"), evento=quando, vencimento=e.get("data"))
    saldo = comp.get("saldo") or {}
    if saldo.get("via") == "financiamento_bancario":
        fgts = comp.get("fgts_centavos") or 0
        add("financiamento", (saldo.get("valor_centavos") or 0) + fgts, valor_fgts=_reais(fgts) if fgts else None)
    else:
        add("saldo", saldo.get("valor_centavos"), evento="na escritura")
    return out


def montar_dados(p: Processo, confirmados: dict[str, dict[str, dict[str, Any]]], imovel: Any) -> Any:
    """The processo as a `DadosContrato` (origem 'gerado', no card contract/atendimento behind it)."""
    from app.modules.card_hub.contrato_gerador.dados import DadosContrato, Financiamento, Imobiliaria, Matricula

    comp = p.composicao_final or {}
    financiado = (comp.get("saldo") or {}).get("via") == "financiamento_bancario"
    vendedores, compradores = pessoas(confirmados)
    return DadosContrato(
        contrato_id=p.id, cliente_id=None, modelo="", vendedores=vendedores, compradores=compradores, imovel=imovel,
        matricula=Matricula(), valor_negociado=_reais(p.valor_proposto_centavos), pct_comissao=None, parcelas=parcelas(p), favorecidos=[],
        intermediarios=[], financiamento=Financiamento(existe=financiado, situacao="aprovado" if comp.get("credito_aprovado_origem") else None,
                                                       fgts=bool(comp.get("fgts_centavos"))),
        imobiliaria=Imobiliaria(), testemunhas=[], origem="gerado",
    )


def imovel_por_codigo(client_factory: Callable[[], Any]) -> Callable[[str, Optional[str], Optional[str]], Any]:
    """The card's imóvel loader by Vista code (registry data, owners, address) -- the real seam."""
    def carregar(org_id: str, codigo: Optional[str], usuario_id: Optional[str]) -> Any:
        if not codigo:
            return None
        from app.modules.card_hub.contrato_gerador.carregador import _imovel

        return _imovel(client_factory(), uuid.UUID(org_id), codigo, usuario_id)
    return carregar


_PARADAS = {
    "ATENDIMENTO_NAO_ENCONTRADO": "O atendimento ligado a esta venda não existe mais. Escolha outro.",
    "ATENDIMENTO_UNIFICADO": "O atendimento ligado a esta venda foi unido a outro. Escolha o que ficou.",
    "CONTRATO_A_ESCOLHER": "O atendimento tem mais de um contrato. Escolha de qual deles a minuta sai.",
    "CONTRATO_ESCOLHIDO_SAIU": "O contrato escolhido não está mais no atendimento. Escolha de novo.",
}


def _parar(codigo: str) -> dict[str, Any]:
    return minuta_atendimento.bloqueio(codigo, _PARADAS[codigo])


def _item(f: dict[str, Any]) -> dict[str, Any]:
    return {"campo": f.get("campo"), "rotulo": f.get("rotulo"), "onde": f.get("onde"), "parte_id": f.get("parte_id")}


@dataclass
class _DoCard:
    """The card hub side of one evaluation. `card`/`atendimento` are None when there is nothing usable on it (then `bloqueios` says why)."""

    dados: Any
    resumo: Optional[dict[str, Any]] = None
    bloqueios: list[dict[str, Any]] = field(default_factory=list)
    diferencas: list[dict[str, Any]] = field(default_factory=list)
    atendimento: Any = None
    card: Any = None
    lados: tuple[str, ...] = ()
    #: where each party's spouse came from (`qualificacao_minuta.Qualificada.conjuges`)
    conjuges: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Leitura:
    """One evaluation: the contract's data, the generator's verdict, and what the card hub side and the checklist add to it."""

    dados: Any
    av: Any
    switches: dict[str, Any]
    assinatura: date
    referencia: date
    documentos: list[dict[str, Any]]
    bloqueios: list[dict[str, Any]] = field(default_factory=list)
    diferencas: list[dict[str, Any]] = field(default_factory=list)
    a_conferir: list[str] = field(default_factory=list)
    atendimento: Optional[dict[str, Any]] = None
    conjuges: list[dict[str, Any]] = field(default_factory=list)

    @property
    def pronto(self) -> bool:
        """Ready to GENERATE: the data and the stops. Missing documents are a warning only (owner 2026-12-16; `documentos_faltando`
        still lists them, and `documentacao_completa` says whether it is complete)."""
        return bool(self.av.pronto and not self.bloqueios)

    def publico(self) -> dict[str, Any]:
        """What is missing, in the two lists the screen shows apart (documents, data), plus what stops it and what the two sides disagree on."""
        return {"documentos_faltando": self.documentos, "documentacao_completa": not self.documentos, "faltando": [_item(f) for f in self.av.faltando],
                "bloqueios": [{"codigo": b.get("codigo"), "mensagem": b.get("mensagem")} for b in (*self.bloqueios, *self.av.bloqueios)],
                "confirmacoes_pendentes": [{"codigo": c.get("codigo"), "mensagem": c.get("mensagem")} for c in self.av.pendentes_confirmacao],
                "diferencas": self.diferencas, "a_conferir": self.a_conferir, "conjuges": self.conjuges}


class GeradorMinuta:
    """Readiness + generation. Staff only; generation only while the contract text is editable."""

    def __init__(self, base: ProcessoServico, *, carregar_imovel: Callable[[str, Optional[str], Optional[str]], Any],
                 adapter: Any, politica: Any = None, hoje: Optional[Callable[[], date]] = None,
                 montar: Callable[[Processo, dict, Any], Any] = montar_dados) -> None:
        from app.modules.card_hub.contrato_gerador import politica as pol
        from app.modules.card_hub.contrato_gerador import service as gerador_service

        self.base, self.carregar_imovel, self.adapter, self.montar = base, carregar_imovel, adapter, montar
        self.politica = politica or pol.POLITICA_PADRAO
        self.hoje = hoje or gerador_service.hoje

    def _staff(self, caller: Caller, pid: str) -> Processo:
        if not caller.is_staff:
            if self.base.carregar(caller.org_id, pid).eh_participante(caller.user_id):
                raise forbidden("papel_insuficiente", exige="staff")
            raise forbidden("sem_acesso")
        return self.base.exige_acesso(caller, pid)

    def _do_atendimento(self, caller: Caller, p: Processo, dados: Any) -> _DoCard:
        """`dados` completed by the linked atendimento. Whatever makes the card unusable stops the contract by name and leaves the sale's own
        data as it was."""
        vinculo, hub = p.atendimento, self.base.atendimentos
        if vinculo is None or hub is None:
            return _DoCard(dados)
        a = hub.por_id(caller.org_id, vinculo["atendimento_id"])
        if a is None:
            return _DoCard(dados, bloqueios=[_parar("ATENDIMENTO_NAO_ENCONTRADO")])
        resumo = {"atendimento_id": a.id, "cliente_nome": a.cliente_nome, "contrato_id": None}
        vivos = [c.id for c in a.contratos]
        parada = (_parar("ATENDIMENTO_UNIFICADO") if a.substituida_por is not None
                  else minuta_atendimento.bloqueio("ATENDIMENTO_DE_OUTRO_IMOVEL") if a.e_de_outro_imovel(p.imovel_codigo)
                  else _parar("CONTRATO_ESCOLHIDO_SAIU") if vinculo["contrato_id"] is not None and vinculo["contrato_id"] not in vivos
                  else _parar("CONTRATO_A_ESCOLHER") if vinculo["contrato_id"] is None and len(vivos) > 1 else None)
        if parada is not None:
            return _DoCard(dados, resumo, [parada])
        resumo["contrato_id"] = contrato = vinculo["contrato_id"] or next(iter(vivos), None)
        card = hub.dados(caller.org_id, a, contrato, caller.user_id)
        c = minuta_atendimento.combinar(dados, card, p.imovel_codigo)
        return _DoCard(c.dados, resumo, c.bloqueios, c.diferencas, a, card, c.lados)

    def _qualificar(self, caller: Caller, p: Processo, c: _DoCard) -> _DoCard:
        """The parties as THIS SALE qualifies them (`qualificacao_minuta`): its spouses, procuradores, company parties and representantes
        over the card's people; the card's spouse stays only where the sale has none yet, and says so."""
        if not p.envolvidos:
            return c
        hub = self.base.atendimentos

        def ler(qual: int) -> Callable[[list[str]], dict[str, Any]]:
            def _ler(ids: list[str]) -> dict[str, Any]:
                if hub is None:                                      # not wired: whoever must be read is named as not found
                    return {}
                return hub.qualificar(caller.org_id, ids if qual == 0 else [], ids if qual == 1 else [], caller.user_id)[qual]
            return _ler

        q = qualificacao_minuta.qualificar(c.dados, p.envolvidos, ler(0), ler(1))
        return replace(c, dados=q.dados, diferencas=[*c.diferencas, *q.diferencas], bloqueios=[*c.bloqueios, *q.bloqueios], conjuges=q.conjuges)

    def _linhas_no_card(self, caller: Caller, p: Processo, c: _DoCard, switches: dict[str, Any], hoje: date) -> dict[str, documentos_card.NoCard]:
        """The checklist rows answered outside the sale's own uploads: by the linked card (for the people of the sides that agree and for this
        property) and by the files SW holds for the people linked to their lead (`leads_das_partes`, owner 2026-12-16)."""
        return documentos_card.juntar(self._linhas_do_card(caller, p, c, switches, hoje), self._linhas_dos_leads(caller, p, hoje))

    def _linhas_dos_leads(self, caller: Caller, p: Processo, hoje: date) -> dict[str, documentos_card.NoCard]:
        """Every person linked on a side must hold the file (certidões included); no link, no row."""
        from .leads_das_partes import arquivos_de, leitura_dos_lados

        pessoas, docs = leitura_dos_lados(self.base.leads_sw, caller.org_id, p)
        if not docs:
            return {}
        return documentos_card.linhas_das_pessoas(pessoas, [x for xs in pessoas.values() for x in xs], arquivos_de(docs), hoje=hoje)

    def _linhas_do_card(self, caller: Caller, p: Processo, c: _DoCard, switches: dict[str, Any], hoje: date) -> dict[str, documentos_card.NoCard]:
        """The checklist rows the linked card answers, for the people of the sides that agree and for this property. No link, no row."""
        from app.modules.card_hub.contrato_gerador.derivacao import signatarios_certificandos

        if c.atendimento is None or not c.lados:
            return {}
        pessoas = [x for ps in documentos_card.pessoas_da_venda(c.dados, c.lados).values() for x in ps]
        certificandos = signatarios_certificandos(c.dados, switches, self.politica)
        guardados = self.base.atendimentos.arquivos(
            caller.org_id, c.atendimento, [x.cliente_id for x in pessoas], p.imovel_codigo,
            [k.resultado_id for x in pessoas for k in x.certidoes if k.resultado_id])
        return documentos_card.linhas_no_card(c.dados, c.lados, certificandos, guardados, hoje=hoje)

    def _ler(self, caller: Caller, p: Processo) -> tuple[_DoCard, dict[str, Any], date]:
        """The contract's data of the sale and its card, the clauses they switch on, and today."""
        from app.modules.card_hub.contrato_gerador.derivacao import derivar_switches

        conf = dados_confirmados(self.base.repo.listar_confirmacoes(caller.org_id, p.id))
        c = self._qualificar(caller, p, self._do_atendimento(caller, p, self.montar(p, conf, self.carregar_imovel(caller.org_id, p.imovel_codigo,
                                                                                                               caller.user_id))))
        hoje = self.hoje()
        return c, derivar_switches(c.dados, self.politica, hoje), hoje

    def _avaliar(self, caller: Caller, p: Processo) -> Leitura:
        from app.modules.card_hub.contrato_gerador.derivacao import avaliar

        if not p.composicao_final:
            raise conflict("proposta_nao_aceita")
        c, switches, hoje = self._ler(caller, p)
        conferencia = self.base.atendimentos.conferir(caller.org_id, c.card, caller.user_id, self.politica) if c.card is not None else Conferencia()
        conflitos = [minuta_atendimento.bloqueio("LEITURA_EM_CONFLITO", f"O atendimento tem leituras que não batem entre si: {r}. Resolva no atendimento.")
                     for r in conferencia.conflitos]
        assinatura = c.dados.assinatura_data or hoje
        return Leitura(c.dados, avaliar(c.dados, switches, self.politica, assinatura, hoje), switches, assinatura, hoje,
                       documentos_etapas.faltando_para_gerar(p, self._linhas_no_card(caller, p, c, switches, hoje), hoje=hoje),
                       bloqueios=[*c.bloqueios, *conflitos], diferencas=c.diferencas, a_conferir=list(conferencia.a_conferir), atendimento=c.resumo,
                       conjuges=c.conjuges)

    def documentos_faltando(self, caller: Caller, p: Processo) -> list[dict[str, Any]]:
        """The document gate alone, for a contract made outside the generator. The card is only asked when the sale's own files are not enough."""
        hoje = self.hoje()
        if not documentos_etapas.faltando_para_gerar(p, hoje=hoje):
            return []
        c, switches, hoje = self._ler(caller, p)
        return documentos_etapas.faltando_para_gerar(p, self._linhas_no_card(caller, p, c, switches, hoje), hoje=hoje)

    def documentos_do_atendimento(self, caller: Caller, pid: str) -> dict[str, Any]:
        """Which checklist rows the linked card already answers: the screen shows them as held there and asks for none of them again."""
        p = self._staff(caller, pid)
        if p.atendimento is None:
            return {"atendimento": None, "linhas": []}
        c, switches, hoje = self._ler(caller, p)
        return {"atendimento": c.resumo, "linhas": documentos_card.resumo(self._linhas_do_card(caller, p, c, switches, hoje))}

    def prontidao(self, caller: Caller, pid: str) -> dict[str, Any]:
        """What the generator still needs, in pt-BR (nothing is generated by asking)."""
        leitura = self._avaliar(caller, self._staff(caller, pid))
        return {"pronto": leitura.pronto, **leitura.publico(), "atendimento": leitura.atendimento}

    def gerar(self, caller: Caller, pid: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        from app.modules.card_hub.contrato_gerador.documento import renderizar
        from app.modules.card_hub.contrato_gerador.lint import lint

        p = self.base.exige_gravavel(self._staff(caller, pid))
        if (r := self.base._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.MinutaGerarIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        if body.get("expected_version") is None:
            raise invalid("expected_version_obrigatorio")
        if body["expected_version"] != p.versao:
            raise conflict("versao_desatualizada", versao_atual=p.versao)
        trilha = p.trilhas.get("contrato")
        if p.fase != "em_andamento" or trilha is None:
            raise conflict("transicao_invalida", de=p.estado, para=None)
        if trilha.estado not in ESTADOS_EDITAVEIS:
            raise conflict("minuta_travada")
        leitura = self._avaliar(caller, p)
        if not leitura.pronto:
            raise DomainError(422, "dados_faltando", "Faltam dados para gerar o contrato.", **leitura.publico())
        av = leitura.av
        renderizado = renderizar(self.adapter, leitura.dados, leitura.switches, self.politica, leitura.assinatura, leitura.referencia)
        achados = lint(renderizado.paragrafos, referencias=renderizado.referencias, clausulas=renderizado.clausulas)
        if achados:
            logger.error("processos: generated minuta failed the review org=%s processo=%s findings=%d", caller.org_id, p.id, len(achados))
            raise DomainError(422, "minuta_reprovada_na_revisao", "O texto gerado não passou na revisão automática; nada foi salvo.",
                              achados=len(achados))
        clausulas = [{"numero": str(i), "texto": t} for i, t in enumerate((t for t in renderizado.paragrafos if t.strip()), start=1)]
        n = len(p.minuta_versoes) + 1
        self.base.repo.gravar_minuta_versao(caller.org_id, p.id, n, clausulas, caller.user_id)
        ev = NewEvent("contrato_versao_gerada", {"versao_n": n, "origem": "gerada", "clausulas": len(clausulas)},
                      event_id=str(uuid.uuid5(uuid.UUID(chave), "minuta-gerada")),
                      metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})
        out = self.base.store.append(caller.org_id, STREAM, p.id, [ev], expected_version=p.versao)
        if out.status == "conflict":
            raise conflict("versao_desatualizada", versao_atual=out.current_version)
        if out.status not in ("ok", "replayed"):
            raise DomainError(503, "servico_indisponivel")
        novo = self.base.carregar(caller.org_id, p.id)
        res = Resultado(201, {"processo_id": p.id, "versao": novo.versao, "versao_n": n, "origem": "gerada",
                              "criada_em": novo.minuta_versoes[-1]["em"], "avisos": [a.get("mensagem") for a in av.avisos]})
        self.base._guardar(caller, chave, h, res)
        return res


#: who asks when the platform itself reads a sale's readiness (no person behind it): never a member, never written anywhere
LEITOR_DO_SISTEMA = "00000000-0000-4000-8000-00000000c0de"


def prontidao_da_minuta(org_id: str, processo_id: str, *, gerador: Optional[GeradorMinuta] = None) -> dict[str, Any]:
    """READ-ONLY: what 'Gerar minuta' (`POST /{pid}/minuta/gerar`) would still miss for this sale, from the sale + its linked card + its linked
    people -- exactly `avaliar`'s answer, with no version written and nothing generated. For the platform's own checks (no HTTP route, no MCP
    tool). `{"pronto": False, "motivo": "proposta_nao_aceita"}` before the proposal is accepted (the generator refuses there)."""
    if gerador is None:
        from .deps import get_gerador_minuta, get_servico

        gerador = get_gerador_minuta(get_servico())
    leitor = Caller(user_id=LEITOR_DO_SISTEMA, org_id=org_id, papel="dono")
    p = gerador.base.carregar(org_id, processo_id)
    if not p.existe:
        raise DomainError(404, "processo_nao_encontrado")
    if not p.composicao_final:
        return {"pronto": False, "motivo": "proposta_nao_aceita", "atendimento_vinculado": p.atendimento is not None}
    leitura = gerador._avaliar(leitor, p)
    return {"pronto": leitura.pronto, **leitura.publico(), "atendimento": leitura.atendimento, "atendimento_vinculado": p.atendimento is not None}


__all__ = ["GeradorMinuta", "LEITOR_DO_SISTEMA", "imovel_por_codigo", "montar_dados", "parcelas", "pessoas", "prontidao_da_minuta"]
