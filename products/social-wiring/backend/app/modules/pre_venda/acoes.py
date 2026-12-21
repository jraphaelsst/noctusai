"""The server-sent action list of a case: `acoes[] = {comando, rotulo, campos:[{chave, tipo, obrigatorio, opcoes?}], principal?}`.

Availability is asked of the DOMAIN itself (`decidir` with a throw-away body): a 409 means "not now"; a 422 means "allowed, the body is just empty".
So the screen can never offer a move the state machine would refuse. One button per step, no confirmation step (closing is a single action).
"""
from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any, Optional

from noctusai_lib.domain.real_estate.processo_venda import BANCOS

from app.modules.processos.rotulos import rotulo_opcao

from . import catalogo as cat
from . import domain
from .domain import Caller, Caso, Ctx
from .errors import DomainError

ROTULO_COMANDO = {
    "designar": "Escolher o corretor", "marcar_visita": "Visita marcada", "visita_resultado": "A visita aconteceu?", "continuar_conversa": "Continua conversando",
    "marcar_sem_resposta": "O cliente não responde", "cliente_respondeu": "O cliente respondeu", "tentar_depois": "Tentar depois", "encerrar": "Encerrar",
    "reabrir": "Reabrir", "registrar_proposta": "Fazer proposta", "pedir_credito": "Pedir o crédito",
    "credito_ja_aprovado": "Crédito já aprovado no banco", "aprovar_credito": "Crédito aprovado", "recusar_credito": "Crédito recusado", "conferir": "Conferir a situação", "anotar": "Anotar", "salvar_perfil": "Salvar perfil",
    "remarcar": "Mudar a próxima data", "definir_passo": "Escrever o próximo passo",
}


def _campo(chave: str, tipo: str, obrigatorio: bool = False, opcoes: Optional[list[tuple[str, str]]] = None) -> dict[str, Any]:
    c: dict[str, Any] = {"chave": chave, "tipo": tipo, "obrigatorio": obrigatorio}
    if opcoes is not None:
        c["opcoes"] = [{"valor": v, "rotulo": r} for v, r in opcoes]
    return c


def campos_do_comando(comando: str, motivos: list[tuple[str, str]], corretores: list[tuple[str, str]], rotulos: dict[str, str], caso: Optional[Caso] = None) -> list[dict[str, Any]]:
    if comando == "designar":
        return [_campo("corretor_id", "corretor", True, corretores)]
    if comando == "marcar_visita":
        return [_campo("data", "data", True), _campo("hora", "hora"), _campo("imovel_codigo", "texto")]
    if comando == "visita_resultado":
        return [_campo("aconteceu", "booleano", True), _campo("realizada_em", "instante")]
    if comando == "continuar_conversa":
        return [_campo("proximo_passo", "texto_longo", True), _campo("volta_em", "data", True)]
    if comando == "tentar_depois":
        return [_campo("volta_em", "data", True)]
    if comando == "encerrar":
        return [_campo("motivo_chave", "enum", True, motivos), _campo("motivo", "texto")] if motivos else [_campo("motivo", "texto", True)]
    if comando == "registrar_proposta":
        return [_campo("processo_id", "uuid", True), _campo("forma_pagamento", "enum", False, [("financiado", "Financiado"), ("a_vista", "À vista")])]
    if comando == "pedir_credito":
        return [_campo("banco", "enum", False, [(b, rotulo_opcao(b)) for b in BANCOS]), _campo("usa_fgts", "booleano"), _campo("clt", "booleano")]
    if comando == "recusar_credito":
        return [_campo("proximo", "enum", True, [("tentar_de_novo", "Tentar de novo"), ("pagar_a_vista", "Pagar à vista"), ("encerrar", "Encerrar o atendimento")]),
                _campo("volta_em", "data"), _campo("motivo_chave", "enum", False, motivos), _campo("motivo", "texto")]
    if comando == "conferir":
        return [_campo("situacao", "enum", True, [(s, rotulos.get(s) or cat.ROTULOS_SITUACAO[s]) for s in cat.SITUACOES_CONFERIVEIS]), _campo("data", "data"),
                _campo("corretor_id", "corretor", not (caso and caso.corretor_id), corretores)]      # "who already has this lead?": required while none is known
    if comando == "anotar":
        return [_campo("texto", "texto_longo", True)]
    if comando == "salvar_perfil":
        return [_campo("campos", "objeto")]
    if comando == "remarcar":
        return [_campo("volta_em", "data", True)]
    if comando == "definir_passo":
        return [_campo("texto", "texto")]
    return []


def _corpo_de_teste(comando: str, caso: Caso, ctx: Ctx) -> dict[str, Any]:
    hoje, amanha = ctx.hoje, ctx.hoje + timedelta(days=1)
    outro = next((c for c in sorted(ctx.corretores_validos) if c != caso.corretor_id or caso.situacao == "novo"), str(uuid.uuid4()))
    return {
        "designar": {"corretor_id": outro}, "marcar_visita": {"data": hoje},
        "visita_resultado": {"aconteceu": True}, "continuar_conversa": {"proximo_passo": "x", "volta_em": amanha}, "tentar_depois": {"volta_em": amanha},
        "encerrar": {"motivo": "x"}, "registrar_proposta": {"processo_id": str(uuid.uuid4()), "forma_pagamento": "a_vista"}, "conferir": {"situacao": "novo"},
        "recusar_credito": {"proximo": "pagar_a_vista"}, "anotar": {"texto": "x"}, "salvar_perfil": {"campos": {}}, "remarcar": {"volta_em": hoje}, "definir_passo": {"texto": "x"},
    }.get(comando, {})


def disponivel(comando: str, caso: Caso, caller: Caller, ctx: Ctx) -> bool:
    if not domain.pode_no_caso(caller, comando, caso):
        return False
    try:
        domain.decidir(comando, _corpo_de_teste(comando, caso, ctx), caso, ctx)
    except DomainError as exc:
        # a designation needs a roster; with none the screen cannot offer the button
        return exc.status_code == 422 and getattr(exc, "code", "") != "corretor_invalido"
    return True


#: the commands a list row may offer (the card menu): asked of the SAME `disponivel`, never decided by the screen
COMANDOS_NA_LINHA = ("encerrar",)


def da_linha(r: dict[str, Any], caller: Caller, ctx: Ctx) -> list[str]:
    """The names (not the fields: those come with the case) of `COMANDOS_NA_LINHA` that `caller` may run on this list row."""
    stub = Caso(id=str(r["caso_id"]), org_id=str(r.get("org_id") or ""), existe=True, situacao=r["situacao"], terminal=bool(r.get("terminal")), corretor_id=r.get("corretor_id"))
    return [c for c in COMANDOS_NA_LINHA if disponivel(c, stub, caller, ctx)]


def principal(caso: Caso, disponiveis: set[str]) -> Optional[str]:
    ordem = {"novo": ["designar"], "com_corretor": ["continuar_conversa"], "conversando": ["continuar_conversa"], "visita_marcada": ["visita_resultado"],
             "visitou": ["continuar_conversa"], "credito": ["registrar_proposta", "aprovar_credito"], "sem_resposta": ["cliente_respondeu"], "conferir": ["conferir"], "encerrado": ["reabrir"]}.get(caso.situacao, [])
    return next((c for c in ordem if c in disponiveis), None)


def montar(caso: Caso, caller: Caller, ctx: Ctx, motivos: list[tuple[str, str]], corretores: list[tuple[str, str]], rotulos: dict[str, str]) -> list[dict[str, Any]]:
    livres = {c for c in cat.COMANDOS if disponivel(c, caso, caller, ctx)}
    destaque = principal(caso, livres)
    out = []
    for c in cat.COMANDOS:
        if c not in livres:
            continue
        rotulo = "Trocar o corretor" if c == "designar" and caso.situacao != "novo" else ROTULO_COMANDO[c]
        a: dict[str, Any] = {"comando": c, "rotulo": rotulo, "campos": campos_do_comando(c, motivos, corretores, rotulos, caso)}
        if c == destaque:
            a["principal"] = True
        out.append(a)
    return out
