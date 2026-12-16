"""The other people party to an atendimento (migration 073).

WHY THIS MODULE IS SO SMALL
---------------------------
Because a comprador is a `clientes` row, and everything a comprador needs
already works on a `cliente_id`.

Luciano buys a flat; Luciano is married; the agency's contract needs his wife's
identity data and her documents to exactly the same standard as his. She is not
a lesser kind of record — she needs the same eight checklist items, the same
RG/CPF uploads, the same extraction, the same access log and the same LGPD
retention. So she IS a cliente, and this module only records the EDGE: which
people are party to which atendimento, and in what role.

That is the whole design, and it is what keeps this file under 200 lines
instead of forking `documento_checklist_service`, `documentos_service` and
`identidade_extracao_service` for person #2.

THE TITULAR IS NOT IN HERE
--------------------------
`atendimentos.cliente_id` already names them. A second row asserting the same
thing is a second truth, and the two disagree the first time either moves. So
this table holds the ADDITIONAL parties and the card renders the titular first
from the atendimento itself — see the migration's header for the full argument.

LINKING VS CREATING
-------------------
Both are supported, and the distinction matters. A spouse who is already a lead
in this org must be LINKED, not copied — copying her would give the org two
records for one person, each accumulating half of her documents. `adicionar`
therefore takes either an existing `cliente_id` or the fields to create one,
never both.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Optional
from uuid import UUID, uuid4

from noctusai_lib.primitives.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError_,
)

from noctusai_lib.integrations.documents import normalizar_nome_parte
from noctusai_lib.primitives.accents import fold_accents_ascii

from app.services import clientes_service as clientes_svc
from app.modules.card_hub.services import (
    AmbiguousAtendimento,
    _atendimentos_do_cliente,
    _now,
    _t,
    ensure_cliente,
    resolve_atendimento_id,
)

logger = logging.getLogger(__name__)

TABLE = "atendimento_partes"
CLIENTES_TABLE = "clientes"
ATENDIMENTOS_TABLE = "atendimentos"

#: The one `papel` that is not merely a label. Every other role describes what
#: a person does on this deal; `conjuge` asserts a fact about two people that
#: outlives it — and CC art. 1.647 makes it decide who has to sign. Named
#: rather than spelled inline so the link rule below and the vocabularies above
#: cannot drift apart on a typo.
PAPEL_CONJUGE = "conjuge"

#: The roles a party can hold, as code rather than a schema CHECK — same
#: reasoning as `documento_checklist_service.ITENS`. The business learns new
#: words (procurador, fiador, anuente) faster than a migration cycle, and the
#: constraint is enforced here regardless.
#:
#: `comprador` is the default and, today, effectively the only one the UI
#: offers: the user's framing is that the titular IS a comprador and adding a
#: party adds ANOTHER comprador — a spouse who is equally a buyer, not a
#: subordinate attached to one.
#:
#: 🔴 ROLES ARE NOW PER SIDE (migration 098), and the two tuples below are not
#: the same list twice. `conjuge` and `procurador` appear in both because they
#: are the same relationship to a DIFFERENT principal — which is precisely why
#: `lado` is its own column rather than a prefix on these strings; 098's header
#: makes the full argument.
#:
#: What differs is the head of each list. The buyer side leads with
#: `comprador`; the seller side leads with `proprietario`, because the person a
#: deal is made with IS the owner — that is "the vendedor is the property
#: owner" stated as data. `inventariante` exists only on the seller side (an
#: estate sells, it never buys) and `fiador` only on the buyer's, for the
#: mirror reason.
LADOS: tuple[str, ...] = ("comprador", "vendedor")
LADO_PADRAO = "comprador"

#: `antigo_proprietario` (contract-automation slice F6): a PREVIOUS owner,
#: not the seller today — due diligence needs their certidões whenever the
#: last registered sale is under 5 years old, but they sign nothing on this
#: deal. Seller-side only: a buyer has no "previous" analogue.
PAPEL_ANTIGO_PROPRIETARIO = "antigo_proprietario"

#: [Migration 193] A seller's spouse/companion who signs the contract WITHOUT
#: owning (consents to the sale — the corpus's "ANUENTE", 7 signed deals).
#: Seller-side only. The spouse link itself stays on the person's record
#: (`clientes.conjuge_cliente_id`, set where it always was): an anuente is
#: not necessarily a spouse, and only a real spouse may be linked as one.
PAPEL_ANUENTE = "anuente"
#: [Migration 193] A person who signs FOR a company party
#: (`atendimento_partes.representa_parte_id`, `atualizar_dados_contrato`).
PAPEL_REPRESENTANTE = "representante"
#: Papéis only a PERSON can hold.
_PAPEIS_SO_PF = frozenset({PAPEL_CONJUGE, PAPEL_ANUENTE, PAPEL_REPRESENTANTE})

PAPEIS_POR_LADO: dict[str, tuple[str, ...]] = {
    "comprador": ("comprador", "conjuge", "fiador", "procurador", PAPEL_REPRESENTANTE, "outro"),
    "vendedor": (
        "proprietario", "conjuge", "procurador", "inventariante",
        PAPEL_ANTIGO_PROPRIETARIO, PAPEL_ANUENTE, PAPEL_REPRESENTANTE, "outro",
    ),
}

#: [Migration 193] A company party's sede, as `atendimento_partes.pj_sede_*`.
CAMPOS_SEDE_PJ: tuple[str, ...] = (
    "logradouro", "numero", "complemento", "bairro", "cidade", "uf", "cep",
)
#: [Migration 193] The contract-qualification fields of a party row
#: (`PATCH .../compradores/{parte_id}/contrato`): a PJ's NIRE + sede, a
#: representante's link to the PJ party it signs for.
CAMPOS_PJ_CONTRATO: tuple[str, ...] = ("pj_nire", *(f"pj_sede_{c}" for c in CAMPOS_SEDE_PJ))
CAMPOS_CONTRATO_PARTE: tuple[str, ...] = (*CAMPOS_PJ_CONTRATO, "representa_parte_id")

PAPEL_PADRAO_POR_LADO: dict[str, str] = {
    "comprador": "comprador",
    "vendedor": "proprietario",
}

#: How `clientes.vinculo_origem` records who introduced this person. Migration
#: 074 left that column TEXT rather than a CHECK precisely so a new
#: relationship path would need no migration; the seller side is that path
#: arriving.
VINCULO_ORIGEM_POR_LADO: dict[str, str] = {
    "comprador": "comprador_atendimento",
    "vendedor": "vendedor_atendimento",
}

#: Kept under its original name for callers that predate `lado`. It is the
#: buyer side's tuple, so an unmigrated call behaves exactly as it always did.
PAPEIS: tuple[str, ...] = PAPEIS_POR_LADO["comprador"]

PAPEL_PADRAO = "comprador"


def normalizar_lado(lado: Optional[str]) -> str:
    """Validate a side, defaulting to the buyer's.

    Defaulting rather than requiring, for the same reason migration 098's
    column defaults: every caller written before the seller side existed means
    the buyer side, and every row written before it is one.
    """
    valor = (lado or LADO_PADRAO).strip().lower()
    if valor not in LADOS:
        raise ValidationError_(
            f"Lado inválido: {lado}. Esperado um de {', '.join(LADOS)}."
        )
    return valor


_FIELDS = (
    "id", "atendimento_id", "cliente_id", "lado", "papel", "ordem",
    "observacao", "created_at",
    # Migration 193 — the PJ party a representante signs for.
    "representa_parte_id",
)

#: Columns of the joined person the card needs to render a party row without a
#: second round-trip. Explicit rather than `*` so widening `clientes` cannot
#: silently widen what this endpoint returns — it is personal data.
#:
#: Migration 097/110 widened this to the qualificação civil the CONTRACT
#: needs from a party — nome oficial, nacionalidade, profissão, estado
#: civil/regime, RG (with órgão), CPF, endereço and the cônjuge link — so the
#: Compradores/Vendedores panel can render (or gate) a party's qualification
#: without a second round-trip per person, the same reasoning the original
#: five columns were picked for.
_CLIENTE_RESUMO = (
    "id", "nome", "nome_completo", "celular", "email",
    "nome_oficial", "nacionalidade", "profissao",
    "estado_civil", "regime_bens", "conjuge_cliente_id",
    "cpf", "rg", "rg_orgao_expedidor",
    "endereco_cep", "endereco_logradouro", "endereco_numero",
    "endereco_complemento", "endereco_bairro", "endereco_cidade",
    "endereco_uf",
)


def _out(row: dict, cliente: Optional[dict] = None) -> dict:
    out = {k: row.get(k) for k in _FIELDS}
    out["cliente"] = (
        {k: cliente.get(k) for k in _CLIENTE_RESUMO} if cliente else None
    )
    return out


def _clientes_por_id(client: Any, org_id: UUID, ids: list[str]) -> dict[str, dict]:
    if not ids:
        return {}
    res = (
        _t(client, CLIENTES_TABLE)
        .select(",".join(_CLIENTE_RESUMO))
        .eq("org_id", str(org_id))
        .in_("id", ids)
        .execute()
    )
    return {str(r["id"]): r for r in (res.data or [])}


def listar(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    *,
    atendimento_id: Optional[UUID] = None,
    lado: Optional[str] = None,
    incluir_antigos: bool = True,
) -> dict:
    """Every additional party on this card's atendimento, in display order.

    `lado` selects the side — one call per panel, so the Comprador and
    Vendedor tabs are the same code reading different rows rather than two
    implementations that drift.

    Returns an EMPTY list — never an error — when the person has no atendimento
    the resolver can name. The card asks this on every open, and a 409 for "no
    open deal" would break a panel that has nothing to show anyway. Creating is
    where ambiguity has to be resolved, because that is where a wrong guess
    writes something.
    """
    lado_alvo = normalizar_lado(lado)
    ensure_cliente(client, org_id, cliente_id)
    try:
        alvo = resolve_atendimento_id(client, org_id, cliente_id, atendimento_id)
    except AmbiguousAtendimento:
        # Caught NARROWLY, and only here. "No open atendimento" and "more than
        # one" both mean this read has no single deal to report on, and the
        # panel has nothing to show either way. A bare `except Exception` would
        # also swallow a NotFoundError for an explicit `atendimento_id` that
        # belongs to someone else — turning an authorization-shaped refusal
        # into an empty list, which is the silent-fallback shape.
        return {"items": [], "total": 0, "atendimento_id": None, "lado": lado_alvo}

    res = (
        _t(client, TABLE)
        .select("*")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", alvo)
        .eq("lado", lado_alvo)
        .execute()
    )
    # 🔴 PF-ONLY BY CONTRACT (atendimento-partes-imoveis §2.2): since migration
    # 179 a party may be an empresa (`cliente_id IS NULL`). This shape's
    # consumers (carregador, FE) assume a non-null `cliente_id`, so PJ rows
    # are filtered out HERE and surface only through
    # `partes_service.listar_partes` (`GET .../partes`).
    # `incluir_antigos=False` (the HTTP listing): previous owners never sign
    # and are not qualified — they live in the Certidões tab (owner
    # 2026-10-05). The contract loader keeps the default.
    rows = sorted(
        [
            r for r in (res.data or [])
            if r.get("cliente_id")
            and (incluir_antigos or r.get("papel") != PAPEL_ANTIGO_PROPRIETARIO)
        ],
        key=lambda r: (r.get("ordem") or 0, str(r.get("created_at") or "")),
    )
    clientes = _clientes_por_id(client, org_id, [str(r["cliente_id"]) for r in rows])
    itens = [_out(r, clientes.get(str(r["cliente_id"]))) for r in rows]
    return {
        "items": itens,
        "total": len(itens),
        "atendimento_id": alvo,
        "lado": lado_alvo,
    }


def adicionar(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    *,
    parte_cliente_id: Optional[UUID] = None,
    nome: Optional[str] = None,
    celular: Optional[str] = None,
    papel: Optional[str] = None,
    observacao: Optional[str] = None,
    atendimento_id: Optional[UUID] = None,
    lado: Optional[str] = None,
    user_id: Optional[UUID] = None,
    empresa_id: Optional[UUID] = None,
    cnpj: Optional[str] = None,
    razao_social: Optional[str] = None,
    cpf: Optional[str] = None,
    origem: Optional[str] = None,
    forcar_novo: bool = False,
) -> dict:
    """Attach another party (PF or PJ) to this card's atendimento.

    EXACTLY ONE of `parte_cliente_id` (link a person who exists), `nome`
    (create a person), `empresa_id` (link a company that exists) or `cnpj`
    (find-or-create the company by normalised CNPJ) — never two, never none.
    Accepting two would make the caller's intent unknowable when they
    disagree; accepting none would write a party with nobody in it.

    `cpf` (digits, already validated by `ParteCreateBody`) rides with `nome` or
    `cliente_id`, never with a company. With `nome` it is stored on the NEW
    person as `cpf_origem='manual'` — and refused (409) when another person of
    this org already holds it, so the operator links that person instead of
    minting a duplicate. With `cliente_id` it is NEVER written over the CPF on
    file: a different one opens an admin conflict (`registrar_cpf_divergente`).

    Returns the legacy `_out` keys (PF callers keep working) merged with the
    contract's `ParteItem` (`partes_service.item_da_parte`).
    """
    lado_alvo = normalizar_lado(lado)
    papeis = PAPEIS_POR_LADO[lado_alvo]
    papel = papel or PAPEL_PADRAO_POR_LADO[lado_alvo]
    if papel not in papeis:
        raise ValidationError_(
            f"Papel inválido para o lado {lado_alvo}: {papel}. "
            f"Esperado um de {', '.join(papeis)}."
        )
    informados = [
        x for x in (parte_cliente_id, nome, empresa_id, cnpj) if x is not None
    ]
    if len(informados) != 1:
        raise ValidationError_(
            "Informe exatamente um de: cliente_id, nome, empresa_id, cnpj."
        )
    e_pj = empresa_id is not None or cnpj is not None
    if cpf and e_pj:
        raise ValidationError_("CPF não se aplica a uma empresa.")
    if e_pj and papel == PAPEL_CONJUGE:
        raise ValidationError_("Uma empresa não pode ser cônjuge.")
    if e_pj and papel in _PAPEIS_SO_PF:
        raise ValidationError_(f"Uma empresa não pode ter o papel '{papel}'.")

    ensure_cliente(client, org_id, cliente_id)
    alvo = resolve_atendimento_id(client, org_id, cliente_id, atendimento_id)

    novo_cliente_id: Optional[str] = None
    novo_empresa_id: Optional[str] = None
    aviso_homonimo: Optional[dict] = None
    if e_pj:
        novo_empresa_id = _resolver_empresa(
            client, org_id, empresa_id=empresa_id, cnpj=cnpj,
            razao_social=razao_social, user_id=user_id,
        )
    elif parte_cliente_id is not None:
        # Validated against THIS org — an unvalidated id would attach a
        # stranger's record to this deal.
        ensure_cliente(client, org_id, parte_cliente_id)
        novo_cliente_id = str(parte_cliente_id)
        # 🔴 BUYER-SIDE ONLY. The titular is named by `atendimentos.cliente_id`
        # and is a buyer by construction, so re-adding them there is a
        # duplicate. On the SELLER side there is no titular column at all
        # (migration 098's header explains the asymmetry) — but the same
        # person still cannot be on both sides of one deal, and that is what
        # `uq_sw_atendimento_partes_pessoa` enforces at the database rather
        # than here.
        if lado_alvo == "comprador" and novo_cliente_id == str(cliente_id):
            raise ValidationError_(
                "O titular já é parte deste atendimento — adicione outra pessoa."
            )
        # A linked person gets the relationship recorded too, not just a
        # created one — "any link to another cliente" is the ask, and a spouse
        # who happened to already be a lead is no less related for it.
        _vincular(client, org_id, novo_cliente_id, cliente_id, lado_alvo)
    else:
        if cpf:
            existentes = clientes_svc.clientes_por_cpf(client, org_id, [cpf])
            if existentes:
                raise ConflictError(
                    "Já existe uma pessoa com este CPF "
                    f"({existentes[0].get('nome_oficial') or existentes[0].get('nome') or 'sem nome'})"
                    " — selecione-a em vez de criar outra."
                )
        # F109 — ONE resolver: an orphan left by an earlier add/remove of the
        # same person is reused, never duplicated.
        novo_cliente_id, aviso_homonimo = _resolver_cliente_novo(
            client, org_id, nome=nome, celular=celular, cpf=cpf,
            titular_id=cliente_id, lado=lado_alvo, forcar_novo=forcar_novo,
        )
        if novo_cliente_id is not None and aviso_homonimo is None:
            _vincular(client, org_id, novo_cliente_id, cliente_id, lado_alvo)
        if cpf:
            # The existing manual-edit path stamps cpf_origem='manual' /
            # cpf_em — the same quinteto a hand-typed CPF on the card gets.
            clientes_svc.update_cliente(
                client, org_id, UUID(novo_cliente_id), cpf=cpf, acting_user_id=user_id
            )

    # No `lado` filter: the same person/empresa cannot be on both sides of one
    # deal (DB unique indexes are per atendimento, not per side).
    coluna, valor = (
        ("empresa_id", novo_empresa_id) if e_pj else ("cliente_id", novo_cliente_id)
    )
    ja = (
        _t(client, TABLE)
        .select("id")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", alvo)
        .eq(coluna, valor)
        .execute()
    )
    if ja.data:
        # A double-click, not an intent. Reported rather than silently ignored:
        # a 201 for a row that was not created teaches the UI to trust a
        # response that is not true.
        raise ConflictError(
            "Esta empresa já é parte deste atendimento."
            if e_pj
            else "Esta pessoa já é parte deste atendimento."
        )

    # 🔴 A party added AS `conjuge` is a marriage, not a label: record the link
    # both ways (same choke point `atualizar_papel` uses). Checked BEFORE the
    # insert so a refusal leaves nothing half-applied; ambiguous principal ->
    # label lands, link does not (guessing would name the wrong signer).
    principal_conjuge: Optional[str] = None
    if papel == PAPEL_CONJUGE and novo_cliente_id:
        principal_conjuge = _principal_do_conjuge(
            client, org_id,
            {"atendimento_id": alvo, "cliente_id": novo_cliente_id},
            lado_alvo,
        )
        if principal_conjuge is not None:
            _recusar_conjuge_ocupado(client, org_id, novo_cliente_id, principal_conjuge)

    # Ordem is per SIDE: each panel numbers its own people from zero, so the
    # first vendedor is ordem 0 (the proprietário) rather than continuing the
    # buyer list's count.
    atual = (
        _t(client, TABLE)
        .select("ordem")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", alvo)
        .eq("lado", lado_alvo)
        .execute()
    )
    proxima_ordem = max(
        [int(r.get("ordem") or 0) for r in (atual.data or [])], default=-1
    ) + 1

    row = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "atendimento_id": alvo,
        "cliente_id": novo_cliente_id,
        "lado": lado_alvo,
        "papel": papel,
        "ordem": proxima_ordem,
        "observacao": observacao,
        "created_at": _now(),
        "created_by": str(user_id) if user_id else None,
    }
    if e_pj:
        row["empresa_id"] = novo_empresa_id
    if origem is not None:
        # Migration 203 — provenance of a previous-owner party row.
        row["origem"] = origem
    _t(client, TABLE).insert(row).execute()
    if principal_conjuge is not None and novo_cliente_id:
        _casar(client, org_id, novo_cliente_id, principal_conjuge)
    if cpf and parte_cliente_id is not None:
        # After the insert: a refused double-click must not leave a conflict.
        clientes_svc.registrar_cpf_divergente(client, org_id, parte_cliente_id, cpf)

    from app.modules.card_hub import partes_service

    clientes = _clientes_por_id(client, org_id, [novo_cliente_id] if novo_cliente_id else [])
    legado = _out(row, clientes.get(novo_cliente_id) if novo_cliente_id else None)
    item = partes_service.item_da_parte(client, org_id, cliente_id, alvo, row["id"])
    out = {**legado, **item}
    if aviso_homonimo:
        out["avisos"] = [aviso_homonimo]
    return out


def _resolver_empresa(
    client: Any,
    org_id: UUID,
    *,
    empresa_id: Optional[UUID],
    cnpj: Optional[str],
    razao_social: Optional[str],
    user_id: Optional[UUID],
) -> str:
    """The `empresas.id` a PJ party points at — an existing one (404 if it is
    not in this org) or find-or-create by normalised CNPJ through the ONE
    creation primitive (`dados_service.obter_ou_criar_por_cnpj`)."""
    from noctusai_lib.integrations.documents.cnpj import is_valid as cnpj_valido

    from app.modules.empresas import dados_service

    if empresa_id is not None:
        return str(dados_service.ensure_empresa(client, org_id, empresa_id)["id"])
    if not cnpj_valido(cnpj):
        raise ValidationError_("CNPJ inválido.")
    return str(
        dados_service.obter_ou_criar_por_cnpj(
            client, org_id, cnpj=cnpj, razao_social=razao_social,
            confirmado_por=user_id,
        )["id"]
    )


def atualizar_papel(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    parte_id: UUID,
    *,
    papel: str,
) -> dict:
    """Change what a party IS to their side — and, for a spouse, WHO to.

    🔴 WHY THIS EXISTS AT ALL, WHEN `adicionar` ALREADY TAKES A `papel`
    -------------------------------------------------------------------
    Because nothing ever sent one. `AdicionarCompradorDialog` asks for the two
    fields `pipeline.stage_gate.CAMPOS_OBRIGATORIOS` requires and nothing else,
    on purpose — the moment a party is added is the moment the operator knows
    LEAST about them. So the side's default was applied and could never be
    corrected: every buyer-side party was a `comprador` and every seller-side
    one a `proprietario`, forever, through an API that had listed five roles
    per side since migration 098.

    That is not a cosmetic gap. A married seller's spouse must consent to the
    sale (CC art. 1.647, and migration 097's header states the consequence): a
    contract cannot ask who has to sign if no row can say `conjuge`.

    🔴 THE SIDE IS READ OFF THE ROW, NEVER TAKEN FROM THE CALLER
    -------------------------------------------------------------
    `PAPEIS_POR_LADO` is the whole validation, so whoever names the `lado`
    names the vocabulary. A caller allowed to claim "this is the buyer side"
    could call a vendedor a `fiador` and this function would agree with them.
    The row already knows which side it is on; that is the answer used.

    🔴 SETTING `conjuge` ALSO LINKS THE SPOUSE — see `_principal_do_conjuge`
    ------------------------------------------------------------------------
    A `papel` of `conjuge` says "married to the principal" and the principal is
    usually derivable, so deriving it is what turns a label into an answerable
    question. When it is NOT derivable the label still lands and the link does
    not — ambiguity is not an error, but guessing which of two co-buyers a
    spouse belongs to would put the wrong name on a contract.

    Moving a party OFF `conjuge` deliberately does NOT unlink: the marriage is
    a fact about two people, not about how this deal labels one of them, and a
    mis-click on a dropdown must not silently erase it. Clearing a wrong spouse
    is `PATCH /api/clientes/{id}` on the person's own record — the same place it
    is set by hand.
    """
    row = dict(_parte_do_cliente(client, org_id, cliente_id, parte_id))

    lado_alvo = normalizar_lado(row.get("lado"))
    papeis = PAPEIS_POR_LADO[lado_alvo]
    if papel not in papeis:
        # Same refusal `adicionar` already gives an unknown role, from the same
        # tuple — one vocabulary, checked the same way at both doors.
        raise ValidationError_(
            f"Papel inválido para o lado {lado_alvo}: {papel}. "
            f"Esperado um de {', '.join(papeis)}."
        )

    if not row.get("cliente_id"):
        # A PJ party (migration 179): no person to link, no spouse semantics.
        if papel == PAPEL_CONJUGE:
            raise ValidationError_("Uma empresa não pode ser cônjuge.")
        if papel in _PAPEIS_SO_PF:
            raise ValidationError_(f"Uma empresa não pode ter o papel '{papel}'.")
        _t(client, TABLE).update({"papel": papel}).eq("id", str(parte_id)).eq(
            "org_id", str(org_id)
        ).execute()
        row["papel"] = papel
        out_pj = _out(row, None)
        out_pj["empresa_id"] = row.get("empresa_id")
        out_pj["conjuge_cliente_id"] = None
        return out_pj

    parte_cliente_id = str(row["cliente_id"])
    principal_id: Optional[str] = None
    if papel == PAPEL_CONJUGE:
        principal_id = _principal_do_conjuge(client, org_id, row, lado_alvo)
        if principal_id is not None:
            # Checked BEFORE the papel is written, so a refusal leaves nothing
            # half-applied. A 409 whose party had already been relabelled would
            # be a lie about what the request did.
            _recusar_conjuge_ocupado(client, org_id, parte_cliente_id, principal_id)

    _t(client, TABLE).update({"papel": papel}).eq("id", str(parte_id)).eq(
        "org_id", str(org_id)
    ).execute()
    row["papel"] = papel

    if principal_id is not None:
        _casar(client, org_id, parte_cliente_id, principal_id)

    clientes = _clientes_por_id(client, org_id, [parte_cliente_id])
    out = _out(row, clientes.get(parte_cliente_id))
    #: Not part of `_FIELDS` — it belongs to the two PEOPLE, not to the edge
    #: row. Returned anyway so the caller can tell the ambiguous case (papel
    #: set, `null` here) from the linked one without a second round-trip.
    out["conjuge_cliente_id"] = principal_id
    return out


def _texto_ou_none(valor: Any) -> Optional[str]:
    texto = " ".join(str(valor).split()) if valor is not None else ""
    return texto or None


def atualizar_dados_contrato(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    parte_id: UUID,
    *,
    valores: dict,
) -> dict:
    """[Migration 193] PATCH a party row's contract-qualification fields —
    only the keys sent are written (`None` clears one).

    - `pj_nire`, `pj_sede_*` — a COMPANY party's qualification (corpus deal
      866: "… CNPJ nº … e NIRE …, com sede na …"). Refused on a person.
    - `representa_parte_id` — on a PERSON party with papel 'representante':
      the company party of the SAME atendimento this person signs for.

    The side, the papel and the atendimento are read off the stored row
    (`_parte_do_cliente` — the ownership check IS the authorisation), never
    taken from the caller."""
    row = dict(_parte_do_cliente(client, org_id, cliente_id, parte_id))
    recusados = sorted(set(valores) - set(CAMPOS_CONTRATO_PARTE))
    if recusados:
        raise ValidationError_(f"Campos não editáveis: {', '.join(recusados)}", field=recusados[0])

    patch: dict[str, Any] = {}
    campos_pj = [c for c in valores if c in CAMPOS_PJ_CONTRATO]
    if campos_pj:
        if not row.get("empresa_id"):
            raise ValidationError_(
                "NIRE e sede só se aplicam a uma parte empresa (PJ).", field=campos_pj[0]
            )
        for campo in campos_pj:
            valor = _texto_ou_none(valores[campo])
            if campo == "pj_sede_uf" and valor is not None:
                valor = valor.upper()
                if not re.fullmatch(r"[A-Z]{2}", valor):
                    raise ValidationError_("UF da sede deve ter 2 letras.", field=campo)
            if campo == "pj_sede_cep" and valor is not None:
                valor = re.sub(r"\D", "", valor)
                if len(valor) != 8:
                    raise ValidationError_("CEP da sede deve ter 8 dígitos.", field=campo)
            patch[campo] = valor

    if "representa_parte_id" in valores:
        alvo = valores["representa_parte_id"]
        if alvo is not None:
            if not row.get("cliente_id") or row.get("papel") != PAPEL_REPRESENTANTE:
                raise ValidationError_(
                    "Só uma pessoa com o papel 'representante' representa uma empresa.",
                    field="representa_parte_id",
                )
            empresa_parte = (
                _t(client, TABLE)
                .select("id, atendimento_id, empresa_id")
                .eq("org_id", str(org_id))
                .eq("id", str(alvo))
                .execute()
            ).data or []
            if (
                not empresa_parte
                or str(empresa_parte[0].get("atendimento_id")) != str(row.get("atendimento_id"))
                or not empresa_parte[0].get("empresa_id")
            ):
                raise ValidationError_(
                    "A parte representada deve ser uma empresa deste mesmo atendimento.",
                    field="representa_parte_id",
                )
            patch["representa_parte_id"] = str(alvo)
        else:
            patch["representa_parte_id"] = None

    if patch:
        _t(client, TABLE).update(patch).eq("id", str(parte_id)).eq("org_id", str(org_id)).execute()
        row.update(patch)
    out = _out(row, None)
    out["empresa_id"] = row.get("empresa_id")
    for campo in CAMPOS_PJ_CONTRATO:
        out[campo] = row.get(campo)
    return out


def _principal_do_conjuge(
    client: Any, org_id: UUID, parte: dict, lado: str
) -> Optional[str]:
    """Whose spouse is this? — or `None` when only a guess could answer.

    🔴 THE TWO SIDES ASK IT DIFFERENTLY, AND THE ASYMMETRY IS REAL
    ---------------------------------------------------------------
    On the SELLER side the principal is a row in this table: the
    `proprietario` (migration 098 — the seller does not arrive as a lead, so
    every seller-side party lives here, the first one being the owner).

    On the BUYER side the principal is `atendimentos.cliente_id`, the titular,
    who is deliberately NOT a row here (migration 073: a second row asserting
    what the atendimento already says is a second truth, and the two disagree
    the first time either moves).

    🔴 A SECOND CO-BUYER MAKES THE QUESTION AMBIGUOUS, NOT HARDER
    --------------------------------------------------------------
    So other buyer-side `comprador` parties count as candidates alongside the
    titular. Luciano and his brother both buying, plus a spouse: "whose?" has
    two defensible answers, and picking the titular because they are easiest to
    find would put a name on a signature line for no reason at all. Zero
    candidates and two candidates get the same treatment — no link — because in
    both cases nothing here knows the answer.
    """
    atendimento_id = str(parte["atendimento_id"])
    eu = str(parte["cliente_id"])
    partes = (
        _t(client, TABLE)
        .select("cliente_id,papel,lado")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", atendimento_id)
        .eq("lado", lado)
        .execute()
    ).data or []
    # `r.get("cliente_id")`: a PJ party (migration 179) has none and is never
    # a marriage principal — without the guard `str(None)` would count as a
    # phantom candidate and flip an unambiguous spouse into "ambiguous".
    candidatos = [
        str(r["cliente_id"])
        for r in partes
        if r.get("cliente_id")
        and r.get("papel") == PAPEL_PADRAO_POR_LADO[lado]
        and str(r["cliente_id"]) != eu
    ]
    if lado == "comprador":
        atd = (
            _t(client, ATENDIMENTOS_TABLE)
            .select("id,cliente_id")
            .eq("org_id", str(org_id))
            .eq("id", atendimento_id)
            .execute()
        ).data or []
        titular = str(atd[0]["cliente_id"]) if atd and atd[0].get("cliente_id") else None
        if titular and titular != eu:
            candidatos.append(titular)
    unicos = sorted(set(candidatos))
    return unicos[0] if len(unicos) == 1 else None


def _conjuge_atual(client: Any, org_id: UUID, cliente_id: str) -> Optional[str]:
    rows = (
        _t(client, CLIENTES_TABLE)
        .select("id,conjuge_cliente_id")
        .eq("org_id", str(org_id))
        .eq("id", str(cliente_id))
        .execute()
    ).data or []
    valor = rows[0].get("conjuge_cliente_id") if rows else None
    return str(valor) if valor else None


def _recusar_conjuge_ocupado(
    client: Any, org_id: UUID, a_id: str, b_id: str
) -> None:
    """Refuse rather than clobber a spouse who is already named.

    A `conjuge_cliente_id` pointing at somebody else is not stale data to be
    corrected in passing — it is either an earlier deal's correct answer or a
    mistake somebody has to look at. Overwriting it from a dropdown would move
    a signature requirement onto a different person with no trace, which is
    precisely the silent-error shape. Idempotent when the two already name each
    other, so re-picking `conjuge` on a linked party is a no-op, not a 409.
    """
    for um, outro in ((a_id, b_id), (b_id, a_id)):
        atual = _conjuge_atual(client, org_id, um)
        if atual is not None and atual != str(outro):
            raise ConflictError(
                "Esta pessoa já tem outro cônjuge vinculado — corrija o "
                "cadastro dela antes de marcar este vínculo."
            )


def _casar(client: Any, org_id: Any, a_id: str, b_id: str) -> None:
    """Write the link in BOTH directions — a marriage is symmetric.

    One-directional would make "who must sign with this owner?" answerable from
    the spouse's card and unanswerable from the owner's, which is the card the
    question is actually asked from. Goes through the one choke point
    (`services.conjuge_vinculo`), which also owns the late-spouse consequence.
    """
    from app.services.conjuge_vinculo import vincular_conjuge

    for um, outro in ((a_id, b_id), (b_id, a_id)):
        vincular_conjuge(client, org_id, um, outro)


def _vincular(
    client: Any,
    org_id: UUID,
    cliente_id: str,
    titular_id: UUID,
    lado: str = LADO_PADRAO,
) -> None:
    """Record who introduced this person — FIRST-WRITER-WINS (migration 074).

    Only written when the column is empty, so someone who was already a lead in
    their own right, or who is a party to an earlier deal, keeps their original
    introducer. Overwriting would make the field mean "the most recent deal
    they appeared in", which is what `atendimento_partes` already says and says
    better.
    """
    if str(cliente_id) == str(titular_id):
        return
    rows = (
        _t(client, CLIENTES_TABLE)
        .select("id,vinculado_a_cliente_id")
        .eq("org_id", str(org_id))
        .eq("id", str(cliente_id))
        .execute()
    ).data or []
    if not rows or rows[0].get("vinculado_a_cliente_id"):
        return
    _t(client, CLIENTES_TABLE).update({
        "vinculado_a_cliente_id": str(titular_id),
        "vinculo_origem": VINCULO_ORIGEM_POR_LADO[lado],
        "vinculado_em": _now(),
    }).eq("id", str(cliente_id)).eq("org_id", str(org_id)).execute()


def criar_cliente_minimo(
    client: Any,
    org_id: UUID,
    *,
    nome: Optional[str],
    celular: Optional[str],
    vinculado_a: Optional[UUID] = None,
    lado: str = LADO_PADRAO,
) -> str:
    """A minimal cliente for a party who is not yet in the system.

    THE one creation of such a person (public: the chaveiro creates an owner who
    takes a key through it too, never a second insert of its own).

    `nome_completo` is set, not just `nome`. The name typed into "Adicionar
    Comprador" is an operator deliberately entering someone's name for a
    contract — that is exactly what `nome_completo` means, and writing it to
    `nome` alone would leave the person's own checklist showing "Nome Completo"
    unticked the moment they were created.

    No `chave_canonica`: this person has not contacted us through any channel,
    so they have no canonical key, and inventing one from the phone would enter
    them into the dedup space as if they had.

    🔴 `vinculado_a_cliente_id` is set at CREATION (migration 074), not left
    for a later pass. Without it this row is indistinguishable from a lead who
    walked in off the street — no channel, no key, no touches, no campaign — and
    `atendimento_partes` only explains her for as long as the atendimento
    exists, because it cascades on its delete.
    """
    row = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "nome": nome,
        "nome_completo": nome,
        "celular": celular,
        "chave_canonica": None,
        "chave_tipo": None,
        "identidade_incerta": False,
        "ativo": True,
        "vinculado_a_cliente_id": str(vinculado_a) if vinculado_a else None,
        "vinculo_origem": VINCULO_ORIGEM_POR_LADO[lado] if vinculado_a else None,
        "vinculado_em": _now() if vinculado_a else None,
        "created_at": _now(),
    }
    _t(client, CLIENTES_TABLE).insert(row).execute()
    return row["id"]


def chave_nome(nome: Any) -> str:
    """Normalised full-name key (accents/case/spacing folded) — the ONE name
    comparison for "is this the same person" without a CPF."""
    return " ".join(
        fold_accents_ascii(normalizar_nome_parte(str(nome or "")) or "").upper().split()
    )


#: Tables whose `cliente_id` makes a cliente more than a stray row. A cliente
#: with any row here is somebody's history — never reused by name alone.
_TABELAS_VINCULO = (
    "atendimento_partes", "atendimentos", "atendimento_propostas",
    "cliente_documentos", "cliente_notas", "cliente_imovel_interesses",
    "imovel_proprietarios",
)


def _tem_vinculos(client: Any, org_id: UUID, cliente_id: str) -> bool:
    for tabela in _TABELAS_VINCULO:
        achou = (
            _t(client, tabela).select("id").eq("org_id", str(org_id))
            .eq("cliente_id", cliente_id).limit(1).execute()
        ).data
        if achou:
            return True
    seguidores = (
        _t(client, CLIENTES_TABLE).select("id").eq("org_id", str(org_id))
        .eq("vinculado_a_cliente_id", cliente_id).limit(1).execute()
    ).data
    return bool(seguidores)


def _resolver_cliente_novo(
    client: Any,
    org_id: UUID,
    *,
    nome: Optional[str],
    celular: Optional[str],
    cpf: Optional[str],
    titular_id: UUID,
    lado: str,
    forcar_novo: bool = False,
) -> tuple[str, Optional[dict]]:
    """THE find-or-create for a party typed/synced by NAME (F109).

    Reuses an org cliente instead of minting a duplicate when, in order:
    1. the CPF matches an existing one (callers that pass a CPF are refused
       earlier with 409 so the operator links explicitly — this is only
       reached CPF-free of conflicts);
    2. no CPF is known (or none is on file) and exactly ONE cliente has the
       same normalised full name, holds no CPF, no canonical channel key, no
       other titular's vínculo, and NO links anywhere (an orphan left by an
       earlier add/remove or sync).
    A homonym with links or a CPF is never merged on name alone: a new cliente
    is created and an `aviso` is returned for the caller to surface. Returns
    `(cliente_id, aviso|None)`.
    """
    chave = chave_nome(nome)
    candidatos: list[dict] = []
    if chave and not forcar_novo:  # explicit "it is someone new" is honoured
        primeiro = chave.split()[0]
        vistos: set[str] = set()
        for coluna in ("nome_completo", "nome"):
            linhas = (
                _t(client, CLIENTES_TABLE)
                .select("id,nome,nome_completo,cpf,chave_canonica,vinculado_a_cliente_id")
                .eq("org_id", str(org_id))
                .ilike(coluna, f"{primeiro}%")
                .execute()
            ).data or []
            for r in linhas:
                rid = str(r["id"])
                if rid in vistos:
                    continue
                vistos.add(rid)
                if chave_nome(r.get("nome_completo") or r.get("nome")) == chave:
                    candidatos.append(r)
    orfaos = []
    homonimos = []
    for r in candidatos:
        rid = str(r["id"])
        if rid == str(titular_id):
            continue
        sem_conflito_cpf = not r.get("cpf")
        pertence = r.get("vinculado_a_cliente_id") in (None, str(titular_id))
        if sem_conflito_cpf and not r.get("chave_canonica") and pertence and not _tem_vinculos(client, org_id, rid):
            orfaos.append(r)
        else:
            homonimos.append(r)
    if len(orfaos) == 1:
        rid = str(orfaos[0]["id"])
        logger.info("cliente órfão %s reutilizado para o mesmo nome (F109)", rid)
        return rid, None
    novo = criar_cliente_minimo(
        client, org_id, nome=nome, celular=celular, vinculado_a=titular_id, lado=lado,
    )
    if len(orfaos) > 1 or homonimos:
        logger.warning("homônimo ambíguo para novo cliente %s (F109): %d órfãos, %d outros",
                       novo, len(orfaos), len(homonimos))
        return novo, {
            "codigo": "HOMONIMO_AMBIGUO",
            "mensagem": "Já existe(m) cadastro(s) com este mesmo nome; foi criado um novo. "
                        "Confira se não é a mesma pessoa.",
            "cliente_ids": [str(r["id"]) for r in orfaos + homonimos],
        }
    return novo, None


def _parte_do_cliente(
    client: Any, org_id: UUID, cliente_id: UUID, parte_id: UUID
) -> dict:
    """The parte row, proven to hang off an atendimento of THIS cliente.

    🔴 THE OWNERSHIP CHECK IS THE AUTHORISATION. `ensure_cliente` proves the
    cliente exists in the org; it says nothing about whether this PARTE belongs
    to them. Scoping the lookup by `org_id + parte_id` alone — which `remover`
    did, and which `atualizar_papel` copied — means any parte in the org is
    reachable through any cliente's URL: `DELETE /clientes/<A>/compradores/
    <parte-of-B>` succeeded and detached B's spouse from B's deal.

    Org is still the tenancy boundary, so this was never a cross-tenant leak.
    Within an org it is an authorisation hole all the same, and the correct
    shape already exists next door: `roteiros_service._obter` refuses a route
    reached through someone else's id, for the reason it states — "an id alone
    must never be enough to read or edit someone else's route."

    `listar` and `adicionar` were already correct (both go through
    `resolve_atendimento_id` and filter on `atendimento_id`). This is the same
    guarantee for the two verbs that lacked it.
    """
    ensure_cliente(client, org_id, cliente_id)
    rows = (
        _t(client, TABLE)
        .select("*")
        .eq("org_id", str(org_id))
        .eq("id", str(parte_id))
        .execute()
    ).data or []
    row = rows[0] if rows else None
    if row is None:
        raise NotFoundError(TABLE, str(parte_id))
    permitidos = {
        str(r["id"]) for r in _atendimentos_do_cliente(client, org_id, cliente_id)
    }
    if str(row.get("atendimento_id")) not in permitidos:
        # Indistinguishable from "does not exist", deliberately: telling a
        # caller that a parte exists but belongs to someone else is itself a
        # disclosure.
        raise NotFoundError(TABLE, str(parte_id))
    return row


def remover(client: Any, org_id: UUID, cliente_id: UUID, parte_id: UUID) -> None:
    """Detach a party. The PERSON is not deleted.

    Removing someone from a deal is not the same as erasing them, and their
    documents belong to them rather than to this atendimento. Cascading to the
    `clientes` row would destroy uploads the org may be legally required to
    retain (`cliente_documento_tipos.retencao_dias`), on a click that reads as
    "they're not part of this purchase after all".
    """
    _parte_do_cliente(client, org_id, cliente_id, parte_id)
    _t(client, TABLE).delete().eq("id", str(parte_id)).eq(
        "org_id", str(org_id)
    ).execute()


__all__ = [
    "PAPEIS",
    "PAPEIS_POR_LADO",
    "CAMPOS_CONTRATO_PARTE",
    "CAMPOS_PJ_CONTRATO",
    "CAMPOS_SEDE_PJ",
    "PAPEL_ANTIGO_PROPRIETARIO",
    "PAPEL_ANUENTE",
    "PAPEL_CONJUGE",
    "PAPEL_REPRESENTANTE",
    "PAPEL_PADRAO",
    "TABLE",
    "adicionar",
    "atualizar_dados_contrato",
    "atualizar_papel",
    "listar",
    "remover",
]
