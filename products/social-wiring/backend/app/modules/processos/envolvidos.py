"""Everyone who takes part in a sale, and in which role (owner decisions 2026-12-16).

A negotiation links the buyer(s) and the seller(s) -- each a PERSON (`clientes`) or an EMPRESA (`empresas`) of the org -- plus the people who
take part in the decision or in the contract: the spouse of a party, a party's procurador, an anuente, an interveniente, the legal
representative of a company party. Every link is a FACT of THIS sale (the `processo_venda` stream), ids and enums only:

- `parte_vinculada_ao_lead{lado, cliente_id}` / `vinculo_da_parte_corrigido{lado, cliente_id, novo_cliente_id|null}`: a PERSON on a side (the
  first shape, 2026-12-16; still the only way to put a person on a side, so a sale recorded before this module reads the same);
- `conjuge_vinculado{conjuge_de, cliente_id, regime_de_bens?, data_casamento?}` / `vinculo_do_conjuge_corrigido{conjuge_de, cliente_id,
  novo_cliente_id|null, regime_de_bens?, data_casamento?}`: the spouse of a person of a side IN THIS SALE. The same person may be married to X
  in sale Z and to Y in sale W: both are facts of their own sale, nothing is copied from one sale to another (a spouse recorded elsewhere is
  only SUGGESTED, `sugestoes_de_conjuge`);
- `participante_vinculado{papel, tipo, id, de_tipo?, de_id?, lado?}` / `vinculo_do_participante_corrigido{..., novo_id|null}`: an EMPRESA on a
  side (`papel` comprador|vendedor), a procurador (of a party), the representante legal (of an EMPRESA party), an anuente, an interveniente.

ONE fold (`aplicar`) keeps them all in `Processo.envolvidos`; `partes_por_lado` is the old `{lado: [person...]}` view of it. Taking a party off
(or swapping it) takes off what hangs on it (its spouse, procurador, representantes): they were facts about THAT party in this sale.

The SQL twin of the projection (`processo_envolvidos_apply`, migration 434) is `aplicar_projecao` below; `test_envolvidos_projecao` feeds both
the same events. The qualification of the parties -- spouse, procurador, anuente, representante -- is collected in the sale track `documentos`
(the owner's "qualificação": after the accepted proposal, before the contract; decision D-sw-participantes-conjuges-empresas-003).
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping, MutableMapping, Optional, Sequence

LADOS = ("comprador", "vendedor")
PAPEIS = ("comprador", "vendedor", "conjuge", "procurador", "anuente", "interveniente", "representante_legal")
#: roles a `participante_vinculado` names (a PERSON on a side is `parte_vinculada_ao_lead`; a spouse is `conjuge_vinculado`)
PAPEIS_DO_PARTICIPANTE = ("comprador", "vendedor", "procurador", "anuente", "interveniente", "representante_legal")
TIPOS = ("pessoa", "empresa")
#: the trilha where the parties are qualified (spouse, procurador, anuente, representante): the owner's "qualificação"
TRILHA_QUALIFICACAO = "documentos"

PARTE_VINCULADA, PARTE_CORRIGIDA = "parte_vinculada_ao_lead", "vinculo_da_parte_corrigido"
CONJUGE_VINCULADO, CONJUGE_CORRIGIDO = "conjuge_vinculado", "vinculo_do_conjuge_corrigido"
PARTICIPANTE_VINCULADO, PARTICIPANTE_CORRIGIDO = "participante_vinculado", "vinculo_do_participante_corrigido"
EVENTOS_DO_CONJUGE = (CONJUGE_VINCULADO, CONJUGE_CORRIGIDO)
EVENTOS_DO_PARTICIPANTE = (PARTICIPANTE_VINCULADO, PARTICIPANTE_CORRIGIDO)
EVENTOS = (PARTE_VINCULADA, PARTE_CORRIGIDA, *EVENTOS_DO_CONJUGE, *EVENTOS_DO_PARTICIPANTE)

#: the estados civis whose spouse is part of the instrument (CC art. 1.647): ONE set with the card's contract completeness rule
#: (`card_hub.documento_checklist_service._ESTADOS_QUE_EXIGEM_CONJUGE`), never a second literal.
def estados_que_exigem_conjuge() -> frozenset[str]:
    from app.modules.card_hub.documento_checklist_service import _ESTADOS_QUE_EXIGEM_CONJUGE

    return frozenset(_ESTADOS_QUE_EXIGEM_CONJUGE)


def estado_civil(valor: Optional[str]) -> Optional[str]:
    """The canonical token of a stored estado civil (legacy spellings mapped), None when unknown: the card's own reader."""
    from app.modules.card_hub.documento_checklist_service import _estado_civil_normalizado

    return _estado_civil_normalizado(valor)


# --------------------------------------------------------------------------- the fold


def _linha(papel: str, tipo: str, id_: str, *, de_tipo: Optional[str] = None, de_id: Optional[str] = None, lado: Optional[str] = None,
           em: Any = None, por: Optional[str] = None, **extra: Any) -> dict[str, Any]:
    return {"papel": papel, "tipo": tipo, "id": str(id_), "de_tipo": de_tipo, "de_id": str(de_id) if de_id else None, "lado": lado,
            "regime_de_bens": extra.get("regime_de_bens"), "data_casamento": extra.get("data_casamento"), "lead_id": extra.get("lead_id"),
            "como": extra.get("como"), "em": em, "por": por}


def _lado_de(envolvidos: Sequence[Mapping[str, Any]], tipo: Optional[str], id_: Optional[str]) -> Optional[str]:
    return next((e["lado"] for e in envolvidos if e["papel"] in LADOS and e["tipo"] == tipo and e["id"] == id_), None)


def _tirar(envolvidos: list[dict[str, Any]], alvo: Mapping[str, Any]) -> Optional[int]:
    """Take `alvo` off and, when it was a party of a side, everything that hangs on it. The position it held (to put its replacement there)."""
    pos = next((i for i, e in enumerate(envolvidos) if all(e.get(k) == alvo.get(k) for k in ("papel", "tipo", "id", "de_id"))), None)
    if pos is None:
        return None
    removido = envolvidos.pop(pos)
    if removido["papel"] in LADOS:
        envolvidos[:] = [e for e in envolvidos if not (e["de_tipo"] == removido["tipo"] and e["de_id"] == removido["id"])]
        pos = min(pos, len(envolvidos))
    return pos


def aplicar(envolvidos: list[dict[str, Any]], t: str, d: Mapping[str, Any], em: Any, por: Optional[str]) -> bool:
    """Fold ONE event into `envolvidos` (in place). True when it was one of this module's events."""
    if t not in EVENTOS:
        return False
    extra = {"lead_id": d.get("lead_id"), "como": d.get("como")}
    if t in (PARTE_VINCULADA, PARTE_CORRIGIDA):
        lado = d["lado"]
        pos = len(envolvidos)
        if t == PARTE_CORRIGIDA:
            pos = _tirar(envolvidos, {"papel": lado, "tipo": "pessoa", "id": str(d["cliente_id"]), "de_id": None})
            pos = len(envolvidos) if pos is None else pos
        novo = d.get("novo_cliente_id") if t == PARTE_CORRIGIDA else d["cliente_id"]
        if novo:
            envolvidos.insert(pos if t == PARTE_CORRIGIDA else len(envolvidos), _linha(lado, "pessoa", novo, lado=lado, em=em, por=por, **extra))
        return True
    if t in EVENTOS_DO_CONJUGE:
        de = str(d["conjuge_de"])
        extra.update(regime_de_bens=d.get("regime_de_bens"), data_casamento=d.get("data_casamento"))
        if t == CONJUGE_CORRIGIDO:
            _tirar(envolvidos, {"papel": "conjuge", "tipo": "pessoa", "id": str(d["cliente_id"]), "de_id": de})
        novo = d.get("novo_cliente_id") if t == CONJUGE_CORRIGIDO else d["cliente_id"]
        if novo:
            envolvidos.append(_linha("conjuge", "pessoa", novo, de_tipo="pessoa", de_id=de, lado=_lado_de(envolvidos, "pessoa", de), em=em, por=por,
                                     **extra))
        return True
    papel, tipo = d["papel"], d["tipo"]
    de_tipo, de_id = d.get("de_tipo"), (str(d["de_id"]) if d.get("de_id") else None)
    lado = papel if papel in LADOS else (_lado_de(envolvidos, de_tipo, de_id) if de_id else d.get("lado"))
    pos = len(envolvidos)
    if t == PARTICIPANTE_CORRIGIDO:
        achado = _tirar(envolvidos, {"papel": papel, "tipo": tipo, "id": str(d["id"]), "de_id": de_id})
        pos = len(envolvidos) if achado is None else achado
    novo = d.get("novo_id") if t == PARTICIPANTE_CORRIGIDO else d["id"]
    if novo:
        envolvidos.insert(pos, _linha(papel, tipo, novo, de_tipo=de_tipo, de_id=de_id, lado=lado, em=em, por=por, **extra))
    return True


def partes_por_lado(envolvidos: Iterable[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """`{lado: [{cliente_id, lead_id, como, em, por}]}`: the PEOPLE on each side (the shape `Processo.partes_leads` always had)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for e in envolvidos:
        if e["papel"] in LADOS and e["tipo"] == "pessoa":
            out.setdefault(e["papel"], []).append({"cliente_id": e["id"], "lead_id": e.get("lead_id"), "como": e.get("como"), "em": e.get("em"),
                                                   "por": e.get("por")})
    return out


def conjuge_de(envolvidos: Iterable[Mapping[str, Any]], cliente_id: str) -> Optional[Mapping[str, Any]]:
    """The spouse link of `cliente_id` IN THIS SALE (None when none was recorded)."""
    return next((e for e in envolvidos if e["papel"] == "conjuge" and e["de_id"] == str(cliente_id)), None)


def ids(envolvidos: Iterable[Mapping[str, Any]], tipo: str) -> list[str]:
    """Every id of `tipo` the sale names (parties, spouses, procuradores, representantes; and whom they are of), in order, once."""
    out: list[str] = []
    for e in envolvidos:
        for t, i in ((e["tipo"], e["id"]), (e["de_tipo"], e["de_id"])):
            if t == tipo and i and i not in out:
                out.append(i)
    return out


# --------------------------------------------------------------------------- decide (pure: the service read the person / company into ctx)


def _erros():
    from .errors import conflict, invalid

    return conflict, invalid


def _exige_encontrado(achado: Any, id_: str, tipo: str) -> None:
    conflict, invalid = _erros()
    if tipo == "pessoa":
        if achado is None or str(achado.cliente_id) != id_:            # unknown and "of another org" are the same answer
            raise invalid("lead_nao_encontrado")
        if achado.unificado_para:
            raise invalid("lead_unificado", unificado_para=achado.unificado_para)
    elif achado is None or str(achado.empresa_id) != id_:
        raise invalid("empresa_nao_encontrada")


def decidir_conjuge(evento: str, body: Mapping[str, Any], envolvidos: Sequence[Mapping[str, Any]], pessoa: Any) -> tuple[str, dict[str, Any]]:
    """The spouse of a person of a side, in this sale: link one, swap one, change the regime / date, or (no new person) take the link off."""
    conflict, invalid = _erros()
    de = str(body["conjuge_de"])
    principal = next((e for e in envolvidos if e["papel"] in LADOS and e["tipo"] == "pessoa" and e["id"] == de), None)
    if principal is None:
        raise invalid("conjuge_de_fora_da_venda")
    atual = conjuge_de(envolvidos, de)
    if evento == CONJUGE_VINCULADO:
        if body.get("novo_cliente_id"):
            raise invalid("campo_invalido", chave="novo_cliente_id")
        if atual is not None:
            raise conflict("conjuge_ja_vinculado")
        anterior, novo = None, str(body["cliente_id"])
    else:
        if atual is None or atual["id"] != str(body["cliente_id"]):
            raise conflict("conjuge_sem_vinculo")
        anterior, novo = atual["id"], (str(body["novo_cliente_id"]) if body.get("novo_cliente_id") else None)
    regime, data = body.get("regime_de_bens"), (str(body["data_casamento"]) if body.get("data_casamento") else None)
    if novo is not None:
        if novo == de:
            raise invalid("conjuge_e_a_propria_pessoa")
        _exige_encontrado(pessoa, novo, "pessoa")
        outro_lado = next((e["lado"] for e in envolvidos if e["papel"] in LADOS and e["tipo"] == "pessoa" and e["id"] == novo), None)
        if outro_lado is not None and outro_lado != principal["lado"]:
            raise conflict("parte_ja_vinculada", lado=outro_lado)
        if any(e["papel"] == "conjuge" and e["id"] == novo and e["de_id"] != de for e in envolvidos) or \
                (conjuge_de(envolvidos, novo) is not None and conjuge_de(envolvidos, novo)["id"] != de):
            raise conflict("conjuge_de_outra_parte")
        if anterior == novo and atual is not None and (atual.get("regime_de_bens"), atual.get("data_casamento")) == (regime, data):
            raise conflict("conjuge_ja_vinculado")
    if evento == CONJUGE_VINCULADO:
        return evento, {"conjuge_de": de, "cliente_id": novo, "regime_de_bens": regime, "data_casamento": data, "como": "escolha_da_equipe"}
    return evento, {"conjuge_de": de, "cliente_id": anterior, "novo_cliente_id": novo, "regime_de_bens": regime if novo else None,
                    "data_casamento": data if novo else None, "como": "escolha_da_equipe"}


def decidir_participante(evento: str, body: Mapping[str, Any], envolvidos: Sequence[Mapping[str, Any]], achado: Any, *,
                         max_por_lado: int) -> tuple[str, dict[str, Any]]:
    """An EMPRESA on a side, a procurador (of a party), the representante legal (of an EMPRESA party), an anuente, an interveniente."""
    conflict, invalid = _erros()
    papel, tipo = str(body["papel"]), str(body["tipo"])
    de_tipo, de_id = body.get("de_tipo"), (str(body["de_id"]) if body.get("de_id") else None)
    if papel in LADOS:
        if tipo != "empresa":
            raise invalid("pessoa_na_parte_usa_parte_vinculada")       # a person on a side is `parte_vinculada_ao_lead`
        if de_id or de_tipo:
            raise invalid("campo_invalido", chave="de_id")
    elif papel in ("procurador", "representante_legal"):
        if tipo != "pessoa":
            raise invalid("campo_invalido", chave="tipo")
        if not de_id or de_tipo not in TIPOS:
            raise invalid("participante_sem_principal")
        if papel == "representante_legal" and de_tipo != "empresa":
            raise invalid("representante_so_de_empresa")
        if not any(e["papel"] in LADOS and e["tipo"] == de_tipo and e["id"] == de_id for e in envolvidos):
            raise invalid("principal_fora_da_venda")
    elif de_id or de_tipo:                                              # anuente / interveniente take part on their own
        raise invalid("campo_invalido", chave="de_id")
    if body.get("lado") is not None and papel not in ("anuente", "interveniente"):
        raise invalid("campo_invalido", chave="lado")
    chave = {"papel": papel, "tipo": tipo, "de_id": de_id}
    mesmo = [e for e in envolvidos if all(e.get(k) == v for k, v in chave.items())]
    if evento == PARTICIPANTE_VINCULADO:
        if body.get("novo_id"):
            raise invalid("campo_invalido", chave="novo_id")
        anterior, novo = None, str(body["id"])
    else:
        if not any(e["id"] == str(body["id"]) for e in mesmo):
            raise conflict("participante_sem_vinculo")
        anterior, novo = str(body["id"]), (str(body["novo_id"]) if body.get("novo_id") else None)
    if novo is not None:
        _exige_encontrado(achado, novo, tipo)
        if any(e["id"] == novo for e in mesmo):
            raise conflict("participante_ja_vinculado")
        if papel in LADOS:
            ligado = next((e["lado"] for e in envolvidos if e["papel"] in LADOS and e["tipo"] == tipo and e["id"] == novo), None)
            if ligado is not None:
                raise conflict("parte_ja_vinculada", lado=ligado)
            if anterior is None and sum(1 for e in envolvidos if e["papel"] == papel) >= max_por_lado:
                raise invalid("partes_demais", maximo=max_por_lado)
        if de_id is not None and novo == de_id:
            raise invalid("participante_e_o_principal")
    data = {"papel": papel, "tipo": tipo, "id": novo if evento == PARTICIPANTE_VINCULADO else anterior, "de_tipo": de_tipo, "de_id": de_id,
            "lado": body.get("lado"), "como": "escolha_da_equipe"}
    if evento == PARTICIPANTE_CORRIGIDO:
        data["novo_id"] = novo
    return evento, data


# --------------------------------------------------------------------------- reads


def arvore(envolvidos: Sequence[Mapping[str, Any]], pessoas: Mapping[str, Any], empresas: Mapping[str, Any],
           quem: Mapping[str, Any]) -> dict[str, Any]:
    """The participant tree: `{lados: {lado: [parte {tipo, id, ..., conjuge, procuradores, representantes}]}, outros: [anuente/interveniente]}`.
    `pessoas` / `empresas` are the masked public shapes by id (a person no longer found reads `encontrado: false`)."""
    def no(e: Mapping[str, Any]) -> dict[str, Any]:
        base = (pessoas.get(e["id"]) if e["tipo"] == "pessoa" else empresas.get(e["id"])) or {}
        return {**base, "tipo": e["tipo"], "id": e["id"], "papel": e["papel"], "encontrado": bool(base), "lado": e.get("lado"),
                "regime_de_bens": e.get("regime_de_bens"), "data_casamento": e.get("data_casamento"), "em": e.get("em"),
                "por": (quem.get(e.get("por")) or {}).get("nome") if e.get("por") else None}

    def de(e: Mapping[str, Any], papel: str) -> list[dict[str, Any]]:
        return [no(x) for x in envolvidos if x["papel"] == papel and x["de_tipo"] == e["tipo"] and x["de_id"] == e["id"]]

    lados = {lado: [{**no(e), "conjuge": (de(e, "conjuge") or [None])[0], "procuradores": de(e, "procurador"),
                     "representantes": de(e, "representante_legal")}
                    for e in envolvidos if e["papel"] == lado] for lado in LADOS}
    return {"lados": lados, "outros": [no(e) for e in envolvidos if e["papel"] in ("anuente", "interveniente")]}


def pendencias_de_qualificacao(envolvidos: Sequence[Mapping[str, Any]], estados_civis: Mapping[str, Optional[str]],
                               nomes: Mapping[str, Optional[str]]) -> list[dict[str, Any]]:
    """WARNINGS of the qualification stage (never a block, like every missing document since a231239b8), per PERSON on a side, in order:
    `estado_civil_desconhecido` (ask it first) or `conjuge_faltando` (married / união estável with no spouse linked in this sale)."""
    exigem = estados_que_exigem_conjuge()
    out: list[dict[str, Any]] = []
    for e in envolvidos:
        if e["papel"] not in LADOS or e["tipo"] != "pessoa":
            continue
        ec = estado_civil(estados_civis.get(e["id"]))
        base = {"cliente_id": e["id"], "nome": nomes.get(e["id"]), "lado": e["papel"], "trilha": TRILHA_QUALIFICACAO}
        if ec is None:
            out.append({**base, "codigo": "estado_civil_desconhecido"})
        elif ec in exigem and conjuge_de(envolvidos, e["id"]) is None:
            out.append({**base, "codigo": "conjuge_faltando", "estado_civil": ec})
    return out


def conjuges_em_outras_vendas(streams: Mapping[str, Sequence[Mapping[str, Any]]], cliente_id: str, *, exceto: Optional[str] = None) -> list[dict[str, Any]]:
    """`[{processo_id, conjuge_id, regime_de_bens, data_casamento}]`: the spouse `cliente_id` had in OTHER sales (`streams`: processo_id ->
    its folded `envolvidos`). Read for the person's history and to SUGGEST a spouse -- never copied into a sale by itself."""
    out = []
    for pid, envs in streams.items():
        if pid == exceto:
            continue
        for e in envs:
            if e["papel"] == "conjuge" and (e["de_id"] == cliente_id or e["id"] == cliente_id):
                out.append({"processo_id": pid, "conjuge_id": e["id"] if e["de_id"] == cliente_id else e["de_id"],
                            "regime_de_bens": e.get("regime_de_bens"), "data_casamento": e.get("data_casamento"), "em": e.get("em")})
    return out


def vendedores_a_registrar(eventos: Sequence[tuple[str, Mapping[str, Any]]], envolvidos_antes: Sequence[Mapping[str, Any]]) -> list[tuple[str, str]]:
    """`[(tipo, id)]`: the sellers a command just put in the sale (a person or a company linked, or swapped in, on the seller side), and --
    when the command attached the imóvel -- every seller the sale already had. The caller registers each as the imóvel's owner (owner
    2026-12-18: the house's owner is linked to the seller's record). Taking a seller off yields nothing: ownership is a fact about the imóvel,
    only an explicit action removes it."""
    out: list[tuple[str, str]] = []

    def por(tipo: str, id_: Any) -> None:
        if id_ and (tipo, str(id_)) not in out:
            out.append((tipo, str(id_)))

    for t, d in eventos:
        if t == "imovel_vinculado":
            for e in envolvidos_antes:
                if e["papel"] == "vendedor":
                    por(e["tipo"], e["id"])
        elif t in (PARTE_VINCULADA, PARTE_CORRIGIDA) and d.get("lado") == "vendedor":
            por("pessoa", d.get("cliente_id") if t == PARTE_VINCULADA else d.get("novo_cliente_id"))
        elif t in EVENTOS_DO_PARTICIPANTE and d.get("papel") == "vendedor":
            por(str(d.get("tipo")), d.get("id") if t == PARTICIPANTE_VINCULADO else d.get("novo_id"))
    return out


def sugestoes_de_vendedor(donos: Sequence[Mapping[str, Any]], envolvidos: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The imóvel's registered owners (`[{tipo, id, origem}]`, oldest first) who are not a party of this sale yet: SUGGESTED as sellers, one
    click to link, never linked by themselves. An owner already on a side (the seller, or the buyer of this sale) is not offered."""
    nas_partes = {(e["tipo"], e["id"]) for e in envolvidos if e["papel"] in LADOS}
    return [{"tipo": d["tipo"], "id": str(d["id"]), "origem": d.get("origem")} for d in donos if (d["tipo"], str(d["id"])) not in nas_partes]


# --------------------------------------------------------------------------- the projection's Python twin (migration 434)


def _chave(sid: str, papel: str, tipo: str, id_: str, de_id: Optional[str]) -> tuple[str, str, str, str, str]:
    return (sid, papel, tipo, id_, de_id or "")


def _proj_tirar(table: MutableMapping[Any, Any], sid: str, papel: str, tipo: str, id_: str, de_id: Optional[str]) -> None:
    if table.pop(_chave(sid, papel, tipo, id_, de_id), None) is not None and papel in LADOS:
        for k in [k for k, r in table.items() if r["processo_id"] == sid and r["de_tipo"] == tipo and r["de_id"] == id_]:
            del table[k]


def _proj_lado(table: Mapping[Any, Any], sid: str, tipo: Optional[str], id_: Optional[str]) -> Optional[str]:
    return next((r["lado"] for r in table.values() if r["processo_id"] == sid and r["papel"] in LADOS and r["tipo"] == tipo
                 and r["envolvido_id"] == id_), None)


def aplicar_projecao(events: Sequence[Any], table: MutableMapping[Any, Any]) -> None:
    """`processo_envolvidos`: one row per (processo, papel, tipo, id, de_id) in force -- who takes part in which sale, to answer "which sales
    is this person / company in" without loading every stream. The SAME rules as `aplicar`, row by row (the SQL twin does exactly this)."""
    for e in events:
        t, d, sid = e.event_type, e.data, str(e.stream_id)
        if t not in EVENTOS:
            continue

        def por(papel: str, tipo: str, id_: str, de_tipo: Optional[str], de_id: Optional[str], lado: Optional[str], **x: Any) -> None:
            table[_chave(sid, papel, tipo, id_, de_id)] = {
                "org_id": e.org_id, "processo_id": sid, "papel": papel, "tipo": tipo, "envolvido_id": id_, "de_tipo": de_tipo, "de_id": de_id,
                "lado": lado, "regime_de_bens": x.get("regime_de_bens"), "data_casamento": x.get("data_casamento"), "desde": e.occurred_at}

        if t in (PARTE_VINCULADA, PARTE_CORRIGIDA):
            if t == PARTE_CORRIGIDA:
                _proj_tirar(table, sid, d["lado"], "pessoa", str(d["cliente_id"]), None)
            novo = d.get("novo_cliente_id") if t == PARTE_CORRIGIDA else d["cliente_id"]
            if novo:
                por(d["lado"], "pessoa", str(novo), None, None, d["lado"])
        elif t in EVENTOS_DO_CONJUGE:
            de = str(d["conjuge_de"])
            if t == CONJUGE_CORRIGIDO:
                _proj_tirar(table, sid, "conjuge", "pessoa", str(d["cliente_id"]), de)
            novo = d.get("novo_cliente_id") if t == CONJUGE_CORRIGIDO else d["cliente_id"]
            if novo:
                por("conjuge", "pessoa", str(novo), "pessoa", de, _proj_lado(table, sid, "pessoa", de), regime_de_bens=d.get("regime_de_bens"),
                    data_casamento=d.get("data_casamento"))
        else:
            papel, tipo = d["papel"], d["tipo"]
            de_tipo, de_id = d.get("de_tipo"), (str(d["de_id"]) if d.get("de_id") else None)
            lado = papel if papel in LADOS else (_proj_lado(table, sid, de_tipo, de_id) if de_id else d.get("lado"))
            if t == PARTICIPANTE_CORRIGIDO:
                _proj_tirar(table, sid, papel, tipo, str(d["id"]), de_id)
            novo = d.get("novo_id") if t == PARTICIPANTE_CORRIGIDO else d["id"]
            if novo:
                por(papel, tipo, str(novo), de_tipo, de_id, lado)


__all__ = [
    "CONJUGE_CORRIGIDO", "CONJUGE_VINCULADO", "EVENTOS", "EVENTOS_DO_CONJUGE", "EVENTOS_DO_PARTICIPANTE", "LADOS", "PAPEIS", "PAPEIS_DO_PARTICIPANTE",
    "PARTICIPANTE_CORRIGIDO", "PARTICIPANTE_VINCULADO", "TIPOS", "TRILHA_QUALIFICACAO", "aplicar", "aplicar_projecao", "arvore", "conjuge_de",
    "conjuges_em_outras_vendas", "decidir_conjuge", "decidir_participante", "estado_civil", "estados_que_exigem_conjuge", "ids", "partes_por_lado",
    "pendencias_de_qualificacao", "sugestoes_de_vendedor", "vendedores_a_registrar",
]
