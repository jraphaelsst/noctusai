"""Pure domain of a pre_venda case: the FOLD of its stream and the DECISIONS (command -> events). No IO, no clock reads (the caller passes `agora`).

Events carry ids, enums and dates, never free text: the text (next step, note, reason, profile) lives in the dossier and the events point at it.
Every date is a calendar day of America/Sao_Paulo; there is no weekend or holiday rule (the owner has not defined one). Nothing here sends a message.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Optional, Sequence
from zoneinfo import ZoneInfo

from noctusai_lib.domain.real_estate.processo_venda import BANCOS

from . import catalogo as cat
from .errors import MENSAGENS, conflito, invalido

TZ = ZoneInfo("America/Sao_Paulo")

#: a back-filled moment (a visit, a lead's arrival) may go back this far, no further: a typo of the year is refused, a late process is not
PASSADO_MAX = timedelta(days=365)
#: a moment this little ahead of the server's clock is the device's clock running ahead, and counts as now; further ahead is refused
TOLERANCIA_FUTURO = timedelta(minutes=2)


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


def parse_dia(v: Any) -> Optional[date]:
    if v in (None, ""):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def hoje_de(agora: datetime) -> date:
    return (agora if agora.tzinfo else agora.replace(tzinfo=timezone.utc)).astimezone(TZ).date()


def hora_txt(v: Any) -> Optional[str]:
    """`time` / "HH:MM[:SS]" -> "HH:MM"; None stays None."""
    if v in (None, ""):
        return None
    if isinstance(v, time):
        return v.strftime("%H:%M")
    return str(v)[:5]


def momento_marcado(dia: Any, hora: Any) -> Optional[datetime]:
    """The booked moment of a visit (its day + hour in America/Sao_Paulo), or None when the hour is not known."""
    d, h = parse_dia(dia), hora_txt(hora)
    if d is None or h is None:
        return None
    hh, mm = (int(x) for x in h.split(":"))
    return datetime.combine(d, time(hh, mm), tzinfo=TZ)


def momento_real(valor: Any, agora: datetime, chave: str, futuro: str, antigo: str) -> datetime:
    """A moment that ALREADY happened, typed by a person: never later than now (a device clock a little ahead counts as now), never more
    than `PASSADO_MAX` back. A refusal names the field (`chave`) with the sentence of that field."""
    m = parse_dt(valor)
    if m is None:
        raise _data_campo(chave, "Data ou hora inválida.")
    if m > agora + TOLERANCIA_FUTURO:
        raise _data_campo(chave, futuro)
    if m < agora - PASSADO_MAX:
        raise _data_campo(chave, antigo)
    return min(m, agora)


@dataclass(frozen=True)
class Caller:
    user_id: str
    org_id: str
    papeis: frozenset[str]          # stored roles + dono/admin from the membership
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

    @property
    def faz_tarefas_do_co(self) -> bool:
        return bool(self.papeis & {cat.DONO, cat.ADMIN, cat.CO})

    @property
    def faz_tarefas_do_ge(self) -> bool:
        return bool(self.papeis & {cat.DONO, cat.ADMIN, cat.GE})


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
    situacao: str = "novo"
    situacao_desde: Optional[str] = None
    corretor_id: Optional[str] = None
    volta_em: Optional[str] = None
    visita_em: Optional[str] = None
    #: the booked hour of that visit ("HH:MM", America/Sao_Paulo) when it was said; None = only the day is known
    visita_hora: Optional[str] = None
    #: the property of the visit that is booked (None = none named); moves to `visitados` once the visit happened
    visita_imovel: Optional[str] = None
    #: the properties whose visit HAPPENED, in order, no repeats: each one can become a proposal ("Fazer proposta" per property)
    visitados: list[str] = field(default_factory=list)
    visitas: int = 0
    #: how the person pays as far as the lead knows (`financiado` once credit is asked/approved, `a_vista` once chosen), None = never said
    forma_pagamento: Optional[str] = None
    #: approved credit: where it came from (`banco` = the client's own bank app, `conosco` = through the agency) and the day; None = not approved
    credito_aprovado_origem: Optional[str] = None
    credito_aprovado_em: Optional[str] = None
    #: what decides the documents of the financing, as far as somebody said (None = not asked): the bank, FGTS in the deal, salaried (CLT)
    banco: Optional[str] = None
    usa_fgts: Optional[bool] = None
    clt: Optional[bool] = None
    credito_recusas: int = 0
    proximo_passo_id: Optional[str] = None
    #: the free-text next step of THIS case (a note; the standard step stays); a standard step completed returns the case to the standard wording
    passo_livre_id: Optional[str] = None
    sem_resposta_n: int = 0
    respondeu_n: int = 0
    reentradas: int = 0
    reentrada_em: Optional[str] = None
    terminal: bool = False
    encerramento: Optional[str] = None
    motivo_chave: Optional[str] = None
    motivo_id: Optional[str] = None
    processos: list[str] = field(default_factory=list)
    eventos: list[dict[str, Any]] = field(default_factory=list)

    @property
    def aberto(self) -> bool:
        return self.existe and not self.terminal


def _muda(c: Caso, situacao: str, volta_em: Optional[str], em: str) -> None:
    if c.situacao != situacao:
        c.situacao_desde = em
    c.situacao, c.volta_em = situacao, volta_em
    c.passo_livre_id = None                                    # a standard step was completed: back to the standard wording


def dobrar(caso: Caso, tipo: str, d: dict[str, Any], em: str) -> None:
    if tipo == "lead_recebido":
        caso.existe = True
        caso.cliente_id, caso.fonte, caso.imovel_codigo = d.get("cliente_id"), d.get("fonte"), d.get("imovel_codigo")
        caso.caso_anterior_id, caso.entrou_em = d.get("caso_anterior_id"), d.get("entrou_em") or em
        caso.lead_ids = [d["lead_id"]] if d.get("lead_id") else []
        caso.corretor_id = d.get("corretor_id")
        caso.situacao, caso.situacao_desde = d.get("situacao_inicial") or "novo", em
        caso.volta_em = d.get("volta_em")
    elif tipo == "reentrada_registrada":
        caso.reentradas += 1
        caso.reentrada_em = em
        if d.get("lead_id") and d["lead_id"] not in caso.lead_ids:
            caso.lead_ids.append(d["lead_id"])
    elif tipo == "corretor_designado":
        caso.corretor_id = d["corretor_id"]
        if d.get("volta_em"):                                   # first designation: novo -> com_corretor
            _muda(caso, "com_corretor", d["volta_em"], em)
    elif tipo == "visita_marcada":
        caso.visita_em, caso.visita_hora = d["data"], d.get("hora")
        caso.visita_imovel = d.get("imovel_codigo")
        _muda(caso, "visita_marcada", d["volta_em"], em)
    elif tipo == "visita_feita":
        caso.visitas += 1
        caso.visita_em = caso.visita_hora = None
        if caso.visita_imovel and caso.visita_imovel not in caso.visitados:
            caso.visitados.append(caso.visita_imovel)
        caso.visita_imovel = None
        _muda(caso, "visitou", d["volta_em"], em)
    elif tipo == "visita_nao_aconteceu":
        caso.visita_em = caso.visita_hora = None
        caso.visita_imovel = None
        _muda(caso, "com_corretor", d["volta_em"], em)
    elif tipo == "credito_pedido":                              # "Quer fazer proposta" -> financed -> credit not approved yet: the card goes to its own column
        caso.forma_pagamento = "financiado"
        caso.banco, caso.usa_fgts, caso.clt = (d.get(k) if d.get(k) is not None else getattr(caso, k) for k in ("banco", "usa_fgts", "clt"))
        caso.visita_em = caso.visita_hora = None
        _muda(caso, "credito", d["volta_em"], em)
    elif tipo == "credito_aprovado":                           # the stage does not change: from "Já visitou" the proposal follows at once; from the credit column it is next
        caso.forma_pagamento = "financiado"
        caso.credito_aprovado_origem, caso.credito_aprovado_em = d["origem"], d.get("aprovado_em") or em
        if d.get("volta_em"):
            caso.volta_em, caso.passo_livre_id = d["volta_em"], None
    elif tipo == "credito_recusado":
        caso.credito_recusas += 1
        proximo = d.get("proximo")
        if proximo == "tentar_de_novo":
            caso.volta_em, caso.passo_livre_id = d["volta_em"], None
        elif proximo == "pagar_a_vista":
            caso.forma_pagamento = "a_vista"
            _muda(caso, "visitou", d["volta_em"], em)
        # "encerrar": the `caso_encerrado` event that follows in the same append closes the case
    elif tipo == "conversa_continuada":
        caso.proximo_passo_id = d.get("proximo_passo_id")
        _muda(caso, "conversando", d["volta_em"], em)
    elif tipo == "cliente_sem_resposta":
        caso.sem_resposta_n += 1
        _muda(caso, "sem_resposta", d["volta_em"], em)
    elif tipo == "cliente_respondeu":
        caso.respondeu_n += 1
        _muda(caso, "com_corretor", d["volta_em"], em)
    elif tipo == "adiado":
        caso.volta_em = d["volta_em"]
        caso.passo_livre_id = None
    elif tipo == "retorno_remarcado":                          # the date icon: only the due day moves, never the stage or the wording
        caso.volta_em = d["volta_em"]
    elif tipo == "proximo_passo_escrito":
        caso.passo_livre_id = d.get("passo_id")
    elif tipo == "proximo_passo_limpo":
        caso.passo_livre_id = None
    elif tipo == "situacao_conferida":
        if d["situacao"] == "visitou":
            caso.visitas += 1
        caso.visita_em = d.get("data") if d["situacao"] == "visita_marcada" else None
        caso.visita_hora = None
        caso.visita_imovel = None                               # a visit confirmed by hand names no property
        if d.get("corretor_id"):
            caso.corretor_id = d["corretor_id"]
        _muda(caso, d["situacao"], d.get("volta_em"), em)
    elif tipo == "caso_encerrado":
        caso.terminal, caso.encerramento, caso.motivo_chave, caso.motivo_id = True, "descartado", d.get("motivo_chave"), d.get("motivo_id")
        caso.visita_em = caso.visita_hora = None
        _muda(caso, "encerrado", None, em)
    elif tipo == "caso_reaberto":
        caso.terminal, caso.encerramento, caso.motivo_chave, caso.motivo_id = False, None, None, None
        _muda(caso, d["situacao"], d.get("volta_em"), em)
    elif tipo == "proposta_vinculada":
        if d["processo_id"] not in caso.processos:
            caso.processos.append(d["processo_id"])
        caso.forma_pagamento = d.get("forma_pagamento") or caso.forma_pagamento      # events written before the credit rule carry none
        caso.visita_em = caso.visita_hora = None
        _muda(caso, "proposta", None, em)
    elif tipo == "cliente_unificado":
        caso.cliente_id = d.get("para_cliente_id") or caso.cliente_id
        if d.get("encerrar"):
            caso.terminal, caso.encerramento = True, "unificado"
            _muda(caso, "encerrado", None, em)
    elif tipo == "pessoa_removida":
        caso.terminal, caso.encerramento = True, "pessoa_removida"
        _muda(caso, "encerrado", None, em)


def fold(org_id: str, caso_id: str, events: Sequence[Any]) -> Caso:
    c = Caso(id=caso_id, org_id=org_id)
    for e in events:
        em = str(e.occurred_at)
        dobrar(c, e.event_type, dict(e.data), em)
        c.versao = e.version
        c.eventos.append({"seq": e.version, "tipo": e.event_type, "em": em, "registrado_em": str(getattr(e, "recorded_at", "") or "") or None, "ator_id": (e.metadata or {}).get("actor_id"),
                          "ator_kind": (e.metadata or {}).get("actor_kind", "user"), "data": dict(e.data)})
    return c


# --------------------------------------------------------------------------- visibility and roles


def pode_ver(caller: Caller, caso: Caso) -> bool:
    return caso.existe and caller.ve_tudo


def pode_comando(caller: Caller, comando: str) -> bool:
    return caller.is_dono or bool(caller.papeis & cat.PERMISSOES[comando])


def pode_no_caso(caller: Caller, comando: str, caso: Caso) -> bool:
    """`pode_comando` plus, for the two icons of "Detalhes", the situation: only the roles that WORK the case's current situation may change its
    date or write its next step (the coordination works `novo`; the management works every other open one; the owner both)."""
    if not pode_comando(caller, comando):
        return False
    if comando not in ("remarcar", "definir_passo") or caller.is_dono:
        return True
    if caso.situacao not in cat.TAREFAS_DO_CO and caso.situacao not in cat.TAREFAS_DO_GE:
        return True                                            # nobody works this situation: `decidir` answers 409, not a misleading 403
    return (caso.situacao in cat.TAREFAS_DO_CO and cat.CO in caller.papeis) or (caso.situacao in cat.TAREFAS_DO_GE and cat.GE in caller.papeis)


def pode_criar_lead(caller: Caller) -> bool:
    return caller.is_dono or bool(caller.papeis & cat.PODE_CRIAR_LEAD)


# --------------------------------------------------------------------------- decisions


@dataclass
class Decisao:
    eventos: list[tuple[str, dict[str, Any]]]
    #: bodies written AFTER the append (idempotent upserts): (tipo, id, corpo)
    corpos: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list)
    mesclar_criterios: Optional[dict[str, Any]] = None
    #: the REAL moment of the events when it is not now (a back-filled visit): their `occurred_at`; None = now. `recorded_at` is never set here.
    ocorrido_em: Optional[str] = None


@dataclass
class Ctx:
    agora: datetime
    config_versao: int
    comando_id: str                       # effective idempotency key (a uuid)
    motivos_validos: tuple[str, ...] = ()
    corretores_validos: frozenset[str] = frozenset()

    @property
    def hoje(self) -> date:
        return hoje_de(self.agora)


def _id(ctx: Ctx, nome: str) -> str:
    return str(uuid.uuid5(uuid.UUID(ctx.comando_id), nome))


def _acompanhavel(c: Caso) -> bool:
    """Open and still in this flow (a case with a proposal belongs to the post-proposal flow)."""
    return c.aberto and c.situacao != "proposta"


def _de(c: Caso, *situacoes: str) -> None:
    if not (c.aberto and c.situacao in situacoes):
        raise conflito("transicao_invalida")


def _data_campo(chave: str, mensagem: str = "A data não pode ser anterior à permitida.") -> Exception:
    return invalido("campo_invalido", mensagem, campos=[{"chave": chave, "mensagem": mensagem}])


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


def decidir(comando: str, body: dict[str, Any], c: Caso, ctx: Ctx) -> Decisao:
    cfg = {"config_versao": ctx.config_versao}
    hoje, amanha = ctx.hoje, ctx.hoje + timedelta(days=1)

    def ev(tipo: str, **d: Any) -> tuple[str, dict[str, Any]]:
        return tipo, {**d, **cfg}

    if comando == "designar":
        if not _acompanhavel(c):
            raise conflito("transicao_invalida")
        cid = str(body["corretor_id"])
        if cid not in ctx.corretores_validos:
            raise invalido("corretor_invalido")
        if c.situacao != "novo" and c.corretor_id == cid:
            raise conflito("transicao_invalida")
        dados: dict[str, Any] = {"corretor_id": cid}
        if c.situacao == "novo":                                # the first choice starts the follow-up clock; later ones only change the broker
            dados["volta_em"] = iso(amanha)
        return Decisao([ev("corretor_designado", **dados)])
    if comando == "marcar_visita":
        _de(c, "com_corretor", "conversando", "visita_marcada", "visitou", "sem_resposta")
        if body["data"] < hoje - PASSADO_MAX:            # a past day back-fills a late process (owner 2026-12-14); a year back is a typo
            raise _data_campo("data", "A data da visita não pode ser de mais de um ano atrás.")
        extra: dict[str, Any] = {"imovel_codigo": body["imovel_codigo"]} if body.get("imovel_codigo") else {}
        if body.get("hora") is not None:
            extra["hora"] = hora_txt(body["hora"])
        # "A visita aconteceu?" comes the day after the visit, or today for a visit already past: a back-filled case is not born overdue
        return Decisao([ev("visita_marcada", data=iso(body["data"]), volta_em=iso(max(body["data"] + timedelta(days=1), hoje)), **extra)])
    if comando == "visita_resultado":
        _de(c, "visita_marcada")
        if not body["aconteceu"]:
            if body.get("realizada_em") is not None:
                raise _data_campo("realizada_em", "A data da visita só vale quando a visita aconteceu.")
            return Decisao([ev("visita_nao_aconteceu", volta_em=iso(hoje))])
        quando = body.get("realizada_em")
        if quando is None:
            marcado, dia = momento_marcado(c.visita_em, c.visita_hora), parse_dia(c.visita_em)
            if marcado is not None and marcado <= ctx.agora:
                quando = marcado                              # the booked moment has passed: that is when it happened
            elif dia is not None and dia < hoje:
                raise _data_campo("realizada_em", "Diga o dia e a hora em que a visita aconteceu.")    # a past day with no hour: never guess
            else:
                quando = ctx.agora
        real = momento_real(quando, ctx.agora, "realizada_em", "A visita não pode ter acontecido no futuro. Confira o dia e a hora.",
                            "A data da visita não pode ser de mais de um ano atrás.")
        # the follow-up ("what did the broker say?") is due on the day it is RECORDED, wherever the visit sits in the past
        return Decisao([ev("visita_feita", volta_em=iso(hoje))], ocorrido_em=real.isoformat())
    if comando == "continuar_conversa":
        _de(c, "com_corretor", "conversando", "visitou", "sem_resposta")
        if body["volta_em"] < amanha:
            raise _data_campo("volta_em", "A data de retorno deve ser a partir de amanhã.")
        pid = _id(ctx, "passo")
        return Decisao([ev("conversa_continuada", proximo_passo_id=pid, volta_em=iso(body["volta_em"]))], corpos=[("passo", pid, {"texto": body["proximo_passo"].strip()})])
    if comando == "marcar_sem_resposta":
        _de(c, "com_corretor", "conversando", "visita_marcada", "visitou")
        return Decisao([ev("cliente_sem_resposta", volta_em=iso(hoje))])
    if comando == "cliente_respondeu":
        _de(c, "sem_resposta")
        return Decisao([ev("cliente_respondeu", volta_em=iso(amanha))])
    if comando == "tentar_depois":
        _de(c, "com_corretor", "conversando", "visita_marcada", "visitou", "sem_resposta")
        if body["volta_em"] < amanha:
            raise _data_campo("volta_em", "A data de retorno deve ser a partir de amanhã.")
        return Decisao([ev("adiado", volta_em=iso(body["volta_em"]))])
    if comando == "encerrar":
        if not _acompanhavel(c):
            raise conflito("transicao_invalida")
        texto, chave = (body.get("motivo") or "").strip(), body.get("motivo_chave")
        if not texto and not chave:
            raise invalido("motivo_obrigatorio")
        if chave == cat.MOTIVO_OUTRO and not texto:            # "Outro" explains nothing by itself: the observation is what says why
            raise invalido("observacao_obrigatoria", campos=[{"chave": "motivo", "mensagem": MENSAGENS["observacao_obrigatoria"]}])
        if chave and ctx.motivos_validos and chave not in ctx.motivos_validos:
            raise invalido("campo_invalido", campos=[{"chave": "motivo_chave", "mensagem": "Valor não permitido."}])
        dados = {}
        corpos: list[tuple[str, str, dict[str, Any]]] = []
        if chave:
            dados["motivo_chave"] = chave
        if texto:
            dados["motivo_id"] = _id(ctx, "motivo")
            corpos.append(("motivo", dados["motivo_id"], {"texto": texto}))
        return Decisao([ev("caso_encerrado", **dados)], corpos=corpos)
    if comando == "reabrir":
        if not (c.terminal and c.encerramento in cat.ENCERRAMENTOS_REABRIVEIS):
            raise conflito("transicao_invalida")
        if c.corretor_id:
            return Decisao([ev("caso_reaberto", situacao="com_corretor", volta_em=iso(hoje))])
        return Decisao([ev("caso_reaberto", situacao="novo")])
    if comando == "registrar_proposta":
        if not c.aberto:
            raise conflito("transicao_invalida")
        pid = str(body["processo_id"])
        if pid in c.processos:
            raise conflito("transicao_invalida")
        forma = body.get("forma_pagamento") or c.forma_pagamento
        if c.situacao != "proposta" and not c.processos:             # a lead that already has a proposal keeps making others as before
            if c.situacao == "credito" and not c.credito_aprovado_origem:
                raise conflito("credito_nao_aprovado")                # waiting for credit: nothing is proposed until it is approved
            if forma != "a_vista" and not c.credito_aprovado_origem:
                raise conflito("credito_nao_aprovado")                # financed, or not said: the credit comes first
        dados = {"processo_id": pid}
        if forma:
            dados["forma_pagamento"] = forma
        return Decisao([ev("proposta_vinculada", **dados)])
    if comando in ("pedir_credito", "credito_ja_aprovado"):
        _de(c, *cat.ANTES_DA_PROPOSTA)
        if c.credito_aprovado_origem:
            raise conflito("transicao_invalida")                      # already approved: the proposal is next, there is nothing to ask
        if comando == "pedir_credito":
            banco = body.get("banco")
            if banco is not None and banco not in BANCOS:
                raise invalido("campo_invalido", campos=[{"chave": "banco", "mensagem": "Escolha um banco da lista."}])
            ditos = {k: body[k] for k in ("banco", "usa_fgts", "clt") if body.get(k) is not None}
            return Decisao([ev("credito_pedido", volta_em=iso(amanha), **ditos)])
        return Decisao([ev("credito_aprovado", origem="banco", aprovado_em=iso(hoje))])
    if comando == "aprovar_credito":
        _de(c, "credito")
        if c.credito_aprovado_origem:
            raise conflito("transicao_invalida")
        return Decisao([ev("credito_aprovado", origem="conosco", aprovado_em=iso(hoje), volta_em=iso(hoje))])
    if comando == "recusar_credito":
        _de(c, "credito")
        if c.credito_aprovado_origem:
            raise conflito("transicao_invalida")
        proximo = body["proximo"]
        if proximo == "tentar_de_novo":
            if body.get("volta_em") is None:
                raise invalido("campo_invalido", campos=[{"chave": "volta_em", "mensagem": "Escolha quando tentar de novo."}])
            if body["volta_em"] < amanha:
                raise _data_campo("volta_em", "A data de retorno deve ser a partir de amanhã.")
            return Decisao([ev("credito_recusado", proximo=proximo, volta_em=iso(body["volta_em"]))])
        if proximo == "pagar_a_vista":
            return Decisao([ev("credito_recusado", proximo=proximo, volta_em=iso(hoje))])
        enc = decidir("encerrar", {"motivo": body.get("motivo"), "motivo_chave": body.get("motivo_chave")}, c, ctx)    # the same reasons, the same body
        return Decisao([ev("credito_recusado", proximo=proximo), *enc.eventos], corpos=enc.corpos)
    if comando == "conferir":
        _de(c, "conferir")
        sit, data = body["situacao"], body.get("data")
        if data is not None and sit != "visita_marcada":
            raise _data_campo("data", "A data só vale para visita marcada.")
        dados = {"situacao": sit}
        quem = str(body["corretor_id"]) if body.get("corretor_id") else None
        if quem is not None and quem not in ctx.corretores_validos:
            raise invalido("corretor_invalido")
        if quem is None and not c.corretor_id and sit != "novo":
            raise invalido("corretor_invalido")                    # "who is the broker?" must be answered when none is known
        if quem is not None:
            dados["corretor_id"] = quem
        if sit == "visita_marcada" and data is not None:
            dados["data"], dados["volta_em"] = iso(data), iso(data + timedelta(days=1))
        elif sit != "novo":
            dados["volta_em"] = iso(hoje)
        return Decisao([ev("situacao_conferida", **dados)])
    if comando == "remarcar":
        _de(c, *cat.COM_PRAZO)
        if body["volta_em"] < hoje:
            raise _data_campo("volta_em", "A data não pode ser anterior a hoje.")
        return Decisao([ev("retorno_remarcado", volta_em=iso(body["volta_em"]))])
    if comando == "definir_passo":
        if not _acompanhavel(c):
            raise conflito("transicao_invalida")
        texto = (body.get("texto") or "").strip()
        if not texto:
            if c.passo_livre_id is None:
                raise conflito("transicao_invalida")           # nothing written to take back
            return Decisao([ev("proximo_passo_limpo")])
        pid = _id(ctx, "passo_livre")
        return Decisao([ev("proximo_passo_escrito", passo_id=pid)], corpos=[("passo", pid, {"texto": texto})])
    if comando == "anotar":
        if not c.existe:
            raise conflito("transicao_invalida")
        nid = _id(ctx, "nota")
        return Decisao([ev("anotacao_registrada", nota_id=nid)], corpos=[("nota", nid, {"texto": body["texto"].strip()})])
    if comando == "salvar_perfil":
        if not c.aberto:
            raise conflito("transicao_invalida")
        limpo = validar_criterios(body["campos"])
        return Decisao([ev("perfil_atualizado", campos=sorted(limpo))], mesclar_criterios=limpo)
    raise conflito("transicao_invalida")


# --------------------------------------------------------------------------- read-side helpers (shared by a folded case and a projection row)


def tarefa_de(situacao: str, volta_em: Any, hoje: date, credito_aprovado: bool = False) -> Optional[str]:
    """What the case needs NOW: `novo` and `conferir` always; the others once their due day has come. None = nothing to do today.
    A case waiting in the credit column whose credit is already approved is asked for the proposal."""
    if situacao in ("novo", "conferir"):
        return cat.TAREFA_DA_SITUACAO[situacao]
    dia = parse_dia(volta_em)
    if situacao in cat.COM_PRAZO and dia is not None and dia <= hoje:
        return cat.TAREFA_CREDITO_APROVADO if situacao == "credito" and credito_aprovado else cat.TAREFA_DA_SITUACAO[situacao]
    return None


def atraso_dias(situacao: str, volta_em: Any, hoje: date) -> int:
    """Days past the due day (0 = not overdue). Overdue means `volta_em` before today."""
    dia = parse_dia(volta_em)
    return max(0, (hoje - dia).days) if situacao in cat.COM_PRAZO and dia is not None else 0


def e_tarefa_de(caller: Caller, situacao: str, volta_em: Any, hoje: date) -> bool:
    if tarefa_de(situacao, volta_em, hoje) is None:
        return False
    return (situacao in cat.TAREFAS_DO_CO and caller.faz_tarefas_do_co) or (situacao in cat.TAREFAS_DO_GE and caller.faz_tarefas_do_ge)
