"""Negociação estruturada — the deal terms a contract instrument needs
(migration 108): structured parcelas, favorecidos, intermediários, and the
org's standing testemunhas; plus (migration 114) the per-deal CLAUSES the
contract generator prints: posse, itens integrantes / ad corpus, ônus,
confissão de dívida, corretagem, permuta-as-payment, and PF/PJ qualification
of intermediários; plus (migration 162) `atendimento_intermediarios.natureza`
— a 'parceiro_split' row is a commission-split beneficiary the generated
contract never qualifies as a contracted party and never requires a CRECI
for, distinct from the table's original 'intermediario' meaning.

WHAT THIS ADDS ON TOP OF `negociacao_service.py`
--------------------------------------------------
`negociacao_service` owns `atendimento_negociacao` — the one-row-per-deal
commercial terms (valor, comissão, split) plus its free-text
`formas_pagamento`/`parcelas` columns. This module owns the STRUCTURED
successors of those free-text columns: a real installment schedule, who each
payment is owed to, and who else brokered the deal. `org_testemunhas` (the
one org-scoped registry here) is handled in `settings_router.py`, mirroring
`org_dados_cadastrais`/`agentes_financeiros` (100) — a settings-page form, not
a card_hub write.

`atendimento_negociacao_termos` (114) is a SEPARATE one-row table rather than
more columns on `atendimento_negociacao`, so that table keeps its single
writer (`negociacao_service._gravar`, which materialises the split defaults on
first insert). See migration 114's header.

🔴 `saldo_nao_alocado` AND `completude` NEVER BLOCK A SAVE
-------------------------------------------------------------
Every write here accepts a partial state — a parcela with no `vencimento`, a
schedule that does not yet cover `valor_negociado`, a permuta parcela with no
imóvel linked yet. `saldo_nao_alocado` (valor_negociado − Σ parcelas) and
`completude` (what a contract still lacks) are REPORTED, never enforced:
terms are drafted over several sittings. What IS refused (400) is a value that
is WRONG rather than missing — an invalid CPF, a negative prazo, a marco
'parcela' that does not name its parcela.

🔴 LGPD — favorecidos AND intermediários CARRY PERSONAL DATA
--------------------------------------------------------------
CPF/CNPJ, bank data, e-mail, address. Nothing in this module logs a row or a
field value; only ids and counts may ever be logged (migrations 108 + 114).

Auth is not re-tested here — `test_auth_boundary.py` (existing) and
`test_auth_boundary_negociacao_estruturada.py` (this surface's routes)
enumerate every mounted card_hub route and assert a strict 401 on each.
"""
from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable, Optional
from uuid import UUID, uuid4

from noctusai_lib.domain.real_estate import dividir_em_parcelas_iguais
from noctusai_lib.integrations.documents import cnpj, cpf
from noctusai_lib.primitives import identificador as ident_primitives
from noctusai_lib.primitives.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError_,
)

from app.modules.card_hub.banco_texto import com_banco_separado
from app.modules.card_hub import marcos_prazo
from app.modules.card_hub import negociacao_service
from app.modules.card_hub import services as svc
from app.modules.card_hub.contrato_gerador.dados import MODO_ACRESCENTAR, MODOS_CLAUSULA_EXTRA
from app.modules.card_hub.contrato_gerador.numeracao import (
    CLAUSULA_CONDICIONAL,
    ORDEM_CLAUSULAS,
    rotulo_clausula,
)
from app.services import identificadores as idf
from app.services import table_reads

TABLE_PARCELAS = "atendimento_negociacao_parcelas"
TABLE_FAVORECIDOS = "atendimento_favorecidos"
#: Migration 251 — the org-level registry a card row may reference.
TABLE_REGISTRO_FAVORECIDOS = "favorecidos"
TABLE_INTERMEDIARIOS = "atendimento_intermediarios"
TABLE_TERMOS = "atendimento_negociacao_termos"
TABLE_PARCELA_PERMUTA_ATIVOS = "atendimento_parcela_permuta_ativos"
#: Migration 192 — one parcela paid to several favorecidos.
TABLE_PARCELA_FAVORECIDOS = "atendimento_parcela_favorecidos"

TIPOS_PARCELA: tuple[str, ...] = (
    "sinal", "intermediaria", "financiamento", "fgts", "saldo", "direta",
    "permuta",
)
TIPOS_INTERMEDIARIO: tuple[str, ...] = ("percentual", "valor_fixo")
#: Migration 162. 'intermediario' (default): a contracted, CRECI-qualified
#: party — the only meaning this table had before 162. 'parceiro_split': a
#: commission-split beneficiary never qualified in the clause header and
#: never required to carry a CRECI (see the migration's header).
NATUREZAS_INTERMEDIARIO: tuple[str, ...] = ("intermediario", "parceiro_split")
PESSOA_TIPOS: tuple[str, ...] = ("pf", "pj")

#: Migration 114 vocabularies — mirrored by the DB CHECKs.
POSSE_MARCOS: tuple[str, ...] = ("assinatura", "parcela", "protocolo_registro")
#: Migration 201: the imóvel's posse (not the permuta's) may also fall on a
#: FIXED calendar date (`posse_data`), paired with the marco by a DB CHECK.
POSSE_MARCOS_IMOVEL: tuple[str, ...] = (*POSSE_MARCOS, "data_fixa")
ONUS_QUITACOES: tuple[str, ...] = (
    "compradores_prazo", "interveniente_quitante", "parcela", "ja_quitado",
    # Migration 192 — the seller pays the lien off by bank slip.
    "vendedores_boleto",
)
CORRETAGEM_CONTRATANTES: tuple[str, ...] = ("vendedores", "compradores", "partes")
#: Migration 299 — the clause `obrigacoes_vendedor` prints in: the ÔNUS
#: clause (default, deal 859) or lettered inside DAS CERTIDÕES (deal 857).
OBRIGACOES_VENDEDOR_LOCAIS: tuple[str, ...] = ("onus", "certidoes")
OBRIGACOES_VENDEDOR_LOCAL_PADRAO = "onus"

#: The only `permuta_ativos.natureza` that is payment currency — a property
#: BROUGHT to the deal (101). A catalog `imovel` or an automobile is not.
NATUREZA_PERMUTA_PAGAMENTO = "permuta_imovel"

#: The erp-imobiliario vocabulary, verbatim
#: (`erp-imobiliario/frontend/src/pages/Financeiro.tsx::FORMAS_PAGAMENTO`).
#: A SUGGESTED list for the dropdown, not a CHECK — erp itself does not
#: constrain the column either. See migration 108's header.
FORMAS_PAGAMENTO_SUGERIDAS: tuple[str, ...] = (
    "Dinheiro",
    "PIX",
    "Cartão de Crédito",
    "Cartão de Débito",
    "Transferência",
    "Boleto",
    "Cheque",
)

_PARCELA_CAMPOS_EDITAVEIS: tuple[str, ...] = (
    "tipo", "valor", "vencimento", "vencimento_precisao", "evento", "forma_pagamento",
    "favorecido_id", "confissao_divida", "ordem", "dispara_corretagem",
    # Migration 192 — the FGTS portion of a financiamento parcela.
    "valor_fgts",
    # Migration 422 — the due-date marco (one vocabulary: `marcos_prazo`).
    "vencimento_marco", "vencimento_prazo_dias",
)
#: The four columns that together say WHEN a parcela is due (294 + 422) —
#: always normalised together by `_normalizar_momento`.
_PARCELA_CAMPOS_MOMENTO: tuple[str, ...] = (
    "vencimento", "vencimento_precisao", "vencimento_marco", "vencimento_prazo_dias",
)
#: The parcela tipos paid INTO an account (the generator's
#: `TIPOS_PAGOS_A_FAVORECIDO`) — the only ones a favorecido split
#: (migration 192) can apply to.
TIPOS_PARCELA_COM_FAVORECIDO: tuple[str, ...] = ("sinal", "intermediaria", "direta", "saldo")
#: NOT NULL columns on the parcela row — an explicit `null` in a PATCH is a
#: 400 naming the field, never a driver-level 500.
_PARCELA_CAMPOS_NAO_NULOS: tuple[str, ...] = (
    "tipo", "valor", "confissao_divida", "ordem", "dispara_corretagem",
)
_FAVORECIDO_CAMPOS_EDITAVEIS: tuple[str, ...] = (
    "nome", "cpf_cnpj", "banco", "agencia", "conta", "pix",
)
#: Same column set as `clientes.endereco_*` (097).
ENDERECO_CAMPOS: tuple[str, ...] = (
    "endereco_cep", "endereco_logradouro", "endereco_numero",
    "endereco_complemento", "endereco_bairro", "endereco_cidade", "endereco_uf",
)
_INTERMEDIARIO_QUALIFICACAO: tuple[str, ...] = (
    "favorecido_id", "pessoa_tipo", "documento", "email", *ENDERECO_CAMPOS,
    "representante_nome", "representante_cpf",
    # Migration 285 — the representative's own CRECI-F (+ printed region).
    "representante_creci", "representante_creci_regiao",
)
_INTERMEDIARIO_CAMPOS_EDITAVEIS: tuple[str, ...] = (
    "corretor_id", "nome", "creci", "tipo", "valor", "natureza", "papel",
    *_INTERMEDIARIO_QUALIFICACAO,
)

#: Every clause `atendimento_negociacao_termos` holds (114). PUT replaces the
#: whole set — an absent key is written as null.
TERMOS_CAMPOS: tuple[str, ...] = (
    "posse_prazo_dias", "posse_marco", "posse_marco_parcela_id",
    # Migration 201 — marco 'data_fixa' ⇔ posse_data.
    "posse_data",
    "permuta_posse_prazo_dias", "permuta_posse_marco",
    "permuta_posse_marco_parcela_id", "permuta_obrigacoes_entrega",
    "itens_integrantes", "itens_integrantes_ausente_confirmado", "ad_corpus",
    # Migration 206 — NOT NULL DEFAULT true; absent/null reads as true.
    "sinal_primeira_parcela",
    "obrigacoes_vendedor",
    # Migration 299 — NOT NULL DEFAULT 'onus'; absent/null reads as 'onus'.
    "obrigacoes_vendedor_local",
    "onus_quitacao", "onus_prazo_dias",
    # Migration 193 — 'ja_quitado': the baixa request's filing date.
    "onus_baixa_protocolo_em",
    "confissao_juros_am", "confissao_garantia",
    "corretagem_contratantes", "corretagem_num_parcelas",
    # Migration 207 — per-clause special conditions + the per-deal posse multa.
    "clausulas_extras", "posse_multa_diaria",
    # Migration 422 — the financing and escritura deadlines, same marco
    # vocabulary as the parcelas (`marcos_prazo`).
    "financiamento_prazo_marco", "financiamento_prazo_dias", "financiamento_prazo_data",
    "escritura_prazo_marco", "escritura_prazo_dias", "escritura_prazo_data",
)
#: Migration 422 — `(prefixo, genitive label, the marco it cannot be)`.
_TERMOS_PRAZOS_MARCO: tuple[tuple[str, str, str], ...] = (
    ("financiamento_prazo", "do prazo do financiamento", marcos_prazo.MARCO_CONTRATO_FINANCIAMENTO),
    ("escritura_prazo", "do prazo da escritura", marcos_prazo.MARCO_ESCRITURA),
)
#: One clause's special-conditions text (migration 207) — a few pages at most.
_CLAUSULA_EXTRA_TEXTO_MAX = 8000
_TERMOS_TEXTO: tuple[str, ...] = (
    "permuta_obrigacoes_entrega", "itens_integrantes", "obrigacoes_vendedor",
    "confissao_garantia",
)
#: Prazos in days: 0 is meaningful ("imediata"), negative is not.
_TERMOS_PRAZOS: dict[str, str] = {
    "posse_prazo_dias": "o prazo de posse",
    "permuta_posse_prazo_dias": "o prazo de posse do imóvel da permuta",
    "onus_prazo_dias": "o prazo de quitação do ônus",
}

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_UF_RE = re.compile(r"^[A-Z]{2}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _t(client: Any, name: str):
    return table_reads.table(client, name)


def _dec(value: Any) -> Optional[Decimal]:
    """Coerce to `Decimal` via `str`, never via `float` — same rationale as
    `negociacao_service._dec`: PostgREST hands numerics back as strings or
    floats depending on the driver, and `Decimal(0.07)` is not `0.07`."""
    if value is None or value == "":
        return None
    return Decimal(str(value))


def _texto(value: Any) -> Optional[str]:
    """Stripped text; blank is `None` — a cleared field, not an empty string
    a contract would print."""
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def _somar_meses(d: date, meses: int) -> date:
    """`d` plus `meses` calendar months, clamping the day to the target
    month's length (31 Jan + 1 mês -> 28/29 Fev, never a `ValueError`).

    Stdlib-only (`calendar.monthrange`) — this module intentionally does not
    add `python-dateutil` as a dependency for one date computation; it is not
    currently installed for this product (unlike `erp-imobiliario`, whose
    `contratos_service.gerar_parcelas` uses `dateutil.relativedelta` for the
    identical shape).
    """
    mes_total = d.month - 1 + meses
    ano = d.year + mes_total // 12
    mes = mes_total % 12 + 1
    dia = min(d.day, calendar.monthrange(ano, mes)[1])
    return date(ano, mes, dia)


# ─── favorecidos ──────────────────────────────────────────────────────────


def _favorecido_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "cpf_cnpj": row.get("cpf_cnpj"),
        "banco": row.get("banco"),
        "agencia": row.get("agencia"),
        "conta": row.get("conta"),
        "pix": row.get("pix"),
        #: Migration 251 — the registry entry this row references (NULL = typed
        #: on the card). When set, the values above are the registry's.
        "favorecido_id": row.get("favorecido_id"),
        # S2 contract §C.6/§H5 — NULL for every favorecido typed by hand
        # (unchanged behaviour); set when the Quadro Resumo's seller credit
        # account filled this row.
        "origem": row.get("origem"),
        "documento_id": row.get("documento_id"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def _listar_favorecidos_rows(client: Any, org_id: UUID, atendimento_id: UUID) -> list[dict]:
    rows = table_reads.paged_rows(
        client, TABLE_FAVORECIDOS, org_id,
        eq_filters={"atendimento_id": str(atendimento_id)},
    )
    rows.sort(key=lambda r: r["created_at"])
    return _sobrepor_registro(client, org_id, rows)


#: The payee columns a linked card row takes from the registry.
_CAMPOS_DO_REGISTRO: tuple[str, ...] = ("nome", "cpf_cnpj", "banco", "agencia", "conta", "pix")


def _sobrepor_registro(client: Any, org_id: UUID, rows: list[dict]) -> list[dict]:
    """Migration 251 — REFERENCE semantics: a card row linked to the registry
    reads the registry's CURRENT payee values (a corrected account reaches
    every open card); an unlinked row, or one whose registry entry vanished,
    keeps its own columns. A key present on the registry row wins even when
    blank — a cleared registry field must not resurrect a stale card copy."""
    ids = [str(r["favorecido_id"]) for r in rows if r.get("favorecido_id")]
    if not ids:
        return rows
    registro = {
        str(r["id"]): r
        for r in table_reads.in_batched_rows(
            client, TABLE_REGISTRO_FAVORECIDOS, org_id, "id", ids
        )
    }
    out: list[dict] = []
    for r in rows:
        reg = registro.get(str(r.get("favorecido_id") or ""))
        if reg is None:
            out.append(r)
        else:
            out.append({**r, **{c: reg.get(c) for c in _CAMPOS_DO_REGISTRO}})
    return out


def _exigir_favorecido(
    client: Any, org_id: UUID, atendimento_id: UUID, favorecido_id: UUID
) -> dict:
    """404 for a wrong org, a wrong atendimento, or an unknown id — same
    non-distinguishing shape `contratos_service._exigir_contrato` uses."""
    rows = (
        _t(client, TABLE_FAVORECIDOS)
        .select("*")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", str(atendimento_id))
        .eq("id", str(favorecido_id))
        .execute()
    ).data or []
    if not rows:
        raise NotFoundError(TABLE_FAVORECIDOS, str(favorecido_id))
    return rows[0]


def _favorecido_canonico(valores: dict) -> dict:
    """`cpf_cnpj` is stored in its canonical PUNCTUATED form when it fits its
    type (owner rule 2026-10-01, `canonical-identifiers`); as typed otherwise.
    Agência/conta typed inside `banco` move to their own fields
    (`banco_texto.com_banco_separado`)."""
    if "banco" in valores:
        valores = com_banco_separado(valores)
    if "cpf_cnpj" not in valores:
        return valores
    return {**valores, "cpf_cnpj": idf.canonico_cpf_cnpj(valores["cpf_cnpj"])}


def criar_favorecido(
    client: Any, org_id: UUID, cliente_id: UUID, *, valores: dict,
    usuario_id: Optional[UUID],
) -> dict:
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    row = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "atendimento_id": str(atendimento_id),
        **_favorecido_canonico(
            {k: valores.get(k) for k in _FAVORECIDO_CAMPOS_EDITAVEIS if k in valores}
        ),
        "created_at": _now(),
        "created_por": str(usuario_id) if usuario_id else None,
    }
    _t(client, TABLE_FAVORECIDOS).insert(row).execute()
    return obter_estruturada(client, org_id, cliente_id)


def atualizar_favorecido(
    client: Any, org_id: UUID, cliente_id: UUID, favorecido_id: UUID, *,
    valores: dict, usuario_id: Optional[UUID],
) -> dict:
    """🔴 Reverse of `negociacao_extracao_service._aplicar_favorecido_
    vendedor`'s machine-write reset (audit finding, 2026-09-28): a HUMAN
    editing a favorecido through this route owns the result — `origem=
    'manual'`, confirmed-by-construction (the editor IS the confirming
    party), the same posture every other D1 surface's human PATCH takes in
    this product. Before this fix a human edit left `origem`/`confirmado_*`
    exactly as the machine last set them, so a vision-read row a person had
    just corrected by hand kept reading as unconfirmed/machine-sourced.
    Only stamped when the PATCH actually touches an editable field — a
    body with none of `_FAVORECIDO_CAMPOS_EDITAVEIS` is a no-op on
    provenance too.
    """
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    atual = _exigir_favorecido(client, org_id, atendimento_id, favorecido_id)
    patch = _favorecido_canonico(
        {k: v for k, v in valores.items() if k in _FAVORECIDO_CAMPOS_EDITAVEIS}
    )
    if atual.get("favorecido_id") and patch:
        # Migration 251: a linked row READS the registry, so a card-level edit
        # would be silently invisible — refuse and say where to edit instead.
        raise ConflictError(
            "este favorecido vem do cadastro da organização; edite-o em Favorecidos"
        )
    now = _now()
    patch["updated_at"] = now
    patch["updated_por"] = str(usuario_id) if usuario_id else None
    if patch.keys() - {"updated_at", "updated_por"}:
        patch["origem"] = "manual"
        patch["confirmado_por"] = str(usuario_id) if usuario_id else None
        patch["confirmado_em"] = now
    _t(client, TABLE_FAVORECIDOS).update(patch).eq("org_id", str(org_id)).eq(
        "id", str(favorecido_id)
    ).execute()
    return obter_estruturada(client, org_id, cliente_id)


def remover_favorecido(
    client: Any, org_id: UUID, cliente_id: UUID, favorecido_id: UUID,
) -> None:
    """204, no body — same convention `contratos_service.remover_contrato`
    uses for a delete on this module."""
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    _exigir_favorecido(client, org_id, atendimento_id, favorecido_id)
    # Hard delete — no soft-delete column on this table (unlike the LGPD
    # document tables): a favorecido is a term of the deal, not a file with
    # an access log to preserve. Any parcela / intermediário pointing at it
    # goes NULL via the migrations' `ON DELETE SET NULL`, never orphaned or
    # blocked.
    _t(client, TABLE_FAVORECIDOS).delete().eq("org_id", str(org_id)).eq(
        "id", str(favorecido_id)
    ).execute()


# ─── intermediários ───────────────────────────────────────────────────────


def _intermediario_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "corretor_id": row.get("corretor_id"),
        "nome": row["nome"],
        "creci": row.get("creci"),
        "tipo": row.get("tipo", "percentual"),
        "valor": None if row.get("valor") is None else str(_dec(row.get("valor"))),
        #: Migration 162 — old rows (pre-162, or written by a stale worker)
        #: read as the table's original, only-ever meaning: a qualified,
        #: CRECI-required party.
        "natureza": row.get("natureza") or "intermediario",
        "papel": row.get("papel"),
        **{campo: row.get(campo) for campo in _INTERMEDIARIO_QUALIFICACAO},
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def _listar_intermediarios_rows(client: Any, org_id: UUID, atendimento_id: UUID) -> list[dict]:
    rows = table_reads.paged_rows(
        client, TABLE_INTERMEDIARIOS, org_id,
        eq_filters={"atendimento_id": str(atendimento_id)},
    )
    rows.sort(key=lambda r: r["created_at"])
    return rows


def _exigir_intermediario(
    client: Any, org_id: UUID, atendimento_id: UUID, intermediario_id: UUID
) -> dict:
    rows = (
        _t(client, TABLE_INTERMEDIARIOS)
        .select("*")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", str(atendimento_id))
        .eq("id", str(intermediario_id))
        .execute()
    ).data or []
    if not rows:
        raise NotFoundError(TABLE_INTERMEDIARIOS, str(intermediario_id))
    return rows[0]


def _validar_intermediario_valor(tipo: str, valor: Optional[Decimal]) -> None:
    """The DB CHECK has the same rule. This exists so the caller gets a
    named, actionable 400 instead of a driver-level 500 — same posture as
    `negociacao_service._validar_split`."""
    if valor is None:
        return
    if tipo == "percentual" and not (Decimal("0") <= valor <= Decimal("100")):
        raise ValidationError_(
            "valor percentual deve estar entre 0 e 100", field="valor"
        )
    if tipo == "valor_fixo" and valor < 0:
        raise ValidationError_("valor fixo não pode ser negativo", field="valor")


def _validar_natureza(natureza: str, corretor_id: Optional[str]) -> None:
    """Migration 162 ships no matching DB CHECK (see its header) — these two
    rules are enforced HERE, at the service layer, plus the Pydantic
    `Literal` at the API boundary for the vocabulary itself. Named,
    actionable 400s, same posture as `_validar_intermediario_valor`."""
    if natureza not in NATUREZAS_INTERMEDIARIO:
        raise ValidationError_(
            f"natureza inválida: {natureza!r}. Permitidos: "
            f"{', '.join(NATUREZAS_INTERMEDIARIO)}",
            field="natureza",
        )
    if corretor_id and natureza != "intermediario":
        raise ValidationError_(
            "um intermediário vinculado a um corretor cadastrado "
            "(corretor_id) não pode ter natureza 'parceiro_split'",
            field="natureza",
        )


def _normalizar_documento(bruto: str) -> tuple[str, str]:
    """`(documento normalizado, 'pf'|'pj')`, or a named 400.

    Eleven digits is a CPF, fourteen characters a CNPJ (alphanumeric since
    July 2026 — see `noctusai_lib.integrations.documents.cnpj`). Check digits
    are verified: a typo'd document printed into a contract qualifies the
    wrong person.
    """
    s = cnpj.normalize(bruto)
    # Stored in the canonical PUNCTUATED form (`canonical-identifiers`, owner
    # rule 2026-10-01) — the contract generator reads digits back out of it
    # (`frases.documento` → `so_digitos`), so the printed contract is unchanged.
    if len(s) == 11 and s.isdigit():
        if not cpf.is_valid(s):
            raise ValidationError_(
                "CPF inválido: os dígitos verificadores não conferem",
                field="documento",
            )
        return ident_primitives.canonico("cpf", s) or s, "pf"
    if len(s) == 14:
        if not cnpj.is_valid(s):
            raise ValidationError_(
                "CNPJ inválido: os dígitos verificadores não conferem",
                field="documento",
            )
        return ident_primitives.canonico("cnpj", s) or s, "pj"
    raise ValidationError_(
        "documento deve ser um CPF (11 dígitos) ou um CNPJ (14 caracteres)",
        field="documento",
    )


def _normalizar_qualificacao(
    client: Any, org_id: UUID, atendimento_id: UUID, valores: dict,
    atual: Optional[dict],
) -> dict:
    """The PF/PJ qualification fields (114) present in `valores`, validated
    and normalised. `atual` is the stored row on an update (None on create) —
    `pessoa_tipo` and `documento` are checked against each other using the
    value that will be stored, whichever side of the pair the caller sent."""
    atual = atual or {}
    out: dict = {}

    for campo in (
        "email", "representante_nome", "endereco_logradouro", "endereco_numero",
        "endereco_complemento", "endereco_bairro", "endereco_cidade",
        "representante_creci_regiao",
    ):
        if campo in valores:
            out[campo] = _texto(valores[campo])
    if out.get("email") and not _EMAIL_RE.match(out["email"]):
        raise ValidationError_("e-mail inválido", field="email")

    if "endereco_uf" in valores:
        uf = _texto(valores["endereco_uf"])
        if uf is not None:
            uf = uf.upper()
            if not _UF_RE.match(uf):
                raise ValidationError_("UF deve ter 2 letras", field="endereco_uf")
        out["endereco_uf"] = uf

    if "endereco_cep" in valores:
        cep = _texto(valores["endereco_cep"])
        if cep is not None:
            cep = re.sub(r"\D", "", cep)
            if len(cep) != 8:
                raise ValidationError_("CEP deve ter 8 dígitos", field="endereco_cep")
            cep = ident_primitives.canonico("cep", cep) or cep
        out["endereco_cep"] = cep

    if "representante_cpf" in valores:
        rep = _texto(valores["representante_cpf"])
        if rep is not None:
            if not cpf.is_valid(rep):
                raise ValidationError_(
                    "CPF do representante inválido: os dígitos verificadores não conferem",
                    field="representante_cpf",
                )
            rep = ident_primitives.canonico("cpf", rep) or cpf.only_digits(rep)
        out["representante_cpf"] = rep

    if "representante_creci" in valores:
        # Migration 285 — the representative is a PERSON: their CRECI must
        # carry the printed F suffix (a J here is the company's, already on
        # `creci`). Stored in the seed's canonical form.
        creci = _texto(valores["representante_creci"])
        if creci is not None:
            lido = ident_primitives.validar_creci(creci)
            if not lido.valido or (lido.partes or {}).get("tipo") != "F":
                raise ValidationError_(
                    "CRECI do representante inválido: informe o CRECI da pessoa, "
                    "com o sufixo F (ex.: 145830-F)",
                    field="representante_creci",
                )
            creci = lido.canonico
        out["representante_creci"] = creci

    if "favorecido_id" in valores:
        if valores["favorecido_id"]:
            _exigir_favorecido(
                client, org_id, atendimento_id, UUID(str(valores["favorecido_id"]))
            )
            out["favorecido_id"] = str(valores["favorecido_id"])
        else:
            out["favorecido_id"] = None

    pessoa_tipo = (
        valores.get("pessoa_tipo") if "pessoa_tipo" in valores
        else atual.get("pessoa_tipo")
    )
    if pessoa_tipo is not None and pessoa_tipo not in PESSOA_TIPOS:
        raise ValidationError_(
            f"pessoa_tipo inválido: {pessoa_tipo!r}. Permitidos: pf, pj",
            field="pessoa_tipo",
        )
    documento = atual.get("documento")
    if "documento" in valores:
        bruto = _texto(valores["documento"])
        if bruto is None:
            documento = None
        else:
            documento, tipo_do_documento = _normalizar_documento(bruto)
            # The document says which kind of person this is when the caller
            # did not — never the other way round (see the mismatch below).
            if pessoa_tipo is None and "pessoa_tipo" not in valores:
                pessoa_tipo = tipo_do_documento
                out["pessoa_tipo"] = pessoa_tipo
        out["documento"] = documento
    if "pessoa_tipo" in valores:
        out["pessoa_tipo"] = pessoa_tipo

    if documento:
        esperado = "pf" if len(cnpj.normalize(documento)) == 11 else "pj"
        if pessoa_tipo is None:
            raise ValidationError_(
                "informe se o intermediário é pessoa física (pf) ou jurídica (pj)",
                field="pessoa_tipo",
            )
        if pessoa_tipo != esperado:
            raise ValidationError_(
                "pessoa física exige CPF (11 dígitos)" if pessoa_tipo == "pf"
                else "pessoa jurídica exige CNPJ (14 caracteres)",
                field="documento",
            )
    return out


def criar_intermediario(
    client: Any, org_id: UUID, cliente_id: UUID, *, valores: dict,
    usuario_id: Optional[UUID],
) -> dict:
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    tipo = valores.get("tipo") or "percentual"
    corretor_id = valores.get("corretor_id")
    natureza = valores.get("natureza") or "intermediario"
    _validar_intermediario_valor(tipo, _dec(valores.get("valor")))
    _validar_natureza(natureza, str(corretor_id) if corretor_id else None)
    # A create body is `model_dump()`ed, so every omitted field arrives as
    # None — on a CREATE that means "not sent" (nothing to clear), and
    # treating it as an explicit null would stop `pessoa_tipo` being inferred
    # from the documento.
    qualificacao = _normalizar_qualificacao(
        client, org_id, atendimento_id,
        {k: v for k, v in valores.items() if v is not None}, None,
    )
    row = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "atendimento_id": str(atendimento_id),
        "corretor_id": (
            str(valores["corretor_id"]) if valores.get("corretor_id") else None
        ),
        "nome": valores["nome"],
        "creci": valores.get("creci"),
        "tipo": tipo,
        "valor": (
            str(_dec(valores["valor"])) if valores.get("valor") is not None else None
        ),
        # Migration 162 — see `_validar_natureza` for the corretor_id pairing
        # rule and `derivacao.py::_intermediacao` for the readiness gate this
        # unlocks.
        "natureza": natureza,
        "papel": valores.get("papel"),
        **{campo: qualificacao.get(campo) for campo in _INTERMEDIARIO_QUALIFICACAO},
        "created_at": _now(),
        "created_por": str(usuario_id) if usuario_id else None,
    }
    _t(client, TABLE_INTERMEDIARIOS).insert(row).execute()
    return obter_estruturada(client, org_id, cliente_id)


def atualizar_intermediario(
    client: Any, org_id: UUID, cliente_id: UUID, intermediario_id: UUID, *,
    valores: dict, usuario_id: Optional[UUID],
) -> dict:
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    atual = _exigir_intermediario(client, org_id, atendimento_id, intermediario_id)

    for campo in ("nome", "tipo", "natureza"):
        if campo in valores and valores[campo] is None:
            raise ValidationError_(f"{campo} não pode ser nulo", field=campo)

    tipo = valores.get("tipo", atual.get("tipo", "percentual"))
    if "valor" in valores:
        _validar_intermediario_valor(tipo, _dec(valores.get("valor")))

    # Effective natureza/corretor_id AFTER this patch — whichever side of the
    # pair the caller did not send keeps its stored value, same treatment
    # `_normalizar_qualificacao` gives `pessoa_tipo` vs `documento`.
    natureza_efetiva = valores.get(
        "natureza", atual.get("natureza") or "intermediario"
    )
    corretor_id_efetivo = (
        valores["corretor_id"] if "corretor_id" in valores
        else atual.get("corretor_id")
    )
    if "natureza" in valores or "corretor_id" in valores:
        _validar_natureza(
            natureza_efetiva,
            str(corretor_id_efetivo) if corretor_id_efetivo else None,
        )

    patch: dict = _normalizar_qualificacao(
        client, org_id, atendimento_id, valores, atual
    )
    for campo in ("corretor_id", "nome", "creci", "tipo", "valor", "natureza", "papel"):
        if campo not in valores:
            continue
        if campo == "corretor_id":
            patch[campo] = str(valores[campo]) if valores[campo] else None
        elif campo == "valor":
            patch[campo] = (
                str(_dec(valores[campo])) if valores[campo] is not None else None
            )
        else:
            patch[campo] = valores[campo]
    patch["updated_at"] = _now()
    patch["updated_por"] = str(usuario_id) if usuario_id else None
    _t(client, TABLE_INTERMEDIARIOS).update(patch).eq("org_id", str(org_id)).eq(
        "id", str(intermediario_id)
    ).execute()
    return obter_estruturada(client, org_id, cliente_id)


def remover_intermediario(
    client: Any, org_id: UUID, cliente_id: UUID, intermediario_id: UUID,
) -> None:
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    _exigir_intermediario(client, org_id, atendimento_id, intermediario_id)
    _t(client, TABLE_INTERMEDIARIOS).delete().eq("org_id", str(org_id)).eq(
        "id", str(intermediario_id)
    ).execute()


# ─── permuta: parcela <-> permuta_ativos (114) ────────────────────────────


def _links_por_parcela(
    client: Any, org_id: UUID, parcela_ids: Iterable[str]
) -> dict[str, list[str]]:
    """`{parcela_id: [permuta_ativo_id, ...]}` for the given parcelas, in
    link-creation order. Batched `.in_()` (URL-length cap) over the seed pager
    (row cap) — `KB § PATTERNS/backend/postgrest-row-cap.md`."""
    ids = [str(p) for p in parcela_ids]
    mapa: dict[str, list[str]] = {pid: [] for pid in ids}
    if not ids:
        return mapa
    rows: list[dict] = []
    for lote in table_reads.batched(ids):
        rows.extend(
            table_reads.paged_rows(
                client, TABLE_PARCELA_PERMUTA_ATIVOS, org_id,
                refine=lambda q, lote=lote: q.in_("parcela_id", lote),
            )
        )
    rows.sort(key=lambda r: r.get("created_at") or "")
    for r in rows:
        mapa.setdefault(str(r["parcela_id"]), []).append(str(r["permuta_ativo_id"]))
    return mapa


def _validar_ativos_permuta(
    client: Any, org_id: UUID, atendimento_id: UUID, ativo_ids: Iterable[Any],
    *, parcela_id: Optional[UUID] = None,
) -> list[str]:
    """The de-duplicated ids, once each is proven linkable:

    - 404 naming the id for an unknown ativo OR one of another org (the same
      non-distinguishing shape every `_exigir_*` here uses — RLS-shaped);
    - 400 when the ativo is not `natureza='permuta_imovel'` — a catalog
      listing or an automobile is not currency this contract can print;
    - 400 when the ativo already pays ANOTHER parcela of this deal.

    The DB trigger in migration 114 holds the first two for writers that
    bypass this; the third is service-only (see that header).
    """
    unicos = list(dict.fromkeys(str(a) for a in ativo_ids))
    if not unicos:
        return []
    encontrados: dict[str, dict] = {}
    for lote in table_reads.batched(unicos):
        # postgrest-unbounded-ok: `id` is the primary key and `lote` is one
        # `batched()` chunk, so the result has at most len(lote) rows.
        rows = (
            _t(client, "permuta_ativos")
            .select("id, natureza")
            .eq("org_id", str(org_id))
            .in_("id", lote)
            .execute()
        ).data or []
        encontrados.update({str(r["id"]): r for r in rows})
    for ativo_id in unicos:
        linha = encontrados.get(ativo_id)
        if linha is None:
            raise NotFoundError("permuta_ativos", ativo_id)
        if linha.get("natureza") != NATUREZA_PERMUTA_PAGAMENTO:
            raise ValidationError_(
                f"o ativo {ativo_id} não é um imóvel de permuta "
                "(natureza permuta_imovel) e não pode pagar uma parcela",
                field="permuta_ativo_ids",
            )

    outras = [
        str(p["id"]) for p in _listar_parcelas_rows(client, org_id, atendimento_id)
        if str(p["id"]) != str(parcela_id)
    ]
    em_uso = {
        a for lista in _links_por_parcela(client, org_id, outras).values()
        for a in lista
    }
    for ativo_id in unicos:
        if ativo_id in em_uso:
            raise ValidationError_(
                f"o imóvel de permuta {ativo_id} já está vinculado a outra "
                "parcela desta negociação",
                field="permuta_ativo_ids",
            )
    return unicos


def _gravar_links(
    client: Any, org_id: UUID, parcela_id: str, ativo_ids: list[str],
    *, usuario_id: Optional[UUID],
) -> None:
    if not ativo_ids:
        return
    _t(client, TABLE_PARCELA_PERMUTA_ATIVOS).insert([
        {
            "id": str(uuid4()),
            "org_id": str(org_id),
            "parcela_id": str(parcela_id),
            "permuta_ativo_id": ativo_id,
            "created_at": _now(),
            "created_por": str(usuario_id) if usuario_id else None,
        }
        for ativo_id in ativo_ids
    ]).execute()


def _apagar_links(client: Any, org_id: UUID, parcela_id: Any) -> None:
    _t(client, TABLE_PARCELA_PERMUTA_ATIVOS).delete().eq("org_id", str(org_id)).eq(
        "parcela_id", str(parcela_id)
    ).execute()


# ─── one parcela, several favorecidos (192) ───────────────────────────────


def _divisao_por_parcela(
    client: Any, org_id: UUID, parcela_ids: Iterable[str]
) -> dict[str, list[dict]]:
    """`{parcela_id: [share row, ...]}` in `ordem`. Same batched + paged read
    as `_links_por_parcela`."""
    ids = [str(p) for p in parcela_ids]
    mapa: dict[str, list[dict]] = {pid: [] for pid in ids}
    if not ids:
        return mapa
    rows: list[dict] = []
    for lote in table_reads.batched(ids):
        rows.extend(
            table_reads.paged_rows(
                client, TABLE_PARCELA_FAVORECIDOS, org_id,
                refine=lambda q, lote=lote: q.in_("parcela_id", lote),
            )
        )
    rows.sort(key=lambda r: (r.get("ordem", 0), r.get("created_at") or ""))
    for r in rows:
        mapa.setdefault(str(r["parcela_id"]), []).append(r)
    return mapa


def _divisao_out(row: dict) -> dict:
    valor = _dec(row.get("valor"))
    percentual = _dec(row.get("percentual"))
    return {
        "id": row["id"],
        "favorecido_id": row.get("favorecido_id"),
        "valor": None if valor is None else str(valor),
        "percentual": None if percentual is None else str(percentual),
        "ordem": row.get("ordem", 0),
    }


def _validar_divisao(
    client: Any, org_id: UUID, atendimento_id: UUID, *, tipo: str,
    favorecido_id: Any, entradas: list[dict],
) -> list[dict]:
    """The split, once each share is proven well-formed. Refuses (400) what
    is WRONG — never what is merely missing (an amount still blank is the
    generator's `faltando`, and Σ shares ≠ parcela is its bloqueio, because
    terms are drafted over several sittings):

    - a split on a tipo that is not paid into an account;
    - a split of ONE share (that is `favorecido_id`);
    - a parcela carrying both `favorecido_id` and a split;
    - a share with both `valor` and `percentual`, or shares mixing the two;
    - the same favorecido twice;
    - a favorecido of another deal (404, `_exigir_favorecido`).
    """
    if not entradas:
        return []
    if tipo not in TIPOS_PARCELA_COM_FAVORECIDO:
        raise ValidationError_(
            "só parcelas de sinal, intermediária, direta ou saldo podem ser "
            "divididas entre favorecidos",
            field="favorecidos_divisao",
        )
    if len(entradas) < 2:
        raise ValidationError_(
            "uma divisão precisa de pelo menos dois favorecidos — para um só, "
            "use o favorecido da parcela",
            field="favorecidos_divisao",
        )
    if favorecido_id:
        raise ValidationError_(
            "a parcela já tem um favorecido único — remova-o (favorecido_id "
            "nulo) para dividi-la entre favorecidos",
            field="favorecidos_divisao",
        )
    normalizadas: list[dict] = []
    vistos: set[str] = set()
    tipos_valor: set[str] = set()
    for i, bruta in enumerate(entradas):
        # A PATCH hands over the body models themselves, a POST their dump.
        e = bruta.model_dump(mode="json") if hasattr(bruta, "model_dump") else bruta
        fav = str(e["favorecido_id"])
        if fav in vistos:
            raise ValidationError_(
                f"o favorecido {fav} aparece duas vezes na divisão",
                field="favorecidos_divisao",
            )
        vistos.add(fav)
        _exigir_favorecido(client, org_id, atendimento_id, UUID(fav))
        valor = _dec(e.get("valor"))
        percentual = _dec(e.get("percentual"))
        if valor is not None and percentual is not None:
            raise ValidationError_(
                "cada favorecido da divisão recebe um valor OU um percentual, não os dois",
                field="favorecidos_divisao",
            )
        if valor is not None:
            tipos_valor.add("valor")
        if percentual is not None:
            tipos_valor.add("percentual")
        normalizadas.append(
            {"favorecido_id": fav, "valor": valor, "percentual": percentual, "ordem": i}
        )
    if len(tipos_valor) > 1:
        raise ValidationError_(
            "a divisão mistura valores e percentuais — use só um dos dois",
            field="favorecidos_divisao",
        )
    return normalizadas


def _gravar_divisao(
    client: Any, org_id: UUID, parcela_id: str, entradas: list[dict],
    *, usuario_id: Optional[UUID],
) -> None:
    if not entradas:
        return
    _t(client, TABLE_PARCELA_FAVORECIDOS).insert([
        {
            "id": str(uuid4()),
            "org_id": str(org_id),
            "parcela_id": str(parcela_id),
            "favorecido_id": e["favorecido_id"],
            "valor": None if e["valor"] is None else str(e["valor"]),
            "percentual": None if e["percentual"] is None else str(e["percentual"]),
            "ordem": e["ordem"],
            "created_at": _now(),
            "created_por": str(usuario_id) if usuario_id else None,
        }
        for e in entradas
    ]).execute()


def _apagar_divisao(client: Any, org_id: UUID, parcela_id: Any) -> None:
    _t(client, TABLE_PARCELA_FAVORECIDOS).delete().eq("org_id", str(org_id)).eq(
        "parcela_id", str(parcela_id)
    ).execute()


def _validar_valor_fgts(tipo: str, valor: Optional[Decimal], valor_fgts: Optional[Decimal]) -> None:
    """[Migration 192] The FGTS portion lives on the financiamento parcela
    (the office's signed wording: "onde será utilizado {FGTS} … e {FIN} por
    meio de recursos de financiamento"), so it must be a strict part of it:
    the DB CHECK holds `> 0` + tipo; `< valor` is checked here (valor is
    nullable since 171, so a CHECK could not)."""
    if valor_fgts is None:
        return
    if tipo != "financiamento":
        raise ValidationError_(
            "o valor de FGTS só existe na parcela de financiamento", field="valor_fgts"
        )
    if valor_fgts <= 0:
        raise ValidationError_("o valor de FGTS precisa ser positivo", field="valor_fgts")
    if valor is not None and valor_fgts >= valor:
        raise ValidationError_(
            "o valor de FGTS precisa ser menor que o valor da parcela de financiamento "
            "(o restante é o valor financiado)",
            field="valor_fgts",
        )


# ─── parcelas ─────────────────────────────────────────────────────────────


def _normalizar_vencimento(
    vencimento: Optional[str], precisao: Optional[str]
) -> tuple[Optional[str], str]:
    """(vencimento, precisao) as stored. [Migration 294] 'mes' needs a date and
    keeps only year+month (normalised to the 1st); no date => always 'dia'."""
    precisao = precisao or "dia"
    if precisao not in ("dia", "mes"):
        raise ValidationError_("precisão de vencimento inválida", field="vencimento_precisao")
    if not vencimento:
        if precisao == "mes":
            raise ValidationError_(
                "informe o mês do prazo", field="vencimento"
            )
        return None, "dia"
    try:
        d = date.fromisoformat(vencimento)
    except ValueError:
        raise ValidationError_("vencimento inválido", field="vencimento") from None
    if precisao == "mes":
        d = d.replace(day=1)
    return d.isoformat(), precisao


def _normalizar_momento(
    vencimento: Optional[str], precisao: Optional[str],
    marco: Optional[str], prazo_dias: Any,
) -> dict:
    """The four "when is it due" columns as stored (migrations 294 + 422).

    A calendar `vencimento` with no marco IS the 'data' marco. An EVENT marco
    ("na assinatura da escritura") carries no date — sending both is two
    answers to one question, refused. `prazo_dias` (dias corridos counted
    from the marco) only exists on an event marco (`marcos_prazo.validar`)."""
    if marco is None and vencimento:
        marco = marcos_prazo.MARCO_DATA
    marco, prazo_dias, _ = marcos_prazo.validar(
        marco, prazo_dias, vencimento if marco == marcos_prazo.MARCO_DATA else None,
        campo_marco="vencimento_marco", campo_prazo="vencimento_prazo_dias",
        campo_data="vencimento", rotulo="do vencimento da parcela",
    )
    if marco != marcos_prazo.MARCO_DATA:
        if vencimento:
            raise ValidationError_(
                "a parcela vence em um marco (assinatura, boleto…) — não informe também uma data",
                field="vencimento",
            )
        if precisao == "mes":
            raise ValidationError_(
                "a precisão por mês só se aplica a um vencimento em data",
                field="vencimento_precisao",
            )
        return {
            "vencimento": None, "vencimento_precisao": "dia",
            "vencimento_marco": marco, "vencimento_prazo_dias": prazo_dias,
        }
    venc, precisao_n = _normalizar_vencimento(vencimento, precisao)
    return {
        "vencimento": venc, "vencimento_precisao": precisao_n,
        "vencimento_marco": marco, "vencimento_prazo_dias": None,
    }


def _parcela_out(
    row: dict, links: dict[str, list[str]],
    divisao: Optional[dict[str, list[dict]]] = None,
) -> dict:
    valor = _dec(row.get("valor"))
    valor_fgts = _dec(row.get("valor_fgts"))
    return {
        "id": row["id"],
        "tipo": row["tipo"],
        # 🔴 `None`, not `"0"` — migration 171 made `valor` nullable so a D2
        # reject on a machine-sourced parcela can empty it without deleting
        # the row (`derivacao.py` already treats `valor is None` as falta).
        # Coercing to `"0"` here would silently hide a real falta as a
        # deal worth nothing.
        "valor": None if valor is None else str(valor),
        "vencimento": row.get("vencimento"),
        "vencimento_precisao": row.get("vencimento_precisao") or "dia",
        # Migration 422 — 'data' for a legacy row with a calendar vencimento.
        "vencimento_marco": marcos_prazo.marco_efetivo_parcela(row),
        "vencimento_prazo_dias": row.get("vencimento_prazo_dias"),
        "evento": row.get("evento"),
        "forma_pagamento": row.get("forma_pagamento"),
        "favorecido_id": row.get("favorecido_id"),
        "confissao_divida": bool(row.get("confissao_divida", False)),
        "dispara_corretagem": bool(row.get("dispara_corretagem", False)),
        "permuta_ativo_ids": list(links.get(str(row["id"]), [])),
        # Migration 192 — the FGTS portion of a financiamento parcela, and
        # the split of a parcela among several favorecidos.
        "valor_fgts": None if valor_fgts is None else str(valor_fgts),
        "favorecidos_divisao": [
            _divisao_out(r) for r in (divisao or {}).get(str(row["id"]), [])
        ],
        "ordem": row.get("ordem", 0),
        # S2 contract §E5.5 — `None` for every parcela created before
        # migration 171 or typed by hand; `derivado` for the H4 suggestion.
        "origem": row.get("origem"),
        "documento_id": row.get("documento_id"),
        "extraido_em": row.get("extraido_em"),
        "confirmado_por": row.get("confirmado_por"),
        "confirmado_em": row.get("confirmado_em"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def _listar_parcelas_rows(client: Any, org_id: UUID, atendimento_id: UUID) -> list[dict]:
    rows = table_reads.paged_rows(
        client, TABLE_PARCELAS, org_id,
        eq_filters={"atendimento_id": str(atendimento_id)},
    )
    rows.sort(key=lambda r: (r.get("ordem", 0), r["created_at"]))
    return rows


def _exigir_parcela(
    client: Any, org_id: UUID, atendimento_id: UUID, parcela_id: UUID
) -> dict:
    rows = (
        _t(client, TABLE_PARCELAS)
        .select("*")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", str(atendimento_id))
        .eq("id", str(parcela_id))
        .execute()
    ).data or []
    if not rows:
        raise NotFoundError(TABLE_PARCELAS, str(parcela_id))
    return rows[0]


_MSG_ATIVOS_SO_EM_PERMUTA = (
    "imóveis de permuta só podem ser vinculados a uma parcela do tipo permuta"
)


def criar_parcela(
    client: Any, org_id: UUID, cliente_id: UUID, *, valores: dict,
    usuario_id: Optional[UUID],
) -> dict:
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    if valores.get("favorecido_id"):
        _exigir_favorecido(client, org_id, atendimento_id, UUID(str(valores["favorecido_id"])))

    tipo = valores["tipo"]
    ativos_pedidos = valores.get("permuta_ativo_ids") or []
    if ativos_pedidos and tipo != "permuta":
        raise ValidationError_(_MSG_ATIVOS_SO_EM_PERMUTA, field="permuta_ativo_ids")
    ativos = _validar_ativos_permuta(client, org_id, atendimento_id, ativos_pedidos)
    # Migration 192.
    valor_fgts = _dec(valores.get("valor_fgts"))
    _validar_valor_fgts(tipo, _dec(valores.get("valor")), valor_fgts)
    divisao = _validar_divisao(
        client, org_id, atendimento_id, tipo=tipo,
        favorecido_id=valores.get("favorecido_id"),
        entradas=list(valores.get("favorecidos_divisao") or []),
    )

    momento = _normalizar_momento(
        valores.get("vencimento"), valores.get("vencimento_precisao"),
        valores.get("vencimento_marco"), valores.get("vencimento_prazo_dias"),
    )

    # 🔴 `ordem` is ALWAYS server-computed on create — same "next slot after
    # the current max" rule `dividir_saldo_em_parcelas` already uses for its
    # batch insert (`ordem_base = max(existing) + 1`). Every parcela created
    # through THIS path used to land at the schema default `ordem=0`
    # (`ParcelaCreateBody` never accepted the field, so every single-create
    # parcela tied at 0) — see migration 108's header for why the printed
    # "Parcela 01/02/03" numbering, the `VENCIMENTOS_FORA_DE_ORDEM` derivação
    # blocker, and `posse_marco_parcela_id` all rest on this column actually
    # being distinct per parcela (see migration 144's backfill for existing rows).
    parcelas_atuais = _listar_parcelas_rows(client, org_id, atendimento_id)
    ordem = max((p.get("ordem", 0) for p in parcelas_atuais), default=-1) + 1

    row = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "atendimento_id": str(atendimento_id),
        "tipo": tipo,
        "valor": str(_dec(valores["valor"])),
        **momento,
        "evento": valores.get("evento"),
        "forma_pagamento": valores.get("forma_pagamento"),
        "favorecido_id": (
            str(valores["favorecido_id"]) if valores.get("favorecido_id") else None
        ),
        "confissao_divida": bool(valores.get("confissao_divida", False)),
        "dispara_corretagem": bool(valores.get("dispara_corretagem", False)),
        "valor_fgts": None if valor_fgts is None else str(valor_fgts),
        "ordem": ordem,
        # S2 contract §C.7 — a human-created parcela is 'manual',
        # confirmed-by-construction (same convention every other D1 writer
        # in this product uses).
        "origem": "manual",
        "documento_id": None,
        "extraido_em": None,
        "confirmado_por": str(usuario_id) if usuario_id else None,
        "confirmado_em": _now(),
        "created_at": _now(),
        "created_por": str(usuario_id) if usuario_id else None,
    }
    _t(client, TABLE_PARCELAS).insert(row).execute()
    # After the parcela exists: migration 114's link trigger reads its tipo.
    _gravar_links(client, org_id, row["id"], ativos, usuario_id=usuario_id)
    _gravar_divisao(client, org_id, row["id"], divisao, usuario_id=usuario_id)
    sincronizar_parcela_intermediaria_derivada(client, org_id, cliente_id)
    return obter_estruturada(client, org_id, cliente_id)


def atualizar_parcela(
    client: Any, org_id: UUID, cliente_id: UUID, parcela_id: UUID, *,
    valores: dict, usuario_id: Optional[UUID],
) -> dict:
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    atual = _exigir_parcela(client, org_id, atendimento_id, parcela_id)

    for campo in _PARCELA_CAMPOS_NAO_NULOS:
        if campo in valores and valores[campo] is None:
            raise ValidationError_(f"{campo} não pode ser nulo", field=campo)

    tipo_final = valores.get("tipo", atual["tipo"])
    substituir_links = "permuta_ativo_ids" in valores
    if substituir_links:
        pedidos = valores["permuta_ativo_ids"] or []
        if pedidos and tipo_final != "permuta":
            raise ValidationError_(_MSG_ATIVOS_SO_EM_PERMUTA, field="permuta_ativo_ids")
        links_finais = _validar_ativos_permuta(
            client, org_id, atendimento_id, pedidos, parcela_id=parcela_id
        )
    else:
        links_finais = _links_por_parcela(client, org_id, [str(parcela_id)])[str(parcela_id)]
        if links_finais and tipo_final != "permuta":
            raise ValidationError_(
                "remova os imóveis de permuta desta parcela antes de mudar o tipo",
                field="tipo",
            )

    # Migration 192 — the FGTS portion and the favorecido split are judged
    # on the FINAL row (this PATCH over the stored one), like the links above.
    valor_final = _dec(valores["valor"]) if "valor" in valores else _dec(atual.get("valor"))
    fgts_final = (
        _dec(valores["valor_fgts"]) if "valor_fgts" in valores else _dec(atual.get("valor_fgts"))
    )
    _validar_valor_fgts(tipo_final, valor_final, fgts_final)
    favorecido_final = (
        valores["favorecido_id"] if "favorecido_id" in valores else atual.get("favorecido_id")
    )
    substituir_divisao = "favorecidos_divisao" in valores
    if substituir_divisao:
        divisao_final = _validar_divisao(
            client, org_id, atendimento_id, tipo=tipo_final,
            favorecido_id=favorecido_final,
            entradas=list(valores["favorecidos_divisao"] or []),
        )
    else:
        existente = _divisao_por_parcela(client, org_id, [str(parcela_id)])[str(parcela_id)]
        if existente and favorecido_final:
            raise ValidationError_(
                "a parcela está dividida entre favorecidos — envie favorecidos_divisao "
                "vazia para usar um favorecido único",
                field="favorecido_id",
            )
        if existente and tipo_final not in TIPOS_PARCELA_COM_FAVORECIDO:
            raise ValidationError_(
                "remova a divisão entre favorecidos desta parcela antes de mudar o tipo",
                field="tipo",
            )

    patch: dict = {}
    if any(campo in valores for campo in _PARCELA_CAMPOS_MOMENTO):
        patch.update(_momento_final(atual, valores))
    for campo in _PARCELA_CAMPOS_EDITAVEIS:
        if campo not in valores or campo in _PARCELA_CAMPOS_MOMENTO:
            continue
        if campo == "valor":
            patch[campo] = str(_dec(valores[campo]))
            # S2 contract §C.7 — a human PATCH of `valor` is ALWAYS 'manual',
            # confirmed-by-construction. Without this, a human edit over a
            # machine-pending/derived parcela would keep reading as pending.
            now_prov = _now()
            patch["origem"] = "manual"
            patch["documento_id"] = None
            patch["extraido_em"] = None
            patch["confirmado_por"] = str(usuario_id) if usuario_id else None
            patch["confirmado_em"] = now_prov
        elif campo == "favorecido_id":
            if valores[campo]:
                _exigir_favorecido(client, org_id, atendimento_id, UUID(str(valores[campo])))
                patch[campo] = str(valores[campo])
            else:
                patch[campo] = None
        elif campo == "valor_fgts":
            patch[campo] = None if fgts_final is None else str(fgts_final)
        else:
            patch[campo] = valores[campo]

    patch["updated_at"] = _now()
    patch["updated_por"] = str(usuario_id) if usuario_id else None

    # Write order matters against migration 114's triggers: old links go
    # BEFORE a tipo change away from 'permuta'; new links go AFTER a tipo
    # change to 'permuta'.
    if substituir_links:
        _apagar_links(client, org_id, parcela_id)
    _t(client, TABLE_PARCELAS).update(patch).eq("org_id", str(org_id)).eq(
        "id", str(parcela_id)
    ).execute()
    if substituir_links:
        _gravar_links(client, org_id, str(parcela_id), links_finais, usuario_id=usuario_id)
    if substituir_divisao:
        _apagar_divisao(client, org_id, parcela_id)
        _gravar_divisao(client, org_id, str(parcela_id), divisao_final, usuario_id=usuario_id)
    sincronizar_parcela_intermediaria_derivada(client, org_id, cliente_id)
    return obter_estruturada(client, org_id, cliente_id)


def _momento_final(atual: dict, valores: dict) -> dict:
    """A PATCH's "when is it due" over the stored row (absent = keep).
    A new calendar date without a marco switches the parcela to the 'data'
    marco; clearing the date of a 'data' parcela leaves it unscheduled; a new
    EVENT marco drops the stored date (unless the PATCH also sends one, which
    `_normalizar_momento` refuses as two answers)."""
    marco_atual = marcos_prazo.marco_efetivo_parcela(atual)
    if "vencimento_marco" in valores:
        marco = valores["vencimento_marco"]
    elif "vencimento" in valores:
        if valores["vencimento"]:
            marco = marcos_prazo.MARCO_DATA
        else:
            marco = None if marco_atual == marcos_prazo.MARCO_DATA else marco_atual
    else:
        marco = marco_atual
    if "vencimento" in valores:
        venc = valores["vencimento"]
    else:
        venc = atual.get("vencimento") if marco == marcos_prazo.MARCO_DATA else None
    if "vencimento_precisao" in valores:
        precisao = valores["vencimento_precisao"]
    elif "vencimento" in valores:
        precisao = "dia"  # a new date without a precision is an exact date
    elif marco == marcos_prazo.MARCO_DATA:
        precisao = atual.get("vencimento_precisao")
    else:
        precisao = None
    if "vencimento_prazo_dias" in valores:
        prazo = valores["vencimento_prazo_dias"]
    elif marco == marco_atual and marco in marcos_prazo.MARCOS_EVENTO:
        prazo = atual.get("vencimento_prazo_dias")
    else:
        prazo = None
    return _normalizar_momento(str(venc) if venc else None, precisao, marco, prazo)


def remover_parcela(
    client: Any, org_id: UUID, cliente_id: UUID, parcela_id: UUID,
) -> None:
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    atual = _exigir_parcela(client, org_id, atendimento_id, parcela_id)

    # A parcela named as a posse marco cannot vanish from under the clause
    # that cites it — migration 114's FK is NO ACTION on purpose; this is the
    # named message instead of that FK's 500.
    termos = _termos_linha(client, org_id, atendimento_id) or {}
    for campo, rotulo in (
        ("posse_marco_parcela_id", "da posse"),
        ("permuta_posse_marco_parcela_id", "da posse do imóvel da permuta"),
    ):
        if termos.get(campo) and str(termos[campo]) == str(parcela_id):
            raise ConflictError(
                f"esta parcela é o marco {rotulo} nos termos do negócio — "
                "altere o marco antes de removê-la",
                resource=TABLE_PARCELAS,
            )

    # A sinal payment fact (migration negocio_fechamento) names this parcela: the
    # history would point at nothing, and the closure rule would silently change.
    from app.modules.card_hub import negocio_fechamento_service as negocio

    if negocio.parcela_tem_pagamento(client, org_id, parcela_id):
        raise ConflictError(
            "esta parcela tem pagamento registrado (confirmação de sinal) — "
            "ela não pode ser removida; estorne a confirmação e mantenha a parcela no histórico",
            resource=TABLE_PARCELAS,
        )

    # The DB CASCADEs these; deleting them explicitly first keeps the service
    # correct on its own terms rather than on a side effect.
    _apagar_links(client, org_id, parcela_id)
    _apagar_divisao(client, org_id, parcela_id)
    _t(client, TABLE_PARCELAS).delete().eq("org_id", str(org_id)).eq(
        "id", str(parcela_id)
    ).execute()

    # H4: a user explicitly dismissing the DERIVED suggestion must not see
    # it instantly reappear — only resync when the deleted row was one of
    # the suggestion's OWN inputs (a sinal/financiamento parcela).
    era_sugestao_derivada = (
        atual["tipo"] == TIPO_INTERMEDIARIA and atual.get("origem") == "derivado"
    )
    if not era_sugestao_derivada:
        sincronizar_parcela_intermediaria_derivada(client, org_id, cliente_id)


#: Migration 195's SQL function — the one atomic write of a new parcela order.
RPC_REORDENAR_PARCELAS = "reordenar_negociacao_parcelas"


def reordenar_parcelas(
    client: Any, org_id: UUID, cliente_id: UUID, *,
    parcela_ids: list[UUID], usuario_id: Optional[UUID],
) -> dict:
    """Set every parcela's `ordem` to its position in `parcela_ids` (dense
    0..N-1) — the contract's "Parcela NN" numbering follows. `parcela_ids`
    must be EXACTLY this atendimento's current parcela set (none missing,
    extra or repeated): a stale client must not drop a parcela out of the
    numbering. Checked here for a named 400; migration 195's function checks
    it again and writes the whole order in one transaction (N PATCHes could
    fail halfway and leave two parcelas tied on one `ordem`)."""
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    atuais = {str(r["id"]) for r in _listar_parcelas_rows(client, org_id, atendimento_id)}
    pedidos = [str(i) for i in parcela_ids]
    if len(set(pedidos)) != len(pedidos):
        raise ValidationError_(
            "a nova ordem repete uma parcela", field="parcela_ids"
        )
    if set(pedidos) != atuais:
        raise ValidationError_(
            "a nova ordem deve listar exatamente as parcelas atuais desta "
            "negociação — recarregue a página e tente de novo",
            field="parcela_ids",
        )
    client.rpc(
        RPC_REORDENAR_PARCELAS,
        {
            "p_org_id": str(org_id),
            "p_atendimento_id": str(atendimento_id),
            "p_parcela_ids": pedidos,
            "p_usuario_id": str(usuario_id) if usuario_id else None,
        },
    ).execute()
    return obter_estruturada(client, org_id, cliente_id)


def dividir_saldo_em_parcelas(
    client: Any, org_id: UUID, cliente_id: UUID, *, num_parcelas: int,
    tipo: str, forma_pagamento: Optional[str], favorecido_id: Optional[UUID],
    vencimento_inicial: Optional[str], usuario_id: Optional[UUID],
) -> dict:
    """Auto-suggest an even split of the CURRENT `saldo_nao_alocado` — a
    starting point, never a completeness gate. See this module's header and
    `noctusai_lib.domain.real_estate.parcelamento`."""
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))

    negociacao = negociacao_service.obter(client, org_id, cliente_id)
    valor_negociado = _dec(negociacao.get("valor_negociado"))
    if valor_negociado is None:
        raise ValidationError_(
            "informe o valor negociado antes de dividir o saldo em parcelas",
            field="valor_negociado",
        )
    parcelas_atuais = _listar_parcelas_rows(client, org_id, atendimento_id)
    ja_alocado = sum((_dec(p.get("valor")) or Decimal("0")) for p in parcelas_atuais)
    saldo = valor_negociado - ja_alocado
    if saldo <= 0:
        raise ValidationError_(
            "não há saldo não alocado para dividir", field="num_parcelas"
        )

    if favorecido_id:
        _exigir_favorecido(client, org_id, atendimento_id, favorecido_id)

    valores = dividir_em_parcelas_iguais(saldo, num_parcelas)
    inicio = date.fromisoformat(vencimento_inicial) if vencimento_inicial else None
    ordem_base = max((p.get("ordem", 0) for p in parcelas_atuais), default=-1) + 1

    rows = []
    for i, valor in enumerate(valores):
        vencimento = _somar_meses(inicio, i).isoformat() if inicio else None
        rows.append({
            "id": str(uuid4()),
            "org_id": str(org_id),
            "atendimento_id": str(atendimento_id),
            "tipo": tipo,
            "valor": str(valor),
            "vencimento": vencimento,
            "evento": None,
            "forma_pagamento": forma_pagamento,
            "favorecido_id": str(favorecido_id) if favorecido_id else None,
            "confissao_divida": False,
            "dispara_corretagem": False,
            "ordem": ordem_base + i,
            "created_at": _now(),
            "created_por": str(usuario_id) if usuario_id else None,
        })
    _t(client, TABLE_PARCELAS).insert(rows).execute()
    sincronizar_parcela_intermediaria_derivada(client, org_id, cliente_id)
    return obter_estruturada(client, org_id, cliente_id)


# ─── H4: derived "intermediária" suggestion ────────────────────────────────
#
# S2 contract `sw-negociacao-extracao-contract.md` §H4 (owner, binding):
# "YES, offer intermediária = valor − sinal − Σ financiamento as a derived
# suggestion (origem 'derivado', D2-pending)."
#
# 🔴 MATERIALISED AS A REAL `atendimento_negociacao_parcelas` ROW, not a
# read-time-only computed field. A D2 confirm/reject action needs an `id` to
# target, and `contrato_gerador` prints whatever parcelas exist — a
# suggestion that never becomes a row could never be accepted OR blocked by
# the validation gate the way every other machine-pending value is. The row
# is `origem='derivado'`, `confirmado_em=None` — machine-pending, exactly
# like an extracted value, until a human confirms or types over it.
#
# 🔴 NEVER CALLED FROM `obter_estruturada` — that function stays read-only
# (this module's own header: "saldo_nao_alocado and completude NEVER
# BLOCK A SAVE" / no writes on read). Every caller of THIS function is
# itself a write: this module's own parcela mutators, `card_hub.router.
# patch_negociacao_route` (when `valor_negociado` moves), and
# `negociacao_extracao_service.aplicar_leitura`.

TIPO_INTERMEDIARIA = "intermediaria"


def sincronizar_parcela_intermediaria_derivada(
    client: Any, org_id: UUID, cliente_id: UUID,
) -> Optional[dict]:
    """Recompute (or create) the derived intermediária suggestion for this
    atendimento, from its CURRENT `valor_negociado` and parcelas.

    A human-typed (or extraction-confirmed) intermediária — `origem` NOT
    `'derivado'` — is NEVER touched: H4's "never overwrite a typed value"
    applies to the WHOLE row, not just its `valor`. With no `valor_
    negociado` yet, there is nothing to suggest (`None`).

    🔴 ONLY OFFERED ONCE THE DEAL ACTUALLY HAS A FINANCIAMENTO PARCELA.
    H4's formula ("valor − sinal − Σ financiamento") is a bank-financing
    suggestion — with no financiamento parcela at all, "valor − sinal − 0"
    is not distinguishing anything a `saldo_nao_alocado` line does not
    already say, and creating that row on the FIRST unrelated parcela write
    (a `saldo` split, a manual `sinal`/`direta` entry — see the caller list
    below) would silently inject an extra, unrequested parcela into every
    cash deal's schedule. This is also why the callers are deliberately
    NARROW: `negociacao_extracao_service.aplicar_leitura` (a financiamento
    parcela just landed or moved) and `card_hub.router.patch_negociacao_
    route` (`valor_negociado` moved) — NOT this module's own manual parcela
    CRUD, which would fire the sync on every `sinal`/`saldo`/`direta` write
    regardless of whether financing is even part of the deal.

    Idempotent: recomputing to the SAME value is a no-op (no spurious
    `updated_at` churn).
    """
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    negociacao = negociacao_service.obter(client, org_id, cliente_id)
    valor_negociado = _dec(negociacao.get("valor_negociado"))
    if valor_negociado is None:
        return None

    parcelas = _listar_parcelas_rows(client, org_id, atendimento_id)
    intermediarias = [p for p in parcelas if p["tipo"] == TIPO_INTERMEDIARIA]
    if any((p.get("origem") or "manual") != "derivado" for p in intermediarias):
        return None
    if not any(p["tipo"] == "financiamento" for p in parcelas):
        return None

    soma_sinal = sum(
        (_dec(p.get("valor")) or Decimal("0")) for p in parcelas if p["tipo"] == "sinal"
    )
    soma_financiamento = sum(
        (_dec(p.get("valor")) or Decimal("0"))
        for p in parcelas if p["tipo"] == "financiamento"
    )
    sugerido = valor_negociado - soma_sinal - soma_financiamento
    if sugerido < 0:
        # A negative suggestion is not a payable installment — floor at
        # zero rather than violate the `valor >= 0` CHECK (071 shape).
        sugerido = Decimal("0.00")

    if intermediarias:
        atual = intermediarias[0]
        if _dec(atual.get("valor")) == sugerido:
            return _parcela_out(atual, {})
        patch = {
            "valor": str(sugerido),
            "extraido_em": _now(),
            "updated_at": _now(),
        }
        _t(client, TABLE_PARCELAS).update(patch).eq("id", atual["id"]).execute()
        return _parcela_out({**atual, **patch}, {})

    ordem = max((p.get("ordem", 0) for p in parcelas), default=-1) + 1
    row = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "atendimento_id": str(atendimento_id),
        "tipo": TIPO_INTERMEDIARIA,
        "valor": str(sugerido),
        "vencimento": None,
        "evento": None,
        "forma_pagamento": None,
        "favorecido_id": None,
        "confissao_divida": False,
        "dispara_corretagem": False,
        "ordem": ordem,
        "origem": "derivado",
        "documento_id": None,
        "extraido_em": _now(),
        "confirmado_por": None,
        "confirmado_em": None,
        "created_at": _now(),
        "created_por": None,
    }
    _t(client, TABLE_PARCELAS).insert(row).execute()
    return _parcela_out(row, {})


# ─── termos do negócio (114) ──────────────────────────────────────────────


def _termos_linha(client: Any, org_id: UUID, atendimento_id: UUID) -> Optional[dict]:
    rows = (
        _t(client, TABLE_TERMOS)
        .select("*")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", str(atendimento_id))
        .limit(1)
        .execute()
    ).data or []
    return rows[0] if rows else None


def _termos_out(row: Optional[dict]) -> dict:
    row = row or {}
    out = {campo: row.get(campo) for campo in TERMOS_CAMPOS}
    protocolo = row.get("onus_baixa_protocolo_em")
    out["onus_baixa_protocolo_em"] = None if protocolo is None else str(protocolo)[:10]
    posse_data = row.get("posse_data")
    out["posse_data"] = None if posse_data is None else str(posse_data)[:10]
    # Migration 206: no row yet / a null = the default, ON.
    out["sinal_primeira_parcela"] = row.get("sinal_primeira_parcela") is not False
    # Migration 299: no row yet / a null = the default clause, ÔNUS.
    out["obrigacoes_vendedor_local"] = (
        row.get("obrigacoes_vendedor_local") or OBRIGACOES_VENDEDOR_LOCAL_PADRAO
    )
    juros = _dec(row.get("confissao_juros_am"))
    out["confissao_juros_am"] = None if juros is None else str(juros)
    # Migration 207: NOT NULL DEFAULT '{}' — no row yet reads as no extras.
    out["clausulas_extras"] = dict(row.get("clausulas_extras") or {})
    multa = _dec(row.get("posse_multa_diaria"))
    out["posse_multa_diaria"] = None if multa is None else str(multa)
    for campo in ("posse_marco_parcela_id", "permuta_posse_marco_parcela_id"):
        out[campo] = None if row.get(campo) is None else str(row[campo])
    # Migration 422 — DATE columns read as their ISO day.
    for prefixo, _rotulo, _proibido in _TERMOS_PRAZOS_MARCO:
        campo = f"{prefixo}_data"
        out[campo] = None if row.get(campo) is None else str(row[campo])[:10]
    return out


def _clausulas_extras_validadas(bruto: Any) -> dict[str, dict[str, str]]:
    """Migration 207 — the PUT's `clausulas_extras`, normalised for storage.
    Absent/None is "no special conditions" (`{}`); an entry with blank text is
    dropped (a cleared field, like every other termos text). WRONG is refused
    with a named 400: a key that is not one of the generator's clauses
    (`numeracao.ORDEM_CLAUSULAS`), a mode outside `MODOS_CLAUSULA_EXTRA`, text
    over the limit. The default mode is "acrescentar"."""
    if bruto is None:
        return {}
    if not isinstance(bruto, dict):
        raise ValidationError_(
            "clausulas_extras deve ser um objeto {cláusula: {texto, modo}}", field="clausulas_extras"
        )
    desconhecidas = sorted(set(bruto) - set(ORDEM_CLAUSULAS))
    if desconhecidas:
        raise ValidationError_(
            f"Cláusula desconhecida em clausulas_extras: {', '.join(desconhecidas)}. "
            f"Permitidas: {', '.join(ORDEM_CLAUSULAS)}",
            field="clausulas_extras",
        )
    saida: dict[str, dict[str, str]] = {}
    for chave in ORDEM_CLAUSULAS:
        entrada = bruto.get(chave)
        if entrada is None:
            continue
        if not isinstance(entrada, dict):
            raise ValidationError_(
                f"condição especial de '{rotulo_clausula(chave)}' deve ser {{texto, modo}}",
                field="clausulas_extras",
            )
        texto = _texto(entrada.get("texto"))
        modo = entrada.get("modo") or MODO_ACRESCENTAR
        if modo not in MODOS_CLAUSULA_EXTRA:
            raise ValidationError_(
                f"modo inválido em '{rotulo_clausula(chave)}': {modo!r}. "
                f"Permitidos: {', '.join(MODOS_CLAUSULA_EXTRA)}",
                field="clausulas_extras",
            )
        if texto is None:
            continue
        if len(texto) > _CLAUSULA_EXTRA_TEXTO_MAX:
            raise ValidationError_(
                f"o texto de '{rotulo_clausula(chave)}' passa de {_CLAUSULA_EXTRA_TEXTO_MAX} caracteres",
                field="clausulas_extras",
            )
        saida[chave] = {"texto": texto, "modo": modo}
    return saida


def _inteiro_ou_none(valor: Any, campo: str) -> Optional[int]:
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValidationError_(f"{campo} deve ser um número inteiro", field=campo)
    return valor


def atualizar_termos(
    client: Any, org_id: UUID, cliente_id: UUID, *, valores: dict,
    usuario_id: Optional[UUID],
) -> dict:
    """PUT — replace this atendimento's clauses as a whole (an absent key is
    stored as null). Returns the aggregate, like every other write here.

    Refuses what is WRONG (a negative prazo, juros outside 0–100% a.m., a
    marco 'parcela' without its parcela or pointing at another deal's), never
    what is merely MISSING — see this module's header.
    """
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))

    recusados = sorted(set(valores) - set(TERMOS_CAMPOS))
    if recusados:
        raise ValidationError_(
            f"Campos não editáveis: {', '.join(recusados)}", field=recusados[0]
        )

    termos: dict = {campo: valores.get(campo) for campo in TERMOS_CAMPOS}

    for campo in _TERMOS_TEXTO:
        termos[campo] = _texto(termos[campo])

    for campo, rotulo in _TERMOS_PRAZOS.items():
        termos[campo] = _inteiro_ou_none(termos[campo], campo)
        if termos[campo] is not None and termos[campo] < 0:
            raise ValidationError_(f"{rotulo} não pode ser negativo", field=campo)

    termos["corretagem_num_parcelas"] = _inteiro_ou_none(
        termos["corretagem_num_parcelas"], "corretagem_num_parcelas"
    )
    if termos["corretagem_num_parcelas"] is not None and termos["corretagem_num_parcelas"] < 1:
        raise ValidationError_(
            "o número de parcelas da corretagem deve ser maior que zero",
            field="corretagem_num_parcelas",
        )

    if termos["confissao_juros_am"] is not None:
        try:
            juros = _dec(termos["confissao_juros_am"])
        except InvalidOperation:
            juros = None
        if juros is None or not (Decimal("0") <= juros <= Decimal("100")):
            raise ValidationError_(
                "os juros da confissão de dívida devem estar entre 0 e 100% ao mês",
                field="confissao_juros_am",
            )
        termos["confissao_juros_am"] = str(juros)

    # Migration 193 — a DATE column; the router hands a `date` (plain
    # `model_dump()`), PostgREST needs its ISO string.
    protocolo = termos["onus_baixa_protocolo_em"]
    if protocolo is not None:
        try:
            termos["onus_baixa_protocolo_em"] = (
                protocolo.isoformat() if hasattr(protocolo, "isoformat")
                else date.fromisoformat(str(protocolo)[:10]).isoformat()
            )
        except ValueError:
            raise ValidationError_(
                "data do protocolo da baixa do ônus inválida", field="onus_baixa_protocolo_em"
            ) from None

    # Migration 201 — a fixed-date posse: the DATE is present exactly when the
    # marco is 'data_fixa' (the DB CHECK is the backstop; this is the named
    # 400). The prazo means nothing for a fixed date, so it is not stored.
    posse_data = termos["posse_data"]
    if posse_data is not None:
        try:
            termos["posse_data"] = (
                posse_data.isoformat() if hasattr(posse_data, "isoformat")
                else date.fromisoformat(str(posse_data)[:10]).isoformat()
            )
        except ValueError:
            raise ValidationError_("data da posse inválida", field="posse_data") from None
    if termos["posse_marco"] == "data_fixa":
        if termos["posse_data"] is None:
            raise ValidationError_("informe a data da entrega da posse", field="posse_data")
        termos["posse_prazo_dias"] = None
    elif termos["posse_data"] is not None:
        raise ValidationError_(
            "posse_data só se aplica quando posse_marco é 'data_fixa'", field="posse_data"
        )

    # Migration 207 — whole-replace like the rest: an absent key stores the
    # empty default (the column is NOT NULL), never an error.
    termos["clausulas_extras"] = _clausulas_extras_validadas(termos["clausulas_extras"])
    multa = termos["posse_multa_diaria"]
    if multa is not None:
        try:
            multa = _dec(multa)
        except InvalidOperation:
            multa = None
        if multa is None or multa <= 0:
            raise ValidationError_(
                "a multa diária da posse deve ser um valor maior que zero "
                "(deixe em branco para usar o valor padrão da imobiliária)",
                field="posse_multa_diaria",
            )
        termos["posse_multa_diaria"] = str(multa)

    # Migration 422 — the financing / escritura deadlines, one vocabulary
    # (`marcos_prazo`): a marco, N dias corridos from it, or a fixed date.
    for prefixo, rotulo, proibido in _TERMOS_PRAZOS_MARCO:
        (
            termos[f"{prefixo}_marco"], termos[f"{prefixo}_dias"], termos[f"{prefixo}_data"],
        ) = marcos_prazo.validar(
            termos[f"{prefixo}_marco"], termos[f"{prefixo}_dias"], termos[f"{prefixo}_data"],
            campo_marco=f"{prefixo}_marco", campo_prazo=f"{prefixo}_dias",
            campo_data=f"{prefixo}_data", rotulo=rotulo, proibido=proibido,
        )

    if termos["ad_corpus"] is not None and not isinstance(termos["ad_corpus"], bool):
        raise ValidationError_("ad_corpus deve ser verdadeiro ou falso", field="ad_corpus")

    # Migration 206 — `NOT NULL DEFAULT TRUE`: an absent key (a PUT stores it
    # as null) means the default, never "off"; only an explicit False turns it off.
    sinal_primeira = termos["sinal_primeira_parcela"]
    if sinal_primeira is None:
        termos["sinal_primeira_parcela"] = True
    elif not isinstance(sinal_primeira, bool):
        raise ValidationError_(
            "sinal_primeira_parcela deve ser verdadeiro ou falso",
            field="sinal_primeira_parcela",
        )

    # Migration 299 — `NOT NULL DEFAULT 'onus'`: an absent key (a PUT stores
    # it as null) means the default clause, never a 500 on the NOT NULL.
    if termos["obrigacoes_vendedor_local"] is None:
        termos["obrigacoes_vendedor_local"] = OBRIGACOES_VENDEDOR_LOCAL_PADRAO

    # 🔴 Migration 163 made this column `NOT NULL DEFAULT FALSE`, but a PUT
    # stores an ABSENT key as null — so every save from a client that does
    # not send it (every client before this control existed) would write NULL
    # into a NOT NULL column and 500. Absent/null means "not confirmed",
    # which is exactly `False`; anything else that is not a bool is refused.
    ausente = termos["itens_integrantes_ausente_confirmado"]
    if ausente is None:
        termos["itens_integrantes_ausente_confirmado"] = False
    elif not isinstance(ausente, bool):
        raise ValidationError_(
            "itens_integrantes_ausente_confirmado deve ser verdadeiro ou falso",
            field="itens_integrantes_ausente_confirmado",
        )
    # Listing items AND confirming there are none are two contradictory
    # answers to one question — refused rather than silently picking one.
    if termos["itens_integrantes"] is not None and termos["itens_integrantes_ausente_confirmado"]:
        raise ValidationError_(
            "informe os itens integrantes OU confirme que não há nenhum, não ambos",
            field="itens_integrantes_ausente_confirmado",
        )

    # Belt-and-suspenders with the router's `Literal` fields — mirrors
    # `contratos_service.atualizar`.
    for campo, permitidos in (
        ("posse_marco", POSSE_MARCOS_IMOVEL),
        ("permuta_posse_marco", POSSE_MARCOS),
        ("onus_quitacao", ONUS_QUITACOES),
        ("corretagem_contratantes", CORRETAGEM_CONTRATANTES),
        ("obrigacoes_vendedor_local", OBRIGACOES_VENDEDOR_LOCAIS),
    ):
        if termos[campo] is not None and termos[campo] not in permitidos:
            raise ValidationError_(
                f"{campo} inválido: {termos[campo]!r}. "
                f"Permitidos: {', '.join(permitidos)}",
                field=campo,
            )

    for prefixo, rotulo in (
        ("posse", "a entrega da posse"),
        ("permuta_posse", "a entrega do imóvel da permuta"),
    ):
        campo_marco = f"{prefixo}_marco"
        campo_parcela = f"{prefixo}_marco_parcela_id"
        parcela_id = termos[campo_parcela]
        if termos[campo_marco] == "parcela":
            if not parcela_id:
                raise ValidationError_(
                    f"informe a parcela que marca {rotulo}", field=campo_parcela
                )
            _exigir_parcela(client, org_id, atendimento_id, UUID(str(parcela_id)))
            termos[campo_parcela] = str(parcela_id)
        elif parcela_id:
            raise ValidationError_(
                f"{campo_parcela} só se aplica quando {campo_marco} é 'parcela'",
                field=campo_parcela,
            )
        else:
            termos[campo_parcela] = None

    atual = _termos_linha(client, org_id, atendimento_id)
    if atual is None:
        _t(client, TABLE_TERMOS).insert({
            "atendimento_id": str(atendimento_id),
            "org_id": str(org_id),
            **termos,
            "created_at": _now(),
            "created_por": str(usuario_id) if usuario_id else None,
        }).execute()
    else:
        _t(client, TABLE_TERMOS).update({
            **termos,
            "updated_at": _now(),
            "updated_por": str(usuario_id) if usuario_id else None,
        }).eq("org_id", str(org_id)).eq("atendimento_id", str(atendimento_id)).execute()
    return obter_estruturada(client, org_id, cliente_id)


# ─── the aggregate view ───────────────────────────────────────────────────


def _completude(
    negociacao: dict, parcelas: list[dict], termos: dict,
    links: dict[str, list[str]],
) -> dict:
    """What this contract's terms still lack. NEVER used to refuse a save —
    see this module's header. An interpretation call: scoped to the fields
    THIS module manages (valor/parcelas/posse/permuta), not the full
    instrument.

    `posse` is satisfied by the 114 clause (marco + prazo) OR the legacy
    108 `posse_data` — a deal drafted before 114 is not suddenly incomplete.
    """
    faltando: list[str] = []
    valor_negociado = _dec(negociacao.get("valor_negociado"))
    if valor_negociado is None:
        faltando.append("valor_negociado")
    if not parcelas:
        faltando.append("parcelas")
    elif valor_negociado is not None:
        soma = sum((_dec(p.get("valor")) or Decimal("0")) for p in parcelas)
        if soma != valor_negociado:
            faltando.append("parcelas_nao_cobrem_valor_negociado")
    # 0 dias is a real prazo (concomitant with the marco); a fixed date needs
    # its date, not a prazo.
    if termos.get("posse_marco") == "data_fixa":
        posse_por_termos = termos.get("posse_data") is not None
    else:
        posse_por_termos = (
            bool(termos.get("posse_marco")) and termos.get("posse_prazo_dias") is not None
        )
    if not (posse_por_termos or negociacao.get("posse_data")):
        faltando.append("posse")
    if any(
        p.get("tipo") == "permuta" and not links.get(str(p["id"]))
        for p in parcelas
    ):
        faltando.append("parcela_permuta_sem_imoveis")
    return {"completo": not faltando, "faltando": faltando}


def _termos_opcoes(client: Any, org_id: UUID) -> dict:
    """What the termos editor needs to RENDER its controls, read-only (never in
    the PUT body): the clauses that accept special conditions — derived from
    the generator's own registry, in contract order — and the office's daily
    posse fine, the placeholder of the per-deal override (migration 207)."""
    # Imported here, not at module top: `settings_router` pulls in the whole
    # settings surface (same reason as `contrato_gerador.carregador._imobiliaria`).
    from app.routers import settings_router

    org = settings_router.get_dados_imobiliaria((None, None, str(org_id)), client)
    multa = _dec(org.get("posse_multa_diaria"))
    return {
        "clausulas": [
            {
                "chave": chave,
                "rotulo": rotulo_clausula(chave),
                "condicional": chave in CLAUSULA_CONDICIONAL,
            }
            for chave in ORDEM_CLAUSULAS
        ],
        "posse_multa_diaria_padrao": None if multa is None else str(multa),
        # Migration 422 — the ONE marco vocabulary (parcelas + deadlines).
        "marcos_prazo": marcos_prazo.opcoes(),
    }


def obter_estruturada(
    client: Any, org_id: UUID, cliente_id: UUID, *, atendimento_id: Optional[UUID] = None
) -> dict:
    """Parcelas + favorecidos + intermediários + termos + the computed saldo
    and completeness block, for one atendimento (named, or the single open one)."""
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id, atendimento_id)))
    negociacao = negociacao_service.obter(client, org_id, cliente_id, atendimento_id=atendimento_id)

    parcelas_rows = _listar_parcelas_rows(client, org_id, atendimento_id)
    favorecidos_rows = _listar_favorecidos_rows(client, org_id, atendimento_id)
    intermediarios_rows = _listar_intermediarios_rows(client, org_id, atendimento_id)
    termos = _termos_out(_termos_linha(client, org_id, atendimento_id))
    links = _links_por_parcela(client, org_id, [str(p["id"]) for p in parcelas_rows])
    divisao = _divisao_por_parcela(client, org_id, [str(p["id"]) for p in parcelas_rows])

    valor_negociado = _dec(negociacao.get("valor_negociado"))
    saldo_nao_alocado: Optional[str] = None
    # S2 contract §B/§E5.5 — "recursos próprios", the arithmetic guard
    # against the Quadro Resumo's printed value: `valor_negociado − Σ
    # financiamento parcelas`. Distinct from `saldo_nao_alocado` (which
    # nets against EVERY parcela) — `a_distribuir` only nets financing out,
    # so it reads as "how much of the price is NOT bank money" even before
    # sinal/intermediária/saldo have been scheduled.
    a_distribuir: Optional[str] = None
    if valor_negociado is not None:
        alocado = sum((_dec(p.get("valor")) or Decimal("0")) for p in parcelas_rows)
        saldo_nao_alocado = str(valor_negociado - alocado)
        financiado = sum(
            (_dec(p.get("valor")) or Decimal("0"))
            for p in parcelas_rows if p["tipo"] == "financiamento"
        )
        a_distribuir = str(valor_negociado - financiado)

    # S2 contract §E5.5 (FE consumer note, 2026-09-25) — the flat
    # `valor_negociado_*` quintet, passed through verbatim from
    # `negociacao_service.obter()`'s own flat keys.
    valor_negociado_quintet = {
        f"valor_negociado_{campo}": negociacao.get(f"valor_negociado_{campo}")
        for campo in ("origem", "documento_id", "em", "confirmado_por", "confirmado_em")
    }

    return {
        "atendimento_id": str(atendimento_id),
        "valor_negociado": negociacao.get("valor_negociado"),
        **valor_negociado_quintet,
        "saldo_nao_alocado": saldo_nao_alocado,
        "a_distribuir": a_distribuir,
        # LEGACY (114): superseded by `termos.posse_*` / permuta parcelas —
        # still returned for the existing panel.
        "posse_data": negociacao.get("posse_data"),
        "posse_condicoes": negociacao.get("posse_condicoes"),
        "permuta_ativo_id": negociacao.get("permuta_ativo_id"),
        "parcelas": [_parcela_out(r, links, divisao) for r in parcelas_rows],
        "favorecidos": [_favorecido_out(r) for r in favorecidos_rows],
        "intermediarios": [_intermediario_out(r) for r in intermediarios_rows],
        "termos": termos,
        "termos_opcoes": _termos_opcoes(client, org_id),
        "completude": _completude(negociacao, parcelas_rows, termos, links),
    }


__all__ = [
    "CORRETAGEM_CONTRATANTES",
    "ENDERECO_CAMPOS",
    "FORMAS_PAGAMENTO_SUGERIDAS",
    "ONUS_QUITACOES",
    "PESSOA_TIPOS",
    "POSSE_MARCOS",
    "POSSE_MARCOS_IMOVEL",
    "TABLE_FAVORECIDOS",
    "TABLE_INTERMEDIARIOS",
    "RPC_REORDENAR_PARCELAS",
    "TABLE_PARCELAS",
    "TABLE_PARCELA_PERMUTA_ATIVOS",
    "TABLE_TERMOS",
    "TERMOS_CAMPOS",
    "TIPOS_INTERMEDIARIO",
    "TIPOS_PARCELA",
    "TIPO_INTERMEDIARIA",
    "atualizar_favorecido",
    "atualizar_intermediario",
    "atualizar_parcela",
    "atualizar_termos",
    "criar_favorecido",
    "criar_intermediario",
    "criar_parcela",
    "dividir_saldo_em_parcelas",
    "sincronizar_parcela_intermediaria_derivada",
    "obter_estruturada",
    "remover_favorecido",
    "remover_intermediario",
    "remover_parcela",
    "reordenar_parcelas",
]
