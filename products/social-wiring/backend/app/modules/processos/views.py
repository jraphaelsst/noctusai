"""The read models of the API (contract § 5): ficha (staff), status didático (corretor + staff), list items, histórico, propostas.

All of them are DERIVED from the folded `Processo` (the log is the truth) plus the mutable text bodies; nothing here writes. The
corretor's views are built by a SEPARATE allow-list function (`status`, `item_corretor`): a field the corretor may see is added
there on purpose, never filtered out of the staff view -- so a new staff field can never leak (AC7).

D35: the corretor sees the VALUES and DATES of his OWN processes on the Status (proposal versions, forecasts) so he can plan his
commission; every future date is labelled `previsao`. Never: CPF/RG, documents, internal comments, internal next actions, party
NAMES, nor anything financeiro (the commission is owner-only, D30/D36).
"""
from __future__ import annotations

from datetime import date
from typing import Any, Iterable, Mapping, Optional

from noctusai_lib.domain.real_estate import processo_venda as pack
from noctusai_lib.domain.state_machine import Code

from app.modules.condominios.nomes import titulo_do_caso

from . import catalog, documentos_etapas, rotulos
from .domain import (
    Caller, Processo, Rodada, etapa_exibida, etapa_principal, fatos, prazo_situacao, proxima_acao_mais_urgente, responsavel_atual,
)

#: Events that never appear on the corretor's side (unread count + timeline) -- everything else is a public step of the process.
EVENTOS_INTERNOS: frozenset[str] = frozenset({
    "campos_da_trilha_atualizados", "proxima_acao_definida", "proxima_acao_removida", "subetapa_corrigida", "comentario_adicionado",
    "acesso_concedido", "acesso_revogado", "documento_anexado", "documento_marcado", "documento_vinculado", "documento_removido_a_pedido",
    "documento_extracao_solicitada", "documento_extracao_concluida", "documento_extracao_falhou", "dados_da_parte_confirmados",
    "financeiro_atualizado", "apontamento_registrado", "apontamento_decidido", "minuta_pdf_acessado", "processo_reaberto",
    "processo_arquivado", "processo_desarquivado", "escrevente_definido", "etapa_movida_manualmente", "imovel_vinculado",
    "atendimento_vinculado", "vinculo_do_atendimento_corrigido", "parte_vinculada_ao_lead", "vinculo_da_parte_corrigido",
    "conjuge_vinculado", "vinculo_do_conjuge_corrigido", "participante_vinculado", "vinculo_do_participante_corrigido",
    "anuncio_retirado", "anuncio_reativado", "anuncio_pendencia_definida",
})


SEM_IMOVEL_TITULO = "Sem imóvel vinculado"


def _titulo_do_imovel(p: Processo, imovel: Optional[Mapping[str, Any]]) -> Optional[str]:
    """What the screens print as the property's name. A sale registered without one (partnership) says so in plain words, never a blank."""
    return SEM_IMOVEL_TITULO if not p.imovel_codigo else titulo_do_caso(p.imovel_codigo, imovel)


def eventos_publicos() -> tuple[str, ...]:
    """The audience of the corretor: every event type the pack can produce minus the internal ones, plus the public comment."""
    return tuple(sorted((pack.todos_os_eventos() - EVENTOS_INTERNOS) | {"comentario_publicado", "proposta_registrada"}))


def _nome(nomes: Mapping[str, Mapping[str, Any]], uid: Optional[str]) -> Optional[str]:
    return (nomes.get(str(uid)) or {}).get("nome") if uid else None


def _pessoa(nomes: Mapping[str, Mapping[str, Any]], uid: Optional[str]) -> Optional[dict[str, Any]]:
    return {"user_id": uid, "nome": _nome(nomes, uid)} if uid else None


def ids_de_texto(p: Processo) -> set[str]:
    """Every text-body id the process references (so ONE read resolves them all)."""
    ids: set[str] = {p.comprador_texto_id} if p.comprador_texto_id else set()
    if p.corretor_parceiro_texto_id:
        ids.add(p.corretor_parceiro_texto_id)
    if (p.escrevente or {}).get("nome_texto_id"):
        ids.add(p.escrevente["nome_texto_id"])
    for e in p.eventos:
        for k in ("motivo_texto_id", "nota_texto_id", "texto_publico_id", "condicoes_texto_id", "banco_texto_id"):
            if e.data.get(k):
                ids.add(e.data[k])
        for k in ("proxima_acao",):
            if (e.data.get(k) or {}).get("texto_id"):
                ids.add(e.data[k]["texto_id"])
    for t in p.trilhas.values():
        ids.update(v for v in t.campos.values() if isinstance(v, str) and len(v) == 36)
    return ids


_SEM = object()


def _proxima(p_: Optional[Mapping[str, Any]], nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str], hoje: date,
             quem: Any = _SEM) -> Optional[dict[str, Any]]:
    if not p_:
        return None
    if quem is not _SEM:                      # rev8: an accepted sale's responsible is DERIVED, whatever an old action stored
        p_ = {**p_, "responsavel_user_id": quem}
    texto = textos.get(p_.get("texto_id") or "") or _TEXTO_DA_ACAO.get(p_.get("codigo") or "", "Próxima ação")
    return {"texto": texto, "responsavel": _pessoa(nomes, p_.get("responsavel_user_id")), "prazo": p_.get("prazo"),
            "prazo_situacao": prazo_situacao(p_, hoje), **({"livre": True} if p_.get("livre") else {})}


_TEXTO_DA_ACAO = {"avaliar_proposta": "Avaliar proposta", "avaliar_contraproposta": "Avaliar contraproposta", "ajustar_proposta": "Ajustar proposta"}


def _com_banco_texto(composicao: dict[str, Any], texto_id: Optional[str], textos: Mapping[str, str]) -> dict[str, Any]:
    """rev8 (staff): the typed bank rides INSIDE the composition (`composicao.banco` / `composicao.banco_texto`, what the UI reads), only for `outro`."""
    if composicao.get("banco") == "outro" and texto_id and textos.get(texto_id):
        return {**composicao, "banco_texto": textos[texto_id]}
    return composicao


def _rodada(r: Rodada, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str] = {}) -> dict[str, Any]:   # noqa: B006 (read-only default)
    return {"rodada_n": r.n, "lado": r.lado, "composicao": _com_banco_texto(r.composicao, r.banco_texto_id, textos), "validade": r.validade, "criado_em": r.criado_em,
            "criado_por": {"nome": _nome(nomes, r.criado_por)}, "resposta": r.resposta, "respondida_em": r.respondida_em}


def _estado_regua(p: Processo, chave: str, estado: str) -> str:
    """A CLOSED sale (`encerrado`) has every track done, whatever state it stopped in: a state that used to be final and now has a next step (rev10)
    must not reopen a sale that was already closed. A cancelled sale keeps its tracks as they were."""
    if p.estado == "encerrado":
        return "concluida"
    t = pack.trilha(chave)
    return "concluida" if estado in t.estados_finais else ("nao_iniciada" if estado == t.estado_inicial else "em_andamento")


def regua(p: Processo) -> list[dict[str, Any]]:
    out = []
    for t in pack.TRILHAS:
        tr = p.trilhas.get(t.chave)
        if tr is None:
            continue
        est = _estado_regua(p, t.chave, tr.estado)
        out.append({"trilha": t.chave, "rotulo": catalog.rotulo_trilha(t.chave), "estado": est,
                    "subetapa": None if est == "nao_iniciada" else {"codigo": tr.estado, "rotulo": catalog.humanizar(tr.estado)}})
    return out


def status_do(p: Processo) -> Optional[dict[str, str]]:
    """rev8: the row's status. A running sale takes the code of the stage it SHOWS (`etapa_exibida`: its main stage, unless a person moved the card)."""
    return catalog.status_do(p.estado, etapa_exibida(p)["trilha"] if p.estado == "em_andamento" else None)


def etapa_manual(p: Processo, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str]) -> Optional[dict[str, Any]]:
    """STAFF ONLY. The manual position in force: where the card was put, where it came from, where the work really is, who and why. None when none."""
    m = p.etapa_manual
    if m is None or etapa_exibida(p).get("manual") is not True:
        return None
    real = etapa_principal(p)
    return {"etapa": m["para"], "rotulo": catalog.rotulo_trilha(m["para"]), "de": {"codigo": m["de"], "rotulo": catalog.rotulo_trilha(m["de"])},
            "derivada": {"trilha": real["trilha"], "rotulo": real["rotulo"]}, "motivo": textos.get(m.get("motivo_texto_id") or "") or None,
            "por": _pessoa(nomes, m.get("por")), "em": m["em"]}


def progresso(p: Processo, *, leigo: bool = False) -> Optional[dict[str, Any]]:
    """rev8: how far the sale got: `{feitas, total, etapas:[{trilha, rotulo, estado}]}` over the tracks the accepted terms opened (`null` before
    the acceptance). `estado` is the ruler's: nao_iniciada | em_andamento | concluida. The corretor reads the plain labels."""
    etapas = [{"trilha": r["trilha"], "rotulo": catalog.rotulo_leigo_trilha(r["trilha"]) if leigo else r["rotulo"], "estado": r["estado"]} for r in regua(p)]
    if not etapas:
        return None
    return {"feitas": sum(1 for e in etapas if e["estado"] == "concluida"), "total": len(etapas), "etapas": etapas}


def _acoes_permitidas(p: Processo, chave: str, caller: Caller) -> list[str]:
    t = pack.trilha(chave)
    tr = p.trilhas[chave]
    fts = [f for f in fatos(p) if f in {g for e in t.machine.edges for g in e.guards}]
    acoes = [ev for ev in t.machine.legal_events(tr.estado)
             if t.machine.decide(tr.estado, ev, grants=caller.grants_do_dominio(), facts=fts).code in (Code.OK, Code.GUARD_FAILED)]
    return acoes + ["campos_da_trilha_atualizados", "proxima_acao_definida", "subetapa_corrigida"]


def _bloqueios(p: Processo, chave: str) -> list[dict[str, Any]]:
    t = pack.trilha(chave)
    tr = p.trilhas[chave]
    fts = [f for f in fatos(p) if f in {g for e in t.machine.edges for g in e.guards}]
    out = []
    for ev in t.machine.legal_events(tr.estado):
        d = t.machine.decide(tr.estado, ev, grants={pack.GRANT_AVALIAR_PROPOSTA, pack.GRANT_APROVAR_MINUTA}, facts=fts)
        if d.code == Code.GUARD_FAILED:
            out.append({"guarda": d.failed_guard, "evento": ev, "rotulo": rotulos.rotulo_evento(ev), "faltando": [rotulos.FALTA.get(d.failed_guard or "", d.failed_guard)]})
    return out


def _campos_legiveis(tr_campos: Mapping[str, Any], defs: Iterable[pack.CampoDef], textos: Mapping[str, str]) -> dict[str, Any]:
    tipos = {c.nome: c.tipo for c in defs}
    return {k: (textos.get(v, v) if tipos.get(k) == "referencia" and isinstance(v, str) else v) for k, v in tr_campos.items()}


_MOTIVO_DO_DESFECHO = {"recusada": "Motivo da recusa", "desistida": "Motivo da desistência", "cancelado": "Motivo do cancelamento"}


def _desfecho(p: Processo, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str]) -> Optional[dict[str, Any]]:
    """rev7 L6: how a closed case ended, in words the screen can show as they are (refused / gave up / outbid / cancelled / closed are
    five different sentences; `cancelamento` above stays for the old readers). `motivo_rotulo` is null when no reason is asked (outbid, closed)."""
    if not p.terminal:
        return None
    fim = p.cancelamento or p.encerramento or {}
    texto = textos.get(fim.get("motivo_texto_id") or "") or None
    return {"codigo": p.estado, "rotulo": rotulos.rotulo_estado(p.estado), "frase": rotulos.frase_agora(p.estado),
            "motivo_rotulo": _MOTIVO_DO_DESFECHO.get(p.estado or "") if texto else None, "motivo": texto,
            "em": fim.get("em"), "por": _pessoa(nomes, fim.get("por")) if fim.get("por") else None}


#: The notice of the property's ad still owed, as the staff screen shows it (the WhatsApp notice says the same, plus the link).
_AVISO_DO_ANUNCIO = {"retirar": "Tirar o imóvel {codigo} do anúncio (Vista: site e portais).",
                     "reativar": "Negociação caiu — reativar o imóvel {codigo} no anúncio?"}


def anuncio(p: Processo) -> Optional[dict[str, Any]]:
    """Staff only: the ad action owed (`retirar` | `reativar`), its sentence and the "Feito" command; null when nothing is owed."""
    if not p.anuncio_pendente:
        return None
    return {"acao": p.anuncio_pendente, "texto": _AVISO_DO_ANUNCIO[p.anuncio_pendente].format(codigo=p.imovel_codigo or "-"),
            "comando": {"retirar": pack.ANUNCIO_RETIRADO, "reativar": pack.ANUNCIO_REATIVADO}[p.anuncio_pendente], "fora": p.anuncio_fora}


def ficha(p: Processo, *, caller: Caller, hoje: date, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str],
          imovel: Optional[Mapping[str, Any]], concorrentes: list[dict[str, Any]], nao_vistos: int, nao_vistos_participantes: int = 0) -> dict[str, Any]:
    ep = etapa_principal(p)
    trilhas: dict[str, Any] = {}
    for chave, tr in p.trilhas.items():
        defs = pack.trilha(chave).campos
        trilhas[chave] = {
            "estado": _estado_regua(p, chave, tr.estado),
            "subetapa": {"codigo": tr.estado, "rotulo": catalog.humanizar(tr.estado)},
            "campos": _campos_legiveis(tr.campos, defs, textos),
            "proxima_acao": None if p.terminal else _proxima(tr.proxima_acao, nomes, textos, hoje, quem=responsavel_atual(p) if p.fase == "em_andamento" else _SEM),
            "prazo_situacao": "sem_prazo" if p.terminal else prazo_situacao(tr.proxima_acao, hoje),
            "bloqueios": _bloqueios(p, chave),
            "acoes_permitidas": _acoes_permitidas(p, chave, caller),
            "flags": ["itbi_vencido"] if _itbi_vencido(tr, hoje) else [],
        }
    ult = p.rodadas[-1] if p.rodadas else None
    motivo = textos.get((p.cancelamento or {}).get("motivo_texto_id") or "")
    return {
        "processo_id": p.id, "versao": p.versao, "versao_minuta": None, "fase": p.fase, "estado": p.estado, "modalidade": p.modalidade,
        "arquivado": p.arquivado, "desfecho": _desfecho(p, nomes, textos), "status": status_do(p), "progresso": progresso(p),
        "cancelamento": ({"motivo": motivo, "em": p.cancelamento["em"], "por": _pessoa(nomes, p.cancelamento["por"])} if p.cancelamento else None),
        "imovel": {"codigo": p.imovel_codigo, "titulo": _titulo_do_imovel(p, imovel), "valor_tabela_centavos": (imovel or {}).get("valor_tabela_centavos")},
        "comprador": {"nome": textos.get(p.comprador_texto_id or "")}, "vendedor": None,
        "corretor": _pessoa(nomes, p.corretor_user_id), "valor_proposto_centavos": p.valor_proposto_centavos,
        "escrevente": escrevente_visto(p, textos), "corretor_parceiro": textos.get(p.corretor_parceiro_texto_id or ""),
        "etapa_principal": ep, "etapa_manual": etapa_manual(p, nomes, textos), "regua": regua(p), "trilhas": trilhas, "documentos_por_etapa": documentos_etapas.checklist(p, hoje=hoje),
        "proposta": {"rodada_atual": ult.n if ult else None, "ultima": _rodada(ult, nomes, textos) if ult else None,
                     "rodadas": [_rodada(r, nomes, textos) for r in p.rodadas],
                     "composicao_aceita": (_com_banco_texto(p.composicao_final, p.banco_texto_id_final, textos) if p.composicao_final else None), "forma": p.forma, "validade": ult.validade if ult else None,
                     "proxima_acao": _proxima(p.proxima_acao_proposta, nomes, textos, hoje) if p.fase == "proposta" else None},
        "concorrentes": concorrentes, "participantes_total": sum(1 for x in p.participantes.values() if x.active), "nao_vistos": nao_vistos,
        "anuncio": anuncio(p),
        "pode": {"aprovar_minuta": caller.pode_aprovar_minuta, "exportar_pasta": caller.is_staff and p.fase == "encerrado",
                 "conceder_acesso": caller.is_staff, "encerrar": caller.is_staff and p.fase == "em_andamento",
                 "reabrir": caller.is_dono and p.terminal and not p.arquivado, "arquivar": caller.is_dono and not p.arquivado, "desarquivar": caller.is_dono and p.arquivado, "ver_financeiro": caller.is_dono,
                 "definir_responsavel_prazo": caller.is_staff and not p.terminal, "mover_etapa": caller.is_staff and p.estado == "em_andamento" and not p.arquivado,
                 "definir_escrevente": (caller.is_staff or p.eh_participante(caller.user_id)) and not p.terminal and not p.arquivado and (p.modalidade or p.forma) == "a_vista",
                 "vincular_imovel": (caller.is_staff or p.eh_participante(caller.user_id)) and not p.terminal and not p.arquivado and not p.imovel_codigo},
    }


def escrevente_visto(p: Processo, textos: Mapping[str, str]) -> Optional[dict[str, Any]]:
    """`{codigo, rotulo, nome}` of the clerk of a cash sale (`nome` = the typed name for `outro`), or None."""
    e = p.escrevente
    if not e:
        return None
    nome = textos.get(e.get("nome_texto_id") or "") if e["codigo"] == "outro" else None
    return {"codigo": e["codigo"], "rotulo": rotulos.rotulo_opcao(e["codigo"]), "nome": nome}


def _itbi_vencido(tr: Any, hoje: date) -> bool:
    prazo = tr.campos.get("itbi_prazo_legal")
    return bool(prazo and not tr.itbi_pago and date.fromisoformat(prazo) < hoje)


# --------------------------------------------------------------------------- corretor-facing (allow-list)


def _previsao(valor: str, hoje: date) -> bool:
    return date.fromisoformat(valor) > hoje


def _datas_do_processo(p: Processo, hoje: date) -> list[dict[str, Any]]:
    out = []
    for chave, tr in p.trilhas.items():
        tipos = {c.nome: c.tipo for c in pack.trilha(chave).campos}
        for nome, valor in sorted(tr.campos.items()):
            if tipos.get(nome) == "data" and isinstance(valor, str):
                out.append({"trilha": chave, "rotulo": catalog.humanizar(nome), "data": valor, "previsao": _previsao(valor, hoje)})
    return out


def _texto_publico_do_evento(e: Any, textos: Mapping[str, str], coment: Mapping[str, str]) -> str:
    if e.tipo == "comentario_publicado":
        return coment.get(e.data.get("comentario_id") or "", "")
    if e.data.get("texto_publico_id"):
        return textos.get(e.data["texto_publico_id"], "")
    chave = e.data.get("trilha")
    if chave and "para" in e.data:
        return f"{catalog.rotulo_leigo_trilha(chave)}: {catalog.subetapa_leiga(e.data['para'])}"
    if e.tipo == "proposta_registrada":
        return "Proposta registrada."
    if "para" in e.data:
        return {"em_andamento": "Proposta aceita. O processo está em andamento.", "recusada": "Proposta recusada.",
                "desistida": "Desistência registrada.", "preterida": "Outra proposta foi aceita para este imóvel.",
                "encerrado": "Processo encerrado.", "cancelado": "Processo cancelado.",
                "devolvida_ao_corretor": "Proposta devolvida para ajuste."}.get(e.data["para"], catalog.humanizar(e.data["para"]) + ".")
    return catalog.humanizar(e.tipo) + "."


def _banco(composicao: Optional[Mapping[str, Any]], texto_id: Optional[str], textos: Mapping[str, str]) -> dict[str, Any]:
    """rev8: the financing bank of an offer, only when it is financed (`banco` set): `{banco}` plus `banco_texto` when it is `outro` and was typed.
    Cash: `{}` (the keys are ABSENT, not null)."""
    banco = (composicao or {}).get("banco")
    if not banco:
        return {}
    out: dict[str, Any] = {"banco": banco}
    if banco == "outro" and texto_id and textos.get(texto_id):
        out["banco_texto"] = textos[texto_id]
    return out


def status(p: Processo, *, caller: Caller, hoje: date, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str],
           comentarios: Mapping[str, str], imovel: Optional[Mapping[str, Any]], nao_vistos: int) -> dict[str, Any]:
    ep = etapa_principal(p)
    passos = [{"trilha": "proposta", "rotulo_leigo": catalog.rotulo_leigo_trilha("proposta"),
               "estado": "concluida" if p.fase != "proposta" and p.estado not in ("recusada", "desistida", "preterida") else "em_andamento",
               "subetapa_didatica": catalog.subetapa_leiga(p.estado) if p.fase == "proposta" else None,
               "explicacao": catalog.explicacao_trilha("proposta")}]
    for chave, tr in p.trilhas.items():
        est = _estado_regua(p, chave, tr.estado)
        passos.append({"trilha": chave, "rotulo_leigo": catalog.rotulo_leigo_trilha(chave), "estado": est,
                       "subetapa_didatica": None if est == "nao_iniciada" else catalog.subetapa_leiga(tr.estado),
                       "explicacao": catalog.explicacao_trilha(chave)})
    proximos = []
    for chave, tr in p.trilhas.items():
        if tr.proxima_acao and _estado_regua(p, chave, tr.estado) != "concluida":
            resp = tr.proxima_acao.get("responsavel_user_id")
            proximos.append({"texto_publico": f"{catalog.rotulo_leigo_trilha(chave)}: em andamento.",
                             "responsavel_rotulo": "Você" if resp == caller.user_id else "Equipe", "prazo": tr.proxima_acao.get("prazo"),
                             "prazo_rotulo": "previsão"})
    datas = _datas_do_processo(p, hoje)
    futuras = sorted(d["data"] for d in datas if d["previsao"])
    publicos = set(eventos_publicos())
    linha = [{"seq": e.seq, "quando": e.em, "quem": {"nome": _nome(nomes, e.ator_id) or "Equipe", "papel": (nomes.get(str(e.ator_id)) or {}).get("papel")},
              "texto_publico": _texto_publico_do_evento(e, textos, comentarios)}
             for e in reversed(p.eventos)
             if e.tipo in publicos]
    comp = p.composicao_final or (p.rodadas[-1].composicao if p.rodadas else None)
    return {
        "processo_id": p.id, "versao": p.versao, "arquivado": p.arquivado, "imovel": {"codigo": p.imovel_codigo, "titulo": _titulo_do_imovel(p, imovel)},
        "etapa_didatica": {"rotulo": catalog.rotulo_leigo_trilha(ep["trilha"]) if ep["trilha"] in catalog.TRILHA_ROTULOS or ep["trilha"] == "proposta" else ep["rotulo"],
                           "explicacao": catalog.explicacao_trilha(ep["trilha"]) or ""},
        "passos": passos, "proximos_passos": proximos,
        "o_que_falta": [f"{catalog.rotulo_leigo_trilha(c)}: {catalog.subetapa_leiga(t.estado)}" for c, t in p.trilhas.items()
                        if _estado_regua(p, c, t.estado) != "concluida"],
        "previsao": {"texto": "previsão", "data": futuras[0] if futuras else None},
        # D35: his own process' values and dates (the commission itself is owner-only and never here)
        "valores": ({"valor_proposto_centavos": comp.get("valor_proposto_centavos"), "composicao": comp,
                     **_banco(comp, p.banco_texto_id_final or (p.rodadas[-1].banco_texto_id if p.rodadas else None), textos)} if comp else None),
        "propostas": [{"rodada_n": r.n, "lado": r.lado, "criado_em": r.criado_em, "resposta": r.resposta,
                       "valor_proposto_centavos": r.composicao.get("valor_proposto_centavos"),
                       "valor_centavos": r.composicao.get("valor_proposto_centavos"), "composicao": r.composicao,
                       **_banco(r.composicao, r.banco_texto_id, textos)}
                      for r in p.rodadas],
        "datas": datas, "linha_do_tempo": linha, "nao_vistos": nao_vistos,
    }


def item_staff(p: Processo, *, hoje: date, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str], imovel: Optional[Mapping[str, Any]],
               nao_vistos: int) -> dict[str, Any]:
    urg = proxima_acao_mais_urgente(p)
    com_quem = responsavel_atual(p)
    proxima = _proxima(urg[1], nomes, textos, hoje, quem=com_quem if p.fase == "em_andamento" else _SEM) if urg else None
    if proxima is not None:
        proxima["trilha"] = urg[0]  # type: ignore[index]
    pior = "sem_prazo"
    ordem = {"atrasado": 0, "vence_hoje": 1, "no_prazo": 2, "sem_prazo": 3}
    acoes = [t.proxima_acao for t in p.trilhas.values() if t.proxima_acao] + ([p.proxima_acao_proposta] if p.proxima_acao_proposta and p.fase == "proposta" else [])
    for a in acoes:
        s = prazo_situacao(a, hoje)
        if ordem[s] < ordem[pior]:
            pior = s
    flags = ["itbi_vencido"] if any(_itbi_vencido(t, hoje) for t in p.trilhas.values()) else []
    return {
        "visao": "completa", "processo_id": p.id, "versao": p.versao, "fase": p.fase, "modalidade": p.modalidade,
        "status": status_do(p), "progresso": progresso(p), "valor_proposto_centavos": p.valor_proposto_centavos,
        "imovel": {"codigo": p.imovel_codigo, "titulo": _titulo_do_imovel(p, imovel)},
        "comprador_nome": textos.get(p.comprador_texto_id or ""), "corretor": _pessoa(nomes, p.corretor_user_id),
        "etapa_principal": etapa_principal(p), "movida_a_mao": etapa_exibida(p).get("manual") is True, "regua": regua(p),
        "com_quem": ({"user_id": com_quem, "nome": _nome(nomes, com_quem), "papel": (nomes.get(str(com_quem)) or {}).get("papel")} if com_quem else None),
        "proxima_acao": proxima, "prazo_situacao": pior, "nao_vistos": nao_vistos, "ultima_atividade_em": p.atualizado_em, "flags": flags,
    }


def item_corretor(p: Processo, *, imovel: Optional[Mapping[str, Any]], nao_vistos: int) -> dict[str, Any]:
    """The corretor's list row: an ALLOW-LIST (no comprador, no responsible, no internal next action)."""
    ep = etapa_exibida(p)
    return {
        "visao": "status", "processo_id": p.id, "fase": p.fase, "imovel": {"codigo": p.imovel_codigo, "titulo": _titulo_do_imovel(p, imovel)},
        "status": status_do(p), "progresso": progresso(p, leigo=True), "valor_proposto_centavos": p.valor_proposto_centavos,
        "etapa_didatica": {"rotulo": catalog.rotulo_leigo_trilha(ep["trilha"]) if ep["trilha"] in catalog.TRILHA_ROTULOS or ep["trilha"] == "proposta" else ep["rotulo"]},
        "nao_vistos": nao_vistos, "atualizado_em": p.atualizado_em,
    }


# --------------------------------------------------------------------------- histórico / propostas / comentários


def _titulo(e: Any) -> str:
    return rotulos.titulo_do_historico(e.tipo)


def historico(p: Processo, *, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str], trilha: Optional[str] = None) -> list[dict[str, Any]]:
    """Auditoria (D37): who did what and when, with before/after. Newest first. Text bodies are NOT here except the motivo."""
    out = []
    for e in reversed(p.eventos):
        d = e.data
        t = d.get("trilha") or d.get("trilha_ref")
        if trilha is not None and t != trilha:
            continue
        sistema = e.ator_kind != "user"
        ator: dict[str, Any] = ({"sistema": str((e.data.get("politica") or "sistema"))} if sistema
                                else {"user_id": e.ator_id, "nome": _nome(nomes, e.ator_id), "papel": (nomes.get(str(e.ator_id)) or {}).get("papel")})
        titulo = "Financeiro atualizado" if e.tipo == "financeiro_atualizado" else _titulo(e)
        out.append({"seq": e.seq, "quando": e.em, "ator": ator, "evento": e.tipo, "trilha": t, "titulo": titulo,
                    "antes": catalog.rotulo_trilha(d["de_etapa"]) if d.get("de_etapa") else (rotulos.rotulo_estado(d["de"]) if d.get("de") else None),
                    "depois": catalog.rotulo_trilha(d["para_etapa"]) if d.get("para_etapa") else (rotulos.rotulo_estado(d["para"]) if d.get("para") else None),
                    "motivo": textos.get(d.get("motivo_texto_id") or "") or None, "correlation_id": None})
    return out


def propostas(p: Processo, nomes: Mapping[str, Mapping[str, Any]], textos: Mapping[str, str] = {}) -> list[dict[str, Any]]:   # noqa: B006
    return [_rodada(r, nomes, textos) for r in p.rodadas]       # ascending by rodada_n; the last one is the current


def participantes(p: Processo, nomes: Mapping[str, Mapping[str, Any]], equipe: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = [{"user_id": x.user_id, "nome": _nome(nomes, x.user_id), "papel": "corretor", "registrou_proposta": x.user_id == p.corretor_user_id,
            "desde": x.concedido_em, "ativo": x.active, "implicito": False} for x in p.participantes.values()]
    out += [{"user_id": m["user_id"], "nome": m.get("nome"), "papel": m["papel"], "registrou_proposta": False, "desde": None, "ativo": True, "implicito": True}
            for m in equipe if m["papel"] in ("dono", "admin")]
    return out
