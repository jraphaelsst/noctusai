"""`ficha.passos_possiveis` and `agora` (rev6 § 1.5): the ONLY source of action buttons, and the one sentence of "where are we?".

Everything here is DERIVED from the same rules the command path enforces (the pack's machines for what is legal and which guard is
missing, `domain.exige_papel` for who may), never from a second table of moves: a step is listed iff the API would at least reach the
guard for it. A listed, non-blocked step must be ACCEPTED when sent as `POST /{id}/comandos/{comando}` with exactly what its `pede`
asks (the property test `test_passos_possiveis.py` walks every reachable state through the real HTTP app and proves it).

Item: `{comando, trilha|null, rotulo, tipo: principal|secundario|perigo, pede: [{chave, rotulo, tipo, onde, opcoes?, obrigatorio,
padrao?}], bloqueado: null|frase}`. `onde` says where the value goes in the request: `data` -> `body.data[chave]`;
`motivo` -> `body.motivo`; `raiz` -> `body[chave]` (`composicao`, `nova_validade`, `versao_n`, `prazo_legal_override`).
`padrao` (additive) is the value the screen should send when the user has no reason to change it (the version being approved).
Money is integer centavos, dates ISO `YYYY-MM-DD`, wire types = the pack's (`valor,data,instante,inteiro,booleano,enum,texto,composicao`).
"""
from __future__ import annotations

from datetime import date
from typing import Any, Callable, Iterable, Mapping, Optional

from noctusai_lib.domain.real_estate import processo_venda as pack
from noctusai_lib.domain.state_machine import Code

from . import catalog, documentos_etapas, rotulos
from .domain import Caller, Processo, etapa_principal, exige_papel, fatos, prazo_de, proxima_acao_mais_urgente, responsavel_atual
from .errors import DomainError

# --------------------------------------------------------------------------- what each step asks

_C = "composicao"


def _p(chave: str, tipo: str, onde: str, obrigatorio: bool, rotulo: Optional[str] = None, opcoes: Optional[Iterable[str]] = None,
       padrao: Any = None) -> dict[str, Any]:
    item: dict[str, Any] = {"chave": chave, "rotulo": rotulo or rotulos.rotulo_campo(chave), "tipo": tipo, "onde": onde, "obrigatorio": obrigatorio}
    if opcoes:
        item["opcoes"] = [{"valor": o, "rotulo": rotulos.rotulo_opcao(o)} for o in opcoes]
    if padrao is not None:
        item["padrao"] = padrao
    return item


_MOTIVO_OBRIGATORIO = lambda: [_p("motivo", "texto", "motivo", True, "Motivo")]       # noqa: E731

#: Events that ask the user for something (everything else is a plain button). Keys not listed ask nothing.
_PEDE: dict[str, Any] = {
    "proposta_devolvida_ao_corretor": _MOTIVO_OBRIGATORIO,
    "proposta_recusada": _MOTIVO_OBRIGATORIO, "proposta_desistida": _MOTIVO_OBRIGATORIO,
    "processo_cancelado": _MOTIVO_OBRIGATORIO, "processo_reaberto": _MOTIVO_OBRIGATORIO,
    "contraproposta_do_vendedor_registrada": lambda: [_p(_C, "composicao", "raiz", True, "Nova proposta de pagamento")],
    "contraproposta_do_comprador_registrada": lambda: [_p(_C, "composicao", "raiz", True, "Nova proposta de pagamento")],
    "proposta_renovada": lambda: [_p("nova_validade", "data", "raiz", True, "Nova validade")],
    "minuta_devolvida": lambda: [_p("motivo", "texto", "motivo", False, "O que precisa mudar")],
    "ccv_enviado_para_assinatura": lambda: [_p("modalidade_de_assinatura", "enum", "data", False, "Forma de assinatura",
                                                 pack.trilha("contrato").campos[4].opcoes)],
    "sinal_pago": lambda: [_p("data_paga", "data", "data", False, "Data do pagamento")],
    "vendedor_pago": lambda: [_p("pagamento_data_paga", "data", "data", False, "Data do pagamento"),
                              # rev10: the number of days until the keys is in the contract: typed here, NEVER a default
                              _p("chaves_prazo_dias", "inteiro", "data", False, "Dias até a entrega das chaves (do contrato)")],
    "chaves_agendadas": lambda: [_p("chaves_data", "data", "data", False, "Data da entrega das chaves")],
    # owner + Marina 2026-12-21: how long the notary takes to return the deed (Carapicuíba: 30 days or more); typed, NEVER a default
    "escritura_assinada": lambda: [_p("escritura_prazo_devolucao_dias", "inteiro", "data", False, "Prazo do cartório para devolver a escritura (em dias)")],
    "nota_fiscal_emitida": lambda: [_p("nota_fiscal_numero", "texto", "data", True), _p("nota_fiscal_data_emissao", "data", "data", True)],
    "registro_protocolado": lambda: [_p("data_entrada_cartorio", "data", "data", True), _p("protocolo", "texto", "data", True)],
}


def _pede_itbi(regras: Mapping[str, int]) -> list[dict[str, Any]]:
    """The ITBI guide: the municipality's legal term is DATA (`REGRAS_ITBI`); a municipality without a rule is not a dead end -- the
    step also takes the due date typed by the user with the reason (`prazo_legal_override` + `motivo`), required when no rule exists at all."""
    sem_regra = not regras
    return [_p("itbi_municipio", "texto", "data", True), _p("itbi_valor", "valor", "data", True), _p("itbi_data_emissao", "data", "data", True),
            _p("prazo_legal_override", "data", "raiz", sem_regra, "Prazo legal para pagar" + ("" if sem_regra else " (só se o município não tiver regra)")),
            _p("motivo", "texto", "motivo", sem_regra, "Por que esse prazo?" if sem_regra else "Por que esse prazo? (só com o prazo acima)")]


def pede_do(comando: str, *, regras_itbi: Mapping[str, int], ultima_versao: Optional[int]) -> list[dict[str, Any]]:
    if comando == "itbi_guia_emitida":
        return _pede_itbi(regras_itbi)
    if comando == "minuta_aprovada":
        return [_p("versao_n", "inteiro", "raiz", True, "Versão que está sendo aprovada", padrao=ultima_versao)]
    fabrica = _PEDE.get(comando)
    return fabrica() if fabrica else []


# --------------------------------------------------------------------------- what is offered, in which order

#: Proposal phase: the most likely step first, per state; then the rest in this order; danger last.
_PRINCIPAL_DA_PROPOSTA = {"recebida": "proposta_aceita", "em_avaliacao": "proposta_aceita", "devolvida_ao_corretor": "proposta_reenviada",
                          "em_negociacao": "proposta_aceita", "contraproposta": "proposta_aceita", "expirada": "proposta_renovada"}
_ORDEM_PROPOSTA = ("proposta_aceita", "proposta_reenviada", "proposta_renovada",
                   "contraproposta_do_vendedor_registrada", "contraproposta_do_comprador_registrada", "proposta_avaliacao_iniciada", "proposta_avaliada",
                   "proposta_devolvida_ao_corretor", "proposta_expirada", "proposta_recusada", "proposta_desistida")
_PERIGOSOS = frozenset({"proposta_recusada", "proposta_desistida", "processo_cancelado"})
#: System-fed moves a person never presses (the ITBI clock marks it overdue by itself).
_NAO_OFERECER = frozenset({"itbi_vencido"})


#: The steps that move a stage forward: the ones that warn when the stage's documents are not all in (never block).
_AVISA_DOCUMENTOS = frozenset({"documentos_completos", "documentos_conferidos", "certidoes_do_contrato_aprovadas", "minuta_enviada_para_aprovacao",
                               "ccv_enviado_para_assinatura", "ccv_assinado", "sinal_pago", "contrato_banco_enviado_ao_banco", "itbi_pago"})


def _falta(guarda: Optional[str]) -> str:
    return rotulos.FALTA.get(guarda or "", "Falta concluir uma etapa anterior.")


def _reais(centavos: Optional[int]) -> str:
    if centavos is None:
        return "o valor registrado"
    inteiro, resto = divmod(int(centavos), 100)
    return f"R$ {inteiro:,}".replace(",", ".") + f",{resto:02d}"


def _confirmar(comando: str, tipo: str, p: Optional[Processo]) -> Optional[str]:
    """The sentence the UI shows BEFORE sending (null = no question). Accepting drops the competitors; closing and every danger item
    cannot be undone by a click, so each one asks."""
    if comando == "proposta_aceita":
        valor = (p.rodadas[-1].composicao.get("valor_proposto_centavos") if (p and p.rodadas) else None)
        return f"Aceitar a proposta de {_reais(valor)}? As outras propostas deste imóvel serão dispensadas."
    if comando == "processo_encerrado":
        return "Encerrar a venda? Depois de encerrada ela sai da lista e só o dono pode reabrir."
    if tipo == "perigo":
        return {"processo_cancelado": "Cancelar a venda? O imóvel volta a ficar livre para novas propostas.",
                "proposta_recusada": "Recusar esta proposta? O corretor será avisado.",
                "proposta_desistida": "Marcar a proposta como desistida? Ela sai da negociação."}.get(comando, "Tem certeza? Esta ação não pode ser desfeita com um clique.")
    return None


def _item(comando: str, trilha: Optional[str], tipo: str, pede: list[dict[str, Any]], bloqueado: Optional[str],
          p: Optional[Processo] = None, bloqueado_por: Optional[str] = None) -> dict[str, Any]:
    if bloqueado_por:        # only when set: the holder the caller may open (an owner), so the screen can link to it
        return {**_item(comando, trilha, tipo, pede, bloqueado, p), "bloqueado_por": {"processo_id": bloqueado_por}}
    item = {"comando": comando, "trilha": trilha, "rotulo": rotulos.rotulo_do_passo(comando, trilha), "tipo": tipo, "pede": pede,
            "bloqueado": bloqueado, "confirmar": _confirmar(comando, tipo, p)}
    return item


def _avisar_documentos(item: dict[str, Any], p: Processo, hoje: date) -> None:
    """rev10: ADVISORY. A missing (or expired) document warns on the step of its stage and never blocks it."""
    trilha = item["trilha"]
    faltando = documentos_etapas.faltando_da_trilha(p, trilha, hoje=hoje) if (trilha and item["comando"] in _AVISA_DOCUMENTOS) else []
    if faltando:
        item["documentos_faltando"] = faltando
        aviso = "Ainda faltam documentos desta etapa: " + "; ".join(faltando[:4]) + (f" e mais {len(faltando) - 4}" if len(faltando) > 4 else "") + ". Você pode continuar assim mesmo."
        item["aviso_documentos"] = aviso      # its own field: `confirmar` stays the server's sentence for accept / close / danger


def _pode(evento: str, caller: Caller, p: Processo) -> bool:
    try:
        exige_papel(evento, caller, p)
    except DomainError:
        return False
    return True


Ocupante = Callable[[], Optional[str]]
OCUPADO_ACEITAR = "Este imóvel já tem outra venda em andamento. Cancele ou conclua essa antes de aceitar esta proposta."
OCUPADO_REABRIR = "Este imóvel já tem outra venda em andamento. Cancele ou conclua essa antes de reabrir esta venda."


def _bloqueio_do_imovel(comando: str, caller: Caller, ocupante: Optional[Ocupante]) -> dict[str, Any]:
    """`bloqueado` / `bloqueado_por` for the two steps the property can refuse (accept, reopen): ONE indexed read (`processo_indice.ocupa_imovel`),
    made only now that the step is really listed. The holder's id goes only to a caller who may open any case (staff); the server still refuses."""
    dono = ocupante() if ocupante is not None else None
    if not dono:
        return {"bloqueado": None, "bloqueado_por": None}
    return {"bloqueado": OCUPADO_ACEITAR if comando == "proposta_aceita" else OCUPADO_REABRIR, "bloqueado_por": dono if caller.is_staff else None}


def _da_proposta(p: Processo, caller: Caller, regras: Mapping[str, int], ocupante: Optional[Ocupante] = None) -> list[dict[str, Any]]:
    legais = set(pack.PROCESSO.legal_events(p.estado))
    principal = _PRINCIPAL_DA_PROPOSTA.get(p.estado or "")
    nomes = [e for e in _ORDEM_PROPOSTA if e in legais and _pode(e, caller, p)]
    nomes = ([principal] if principal in nomes else []) + [e for e in nomes if e != principal]
    out: list[dict[str, Any]] = []
    for e in nomes:
        dec = pack.PROCESSO.decide(p.estado, e, grants=caller.grants_do_dominio(), facts=())
        if dec.code == Code.MISSING_GRANT:
            continue
        tipo = "perigo" if e in _PERIGOSOS else ("principal" if e == principal else "secundario")
        b = _bloqueio_do_imovel(e, caller, ocupante) if e == "proposta_aceita" else {"bloqueado": None, "bloqueado_por": None}
        out.append(_item(e, None, tipo, pede_do(e, regras_itbi=regras, ultima_versao=None), b["bloqueado"], p=p, bloqueado_por=b["bloqueado_por"]))
    out.sort(key=lambda i: i["tipo"] == "perigo")                    # danger last, the rest keeps its order
    return out


#: The happy path of each track, in order: the first of these that is legal from the current sub-stage is THE likely next step
#: (`principal`); detours (credit refused, certificate with a finding, registry demand...) follow it as `secundario`.
CAMINHO_FELIZ: dict[str, tuple[str, ...]] = {
    "documentos": ("documentos_solicitados", "documentos_completos", "documentos_conferidos", "certidoes_emitidas", "documentos_aprovados_pelo_juridico"),
    "contrato": ("certidoes_do_contrato_emitidas", "certidoes_do_contrato_aprovadas", "minuta_enviada_para_aprovacao", "minuta_aprovada",
                 "minuta_enviada_as_partes", "partes_de_acordo", "ccv_enviado_para_assinatura", "ccv_assinado", "certificado_de_assinatura_enviado"),
    "sinal": ("sinal_pago",),
    "financiamento": ("vistoria_agendada", "laudo_emitido", "analise_juridica_iniciada", "analise_juridica_concluida",
                      "contrato_banco_enviado_ao_banco", "contrato_banco_em_analise_pelo_banco", "contrato_banco_aprovado",
                      "assinatura_banco_agendada", "contrato_banco_assinado", "itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_pago",
                      "financiamento_concluido", "itbi_e_registro_com_o_banco", "simulacao_realizada", "analise_de_credito_iniciada", "credito_aprovado"),
    "escritura": ("minuta_da_escritura_recebida", "itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_pago", "escritura_agendada", "escritura_assinada",
                  "escritura_devolvida_pelo_cartorio", "compradores_avisados_da_escritura"),
    "registro": ("registro_feito_pelo_banco", "registro_protocolado", "registro_emolumentos_pagos", "registro_concluido",
                 "registro_retirado_do_cartorio", "compradores_avisados_do_registro"),
    "encerramento": ("contrato_devolvido_ao_banco", "vendedor_pago", "chaves_agendadas", "chaves_entregues", "notas_fiscais_concluidas",
                     "nota_fiscal_solicitada", "nota_fiscal_emitida"),
}
SEM_VERSAO = "Envie primeiro o arquivo do contrato."


def _das_trilhas(p: Processo, caller: Caller, regras: Mapping[str, int], ultima_versao: Optional[int]) -> list[dict[str, Any]]:
    principal = etapa_principal(p)["trilha"]
    ordem = sorted(p.trilhas, key=lambda k: (k != principal, pack.trilha(k).ordem, k))
    fts = fatos(p)
    out: list[dict[str, Any]] = []
    for chave in ordem:
        t, tr = pack.trilha(chave), p.trilhas[chave]
        if tr.estado in t.estados_finais:
            continue
        declaradas = [f for f in fts if f in {g for e in t.machine.edges for g in e.guards}]
        feliz = CAMINHO_FELIZ.get(chave, ())
        base = [e for e in t.machine.legal_events(tr.estado) if e not in _NAO_OFERECER]
        eventos = sorted(base, key=lambda e: (feliz.index(e) if e in feliz else len(feliz) + base.index(e)))
        for i, ev in enumerate(eventos):
            dec = t.machine.decide(tr.estado, ev, grants=caller.grants_do_dominio(), facts=declaradas)
            if dec.code == Code.MISSING_GRANT or dec.code not in (Code.OK, Code.GUARD_FAILED) or not _pode(ev, caller, p):
                continue
            if dec.code == Code.GUARD_FAILED and dec.failed_guard in pack.GUARDAS_DE_APLICABILIDADE:
                continue          # rev10: the step does not exist for this sale (it is not "blocked", it is not there)
            bloqueado = _falta(dec.failed_guard) if dec.code == Code.GUARD_FAILED else None
            if ev in ("minuta_enviada_para_aprovacao", "minuta_aprovada") and ultima_versao is None and bloqueado is None:
                bloqueado = SEM_VERSAO
            tipo = "principal" if (chave == principal and ev in feliz and i == 0) else "secundario"
            pede = pede_do(ev, regras_itbi=regras, ultima_versao=ultima_versao)
            if ev == "contrato_banco_assinado" and ((p.composicao_final or {}).get("banco") in pack.BANCOS_COM_REGISTRO_DIGITAL):
                # rev10: asked ONLY where the bank has both ways (Itau, Caixa); the other banks keep the physical path without a question
                pede = [*pede, _p("registro_via", "enum", "data", False, "Como será o registro?", opcoes=pack.REGISTRO_VIAS)]
            out.append(_item(ev, chave, tipo, pede, bloqueado, p=p))
    return out


def _lista(p: Processo, caller: Caller, regras_itbi: Mapping[str, int], ocupante: Optional[Ocupante] = None) -> list[dict[str, Any]]:
    """The ordered list of steps THIS caller may take now (most likely first). The corretor's list is the same function: it is just
    shorter, because `exige_papel` removes whatever a corretor may not do."""
    if not p.existe or p.arquivado:       # an archived case offers nothing (its one way back is `processo_desarquivado`, owner only, outside this list)
        return []
    if p.terminal:
        if caller.is_dono and p.trilhas and p.estado in ("encerrado", "cancelado"):
            b = _bloqueio_do_imovel("processo_reaberto", caller, ocupante) if p.estado == "cancelado" else {"bloqueado": None, "bloqueado_por": None}
            return [_item("processo_reaberto", None, "secundario", pede_do("processo_reaberto", regras_itbi=regras_itbi, ultima_versao=None), b["bloqueado"],
                          p=p, bloqueado_por=b["bloqueado_por"])]
        return []
    if p.fase == "proposta":
        return _da_proposta(p, caller, regras_itbi, ocupante)
    if p.fase != "em_andamento":
        return []
    ultima = max((v["n"] for v in p.minuta_versoes), default=None)
    itens = _das_trilhas(p, caller, regras_itbi, ultima)
    if caller.is_staff:
        dec = pack.PROCESSO.decide(p.estado, "processo_encerrado", grants=caller.grants_do_dominio(), facts=[f for f in fatos(p) if f == "todas_as_trilhas_concluidas"])
        pronto = dec.code == Code.OK
        enc = _item("processo_encerrado", None, "principal" if pronto else "secundario", [], None if pronto else _falta("todas_as_trilhas_concluidas"), p=p)
        itens = ([enc] + itens) if pronto else (itens + [enc])
        itens.append(_item("processo_cancelado", None, "perigo", pede_do("processo_cancelado", regras_itbi=regras_itbi, ultima_versao=None), None, p=p))
    return itens


#: The "Feito" of each ad action owed (phase 1: done by hand in Vista, site and portals).
_COMANDO_DO_ANUNCIO = {"retirar": pack.ANUNCIO_RETIRADO, "reativar": pack.ANUNCIO_REATIVADO}


def _do_anuncio(p: Processo, caller: Caller) -> list[dict[str, Any]]:
    if not p.existe or p.arquivado or not p.anuncio_pendente or not _pode(_COMANDO_DO_ANUNCIO[p.anuncio_pendente], caller, p):
        return []
    return [_item(_COMANDO_DO_ANUNCIO[p.anuncio_pendente], None, "secundario", [], None, p=p)]


def passos_possiveis(p: Processo, caller: Caller, *, regras_itbi: Mapping[str, int], hoje: date, ocupante: Optional[Ocupante] = None) -> list[dict[str, Any]]:
    """`_lista` with the rule "at most ONE `principal`": the first one stays (the thing to do now), any other becomes `secundario`.
    The property's ad action owed (take it off / put it back on the ads) is offered to the staff in any state, after the sale's own steps
    (the notice and the ficha's `anuncio` carry it to the screen; it never takes the place of the next step of the sale)."""
    itens, visto = _lista(p, caller, regras_itbi, ocupante) + _do_anuncio(p, caller), False
    for it in itens:
        _avisar_documentos(it, p, hoje)
        if it["tipo"] == "principal":
            if visto:
                it["tipo"] = "secundario"
            visto = True
    return itens


def comandos_oferecidos() -> frozenset[str]:
    """EVERY command `passos_possiveis` can ever list, derived from the pack (the golden suite asserts a `cmd_<x>` golden for each)."""
    eventos = {e.event for t in pack.TRILHAS for e in t.machine.edges} - {pack.ABERTURA_DAS_TRILHAS} - _NAO_OFERECER
    return frozenset(eventos | set(_ORDEM_PROPOSTA) | _PERIGOSOS | {"processo_encerrado", "processo_reaberto", pack.ANUNCIO_RETIRADO, pack.ANUNCIO_REATIVADO})


# --------------------------------------------------------------------------- agora

def agora(p: Processo, *, hoje: date, nomes: Mapping[str, Mapping[str, Any]], mostrar_quem: bool) -> dict[str, Any]:
    """`{frase, com_quem, prazo}`: one sentence, what we are waiting for. The corretor's never names a person (D35 / AC7)."""
    if p.terminal or not p.estado:      # an ended case is never an orphan: it is with the post-sale responsible, and it has no deadline
        fim = responsavel_atual(p) if (p.estado and mostrar_quem) else None
        return {"frase": rotulos.frase_agora(p.estado), "com_quem": {"user_id": fim, "nome": (nomes.get(str(fim)) or {}).get("nome")} if fim else None, "prazo": None}
    if p.fase == "proposta":
        frase, urgente = rotulos.frase_agora(p.estado), (("proposta", p.proxima_acao_proposta) if p.proxima_acao_proposta else None)
    else:
        ep = etapa_principal(p)
        urgente = proxima_acao_mais_urgente(p)
        if ep["trilha"] == "encerramento" and ep["subetapa"]["codigo"] == "concluida":
            frase = "Todas as etapas concluídas. Falta encerrar a venda."
        else:
            frase = rotulos.frase_agora(ep["subetapa"]["codigo"]) or ep["subetapa"]["rotulo"] + "."
    acao = urgente[1] if urgente else None
    quem = responsavel_atual(p)             # rev8: ONE derivation (accepted sale: the org's responsible by the current step)
    com_quem = ({"user_id": quem, "nome": (nomes.get(str(quem)) or {}).get("nome")} if (quem and mostrar_quem) else None)
    prazo = acao.get("prazo") if (acao and mostrar_quem) else None
    return {"frase": frase, "com_quem": com_quem, "prazo": prazo}
