"""The vocabulary served by `GET /catalogo` (contract § 4/§ 5.11): fases, trilhas, subetapas, labels, notice kinds.

The structure comes from the real-estate pack (`noctusai_lib.domain.real_estate.processo_venda`, DATA); this module adds only
the pt-BR LABELS (clinical, deterministic templates -- the corretor's "Status" never uses AI). A code without a label falls back to
its humanised snake_case so a new edge in the pack never breaks a screen; Gilson/Marina validate the wording.
"""
from __future__ import annotations

from typing import Any, Optional

from noctusai_lib.domain.real_estate import processo_venda as pack

from . import rotulos

#: Fase (phase) of the process, derived from the process machine's state.
FASES: tuple[str, ...] = ("proposta", "em_andamento", "encerrado", "cancelado")
_FASE_DO_ESTADO = {
    "recebida": "proposta", "em_avaliacao": "proposta", "devolvida_ao_corretor": "proposta", "em_negociacao": "proposta",
    "contraproposta": "proposta", "expirada": "proposta", "em_andamento": "em_andamento", "encerrado": "encerrado",
    "recusada": "cancelado", "desistida": "cancelado", "preterida": "cancelado", "cancelado": "cancelado",
}
ESTADOS_TERMINAIS: frozenset[str] = frozenset({"encerrado", "cancelado", "recusada", "desistida", "preterida"})
ESTADOS_DA_PROPOSTA: frozenset[str] = frozenset(e for e, f in _FASE_DO_ESTADO.items() if f == "proposta")


#: rev8: the closed enum a list row carries (colour + chip). Derived from the state and, while the sale runs, from the main stage.
STATUS: tuple[tuple[str, str], ...] = (
    ("nova", "Nova"), ("em_avaliacao", "Em avaliação"), ("devolvida", "Devolvida ao corretor"), ("em_negociacao", "Em negociação"),
    ("expirada", "Expirada"), ("documentos", "Documentos"), ("contrato", "Contrato"), ("sinal", "Sinal"), ("financiamento", "Financiamento"),
    ("escritura", "Escritura"), ("registro", "Registro"), ("encerramento", "Encerramento"), ("concluida", "Concluída"),
    ("recusada", "Recusada"), ("desistida", "Desistida"), ("preterida", "Outra proposta aceita"), ("cancelada", "Cancelada"),
)
STATUS_ROTULO: dict[str, str] = dict(STATUS)
#: Process state -> status code for every state that does not depend on the main stage (`em_andamento` does: it takes the stage's code).
_STATUS_DO_ESTADO = {
    "recebida": "nova", "em_avaliacao": "em_avaliacao", "devolvida_ao_corretor": "devolvida", "em_negociacao": "em_negociacao",
    "contraproposta": "em_negociacao", "expirada": "expirada", "encerrado": "concluida", "recusada": "recusada",
    "desistida": "desistida", "preterida": "preterida", "cancelado": "cancelada",
}
#: The statuses of a case that is still open, in screen order; the terminal ones follow (`STATUS` order).
STATUS_ABERTOS: tuple[str, ...] = tuple(c for c, _ in STATUS[:12])
PERDAS: tuple[str, ...] = ("recusada", "desistida", "preterida", "cancelada")


#: A manual card move (`etapa_movida_manualmente`) never lands on these: each ends the sale through a command of its own that asks what the
#: move cannot (closing needs the invoice, cancelling needs its reason). status code -> the command that does it.
ETAPAS_COM_COMANDO_PROPRIO: dict[str, str] = {
    "concluida": "processo_encerrado", "cancelada": "processo_cancelado", "recusada": "processo_cancelado", "desistida": "processo_cancelado",
    "preterida": "processo_cancelado",
}
MENSAGEM_ETAPA_COM_COMANDO: dict[str, str] = {
    "processo_encerrado": "Para concluir a venda use “Encerrar a venda” na ficha: ela pede a nota fiscal.",
    "processo_cancelado": "Para cancelar a venda use “Cancelar a venda” na ficha: ela pede o motivo.",
}


def status_do(estado: Optional[str], etapa: Optional[str]) -> Optional[dict[str, str]]:
    """`{codigo, rotulo}` of a case: its state, and for a running sale (`em_andamento`) the code of its main stage `etapa`."""
    codigo = _STATUS_DO_ESTADO.get(estado or "") or (etapa if estado == "em_andamento" and etapa in STATUS_ROTULO else None)
    return {"codigo": codigo, "rotulo": STATUS_ROTULO[codigo]} if codigo else None


def fase_do_estado(estado: Optional[str]) -> Optional[str]:
    return _FASE_DO_ESTADO.get(estado or "")


#: Trilha code -> (rotulo, rotulo_leigo, explicacao). The pack keys are the codes (documentos, contrato, sinal, ...).
TRILHA_ROTULOS: dict[str, tuple[str, str, str]] = {
    "sinal": ("Sinal", "Sinal", "O comprador paga o sinal para reservar o imóvel."),
    "documentos": ("Documentos e certidões", "Documentos", "Reunimos e conferimos os documentos e as certidões do imóvel e das partes."),
    "contrato": ("Contrato de compra e venda", "Contrato", "O contrato é redigido, aprovado e assinado pelas partes."),
    "financiamento": ("Financiamento", "Financiamento", "O banco analisa o crédito e prepara o contrato do financiamento."),
    "escritura": ("Escritura", "Escritura", "A escritura é preparada e assinada no cartório."),
    "registro": ("Registro", "Registro", "O cartório registra o imóvel no nome do comprador."),
    "encerramento": ("Encerramento", "Encerramento", "Pagamento ao vendedor, entrega das chaves e nota fiscal."),
}
FASE_PROPOSTA_ROTULO = ("Proposta", "Proposta", "A proposta está sendo avaliada e negociada.")

_ROTULOS_ESTADO: dict[str, str] = {
    "recebida": "Recebida", "em_avaliacao": "Em avaliação", "devolvida_ao_corretor": "Devolvida ao corretor",
    "em_negociacao": "Em negociação com o vendedor", "contraproposta": "Contraproposta", "expirada": "Expirada",
    "em_andamento": "Em andamento", "recusada": "Recusada", "desistida": "Desistência", "preterida": "Outra proposta aceita",
    "encerrado": "Encerrado", "cancelado": "Cancelado",
    "itbi_guia_emitida": "Guia do ITBI emitida", "itbi_aguardando_pagamento": "ITBI aguardando pagamento",
    "itbi_vencido": "ITBI vencido", "itbi_pago": "ITBI pago", "nota_fiscal_a_emitir": "Nota fiscal a emitir",
    "nota_fiscal_emitida": "Nota fiscal emitida", "vendedor_pago": "Vendedor pago",
}

#: What the corretor reads on the Status tab for a sub-stage ("didactic"); falls back to a neutral sentence.
_LEIGO: dict[str, str] = {
    "a_solicitar": "Vamos pedir os documentos.", "solicitados": "Documentos solicitados.", "completos": "Documentos completos.",
    "aprovado_pelo_juridico": "Documentos aprovados pelo jurídico.", "aguardando_pagamento": "Aguardando o pagamento do sinal.",
    "pago": "Sinal pago.", "em_redacao": "Contrato em redação.", "aguardando_aprovacao": "Contrato aguardando aprovação.",
    "aprovado": "Contrato aprovado.", "em_revisao_pelas_partes": "Contrato com as partes para revisão.",
    "aguardando_assinatura": "Aguardando assinatura do contrato.", "assinado": "Assinado.",
    "credito_aprovado": "Crédito aprovado pelo banco.", "analise_de_credito": "Banco analisando o crédito.",
    "registro_protocolado": "Registro protocolado no cartório.", "registro_em_exigencia": "Cartório fez uma exigência; estamos resolvendo.",
    "registro_concluido": "Imóvel registrado.", "nota_fiscal_emitida": "Nota fiscal emitida.", "chaves_entregues": "Chaves entregues.",
}


def humanizar(codigo: Optional[str]) -> str:
    """The accented pt-BR label of a state / event code (`rotulos`); an unknown code falls back to humanised snake_case."""
    if not codigo:
        return ""
    if codigo in rotulos.ESTADOS:
        return rotulos.ESTADOS[codigo][0]
    if codigo in rotulos.EVENTOS:
        return rotulos.EVENTOS[codigo]
    if codigo in _ROTULOS_ESTADO:
        return _ROTULOS_ESTADO[codigo]
    return rotulos.rotulo_estado(codigo)


def rotulo_trilha(chave: str) -> str:
    return TRILHA_ROTULOS.get(chave, (humanizar(chave), humanizar(chave), ""))[0] if chave != "proposta" else FASE_PROPOSTA_ROTULO[0]


def rotulo_leigo_trilha(chave: str) -> str:
    return TRILHA_ROTULOS.get(chave, (humanizar(chave), humanizar(chave), ""))[1] if chave != "proposta" else FASE_PROPOSTA_ROTULO[1]


def explicacao_trilha(chave: str) -> str:
    return (FASE_PROPOSTA_ROTULO[2] if chave == "proposta" else TRILHA_ROTULOS.get(chave, ("", "", ""))[2])


def subetapa_leiga(estado: Optional[str]) -> Optional[str]:
    if not estado:
        return None
    return _LEIGO.get(estado) or rotulos.frase_agora(estado) or humanizar(estado) + "."


#: Notice kinds (contract § 9). `quem_pode_silenciar`: roles that may mute the kind.
TIPOS_AVISO: tuple[dict[str, Any], ...] = (
    {"chave": "responsavel_mudou", "rotulo": "Você virou responsável por uma etapa", "canais": ["whatsapp"], "quem_pode_silenciar": ["dono", "admin"]},
    {"chave": "prazo_vence", "rotulo": "Prazo vencendo ou vencido", "canais": ["whatsapp"], "quem_pode_silenciar": ["dono", "admin"]},
    {"chave": "minuta_enviada", "rotulo": "Contrato enviado para aprovação", "canais": ["whatsapp"], "quem_pode_silenciar": ["dono", "admin"]},
    {"chave": "minuta_aprovada", "rotulo": "Contrato aprovado", "canais": ["whatsapp"], "quem_pode_silenciar": ["dono", "admin"]},
    {"chave": "proposta_registrada", "rotulo": "Nova proposta registrada", "canais": ["whatsapp"], "quem_pode_silenciar": ["dono"]},
    {"chave": "itbi_vencido", "rotulo": "ITBI vencido", "canais": ["whatsapp"], "quem_pode_silenciar": ["dono", "admin"]},
    {"chave": "etapa_mudou", "rotulo": "A etapa do seu processo mudou", "canais": ["whatsapp"], "quem_pode_silenciar": ["corretor"]},
    {"chave": "resumo_diario", "rotulo": "Resumo diário", "canais": ["whatsapp"], "quem_pode_silenciar": ["dono"]},
)
CHAVES_AVISO: frozenset[str] = frozenset(t["chave"] for t in TIPOS_AVISO)

FORMAS_PAGAMENTO: tuple[str, ...] = pack.MODALIDADES
BANCOS: tuple[str, ...] = pack.BANCOS                      # ONE spelling with the pack; `bb` is read as an alias
BANCO_ALIAS = dict(pack.BANCO_ALIAS)


def banco_canonico(valor: Any) -> Any:
    return BANCO_ALIAS.get(valor, valor) if isinstance(valor, str) else valor

ORIGENS_FINANCIAMENTO: tuple[str, ...] = ("ja_aprovado_fora", "vai_fazer_com_a_one")
#: rev9: where the credit was approved. A financed proposal is never registered without it (the credit comes BEFORE the proposal).
ORIGENS_CREDITO: tuple[str, ...] = ("app_do_banco", "com_a_one")
QUEM_PEDIU: tuple[str, ...] = ("comprador", "vendedor", "advogado_comprador", "advogado_vendedor", "interno")
#: The clerk (escrevente) that handles the deed of a CASH sale; "outro" asks for a name. Served by `GET /catalogo` (the UI hardcodes none).
ESCREVENTES: tuple[str, ...] = ("dorival", "antonio", "do_cliente", "outro")
VERSAO_CATALOGO = "2026-12-11.1"


def _vr(codigos: Any) -> list[dict[str, str]]:
    """`[{valor, rotulo}]`: the wire shape of EVERY enumeration of the catalog (the UI hardcodes none)."""
    return [{"valor": c, "rotulo": rotulos.rotulo_opcao(c)} for c in codigos]


def _marcos() -> list[dict[str, Any]]:
    """`marcos_da_entrada`: `[{valor, rotulo, so?, apos?}]`. `so` = `financiamento` | `a_vista` when the marco exists in only one kind of sale;
    `apos` = the phrase a `dias_corridos` installment counts from (present only on the event marcos it can count from)."""
    out: list[dict[str, Any]] = []
    for c in pack.MARCOS_DA_ENTRADA:
        item: dict[str, Any] = {"valor": c, "rotulo": rotulos.rotulo_marco(c)}
        if c in pack.MARCOS_SO_COM_FINANCIAMENTO:
            item["so"] = "financiamento"
        elif c in pack.MARCOS_SO_SEM_FINANCIAMENTO:
            item["so"] = "a_vista"
        if c in rotulos.APOS_DOS_MARCOS:
            item["apos"] = rotulos.APOS_DOS_MARCOS[c]
        out.append(item)
    return out


#: pack field type -> wire type (rev6 § 1.6): a `referencia` that holds text is served and accepted as `texto`.
TIPO_NO_FIO = {"referencia": "texto"}


def tipo_no_fio(tipo: str) -> str:
    return TIPO_NO_FIO.get(tipo, tipo)


def catalogo(*, completo: bool) -> dict[str, Any]:
    """`GET /catalogo`. A corretor gets the Proposta-facing vocabulary only (no internal field catalog / guards)."""
    base: dict[str, Any] = {
        "versao_catalogo": VERSAO_CATALOGO, "fases": list(FASES), "formas_pagamento": _vr(FORMAS_PAGAMENTO),
        "bancos": _vr(BANCOS), "origens_financiamento": _vr(ORIGENS_FINANCIAMENTO), "origens_credito": _vr(ORIGENS_CREDITO), "escreventes": _vr(ESCREVENTES),
        "sinal_vencimentos": _vr(pack.SINAL_VENCIMENTOS), "marcos_da_entrada": _marcos(),
        "tipos_aviso": [dict(t) for t in TIPOS_AVISO],
        "status": [{"codigo": c, "rotulo": r} for c, r in STATUS],
    }
    if not completo:
        return base
    trilhas = []
    for t in pack.TRILHAS:
        trilhas.append({
            "valor": t.chave, "chave": t.chave, "rotulo": rotulo_trilha(t.chave), "rotulo_leigo": rotulo_leigo_trilha(t.chave),
            "explicacao": explicacao_trilha(t.chave), "ordem": t.ordem,
            "condicao": "sempre" if t.modalidades is None else ("financiado" if "financiado" in t.modalidades else "a_vista"),
            "subetapas": [{"codigo": s, "rotulo": humanizar(s), "rotulo_leigo": subetapa_leiga(s) or "", "terminal": s in t.estados_finais}
                          for s in t.machine.states],
            "campos": [{"chave": c.nome, "rotulo": rotulos.rotulo_campo(c.nome), "tipo": tipo_no_fio(c.tipo),
                        **({"opcoes": _vr(c.opcoes)} if c.opcoes else {})} for c in t.campos],
            "guardas": [{"valor": g, "rotulo": rotulos.FALTA.get(g, g)} for g in sorted({g for e in t.machine.edges for g in e.guards})],
        })
    base.update(trilhas=trilhas, quem_pediu=_vr(QUEM_PEDIU))
    return base
