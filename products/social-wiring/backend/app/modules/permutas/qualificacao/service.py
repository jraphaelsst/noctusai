"""Permuta qualification — who still has to be asked what they accept, and the record of asking.

The WRITES are plpgsql functions (migration 416): each state change and its intent-named event(s) land in ONE transaction, so there is never a
state without its event nor an event without its state. This module is the reads, the pre-checks that give a friendly message, and the single
"may we contact this owner?" answer every outbound path must use: :func:`pode_contatar_proprietario`.

Every call takes a USER-scoped client (RLS scopes the rows to the caller's org; the `.eq("org_id", ...)` predicates are belt and braces).
"""
from __future__ import annotations

import re
from typing import Any, Iterable, Optional
from uuid import UUID

from noctusai_lib.integrations.persistence.paging import iter_paged_rows
from noctusai_lib.primitives.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError_ as ValidationError,
)

from app.modules.permutas import adapter

SCHEMA = "social_wiring"
ATIVOS = "permuta_ativos"
INTERESSES = "permuta_interesses"
MATCHES = "permuta_matches"
QUALIFICACOES = "permuta_qualificacoes"
EVENTOS = "permuta_qualificacao_eventos"
NAO_CONTATAR = "permuta_proprietario_nao_contatar"

#: A qualification that ended with one of these takes the ativo off the queue. `parcial` and `sem_resposta` stay: more work is owed.
RESULTADOS_QUE_SAEM_DA_FILA = ("qualificado", "nao_aceita_mais_permuta", "nao_contatar")
#: Free text shorter than this is a stub ("ok", "verificar"), not information about what the owner accepts.
OBSERVACAO_MINIMA = 20

#: Where the structured criteria were typed by a person; the LLM extraction slice must skip rows carrying it.
CRITERIOS_ORIGEM_HUMANO = "corretor"
CRITERIOS_ORIGEM_IA = "ia"

_ERROS_DB = {
    "ativo_nao_encontrado": lambda: NotFoundError("Imóvel em permuta", feminino=False),
    "qualificacao_nao_encontrada": lambda: NotFoundError("Qualificação", feminino=True),
    "qualificacao_concluida": lambda: ConflictError("Esta qualificação já foi concluída."),
    "nao_contatar": lambda: ConflictError("Este proprietário está marcado como “não contatar”."),
    "toque_invalido": lambda: ValidationError("O toque deve ser de 0 a 3."),
    "resposta_vazia": lambda: ValidationError("Informe o que o proprietário respondeu ou ao menos um critério."),
    "resultado_invalido": lambda: ValidationError("Resultado inválido."),
}

_ATIVO_COLS = (
    "id,org_id,natureza,imovel_codigo,codigo,proprietario_nome,proprietario_telefone,proprietario_email,"
    "tipo_imovel,logradouro,numero,bairro,cidade,uf,valor,observacoes,status,created_at,"
    "regiao_preferida,faixa_preco_min,faixa_preco_max,percentual_max,aceita_completar_diferenca,limite_complemento,"
    "criterios_origem,criterios_a_qualificar,nao_contatar_em,nao_contatar_motivo"
)


def _t(client: Any, table: str):
    return client.schema(SCHEMA).table(table)


def _rpc(client: Any, nome: str, params: dict) -> Any:
    """Call one write function; a RAISEd code from the function becomes the matching readable HTTP error."""
    try:
        return client.schema(SCHEMA).rpc(nome, params).execute().data
    except Exception as exc:  # postgrest APIError carries the RAISE text in .message
        codigo = str(getattr(exc, "message", None) or exc)
        for chave, fabrica in _ERROS_DB.items():
            if chave in codigo:
                raise fabrica() from exc
        raise


def _todas(client: Any, table: str, cols: str, org_id: UUID, **eq: str) -> list[dict]:
    """Every row of the org (past PostgREST's 1000-row cap)."""
    def pagina(start: int, end: int):
        q = _t(client, table).select(cols).eq("org_id", str(org_id))
        for k, v in eq.items():
            q = q.eq(k, v)
        return q.order("id").range(start, end).execute().data

    return list(iter_paged_rows(pagina, label=table))


def _dedup_chave(ativo: dict) -> Optional[str]:
    """The owner's contact key — the SAME identity the swap engine uses to know two ativos share an owner."""
    return adapter.identidade_proprietario(ativo)


def _texto_util(texto: Optional[str]) -> bool:
    return len(re.sub(r"\s+", " ", texto or "").strip()) >= OBSERVACAO_MINIMA


# ── The one question every outbound path asks ───────────────────────────────


def pode_contatar_proprietario(
    client: Any,
    org_id: UUID,
    *,
    ativo_id: Optional[UUID] = None,
    ativo: Optional[dict] = None,
    telefone: Optional[str] = None,
    email: Optional[str] = None,
) -> dict:
    """May this owner be contacted? `{"pode": bool, "motivo": str|None}`.

    Pass the ativo (id or row) and/or the owner's phone/e-mail. False when the ativo itself is flagged OR the owner's contact key is flagged
    (so the flag covers every ativo of that owner, including ones registered later). This is the only function an outbound path (a person's
    queue, the cadence engine, the Julia agent) should consult; it never raises for "no".
    """
    row = dict(ativo) if ativo else {}
    if ativo_id and not ativo:
        achados = (
            _t(client, ATIVOS)
            .select("id,proprietario_telefone,proprietario_email,nao_contatar_em,nao_contatar_motivo")
            .eq("org_id", str(org_id))
            .eq("id", str(ativo_id))
            .limit(1)
            .execute()
        ).data or []
        if not achados:
            raise NotFoundError("Imóvel em permuta", feminino=False)
        row = achados[0]
    if telefone:
        row.setdefault("proprietario_telefone", telefone)
    if email:
        row.setdefault("proprietario_email", email)

    if row.get("nao_contatar_em"):
        return {"pode": False, "motivo": row.get("nao_contatar_motivo") or "marcado como não contatar"}
    chave = _dedup_chave(row)
    if chave:
        hit = (
            _t(client, NAO_CONTATAR).select("chave,motivo").eq("org_id", str(org_id)).eq("chave", chave).limit(1).execute()
        ).data or []
        if hit:
            return {"pode": False, "motivo": hit[0].get("motivo") or "proprietário marcado como não contatar"}
    return {"pode": True, "motivo": None}


# ── The queue ───────────────────────────────────────────────────────────────


def listar_fila(client: Any, org_id: UUID) -> dict:
    """Ativos still to qualify, those that unlock the most candidate matches first.

    In the queue: active, not do-not-contact (the ativo or its owner), and either (a) no interest and no meaningful observacoes, or (b) a
    qualification that is open or ended `parcial`/`sem_resposta`. Out: anything whose latest qualification already settled it.
    """
    ativos = _todas(client, ATIVOS, _ATIVO_COLS, org_id, status="ativo")
    if not ativos:
        return {"items": [], "total": 0}

    com_interesse = {r["ativo_id"] for r in _todas(client, INTERESSES, "id,ativo_id", org_id)}
    bloqueados = {r["chave"] for r in _todas_sem_id(client, NAO_CONTATAR, "chave", org_id)}

    ultima: dict[str, dict] = {}
    for q in sorted(
        _todas(client, QUALIFICACOES, "id,ativo_id,status,resultado,created_at,operador_tipo,operador_nome", org_id),
        key=lambda r: r["created_at"],
    ):
        ultima[q["ativo_id"]] = q  # ascending sort: the last write is the latest

    casamentos: dict[str, int] = {}
    for m in _todas(client, MATCHES, "id,ativo_origem_id,ativo_destino_id", org_id):
        for lado in (m["ativo_origem_id"], m["ativo_destino_id"]):
            casamentos[lado] = casamentos.get(lado, 0) + 1

    catalogo = _catalogo(client, org_id, [a["imovel_codigo"] for a in ativos if a.get("imovel_codigo")])

    itens = []
    for a in ativos:
        if a.get("nao_contatar_em") or (_dedup_chave(a) in bloqueados):
            continue
        q = ultima.get(a["id"])
        em_andamento = bool(q and (q["status"] == "aberta" or q["resultado"] in ("parcial", "sem_resposta")))
        if q and q["status"] == "concluida" and q["resultado"] in RESULTADOS_QUE_SAEM_DA_FILA:
            continue
        sem_informacao = a["id"] not in com_interesse and not _texto_util(a.get("observacoes"))
        if not (sem_informacao or em_andamento):
            continue
        itens.append(_resumo(a, catalogo.get(a.get("imovel_codigo") or ""), casamentos.get(a["id"], 0), q))

    itens.sort(key=lambda i: (-i["matches_potenciais"], i["created_at"] or ""))
    return {"items": itens, "total": len(itens)}


def _todas_sem_id(client: Any, table: str, cols: str, org_id: UUID) -> list[dict]:
    """A table with a composite key and no `id`: one bounded read (the do-not-contact list is tiny)."""
    return (_t(client, table).select(cols).eq("org_id", str(org_id)).limit(5000).execute()).data or []


def _catalogo(client: Any, org_id: UUID, codigos: Iterable[str]) -> dict[str, dict]:
    codigos = sorted(set(codigos))
    if not codigos:
        return {}
    achados: dict[str, dict] = {}
    for i in range(0, len(codigos), 200):  # an `in_` list is a URL: keep it short
        linhas = (
            _t(client, "imoveis")
            .select("codigo,titulo,categoria,bairro,cidade,uf,valor_venda,logradouro,numero")
            .eq("org_id", str(org_id))
            .in_("codigo", codigos[i : i + 200])
            .execute()
        ).data or []
        achados.update({l["codigo"]: l for l in linhas})
    return achados


def _resumo(a: dict, imovel: Optional[dict], n_matches: int, q: Optional[dict]) -> dict:
    imovel = imovel or {}
    endereco = ", ".join(
        p for p in (
            " ".join(x for x in (a.get("logradouro") or imovel.get("logradouro"), a.get("numero") or imovel.get("numero")) if x),
            a.get("bairro") or imovel.get("bairro"),
            a.get("cidade") or imovel.get("cidade"),
        ) if p
    )
    return {
        "ativo_id": a["id"],
        "codigo": a.get("imovel_codigo") or a.get("codigo"),
        "titulo": imovel.get("titulo"),
        "endereco": endereco or None,
        "valor": a.get("valor") if a.get("valor") is not None else imovel.get("valor_venda"),
        "proprietario_nome": a.get("proprietario_nome"),
        "proprietario_telefone": a.get("proprietario_telefone"),
        "matches_potenciais": n_matches,
        "qualificacao_id": q["id"] if q and q["status"] == "aberta" else None,
        "ultimo_resultado": q["resultado"] if q else None,
        "created_at": a.get("created_at"),
    }


# ── One ativo, for the drawer ───────────────────────────────────────────────


def obter_ficha(client: Any, org_id: UUID, ativo_id: UUID) -> dict:
    """Everything the drawer shows: owner, ativo, current qualification, the attempts timeline, and whether the owner may be contacted."""
    linhas = (
        _t(client, ATIVOS).select(_ATIVO_COLS).eq("org_id", str(org_id)).eq("id", str(ativo_id)).limit(1).execute()
    ).data or []
    if not linhas:
        raise NotFoundError("Imóvel em permuta", feminino=False)
    ativo = linhas[0]
    catalogo = _catalogo(client, org_id, [ativo["imovel_codigo"]] if ativo.get("imovel_codigo") else [])
    quals = (
        _t(client, QUALIFICACOES)
        .select("id,operador_tipo,operador_nome,status,resultado,criterios,created_at,concluida_at")
        .eq("org_id", str(org_id))
        .eq("ativo_id", str(ativo_id))
        .order("created_at", desc=True)
        .execute()
    ).data or []
    eventos = (
        _t(client, EVENTOS)
        .select("id,qualificacao_id,evento,payload,operador_tipo,operador_nome,quando")
        .eq("org_id", str(org_id))
        .eq("ativo_id", str(ativo_id))
        .order("quando")
        .execute()
    ).data or []
    interesses = (
        _t(client, INTERESSES)
        .select("id,tipo,tipo_imovel,valor_maximo,percentual_max")
        .eq("ativo_id", str(ativo_id))
        .execute()
    ).data or []
    atual = next((q for q in quals if q["status"] == "aberta"), None)
    return {
        "ativo": {**ativo, **_resumo(ativo, catalogo.get(ativo.get("imovel_codigo") or ""), 0, atual)},
        "interesses": interesses,
        "qualificacao_atual": atual,
        "qualificacoes": quals,
        "eventos": eventos,
        "contato": pode_contatar_proprietario(client, org_id, ativo=ativo),
    }


# ── The writes (each one RPC = one transaction) ─────────────────────────────


def iniciar(client: Any, org_id: UUID, ativo_id: UUID, *, operador_tipo: str, operador_nome: str, user_id: Optional[UUID]) -> dict:
    permissao = pode_contatar_proprietario(client, org_id, ativo_id=ativo_id)
    if not permissao["pode"]:
        raise ConflictError(f"Não contatar este proprietário: {permissao['motivo']}.")
    qual_id = _rpc(client, "permuta_qualificacao_iniciar", {
        "p_org": str(org_id), "p_ativo": str(ativo_id), "p_operador_tipo": operador_tipo,
        "p_operador_nome": operador_nome, "p_por": str(user_id) if user_id else None,
    })
    return {"qualificacao_id": qual_id}


def registrar_tentativa(
    client: Any, org_id: UUID, qualificacao_id: UUID, *, toque: int, canal: str, enviada_em: Optional[str], user_id: Optional[UUID],
) -> dict:
    ev = _rpc(client, "permuta_qualificacao_tentativa", {
        "p_org": str(org_id), "p_qual": str(qualificacao_id), "p_toque": toque, "p_canal": canal,
        "p_enviada_em": enviada_em, "p_por": str(user_id) if user_id else None,
    })
    return {"evento_id": ev}


def registrar_resposta(
    client: Any, org_id: UUID, qualificacao_id: UUID, *, texto: Optional[str], criterios: Optional[dict], user_id: Optional[UUID],
) -> dict:
    """The owner's words go in VERBATIM (the function dates and attributes them); the criteria go to the existing columns marked 'corretor'."""
    ev = _rpc(client, "permuta_qualificacao_resposta", {
        "p_org": str(org_id), "p_qual": str(qualificacao_id), "p_texto": texto,
        "p_criterios": criterios or {}, "p_por": str(user_id) if user_id else None,
    })
    return {"evento_id": ev}


def concluir(
    client: Any, org_id: UUID, qualificacao_id: UUID, *, resultado: str, motivo: Optional[str], user_id: Optional[UUID],
) -> dict:
    if resultado == "nao_contatar":
        ativo_id = _ativo_da_qualificacao(client, org_id, qualificacao_id)
        ativo = obter_ativo_basico(client, org_id, ativo_id)
        chave = _dedup_chave(ativo)
    else:
        chave = None
    _rpc(client, "permuta_qualificacao_concluir", {
        "p_org": str(org_id), "p_qual": str(qualificacao_id), "p_resultado": resultado,
        "p_chave": chave, "p_motivo": motivo, "p_por": str(user_id) if user_id else None,
    })
    return {"qualificacao_id": str(qualificacao_id), "resultado": resultado}


def nao_contatar(
    client: Any, org_id: UUID, ativo_id: UUID, *, motivo: Optional[str], operador_tipo: str, operador_nome: str, user_id: Optional[UUID],
) -> dict:
    """The one-click "do not contact": flags the ativo and its owner and closes the qualification, in one transaction."""
    ativo = obter_ativo_basico(client, org_id, ativo_id)
    qual_id = _rpc(client, "permuta_qualificacao_nao_contatar", {
        "p_org": str(org_id), "p_ativo": str(ativo_id), "p_chave": _dedup_chave(ativo), "p_motivo": motivo,
        "p_operador_tipo": operador_tipo, "p_operador_nome": operador_nome, "p_por": str(user_id) if user_id else None,
    })
    return {"qualificacao_id": qual_id, "resultado": "nao_contatar"}


def obter_ativo_basico(client: Any, org_id: UUID, ativo_id: UUID) -> dict:
    linhas = (
        _t(client, ATIVOS)
        .select("id,proprietario_telefone,proprietario_email,nao_contatar_em")
        .eq("org_id", str(org_id))
        .eq("id", str(ativo_id))
        .limit(1)
        .execute()
    ).data or []
    if not linhas:
        raise NotFoundError("Imóvel em permuta", feminino=False)
    return linhas[0]


def _ativo_da_qualificacao(client: Any, org_id: UUID, qualificacao_id: UUID) -> UUID:
    linhas = (
        _t(client, QUALIFICACOES).select("ativo_id").eq("org_id", str(org_id)).eq("id", str(qualificacao_id)).limit(1).execute()
    ).data or []
    if not linhas:
        raise NotFoundError("Qualificação", feminino=True)
    return UUID(str(linhas[0]["ativo_id"]))
