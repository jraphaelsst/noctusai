"""Pure domain of a pre_venda case: the FOLD of its stream and the DECISIONS (command -> events). No IO, no clock reads (the caller passes `agora`).

Qualification is advisory: nothing here blocks a command because a profile field is missing. Events carry ids and enums, never free text.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional, Sequence

from . import catalogo as cat
from .errors import conflito, invalido, proibido

_VARS = re.compile(r"\{(nome|imovel|atendente)\}")


def iso(v: Any) -> str:
    return v.isoformat() if isinstance(v, (datetime, date)) else str(v)


def parse_dt(v: Any) -> Optional[datetime]:
    if v in (None, ""):
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class Caller:
    user_id: str
    org_id: str
    papeis: frozenset[str]          # stored roles + dono/admin/corretor from the membership
    nome: Optional[str] = None

    @property
    def is_dono(self) -> bool:
        return cat.DONO in self.papeis

    @property
    def ve_tudo(self) -> bool:
        return bool(self.papeis & set(cat.STAFF_VE_TUDO))

    @property
    def pode_ver_equipe(self) -> bool:
        return self.ve_tudo


@dataclass
class Caso:
    id: str
    org_id: str
    existe: bool = False
    versao: int = 0
    cliente_id: Optional[str] = None
    lead_ids: list[str] = field(default_factory=list)
    fonte: Optional[str] = None
    imovel_codigo: Optional[str] = None
    caso_anterior_id: Optional[str] = None
    entrou_em: Optional[str] = None
    etapa: str = "novo"
    etapa_desde: Optional[str] = None
    com_quem: str = "primeiro_contato"
    posse_desde: Optional[str] = None
    corretor_user_id: Optional[str] = None
    tipo_contato: Optional[str] = None
    temperatura: Optional[str] = None
    primeiro_contato_em: Optional[str] = None
    respondeu_em: Optional[str] = None
    ultimo_resultado: Optional[str] = None
    reentradas: int = 0
    reentrada_em: Optional[str] = None
    cobranca_desde: Optional[str] = None
    descarte: Optional[dict[str, Any]] = None
    retorno_em: Optional[str] = None
    terminal: bool = False
    encerramento: Optional[str] = None
    processos: list[str] = field(default_factory=list)
    resumo_id: Optional[str] = None
    eventos: list[dict[str, Any]] = field(default_factory=list)

    @property
    def aberto(self) -> bool:
        return self.existe and not self.terminal


def dobrar(caso: Caso, tipo: str, d: dict[str, Any], em: str) -> None:
    if tipo == "lead_recebido":
        caso.existe = True
        caso.cliente_id, caso.fonte, caso.imovel_codigo = d.get("cliente_id"), d.get("fonte"), d.get("imovel_codigo")
        caso.caso_anterior_id, caso.entrou_em = d.get("caso_anterior_id"), d.get("entrou_em") or em
        caso.lead_ids = [d["lead_id"]] if d.get("lead_id") else []
        caso.etapa, caso.com_quem, caso.etapa_desde, caso.posse_desde = "novo", "primeiro_contato", em, em
    elif tipo == "reentrada_registrada":
        caso.reentradas += 1
        caso.reentrada_em = em
        if d.get("lead_id") and d["lead_id"] not in caso.lead_ids:
            caso.lead_ids.append(d["lead_id"])
    elif tipo == "contato_registrado":
        caso.primeiro_contato_em = caso.primeiro_contato_em or em
        caso.ultimo_resultado = d.get("resultado")
        caso.cobranca_desde = None
        if d.get("resultado") == "respondeu":
            caso.respondeu_em = caso.respondeu_em or em
            if caso.etapa == "novo":
                caso.etapa, caso.etapa_desde = "em_conversa", em
    elif tipo == "etapa_definida":
        caso.etapa, caso.etapa_desde, caso.retorno_em = d["para"], em, d.get("retorno_em")
    elif tipo == "encaminhado_ao_coordenador":
        caso.com_quem, caso.posse_desde, caso.resumo_id = "coordenacao", em, d.get("resumo_id")
        caso.temperatura = d.get("temperatura") or caso.temperatura
    elif tipo == "devolvido_ao_primeiro_contato":
        caso.com_quem, caso.posse_desde = "primeiro_contato", em
    elif tipo == "corretor_designado":
        caso.com_quem, caso.corretor_user_id, caso.posse_desde, caso.cobranca_desde = "corretor_pendente", d["user_id"], em, None
    elif tipo == "corretor_aceitou":
        caso.com_quem, caso.posse_desde = "corretor", em
    elif tipo in ("corretor_recusou", "lead_devolvido"):
        caso.com_quem, caso.corretor_user_id, caso.posse_desde = "coordenacao", None, em
    elif tipo == "visita_agendada":
        caso.etapa, caso.etapa_desde = "visitas", em
    elif tipo == "descarte_sugerido":
        caso.descarte = {"desfecho": d.get("desfecho", "descartado"), "motivo_id": d.get("motivo_id"), "motivo_chave": d.get("motivo_chave"), "em": em}
    elif tipo == "descarte_confirmado":
        caso.terminal, caso.encerramento, caso.etapa, caso.etapa_desde = True, d.get("desfecho", "descartado"), "descartado", em
        caso.descarte = None
    elif tipo == "descarte_recusado":
        caso.descarte = None
    elif tipo == "caso_reaberto":
        caso.terminal, caso.encerramento, caso.etapa, caso.etapa_desde = False, None, "em_conversa", em
        caso.com_quem, caso.posse_desde = "coordenacao", em
    elif tipo == "proposta_vinculada":
        if d["processo_id"] not in caso.processos:
            caso.processos.append(d["processo_id"])
        caso.etapa, caso.etapa_desde = "proposta", em
    elif tipo == "proposta_desfeita":
        caso.processos = [p for p in caso.processos if p != d["processo_id"]]
        if not caso.processos and caso.etapa == "proposta":
            caso.etapa, caso.etapa_desde = "visitas", em
    elif tipo == "contato_classificado":
        caso.tipo_contato = d["para"]
    elif tipo == "cliente_cobrou_retorno":
        caso.cobranca_desde = em
    elif tipo == "cliente_unificado":
        caso.cliente_id = d.get("para_cliente_id") or caso.cliente_id
        if d.get("encerrar"):
            caso.terminal, caso.encerramento = True, "unificado"
    elif tipo == "pessoa_removida":
        caso.terminal, caso.encerramento = True, "pessoa_removida"


def fold(org_id: str, caso_id: str, events: Sequence[Any]) -> Caso:
    c = Caso(id=caso_id, org_id=org_id)
    for e in events:
        em = str(e.occurred_at)
        dobrar(c, e.event_type, dict(e.data), em)
        c.versao = e.version
        c.eventos.append({"seq": e.version, "tipo": e.event_type, "em": em, "ator_id": (e.metadata or {}).get("actor_id"),
                          "ator_kind": (e.metadata or {}).get("actor_kind", "user"), "data": dict(e.data)})
    return c


# --------------------------------------------------------------------------- visibility and roles


def pode_ver(caller: Caller, caso: Caso) -> bool:
    if not caso.existe:
        return False
    if caller.ve_tudo:
        return True
    if cat.PC in caller.papeis and caso.com_quem == "primeiro_contato":
        return True
    return caso.corretor_user_id is not None and caso.corretor_user_id == caller.user_id


def papeis_no_caso(caller: Caller, caso: Caso) -> frozenset[str]:
    extra = {cat.BR} if caso.corretor_user_id and caso.corretor_user_id == caller.user_id else set()
    return frozenset(caller.papeis | extra)


def pode_comando(caller: Caller, caso: Caso, comando: str) -> bool:
    if caller.is_dono:
        return True
    return bool(papeis_no_caso(caller, caso) & cat.PERMISSOES[comando])


# --------------------------------------------------------------------------- decisions


@dataclass
class Decisao:
    eventos: list[tuple[str, dict[str, Any]]]
    #: bodies written AFTER the append (idempotent upserts): (tipo, id, corpo)
    corpos: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list)
    mesclar_criterios: Optional[dict[str, Any]] = None


@dataclass
class Ctx:
    agora: datetime
    config_versao: int
    comando_id: str                       # effective idempotency key (a uuid)
    motivos_validos: tuple[str, ...] = ()
    membros_validos: frozenset[str] = frozenset()
    prazo_nutrir_dias: Optional[int] = None


def _id(ctx: Ctx, nome: str) -> str:
    return str(uuid.uuid5(uuid.UUID(ctx.comando_id), nome))


def _nao_terminal(c: Caso) -> None:
    if not c.aberto:
        raise conflito("transicao_invalida")


def _motivo(body: dict[str, Any], ctx: Ctx, *, obrigatorio: bool = True) -> tuple[dict[str, Any], list[tuple[str, str, dict[str, Any]]]]:
    texto = (body.get("motivo") or "").strip()
    chave = body.get("motivo_chave")
    if obrigatorio and not texto and not chave:
        raise invalido("motivo_obrigatorio")
    if chave and ctx.motivos_validos and chave not in ctx.motivos_validos:
        raise invalido("campo_invalido", campos=[{"chave": "motivo_chave", "mensagem": "Valor não permitido."}])
    dados: dict[str, Any] = {}
    corpos: list[tuple[str, str, dict[str, Any]]] = []
    if chave:
        dados["motivo_chave"] = chave
    if texto:
        mid = _id(ctx, "motivo")
        dados["motivo_id"] = mid
        corpos.append(("motivo", mid, {"texto": texto}))
    return dados, corpos


def validar_criterios(campos: dict[str, Any]) -> dict[str, Any]:
    """`{chave: valor}` -> cleaned (None clears). Unknown key / bad value -> 422 `campo_invalido` with `campos[]`."""
    erros, limpo = [], {}
    for k, v in campos.items():
        d = cat.CRITERIOS_POR_CHAVE.get(k)
        if d is None:
            erros.append({"chave": k, "mensagem": "Campo não reconhecido."})
            continue
        if v is None or (isinstance(v, str) and not v.strip()):
            limpo[k] = None
        elif not isinstance(v, str) or len(v) > (2000 if d["tipo"] == "texto_longo" else 300):
            erros.append({"chave": k, "mensagem": "Valor inválido."})
        elif d["tipo"] == "enum" and v not in d["opcoes"]:
            erros.append({"chave": k, "mensagem": "Valor não permitido."})
        else:
            limpo[k] = v.strip()
    if erros:
        raise invalido("campo_invalido", "Há campos com valor inválido.", campos=erros)
    return limpo


def faltando(criterios: dict[str, Any], etapa: str) -> list[str]:
    alvo = cat.QUALIFICACAO.get(etapa) or cat.QUALIFICACAO["qualificado"]
    return [k for k in alvo if not criterios.get(k)]


def decidir(comando: str, body: dict[str, Any], c: Caso, caller: Caller, ctx: Ctx, criterios: Optional[dict[str, Any]] = None) -> Decisao:
    cfg = {"config_versao": ctx.config_versao}

    def ev(tipo: str, **d: Any) -> tuple[str, dict[str, Any]]:
        return tipo, {**d, **cfg}

    if comando == "registrar_contato":
        _nao_terminal(c)
        return Decisao([ev("contato_registrado", canal=body["canal"], resultado=body["resultado"])])
    if comando == "salvar_perfil":
        _nao_terminal(c)
        limpo = validar_criterios(body["campos"])
        return Decisao([ev("perfil_atualizado", campos=sorted(limpo))], mesclar_criterios=limpo)
    if comando == "definir_etapa":
        _nao_terminal(c)
        para = body["para"]
        if para not in cat.ETAPAS_DEFINIVEIS:
            raise invalido("campo_invalido", campos=[{"chave": "para", "mensagem": "Valor não permitido."}])
        if c.etapa in cat.ETAPAS_TRAVADAS or para == c.etapa:
            raise conflito("transicao_invalida")
        retorno = body.get("retorno_em")
        if para == "nutrir" and not retorno and ctx.prazo_nutrir_dias:
            retorno = (ctx.agora + timedelta(days=ctx.prazo_nutrir_dias)).date()
        crit = criterios or {}
        return Decisao([ev("etapa_definida", de=c.etapa, para=para, faltando=faltando(crit, para), retorno_em=iso(retorno) if retorno else None)])
    if comando == "encaminhar":
        _nao_terminal(c)
        if c.com_quem != "primeiro_contato":
            raise conflito("transicao_invalida")
        passo = (body.get("proximo_passo") or "").strip()
        if not passo:
            raise invalido("resumo_obrigatorio")
        rid = _id(ctx, "resumo")
        resumo = {k: (body.get(k) or "").strip() for k in ("interesse", "orcamento", "prazo", "situacao", "observacoes") if (body.get(k) or "").strip()}
        resumo["proximo_passo"] = passo
        if body.get("temperatura"):
            resumo["temperatura"] = body["temperatura"]
        dados = {"resumo_id": rid}
        if body.get("temperatura"):
            dados["temperatura"] = body["temperatura"]
        return Decisao([ev("encaminhado_ao_coordenador", **dados)], corpos=[("resumo", rid, resumo)])
    if comando == "devolver_ao_contato":
        _nao_terminal(c)
        if c.com_quem != "coordenacao":
            raise conflito("transicao_invalida")
        dados, corpos = _motivo(body, ctx)
        return Decisao([ev("devolvido_ao_primeiro_contato", **dados)], corpos=corpos)
    if comando == "designar":
        _nao_terminal(c)
        uid = str(body["user_id"])
        if uid not in ctx.membros_validos:
            raise invalido("participante_invalido")
        if c.corretor_user_id == uid or c.com_quem == "primeiro_contato":      # nothing is designated before the hand-off to the coordinator
            raise conflito("transicao_invalida")
        return Decisao([ev("corretor_designado", user_id=uid)])
    if comando == "aceitar":
        _nao_terminal(c)
        if c.com_quem != "corretor_pendente":
            raise conflito("transicao_invalida")
        return Decisao([ev("corretor_aceitou")])
    if comando in ("recusar", "devolver"):
        _nao_terminal(c)
        if c.com_quem != ("corretor_pendente" if comando == "recusar" else "corretor"):
            raise conflito("transicao_invalida")
        dados, corpos = _motivo(body, ctx)
        return Decisao([ev("corretor_recusou" if comando == "recusar" else "lead_devolvido", **dados)], corpos=corpos)
    if comando == "agendar_visita":
        _nao_terminal(c)
        if not c.corretor_user_id or c.etapa == "proposta":
            raise conflito("transicao_invalida")
        dados = {"data": iso(body["data"])}
        if body.get("roteiro_chave"):
            dados["roteiro_chave"] = body["roteiro_chave"]
        return Decisao([ev("visita_agendada", **dados)])
    if comando == "visita_resultado":
        _nao_terminal(c)
        if c.etapa != "visitas":
            raise conflito("transicao_invalida")
        return Decisao([ev("visita_resultado_registrado", resultado=body["resultado"])])
    if comando == "sugerir_descarte":
        _nao_terminal(c)
        if c.descarte or c.processos:
            raise conflito("transicao_invalida")
        desfecho = body.get("desfecho") or "descartado"
        if desfecho == "nao_e_lead" and c.tipo_contato not in cat.FORA_DO_FUNIL:
            raise conflito("transicao_invalida")
        dados, corpos = _motivo(body, ctx)
        return Decisao([ev("descarte_sugerido", desfecho=desfecho, **dados)], corpos=corpos)
    if comando in ("confirmar_descarte", "recusar_descarte"):
        _nao_terminal(c)
        if not c.descarte:
            raise conflito("transicao_invalida")
        if comando == "confirmar_descarte":
            return Decisao([ev("descarte_confirmado", desfecho=c.descarte["desfecho"])])
        dados, corpos = _motivo(body, ctx, obrigatorio=False)
        return Decisao([ev("descarte_recusado", **dados)], corpos=corpos)
    if comando == "reabrir":
        if not (c.terminal and c.encerramento in cat.ENCERRAMENTOS_REABRIVEIS):
            raise conflito("transicao_invalida")
        dados, corpos = _motivo(body, ctx)
        return Decisao([ev("caso_reaberto", **dados)], corpos=corpos)
    if comando == "registrar_proposta":
        _nao_terminal(c)
        pid = str(body["processo_id"])
        if not c.corretor_user_id or pid in c.processos:
            raise conflito("transicao_invalida")
        return Decisao([ev("proposta_vinculada", processo_id=pid)])
    if comando == "proposta_desfeita":
        _nao_terminal(c)
        pid = str(body["processo_id"])
        if pid not in c.processos:
            raise conflito("transicao_invalida")
        return Decisao([ev("proposta_desfeita", processo_id=pid, ultimo=len(c.processos) == 1)])
    if comando == "classificar_contato":
        _nao_terminal(c)
        if body["tipo_contato"] == c.tipo_contato:
            raise conflito("transicao_invalida")
        return Decisao([ev("contato_classificado", de=c.tipo_contato, para=body["tipo_contato"])])
    if comando == "registrar_cobranca":
        _nao_terminal(c)
        return Decisao([ev("cliente_cobrou_retorno")])
    raise conflito("transicao_invalida")


# --------------------------------------------------------------------------- read-side helpers


def situacao(c: Caso) -> str:
    """Code of the situation a script may be written for (convention: a roteiro whose `chave` equals it)."""
    if c.terminal:
        return "encerrado"
    if c.com_quem == "primeiro_contato":
        if c.ultimo_resultado == "sem_resposta":
            return "sem_resposta"
        return "primeiro_contato" if not c.primeiro_contato_em else "em_conversa"
    if c.etapa == "nutrir":
        return "nutrir"
    if c.etapa in ("visitas", "proposta"):
        return c.etapa
    return c.com_quem


def preencher(texto: str, nome: Optional[str], imovel: Optional[str], atendente: Optional[str]) -> str:
    vals = {"nome": nome, "imovel": imovel, "atendente": atendente}
    return _VARS.sub(lambda m: vals[m.group(1)] or m.group(0), texto)


def atrasado(c: Caso, agora: datetime, prazos: dict[str, Any]) -> bool:
    if c.terminal:
        return False

    def passou(desde: Optional[str], horas: Optional[int]) -> bool:
        d = parse_dt(desde)
        return bool(horas and d and agora - d > timedelta(hours=horas))

    if c.com_quem == "primeiro_contato" and not c.primeiro_contato_em:
        return passou(c.entrou_em, prazos.get("primeiro_contato_horas"))
    if c.com_quem == "coordenacao":
        return passou(c.posse_desde, prazos.get("coordenacao_horas"))
    if c.com_quem == "corretor_pendente":
        return passou(c.posse_desde, prazos.get("aceite_horas"))
    return False
