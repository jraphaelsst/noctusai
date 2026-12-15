"""The commercial terms of one atendimento, and who gets what (migration 077).

Valor negociado, % de comissão, parceria, formas de pagamento, parcelas,
financiamento e FGTS — plus the computed breakdown the card renders.

🔴 THE PERCENTAGES ARE COPIED AT CREATION, NEVER RE-READ
--------------------------------------------------------
`negociacao_defaults` is the org's CURRENT rule. It is read exactly once per
negociação — when the row is created — and the values are written onto the
row. Changing the org default afterwards must not rewrite what was agreed on
a past deal, and a commission split is a record of an agreement rather than a
current setting.

🔴 MONEY IS `Decimal`, AND THE PARTS ALWAYS SUM TO THE WHOLE
-------------------------------------------------------------
Floats cannot represent centavos, and three independent
`round(total * pct / 100, 2)` calls do not add back up to `total` — they are
short or over by a centavo or two, unpredictably. On a R$ 500.000 sale with a
6% commission that is small money and a large problem: the agency's ledger
and the sum of its parts disagree, and nobody can tell which is right.

So every division here goes through `_ratear`, which allocates with the
largest-remainder method: each share is floored to the centavo, and the
leftover centavos are handed out one at a time to the largest remainders. The
result is exact by construction — `sum(parts) == total`, always, and a test
pins it on a deliberately awkward number.

🔴 `imovel_codigo` IS THE DEAL. `leads.codigo_imovel` IS THE ORIGIN.
--------------------------------------------------------------------
Two different facts, two different columns, and nothing copies one into the
other automatically. The owner stated it directly: a portal lead always names
the listing the person enquired about, and "not necessarily that ref is the
one that will have the proposta" — the deal's imóvel is the one that generated
the proposta that was ACCEPTED.

It *can* be the same property, and often is. That is why `obter` returns the
lead's origin código as `lead_imovel`, clearly labelled and separate: the UI
offers it as a one-click shortcut an operator can take. What no code here does
is take it FOR them. A prefilled deal property is a claim nobody made, and it
would be indistinguishable on screen from one somebody verified.

The single legitimate auto-write is the opposite case — see
`definir_imovel_do_atendimento`, which records an acceptance a human just
asserted.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal
from typing import Any, Optional
from uuid import UUID

from noctusai_lib.primitives.exceptions import NotFoundError, ValidationError_

from app.modules.card_hub import services as svc
from app.modules.imovel_hub import atendimento_imoveis_service as imoveis_do_atendimento
from app.modules.imovel_hub import busca_service as imovel_busca
from app.modules.imovel_hub.dados_service import ensure_imovel
from app.services import table_reads

TABLE = "atendimento_negociacao"
DEFAULTS_TABLE = "negociacao_defaults"

CENTAVO = Decimal("0.01")

#: 🔴 The canonical business rule, in code — NOT a coincidence copied from
#: consumer #1 (`KB § PATTERNS/architect/seed-canonical-defaults.md`).
#:
#: An org with no `negociacao_defaults` row uses exactly this, so a brand-new
#: org works with no data step and the override table means only "we differ".
#:
#: `pct_comissao` is absent on purpose: the user specified the SPLIT (50/45/5,
#: parceria 50) and never a commission RATE. Inventing one would put a number
#: nobody chose onto every new deal.
DEFAULTS: dict[str, Decimal] = {
    "pct_parceria": Decimal("50"),
    "pct_agencia": Decimal("50"),
    "pct_agentes": Decimal("45"),
    "pct_captador": Decimal("5"),
}

#: The percentages a caller may set. `pct_comissao` is here; the derived money
#: values are not — they are computed, never stored, so they cannot drift from
#: the inputs that produced them.
CAMPOS_EDITAVEIS: tuple[str, ...] = (
    "imovel_codigo",
    "valor_negociado",
    "pct_comissao",
    "tem_parceria",
    "pct_parceria",
    "pct_agencia",
    "pct_agentes",
    "pct_captador",
    "formas_pagamento",
    "parcelas",
    "financiamento",
    "fgts",
    "observacoes",
    "posse_data",
    "posse_condicoes",
    "permuta_ativo_id",
)

_PERCENTUAIS_INTERNOS = ("pct_agencia", "pct_agentes", "pct_captador")

#: Columns whose DB type is `numeric`. PostgREST hands these back as JSON
#: numbers, so they are stringified on the way out — see `_saida`.
_CAMPOS_NUMERICOS = (
    "valor_negociado",
    "pct_comissao",
    "pct_parceria",
    *_PERCENTUAIS_INTERNOS,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _t(client: Any, name: str):
    return table_reads.table(client, name)


def _dec(value: Any) -> Optional[Decimal]:
    """Coerce to `Decimal` via `str`, never via `float`.

    `Decimal(0.07)` is 0.070000000000000006938893903907228377647697925567626953125.
    `Decimal("0.07")` is 0.07. PostgREST hands numerics back as strings or
    floats depending on the driver, so the coercion has to be explicit.
    """
    if value is None or value == "":
        return None
    return Decimal(str(value))


def _ratear(total: Decimal, pesos: list[Decimal]) -> list[Decimal]:
    """Split `total` across `pesos` so the parts sum EXACTLY to `total`.

    Largest-remainder allocation: floor every share to the centavo, then hand
    the leftover centavos out one at a time, biggest remainder first.

    🔴 The naive alternative — rounding each share independently — is short or
    over by a few centavos depending on the numbers, so the agency's total and
    the sum of its parts disagree and neither is obviously wrong. That is the
    kind of discrepancy someone finds at payout time and cannot reconstruct.
    """
    soma_pesos = sum(pesos)
    if total <= 0 or soma_pesos <= 0:
        return [Decimal("0.00") for _ in pesos]

    exatos = [total * p / soma_pesos for p in pesos]
    pisos = [e.quantize(CENTAVO, rounding=ROUND_DOWN) for e in exatos]
    restante = int(((total - sum(pisos)) / CENTAVO).to_integral_value())

    # Biggest fractional remainder first; index breaks ties so the result is
    # deterministic rather than dependent on sort stability.
    ordem = sorted(
        range(len(pesos)),
        key=lambda i: (exatos[i] - pisos[i], -i),
        reverse=True,
    )
    for k in range(restante):
        pisos[ordem[k % len(pisos)]] += CENTAVO
    return pisos


def resolver_defaults(client: Any, org_id: UUID) -> dict[str, Decimal]:
    """The org's split rule — its override row, else the code constants."""
    rows = (
        _t(client, DEFAULTS_TABLE)
        .select("*")
        .eq("org_id", str(org_id))
        .limit(1)
        .execute()
    ).data or []
    resolvido = dict(DEFAULTS)
    resolvido["pct_comissao"] = None  # type: ignore[assignment]
    if rows:
        row = rows[0]
        for campo in ("pct_parceria", *_PERCENTUAIS_INTERNOS, "pct_comissao"):
            valor = _dec(row.get(campo))
            if valor is not None:
                resolvido[campo] = valor
    return resolvido


def _linha(client: Any, org_id: UUID, atendimento_id: UUID) -> Optional[dict]:
    rows = (
        _t(client, TABLE)
        .select("*")
        .eq("org_id", str(org_id))
        .eq("atendimento_id", str(atendimento_id))
        .limit(1)
        .execute()
    ).data or []
    return rows[0] if rows else None


def _membros(client: Any, org_id: UUID, cliente_id: UUID) -> list[dict]:
    """The funnel card's membros — the agents the agentes slice is split among.

    Read through `card_hub.services.get_membros` rather than re-querying
    `cliente_membros` here: that function already knows the table has no `id`
    column and pages on `lead_corretor_id`, and a second copy of that would be
    a second place to get it wrong.
    """
    return svc.get_membros(client, org_id, cliente_id)["items"]


def _captador(client: Any, org_id: UUID, imovel_codigo: Optional[str]) -> Optional[str]:
    if not imovel_codigo:
        return None
    rows = (
        _t(client, "imovel_dados")
        .select("captador_user_id")
        .eq("org_id", str(org_id))
        .eq("codigo", imovel_codigo)
        .limit(1)
        .execute()
    ).data or []
    return rows[0].get("captador_user_id") if rows else None


def calcular(
    row: dict,
    *,
    membros: list[dict],
    captador: Optional[dict],
) -> dict:
    """The money breakdown. Pure — no I/O, so it is trivially testable.

    Every amount is a string, not a float: this crosses JSON, and a float
    would reintroduce exactly the representation error `Decimal` was chosen to
    avoid the moment it is parsed on the other side.
    """
    valor = _dec(row.get("valor_negociado")) or Decimal("0")
    pct_comissao = _dec(row.get("pct_comissao"))

    if pct_comissao is None or valor <= 0:
        # Not an error — terms are routinely drafted before a price is agreed.
        # Returning zeroes rather than nulls would claim a split was computed.
        return {
            "calculavel": False,
            "motivo": "informe valor negociado e % de comissão",
            "comissao_total": None,
            "parceria": None,
            "nossa_parte": None,
            "agencia": None,
            "agentes_total": None,
            "agentes": [],
            "captador_total": None,
            "captador": captador,
        }

    comissao_total = (valor * pct_comissao / 100).quantize(CENTAVO)

    tem_parceria = bool(row.get("tem_parceria"))
    pct_parceria = _dec(row.get("pct_parceria")) or Decimal("0")
    if tem_parceria:
        parceria, nossa_parte = _ratear(
            comissao_total, [pct_parceria, Decimal("100") - pct_parceria]
        )
    else:
        parceria, nossa_parte = Decimal("0.00"), comissao_total

    agencia, agentes_total, captador_total = _ratear(
        nossa_parte,
        [
            _dec(row.get("pct_agencia")) or Decimal("0"),
            _dec(row.get("pct_agentes")) or Decimal("0"),
            _dec(row.get("pct_captador")) or Decimal("0"),
        ],
    )

    # The agentes slice, split equally among the card's membros. With no
    # membros the slice is reported as UNALLOCATED rather than quietly folded
    # into the agency's share — the money is owed to somebody who has not been
    # named yet, and saying so is the difference between a gap and a silent
    # reassignment.
    if membros:
        partes = _ratear(agentes_total, [Decimal("1")] * len(membros))
        agentes = [
            {"id": m["id"], "nome": m["nome"], "valor": str(v)}
            for m, v in zip(membros, partes)
        ]
    else:
        agentes = []

    return {
        "calculavel": True,
        "motivo": None,
        "comissao_total": str(comissao_total),
        "parceria": str(parceria),
        "nossa_parte": str(nossa_parte),
        "agencia": str(agencia),
        "agentes_total": str(agentes_total),
        "agentes": agentes,
        # Null captador means the 5% is unallocated, never silently the
        # agency's — same reason migration 075 leaves `captador_user_id` null.
        "captador_total": str(captador_total),
        "captador": captador,
    }


def _saida(
    row: Optional[dict],
    atendimento_id: UUID,
    *,
    defaults: dict,
    membros: list[dict],
    captador: Optional[dict],
    lead_imovel: Optional[dict] = None,
) -> dict:
    """An atendimento with no negociação row yet reads as the DEFAULTS, empty.

    Not a 404 and not `{}`: no terms recorded is the normal state of a new
    deal, and the percentages a user would start from are the org's rule.
    """
    if row is None:
        row = {
            "atendimento_id": str(atendimento_id),
            "imovel_codigo": None,
            "valor_negociado": None,
            "pct_comissao": (
                str(defaults["pct_comissao"])
                if defaults.get("pct_comissao") is not None
                else None
            ),
            "tem_parceria": False,
            "pct_parceria": str(defaults["pct_parceria"]),
            "pct_agencia": str(defaults["pct_agencia"]),
            "pct_agentes": str(defaults["pct_agentes"]),
            "pct_captador": str(defaults["pct_captador"]),
            "formas_pagamento": None,
            "parcelas": None,
            "financiamento": False,
            "fgts": False,
            "observacoes": None,
            "posse_data": None,
            "posse_condicoes": None,
            "permuta_ativo_id": None,
            "created_at": None,
            "updated_at": None,
            "existe": False,
        }
    else:
        row = {**row, "existe": True}

    out = {
        k: row.get(k)
        for k in (
            "atendimento_id",
            "imovel_codigo",
            "tem_parceria",
            "formas_pagamento",
            "parcelas",
            "financiamento",
            "fgts",
            "observacoes",
            "posse_data",
            "posse_condicoes",
            "permuta_ativo_id",
            "created_at",
            "updated_at",
            "existe",
        )
    }
    # S2 contract §C.3/§E5.5 — `valor_negociado`'s D1 quintet, FLAT (FE
    # consumer note, 2026-09-25 — S3 reads these keys directly, not a
    # nested `_proveniencia` dict). `None` on every quintet field for a
    # manually-typed or not-yet-set value — no provenance to show.
    for campo in ("origem", "documento_id", "em", "confirmado_por", "confirmado_em"):
        out[f"valor_negociado_{campo}"] = row.get(f"valor_negociado_{campo}")

    # 🔴 EVERY NUMERIC LEAVES AS A STRING, INCLUDING THE STORED INPUTS.
    #
    # `calcular` already stringified the DERIVED amounts, but these — the
    # values the user typed — were passed through raw, and PostgREST returns
    # `numeric` as a JSON NUMBER. So the contract said `string` while the wire
    # sent `500000.0`, and the frontend's `.trim()` on a "string" threw
    # `TypeError: e.trim is not a function` the moment a saved negociação was
    # re-opened. Every test fixture had been hand-written as strings, matching
    # the declared type rather than the wire, so nothing caught it — only a
    # live round-trip did.
    #
    # Strings, not floats, for the same reason the split is computed in
    # `Decimal`: `JSON.parse` turns 0.1 into a value that is not 0.1, and this
    # is money.
    for campo in _CAMPOS_NUMERICOS:
        valor = row.get(campo)
        out[campo] = None if valor is None else str(valor)

    # 🔴 A SIBLING OF `imovel_codigo`, NEVER A FALLBACK FOR IT. The frontend
    # renders this as labelled read-only context with a "usar este imóvel"
    # button; nothing here or downstream reads it when `imovel_codigo` is
    # null. See the module docstring for why that separation is load-bearing.
    out["lead_imovel"] = lead_imovel
    out["calculo"] = calcular(row, membros=membros, captador=captador)
    return out


def obter(
    client: Any, org_id: UUID, cliente_id: UUID, *, atendimento_id: Optional[UUID] = None
) -> dict:
    """The terms of this card's atendimento, plus the computed split. A caller that already knows WHICH
    atendimento it wants names it (`atendimento_id`, validated as this cliente's)."""
    atendimento_id = svc.resolve_atendimento_id(client, org_id, cliente_id, atendimento_id)
    row = _linha(client, org_id, UUID(str(atendimento_id)))
    defaults = resolver_defaults(client, org_id)
    membros = _membros(client, org_id, cliente_id)
    captador_id = _captador(client, org_id, (row or {}).get("imovel_codigo"))
    captador = table_reads.actor(
        table_reads.resolve_actors({captador_id} if captador_id else set()),
        captador_id,
    )
    return _saida(
        row,
        UUID(str(atendimento_id)),
        defaults=defaults,
        membros=membros,
        captador=captador,
        lead_imovel=_imovel_de_origem(client, org_id, UUID(str(atendimento_id))),
    )


def _imovel_de_origem(
    client: Any, org_id: UUID, atendimento_id: UUID
) -> Optional[dict]:
    """The listing the LEAD came from — context, never the answer.

    🔴 Returned under its own key (`lead_imovel`) and never merged into
    `imovel_codigo`. A portal lead names the anúncio the person enquired about;
    the deal is whatever property the accepted proposta was for, and the two
    coincide often enough to offer as a shortcut and rarely enough that
    assuming it would be wrong in a way nobody could see afterwards.

    `None` for a manually-created card, for a lead with no código, for a lead
    row that has since been deleted, and — 🔴 — for a código with no registry
    identity. All mean the same thing to the UI ("there is no anúncio to
    offer") and it renders nothing rather than an empty affordance.

    That last case is not hypothetical: `leads.codigo_imovel` is free text with
    no FK, while `imovel_codigo` is FK'd to `imovel_registry`, so a código the
    registry has never seen is offerable and unsaveable at the same time.
    Migration 063 measured 1019 distinct such códigos. Offering one produced a
    working-looking shortcut whose save 404s — and labelled it "fora do
    catálogo", which claims we know the property and it sold. `registrar_imovel`
    now gives every NEW portal lead an identity; this guard is what keeps the
    backlog from surfacing a dead button.
    """
    atendimentos = (
        _t(client, "atendimentos")
        .select("lead_id")
        .eq("org_id", str(org_id))
        .eq("id", str(atendimento_id))
        .limit(1)
        .execute()
    ).data or []
    lead_id = (atendimentos[0] if atendimentos else {}).get("lead_id")
    if not lead_id:
        return None

    leads = (
        _t(client, "leads")
        .select("codigo_imovel")
        .eq("org_id", str(org_id))
        .eq("id", str(lead_id))
        .limit(1)
        .execute()
    ).data or []
    bruto = (leads[0] if leads else {}).get("codigo_imovel")
    codigo = imovel_busca.canonical(str(bruto or ""))
    if not codigo:
        return None

    # Enriched through the SAME path the picker uses, so "veio do anúncio
    # ONE10337 — Apartamento, Pinheiros" reads identically to the row the
    # operator would have picked by hand, including `ativo_no_vista`.
    imovel = imovel_busca.enriquecer(client, org_id, [codigo]).get(codigo)
    # 🔴 Only offer what the save path would ACCEPT. `imovel_codigo` is FK'd to
    # `imovel_registry`; a código with no registry identity would render a
    # shortcut that 404s on Save. See the docstring.
    if not imovel or not imovel.get("registrado"):
        return None
    return imovel


def atualizar(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    *,
    valores: dict,
    usuario_id: Optional[UUID],
) -> dict:
    """Create or update this atendimento's terms. Absence means "leave alone"."""
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))

    recusados = sorted(set(valores) - set(CAMPOS_EDITAVEIS))
    if recusados:
        raise ValidationError_(
            f"Campos não editáveis: {', '.join(recusados)}", field=recusados[0]
        )

    patch = {k: v for k, v in valores.items() if k in CAMPOS_EDITAVEIS}

    # Decimals cross the wire as strings so PostgREST stores them exactly.
    for campo in ("valor_negociado", "pct_comissao", "pct_parceria", *_PERCENTUAIS_INTERNOS):
        if campo in patch and patch[campo] is not None:
            patch[campo] = str(_dec(patch[campo]))

    # 🔴 A human PATCH of `valor_negociado` is ALWAYS 'manual',
    # confirmed-by-construction (S2 contract §C.7 — "manual writers must
    # stamp provenance", same convention `clientes_service.update_cliente`
    # uses). Without this, a human edit over a machine-pending value would
    # leave it reading as still-pending and keep blocking `gerar` (409) on a
    # value a person just typed.
    if "valor_negociado" in patch:
        now_prov = _now()
        patch["valor_negociado_origem"] = "manual"
        patch["valor_negociado_documento_id"] = None
        patch["valor_negociado_em"] = now_prov
        patch["valor_negociado_confirmado_por"] = str(usuario_id) if usuario_id else None
        patch["valor_negociado_confirmado_em"] = now_prov

    if "imovel_codigo" in patch:
        patch["imovel_codigo"] = _canonizar_imovel(client, org_id, patch["imovel_codigo"])

    if "permuta_ativo_id" in patch:
        patch["permuta_ativo_id"] = _validar_permuta_ativo(
            client, org_id, patch["permuta_ativo_id"]
        )

    _gravar(client, org_id, atendimento_id, patch, usuario_id=usuario_id)
    return obter(client, org_id, cliente_id)


def _validar_permuta_ativo(
    client: Any, org_id: UUID, valor: Optional[Any]
) -> Optional[str]:
    """A 404 naming the id, never a raw FK violation — same argument
    `_canonizar_imovel` makes for `imovel_codigo`, applied to the sibling
    column migration 108 adds."""
    if valor is None:
        return None
    rows = (
        _t(client, "permuta_ativos")
        .select("id")
        .eq("org_id", str(org_id))
        .eq("id", str(valor))
        .limit(1)
        .execute()
    ).data or []
    if not rows:
        raise NotFoundError("permuta_ativos", str(valor))
    return str(valor)


def _canonizar_imovel(client: Any, org_id: UUID, valor: Any) -> Optional[str]:
    """Canonicalise the deal's código and PROVE it is one we know.

    🔴 Neither of these happened before, and both are the same bug wearing two
    hats. `imovel_codigo` is FK'd to `imovel_registry (org_id,
    codigo_canonical)` (077) — an uppercase-only column. A lowercase `one4770`
    and a typo'd `ONE4771` were both handed straight to PostgREST, which
    answered with a raw foreign-key violation; the driver surfaced that as a
    500 and the operator saw "erro ao salvar" with no mention of the código
    they had just typed.

    `roteiros_service._validar_codigos` already made exactly this argument for
    `visitas` — "a raw FK violation would surface as a 500 from the driver and
    tell the caller nothing" — and reached for the same `ensure_imovel`. This
    is that decision applied to the sibling column that was still missing it.

    An empty string is `None`, not `''`: clearing which property a deal is
    about is a real operation, and `''` is not a código the registry can hold.
    """
    if valor is None:
        return None
    codigo = imovel_busca.canonical(str(valor))
    if not codigo:
        return None
    # 404 naming the código, never a driver-level 500 naming a constraint.
    ensure_imovel(client, org_id, codigo)
    return codigo


def _gravar(
    client: Any,
    org_id: UUID,
    atendimento_id: UUID,
    patch: dict,
    *,
    usuario_id: Optional[UUID],
) -> None:
    """Write the row, then keep `imovel_codigo ∈ atendimento_imoveis`.

    🔴 THE SINGLE WRITER OF `imovel_codigo` (also reached by
    `roteiros_service.registrar_proposta` through
    `definir_imovel_do_atendimento`), which is why the junction invariant of
    contract `atendimento-partes-imoveis` §3.5 is enforced HERE and nowhere
    else: the imóvel under negotiation must always be one of the imóveis the
    atendimento is linked to. `origem="negociacao"` upgrades a weaker link
    (lead/manual) and revives a soft-deleted one — the deal is now explicitly
    about it. Clearing the código (`None`) never unlinks: the junction holds
    every imóvel the atendimento is about, not only the negotiated one.

    Runs AFTER the row write so a failed write never links an imóvel the deal
    does not name; the código reaching here has already passed
    `_canonizar_imovel`, so the registry FK cannot fail.
    """
    _gravar_linha(client, org_id, atendimento_id, patch, usuario_id=usuario_id)
    codigo = patch.get("imovel_codigo")
    if codigo:
        imoveis_do_atendimento.garantir_vinculo(
            client, org_id, atendimento_id, codigo, origem="negociacao",
            usuario_id=usuario_id,
        )


def _gravar_linha(
    client: Any,
    org_id: UUID,
    atendimento_id: UUID,
    patch: dict,
    *,
    usuario_id: Optional[UUID],
) -> None:
    """Insert-with-defaults or update, whichever this atendimento needs.

    Extracted from `atualizar` when `definir_imovel_do_atendimento` became a
    second writer: both have to know that a first write materialises the org's
    split rule onto the row, and a copy of that would be the place the two
    quietly diverge.
    """
    atual = _linha(client, org_id, atendimento_id)
    if atual is None:
        # 🔴 The one moment the org defaults are read for this row. From here
        # on the percentages are this agreement's own, and swapping the org
        # rule never touches them.
        defaults = resolver_defaults(client, org_id)
        base = {
            "atendimento_id": str(atendimento_id),
            "org_id": str(org_id),
            "tem_parceria": False,
            "financiamento": False,
            "fgts": False,
            "pct_parceria": str(defaults["pct_parceria"]),
            "pct_agencia": str(defaults["pct_agencia"]),
            "pct_agentes": str(defaults["pct_agentes"]),
            "pct_captador": str(defaults["pct_captador"]),
            "created_at": _now(),
            "created_por": str(usuario_id) if usuario_id else None,
        }
        if defaults.get("pct_comissao") is not None:
            base["pct_comissao"] = str(defaults["pct_comissao"])
        linha = {**base, **patch}
        _validar_split(linha)
        _t(client, TABLE).insert(linha).execute()
        _sincronizar_valor_processo(client, org_id, atendimento_id, patch)
        return

    _validar_split({**atual, **patch})
    patch = {
        **patch,
        "updated_at": _now(),
        "updated_por": str(usuario_id) if usuario_id else None,
    }
    _t(client, TABLE).update(patch).eq("org_id", str(org_id)).eq(
        "atendimento_id", str(atendimento_id)
    ).execute()
    _sincronizar_valor_processo(client, org_id, atendimento_id, patch)


def _sincronizar_valor_processo(
    client: Any, org_id: UUID, atendimento_id: UUID, patch: dict
) -> None:
    """Keep `processos_venda.valor` equal to `valor_negociado`.

    The processo card (and the Processos board totals) read `valor`; it is
    seeded at accept time (`pipeline.aceite`), and this keeps it in step when
    the negotiated value changes afterwards. A no-op until a processo exists
    and while `valor_negociado` is not part of the write. A cleared value
    (None) maps to 0 — the column is NOT NULL.
    """
    if "valor_negociado" not in patch:
        return
    novo = _dec(patch["valor_negociado"]) or Decimal("0")
    _t(client, "processos_venda").update({"valor": str(novo)}).eq(
        "org_id", str(org_id)
    ).eq("atendimento_id", str(atendimento_id)).execute()


def imovel_do_atendimento(
    client: Any, org_id: UUID, atendimento_id: UUID
) -> Optional[str]:
    """Which property this deal is about, or `None` if nobody has said yet."""
    return (_linha(client, org_id, atendimento_id) or {}).get("imovel_codigo")


def definir_imovel_do_atendimento(
    client: Any,
    org_id: UUID,
    atendimento_id: UUID,
    codigo: Optional[str],
    *,
    usuario_id: Optional[UUID],
) -> Optional[str]:
    """Record the property of a deal, keyed on the ATENDIMENTO.

    🔴 THIS IS THE ONE AUTO-WRITE OF `imovel_codigo` THAT IS CORRECT, and it
    looks like the one the module docstring forbids. The difference is WHO
    ASSERTED IT.

    The lead's origin código must never be copied here, because no human said
    "this is the property being sold" — a portal supplied it, and the
    enquiry-to-purchase mapping is only usually the identity. An ACCEPTED
    PROPOSTA is the exact opposite: an operator has just explicitly recorded
    that this property, on this deal, had its offer accepted. Copying that into
    the deal is not an inference, it is the recording of a decision that has
    already been made — and NOT copying it would mean asking the same person to
    type the same fact a second time, which is how the two drift apart.

    Do not "fix" one of these two rules to match the other. They disagree on
    purpose.

    Returns the código now stored.
    """
    canonico = _canonizar_imovel(client, org_id, codigo)
    _gravar(
        client, org_id, atendimento_id, {"imovel_codigo": canonico},
        usuario_id=usuario_id,
    )
    return canonico


def _validar_split(linha: dict) -> None:
    """The in-house split must total 100%.

    The DB has the same CHECK. This exists so the caller gets a named,
    actionable 400 instead of a driver-level 500 — the constraint is the
    backstop, not the message.
    """
    soma = sum(
        (_dec(linha.get(c)) or Decimal("0")) for c in _PERCENTUAIS_INTERNOS
    )
    if soma != Decimal("100"):
        raise ValidationError_(
            "A divisão interna (agência + agentes + captador) precisa somar "
            f"100% — informado: {soma}%",
            field="pct_agencia",
        )


def obter_defaults(client: Any, org_id: UUID) -> dict:
    resolvido = resolver_defaults(client, org_id)
    return {
        k: (str(v) if v is not None else None) for k, v in resolvido.items()
    }


def atualizar_defaults(
    client: Any, org_id: UUID, *, valores: dict, usuario_id: Optional[UUID]
) -> dict:
    """Swap the org's business rule.

    🔴 Existing negociações are NOT touched — that is the entire reason the
    percentages are copied onto each row. This changes what the NEXT deal
    starts from.
    """
    permitidos = ("pct_comissao", "pct_parceria", *_PERCENTUAIS_INTERNOS)
    recusados = sorted(set(valores) - set(permitidos))
    if recusados:
        raise ValidationError_(
            f"Campos não editáveis: {', '.join(recusados)}", field=recusados[0]
        )

    atual = (
        _t(client, DEFAULTS_TABLE)
        .select("*")
        .eq("org_id", str(org_id))
        .limit(1)
        .execute()
    ).data or []

    patch = {
        k: (str(_dec(v)) if v is not None else None) for k, v in valores.items()
    }
    _validar_split({**(atual[0] if atual else _defaults_como_linha()), **patch})

    if atual:
        patch["updated_at"] = _now()
        patch["updated_por"] = str(usuario_id) if usuario_id else None
        _t(client, DEFAULTS_TABLE).update(patch).eq("org_id", str(org_id)).execute()
    else:
        linha = {
            "org_id": str(org_id),
            **_defaults_como_linha(),
            **patch,
            "created_at": _now(),
            "updated_por": str(usuario_id) if usuario_id else None,
        }
        _t(client, DEFAULTS_TABLE).insert(linha).execute()

    return obter_defaults(client, org_id)


def _defaults_como_linha() -> dict:
    return {k: str(v) for k, v in DEFAULTS.items()}


__all__ = [
    "CAMPOS_EDITAVEIS",
    "DEFAULTS",
    "TABLE",
    "atualizar",
    "atualizar_defaults",
    "calcular",
    "obter",
    "obter_defaults",
    "resolver_defaults",
]
