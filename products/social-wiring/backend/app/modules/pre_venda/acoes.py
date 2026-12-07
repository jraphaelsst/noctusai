"""The server-sent action list of a case: `acoes[] = {comando, rotulo, campos:[{chave, tipo, obrigatorio, opcoes?}], confirmar?, principal?}`.

Availability is asked of the DOMAIN itself (`decidir` with a throw-away body): a 409 means "not now"; a 422 means "allowed, the body is just empty".
So the screen can never offer a move the state machine would refuse.
"""
from __future__ import annotations

import uuid
from typing import Any, Optional

from . import catalogo as cat
from . import domain
from .domain import Caller, Caso, Ctx
from .errors import DomainError

ROTULO_COMANDO = {
    "registrar_contato": "Registrar contato", "salvar_perfil": "Salvar perfil", "definir_etapa": "Mudar etapa", "encaminhar": "Encaminhar ao coordenador",
    "devolver_ao_contato": "Devolver ao primeiro contato", "designar": "Designar corretor", "aceitar": "Aceitar atendimento", "recusar": "Recusar atendimento",
    "devolver": "Devolver ao coordenador", "agendar_visita": "Agendar visita", "visita_resultado": "Registrar resultado da visita",
    "sugerir_descarte": "Sugerir descarte", "confirmar_descarte": "Confirmar descarte", "recusar_descarte": "Manter atendimento aberto",
    "reabrir": "Reabrir atendimento", "registrar_proposta": "Fazer proposta", "proposta_desfeita": "Desfazer proposta",
    "classificar_contato": "Classificar contato", "registrar_cobranca": "Cliente cobrou retorno",
}
CONFIRMAR = frozenset({"sugerir_descarte", "confirmar_descarte", "devolver", "recusar", "proposta_desfeita"})


def _campo(chave: str, tipo: str, obrigatorio: bool = False, opcoes: Optional[list[tuple[str, str]]] = None) -> dict[str, Any]:
    c: dict[str, Any] = {"chave": chave, "tipo": tipo, "obrigatorio": obrigatorio}
    if opcoes is not None:
        c["opcoes"] = [{"valor": v, "rotulo": r} for v, r in opcoes]
    return c


def campos_do_comando(comando: str, caso: Caso, motivos: list[tuple[str, str]], rotulo_etapa: dict[str, str]) -> list[dict[str, Any]]:
    motivo = [_campo("motivo", "texto", True)] + ([_campo("motivo_chave", "enum", False, motivos)] if motivos else [])
    if comando == "registrar_contato":
        return [_campo("canal", "enum", True, [(c, c) for c in cat.CANAIS]), _campo("resultado", "enum", True, [(r, r) for r in cat.RESULTADOS_CONTATO])]
    if comando == "salvar_perfil":
        return [_campo("campos", "objeto", False)]
    if comando == "definir_etapa":
        return [_campo("para", "enum", True, [(e, rotulo_etapa.get(e) or cat.ROTULOS_ETAPA[e]) for e in cat.ETAPAS_DEFINIVEIS if e != caso.etapa]), _campo("retorno_em", "data")]
    if comando == "encaminhar":
        return [_campo("proximo_passo", "texto_longo", True), _campo("interesse", "texto_longo"), _campo("orcamento", "texto"), _campo("prazo", "texto"),
                _campo("situacao", "texto_longo"), _campo("observacoes", "texto_longo"), _campo("temperatura", "enum", False, [(t, t) for t in cat.TEMPERATURAS])]
    if comando in ("devolver_ao_contato", "recusar", "devolver", "reabrir"):
        return motivo
    if comando == "sugerir_descarte":
        desf = [("descartado", "Descartado")] + ([("nao_e_lead", "Não é lead")] if caso.tipo_contato in cat.FORA_DO_FUNIL else [])
        return motivo + [_campo("desfecho", "enum", False, desf)]
    if comando == "recusar_descarte":
        return [_campo("motivo", "texto")]
    if comando == "designar":
        return [_campo("user_id", "usuario", True)]
    if comando == "agendar_visita":
        return [_campo("data", "data_hora", True), _campo("roteiro_chave", "texto")]
    if comando == "visita_resultado":
        return [_campo("resultado", "enum", True, [(r, r) for r in cat.RESULTADOS_VISITA])]
    if comando in ("registrar_proposta", "proposta_desfeita"):
        return [_campo("processo_id", "uuid", True)]
    if comando == "classificar_contato":
        return [_campo("tipo_contato", "enum", True, [(t, cat.ROTULOS_TIPO[t]) for t in cat.TIPOS_CONTATO if t != caso.tipo_contato])]
    return []


def _corpo_de_teste(comando: str, caso: Caso) -> Optional[dict[str, Any]]:
    uid = str(uuid.uuid4())
    if comando == "proposta_desfeita":
        return {"processo_id": caso.processos[0]} if caso.processos else None
    return {
        "registrar_contato": {"canal": "whatsapp", "resultado": "respondeu"}, "salvar_perfil": {"campos": {}},
        "definir_etapa": {"para": next((e for e in cat.ETAPAS_DEFINIVEIS if e != caso.etapa), "nutrir")}, "encaminhar": {"proximo_passo": "x"},
        "devolver_ao_contato": {"motivo": "x"}, "designar": {"user_id": uid}, "recusar": {"motivo": "x"}, "devolver": {"motivo": "x"},
        "agendar_visita": {"data": "2026-01-01"}, "visita_resultado": {"resultado": "remarcada"}, "sugerir_descarte": {"motivo": "x"},
        "reabrir": {"motivo": "x"}, "registrar_proposta": {"processo_id": uid},
        "classificar_contato": {"tipo_contato": next((t for t in cat.TIPOS_CONTATO if t != caso.tipo_contato), "outro")},
    }.get(comando, {})


def disponivel(comando: str, caso: Caso, caller: Caller, ctx: Ctx) -> bool:
    if not domain.pode_comando(caller, caso, comando):
        return False
    corpo = _corpo_de_teste(comando, caso)
    if corpo is None:
        return False
    try:
        domain.decidir(comando, corpo, caso, caller, ctx, {})
    except DomainError as exc:
        return exc.status_code == 422
    return True


def principal(caso: Caso, disponiveis: set[str]) -> Optional[str]:
    if caso.terminal:
        ordem = ["reabrir"]
    elif caso.descarte:
        ordem = ["confirmar_descarte"]
    elif caso.com_quem == "primeiro_contato":
        ordem = ["encaminhar"] if caso.primeiro_contato_em else ["registrar_contato"]
    elif caso.com_quem == "coordenacao":
        ordem = ["designar"]
    elif caso.com_quem == "corretor_pendente":
        ordem = ["aceitar", "designar"]
    elif caso.etapa == "visitas":
        ordem = ["visita_resultado", "registrar_proposta"]
    elif caso.etapa == "proposta":
        ordem = []
    else:
        ordem = ["agendar_visita"]
    if caso.cobranca_desde:
        ordem = ["designar"] + ordem
    return next((c for c in ordem if c in disponiveis), None)


def montar(caso: Caso, caller: Caller, ctx: Ctx, motivos: list[tuple[str, str]], rotulo_etapa: dict[str, str]) -> list[dict[str, Any]]:
    livres = {c for c in cat.COMANDOS if disponivel(c, caso, caller, ctx)}
    destaque = principal(caso, livres)
    out = []
    for c in cat.COMANDOS:
        if c not in livres:
            continue
        a: dict[str, Any] = {"comando": c, "rotulo": ROTULO_COMANDO[c], "campos": campos_do_comando(c, caso, motivos, rotulo_etapa)}
        if c in CONFIRMAR:
            a["confirmar"] = True
        if c == destaque:
            a["principal"] = True
        out.append(a)
    return out
