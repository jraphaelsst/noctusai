"""'Gerar minuta' (owner goal 2026-12-11): the card_hub contract generator run over the processo's OWN data.

The generator's pure pieces are reused unchanged: `derivar_switches` -> `avaliar` (the named pt-BR list of what is missing)
-> `renderizar` -> `lint`. This module only BUILDS the `DadosContrato` from what the processo holds:
- the parties = the team's confirmed data (`extracao.dados_confirmados`; one person per side, `clientes` column names);
- the money = the accepted composição (sinal -> `sinal`, entradas -> `intermediaria`, financed saldo -> `financiamento` with the
  FGTS, saldo by deed -> `saldo`);
- the property = its Vista code (the card's imóvel loader, a DI seam).
Matrícula selection, deal terms, intermediation, the signing company and witnesses have no home in a processo yet: `avaliar`
names them as missing and nothing is generated (NOTES-extracao-minuta.md § 5, an owner question). Never a half contract.

A generated version is an ordinary version: its clauses go to `processo_minuta_versoes`, the fact is
`contrato_versao_gerada{versao_n, origem: "gerada"}`; it stays editable (`minuta_redigida`) and is approved as today.
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import date
from decimal import Decimal
from typing import Any, Callable, Optional

from pydantic import ValidationError

from noctusai_lib.domain.event_store import NewEvent

from . import rotulos, schemas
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
        add("intermediaria", e.get("valor_centavos"), evento=_rotulo(e.get("marco")), vencimento=e.get("data"))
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


def _item(f: dict[str, Any]) -> dict[str, Any]:
    return {"campo": f.get("campo"), "rotulo": f.get("rotulo"), "onde": f.get("onde"), "parte_id": f.get("parte_id")}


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

    def _avaliar(self, caller: Caller, p: Processo) -> tuple[Any, Any, dict, date, date]:
        from app.modules.card_hub.contrato_gerador.derivacao import avaliar, derivar_switches

        if not p.composicao_final:
            raise conflict("proposta_nao_aceita")
        conf = dados_confirmados(self.base.repo.listar_confirmacoes(caller.org_id, p.id))
        dados = self.montar(p, conf, self.carregar_imovel(caller.org_id, p.imovel_codigo, caller.user_id))
        referencia = self.hoje()
        assinatura = dados.assinatura_data or referencia
        switches = derivar_switches(dados, self.politica, referencia)
        return dados, avaliar(dados, switches, self.politica, assinatura, referencia), switches, assinatura, referencia

    def prontidao(self, caller: Caller, pid: str) -> dict[str, Any]:
        """What the generator still needs, in pt-BR (nothing is generated by asking)."""
        p = self._staff(caller, pid)
        _, av, *_ = self._avaliar(caller, p)
        return {"pronto": av.pronto, "faltando": [_item(f) for f in av.faltando],
                "bloqueios": [{"codigo": b.get("codigo"), "mensagem": b.get("mensagem")} for b in av.bloqueios],
                "confirmacoes_pendentes": [{"codigo": c.get("codigo"), "mensagem": c.get("mensagem")} for c in av.pendentes_confirmacao]}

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
        dados, av, switches, assinatura, referencia = self._avaliar(caller, p)
        if not av.pronto:
            raise DomainError(422, "dados_faltando", "Faltam dados para gerar o contrato.",
                              faltando=[_item(f) for f in av.faltando],
                              bloqueios=[{"codigo": b.get("codigo"), "mensagem": b.get("mensagem")} for b in av.bloqueios],
                              confirmacoes_pendentes=[{"codigo": c.get("codigo"), "mensagem": c.get("mensagem")} for c in av.pendentes_confirmacao])
        renderizado = renderizar(self.adapter, dados, switches, self.politica, assinatura, referencia)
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


__all__ = ["GeradorMinuta", "imovel_por_codigo", "montar_dados", "parcelas", "pessoas"]
