"""Projects this product's rows into the shared scorer's vocabulary.

🔴 THIS FILE IS THE WHOLE REASON THE ENGINE COULD BE SHARED.

``noctusai_lib.domain.real_estate.matching`` scores two plain dicts and knows
nothing about either product's storage. erp hands it rows straight out of one
wide ``ativos`` table. This product cannot: the property data lives in
``social_wiring.imoveis``, which is Vista's mirror — 2065 rows, resynced on a
schedule, and NOT ours to write. The swap intent lives in
``permuta_ativos``/``permuta_interesses``, which are ours.

So the ``imovel`` side of every pair is assembled at read time from two rows,
and this module is where the two vocabularies are reconciled. Getting it wrong
is silent: a mis-mapped field does not raise, it just scores zero forever and
the matches quietly get worse.

THE MAPPING, AND THE FOUR PLACES THE NAMES DISAGREE
───────────────────────────────────────────────────
    scorer            social_wiring.imoveis        why it differs
    ─────────────────────────────────────────────────────────────────────
    valor             valor_venda                  Vista splits venda/locação
    estado            uf                           Vista's own column name
    quartos           dormitorios                  Vista's own column name
    tipo_imovel       categoria                    Vista's own column name
    titulo_anuncio    titulo
    descricao_seo     descricao_web
    tour_virtual_url  tour_360
    condominio_nome   empreendimento               Vista has no condo entity

Everything else lines up by name. `pontos_de_interesse` has no Vista
equivalent and is left absent rather than faked from `caracteristicas` — the
scorer gives it one listing-quality point, and inventing a value to collect it
would flatter every listing equally, which is the same as scoring nobody.

🔴 `aceita_permutas` IS DERIVED FOR THE SCORER, AND THE CATALOG FLAG FILTERS.
A listing with an intent row in `permuta_ativos` is offered for a swap, so the
scorer's `aceita_permutas` is True for it. ``imoveis.aceita_permuta`` was NULL
everywhere until late 2026; Vista fills it now (278 True on 2026-12-08), so an
explicit False is read as "the owner does not accept a swap" and the listing
is left out (`motivo_indisponivel`). NULL still means "unknown", never "no".
"""
from __future__ import annotations

import logging
import re
from typing import Any, Iterable, Optional

from noctusai_lib.domain.real_estate.permuta import PERCENTUAL_NEGOCIAVEL, resolver_lugares

from app.services.vista_status import status_fora_do_mercado

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"

#: Only what the scorer reads, plus `codigo` to join on. Explicit rather than
#: `*` so widening `imoveis` (69 columns and growing) cannot silently widen
#: every matching query.
IMOVEL_FIELDS = (
    "codigo,titulo,categoria,status,aceita_permuta,cidade,bairro,uf,zona,regiao,empreendimento,"
    "valor_venda,area_total,area_privativa,dormitorios,suites,vagas,"
    "descricao_web,fotos,foto_destaque,tour_360,caracteristicas,corretores"
)

ATIVO_FIELDS = (
    "id,org_id,natureza,imovel_codigo,codigo,corretor_id,"
    "proprietario_nome,proprietario_telefone,proprietario_email,"
    "tipo_imovel,cep,logradouro,numero,bairro,cidade,uf,zona,condominio_nome,"
    "valor,area_total,area_privativa,quartos,suites,vagas,"
    "faixa_preco_min,faixa_preco_max,regiao_preferida,"
    "aceita_completar_diferenca,limite_complemento,percentual_min,percentual_max,"
    "observacoes,interesses_descricao,status,origem,origem_id,"
    "tipos_aceitos,quartos_min,vagas_min,condominio_fechado,"
    "embedding,embedding_interesses"
)

INTERESSE_FIELDS = (
    "id,ativo_id,tipo,tipo_imovel,zona,cidade,bairro,"
    "valor_minimo,valor_maximo,percentual_min,percentual_max,"
    "marca,modelo,ano_min,ano_max,observacoes"
)


def _f(value: Any) -> Optional[float]:
    """Numeric columns arrive as Decimal or str from the driver."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def interesse_para_scorer(row: dict) -> dict:
    """One `permuta_interesses` row in the shape the scorer's gate reads.

    The scorer calls these `valor_min`/`valor_max`; the table calls them
    `valor_minimo`/`valor_maximo` to match every other value band in this
    schema (`atendimento_negociacao`, `agentes_financeiros`). The rename lives
    here rather than in the column names, because the schema's internal
    consistency outlives any one consumer's vocabulary.
    """
    return {
        "tipo": row.get("tipo") or "imovel",
        "tipo_imovel": row.get("tipo_imovel"),
        "cidade": row.get("cidade"),
        "bairro": row.get("bairro"),
        "zona": row.get("zona"),
        "valor_min": _f(row.get("valor_minimo")),
        "valor_max": _f(row.get("valor_maximo")),
        # "até X% do valor em permuta" -- read by the scorer's `acima_do_pedido`.
        "percentual_max": _f(row.get("percentual_max")),
        "marca": row.get("marca"),
        "modelo": row.get("modelo"),
        "observacoes": row.get("observacoes"),
    }


def listar_regioes(client: Any, org_id: str) -> list[dict]:
    """The org's place gazetteer (`permuta_regioes`), or [] when it has none.

    Org-scoped DATA: the seed scorer holds no region list. A missing table (the
    migration not applied yet) reads as "no gazetteer" -- places then resolve as
    plain names, never as a crash in the matching run.
    """
    try:
        return (
            client.schema(SCHEMA).table("permuta_regioes")
            .select("chave,nome,aliases,cidades,km_min,km_max")
            .eq("org_id", org_id).execute()
        ).data or []
    except Exception as exc:  # noqa: BLE001 -- logged; matching proceeds without the gazetteer
        logger.warning("permutas: gazetteer indisponivel (%s) -- lugares lidos como nomes simples", type(exc).__name__)
        return []


def _interesse_estruturado(ativo: dict) -> list[dict]:
    """The ativo's own structured wants as scorer interests (no `permuta_interesses` rows).

    From `tipos_aceitos` + `faixa_preco_*` -- written by a broker or read from the
    owner's text (origem in `criterios_origem`). One interest per accepted type,
    so "apartamento ou casa" accepts either; a ceiling alone is one open-type interest.
    """
    tipos = [t for t in (ativo.get("tipos_aceitos") or []) if t]
    vmin, vmax = _f(ativo.get("faixa_preco_min")), _f(ativo.get("faixa_preco_max"))
    if not tipos and not (vmin or vmax):
        return []
    return [
        {"tipo": "imovel", "tipo_imovel": t, "valor_min": vmin, "valor_max": vmax,
         "percentual_max": _f(ativo.get("percentual_max")), "observacoes": None}
        for t in (tipos or [None])
    ]


def ativo_para_scorer(
    ativo: dict,
    *,
    imovel: Optional[dict] = None,
    interesses: Iterable[dict] = (),
    regioes: Iterable[dict] = (),
    percentual_modo: Optional[str] = None,
) -> Optional[dict]:
    """Build the scorer's dict for one ativo.

    Returns ``None`` for a `natureza='imovel'` row whose catalog listing could
    not be resolved.

    🔴 NONE, NOT A STUB. An `imovel` ativo carries no specs of its own — every
    one of them lives in `imoveis`. Emitting the row anyway would put a
    property with no price, no area and no location into the candidate pool,
    where the scorer would rate it against everything and the hard gate would
    reject it for reasons that have nothing to do with the actual property.
    The caller counts these and reports them; see `listar_ativos_para_scorer`.
    """
    natureza = ativo.get("natureza")
    lista_interesses = [interesse_para_scorer(i) for i in interesses]
    if not lista_interesses:
        lista_interesses = _interesse_estruturado(ativo)

    base = {
        "id": ativo["id"],
        "natureza": natureza,
        "status": ativo.get("status") or "ativo",
        "interesses": lista_interesses,
        "embedding": ativo.get("embedding"),
        "embedding_interesses": ativo.get("embedding_interesses"),
        # The scorer excludes a pair whose two sides share an owner. There is
        # still no `clientes` identity behind a legacy ativo (migration 101),
        # but the row carries the owner's CONTACT, and that is identity
        # enough to say "same person": 2026-10-12 live smoke, the top match
        # paired two properties of the same owner ("MPM", 22 ativos under 2
        # phones). Phone digits, else e-mail — never the bare name ("Larissa"
        # x2 are two people). No contact => None, which the lib's guard reads
        # as "unknown", never as "same".
        "owner_id": identidade_proprietario(ativo),
        # The intent's own prose. The swap scorer reads it next to each
        # interest's `observacoes` when looking for a named place.
        "observacoes": ativo.get("observacoes"),
        # The owner's stated places, resolved against the org gazetteer. [] =
        # unknown (soft); non-empty = a listing outside them is rejected.
        "lugares_aceitos": resolver_lugares(ativo.get("regiao_preferida") or [], regioes),
        # Share of the owner's value accepted as a property (>=100 = no limit)
        # and what to do with an offer above it: 'negociavel' | 'rejeitar'.
        "percentual_max": _f(ativo.get("percentual_max")),
        "percentual_modo": percentual_modo or PERCENTUAL_NEGOCIAVEL,
        "limite_complemento": _f(ativo.get("limite_complemento")),
        "criterios": {
            "quartos_min": ativo.get("quartos_min"),
            "vagas_min": ativo.get("vagas_min"),
            "condominio_fechado": ativo.get("condominio_fechado"),
        },
    }

    if natureza == "imovel":
        if not imovel:
            return None
        return {
            **base,
            # 🔴 DERIVED — see the module header. The stored column is NULL on
            # every Vista row; the intent row IS the acceptance.
            "aceita_permutas": True,
            "tipo_imovel": imovel.get("categoria"),
            "cidade": imovel.get("cidade"),
            "bairro": imovel.get("bairro"),
            "estado": imovel.get("uf"),
            "zona": imovel.get("zona") or imovel.get("regiao"),
            "valor": _f(imovel.get("valor_venda")),
            "area_total": _f(imovel.get("area_total")),
            "area_privativa": _f(imovel.get("area_privativa")),
            "quartos": imovel.get("dormitorios"),
            "suites": imovel.get("suites"),
            "vagas": imovel.get("vagas"),
            "titulo_anuncio": imovel.get("titulo"),
            "descricao_seo": imovel.get("descricao_web"),
            "fotos": imovel.get("fotos") or [],
            "tour_virtual_url": imovel.get("tour_360"),
            "condominio_nome": imovel.get("empreendimento"),
            # The bands and the prose stay on OUR row even for the imóvel
            # side: they are the intent, not the property.
            "faixa_preco_min": _f(ativo.get("faixa_preco_min")),
            "faixa_preco_max": _f(ativo.get("faixa_preco_max")),
            "regiao_preferida": ativo.get("regiao_preferida") or [],
            "aceita_completar_diferenca": ativo.get("aceita_completar_diferenca"),
        }

    # `permuta_imovel` / `permuta_automovel` — everything is ours, because a
    # property a client brings is frequently not in the catalog at all.
    return {
        **base,
        "tipo_imovel": ativo.get("tipo_imovel"),
        "cidade": ativo.get("cidade"),
        "bairro": ativo.get("bairro"),
        "estado": ativo.get("uf"),
        "zona": ativo.get("zona"),
        "valor": _f(ativo.get("valor")),
        "area_total": _f(ativo.get("area_total")),
        "area_privativa": _f(ativo.get("area_privativa")),
        "quartos": ativo.get("quartos"),
        "suites": ativo.get("suites"),
        "vagas": ativo.get("vagas"),
        "condominio_nome": ativo.get("condominio_nome"),
        "faixa_preco_min": _f(ativo.get("faixa_preco_min")),
        "faixa_preco_max": _f(ativo.get("faixa_preco_max")),
        "regiao_preferida": ativo.get("regiao_preferida") or [],
        "aceita_completar_diferenca": ativo.get("aceita_completar_diferenca"),
    }


def identidade_proprietario(ativo: dict) -> Optional[str]:
    """A stable owner key from the ativo's own contact columns, or None.

    Phone first (digits only; a leading Brazil 55 dropped from 12-13 digit
    numbers so "+55 11 9..." and "(11) 9..." agree; a pre-2016 8-digit
    mobile gains its 9), then e-mail (lower-
    cased). Fewer than 8 digits is not a phone. The NAME is deliberately not
    used: a shared first name is not a shared owner.
    """
    digitos = re.sub(r"\D", "", str(ativo.get("proprietario_telefone") or ""))
    if len(digitos) in (12, 13) and digitos.startswith("55"):
        digitos = digitos[2:]
    # A pre-2016 mobile is stored without the leading 9 (DDD + 8 digits whose
    # first is 6-9; landlines start 2-5): "1181938800" and "11981938800" are
    # the same phone — 2026-10-12 live smoke, the MPM self-swap survived on
    # exactly this.
    if len(digitos) == 10 and digitos[2] in "6789":
        digitos = digitos[:2] + "9" + digitos[2:]
    if len(digitos) >= 8:
        return f"tel:{digitos}"
    email = str(ativo.get("proprietario_email") or "").strip().lower()
    if "@" in email:
        return f"email:{email}"
    return None


#: Why a catalog listing cannot be offered in a swap today. 2026-12-08: 94 of 293 suggestions paired a listing
#: Vista had delisted, one offered only for rent, or one whose owner Vista says does NOT accept a swap.
INDISPONIVEL_FORA_DO_VISTA = "fora_do_vista"
INDISPONIVEL_SO_ALUGUEL = "so_aluguel"
INDISPONIVEL_SEM_PERMUTA = "nao_aceita_permuta"
INDISPONIVEL_FORA_DO_MERCADO = "fora_do_mercado"  # still in Vista, but sold / rented / suspended / pending


def motivo_indisponivel(imovel: dict, registro: Optional[dict]) -> Optional[str]:
    """Why this listing is out of the market for a swap, or None when it is available.

    A listing with no registry row is NOT out: the registry is filled by the Vista refresh, and "not seen yet" is
    not "delisted". `aceita_permuta` None (Vista never set it) is not a no either."""
    if registro is not None and registro.get("ativo_no_vista") is False:
        return INDISPONIVEL_FORA_DO_VISTA
    if status_fora_do_mercado(imovel.get("status")):
        return INDISPONIVEL_FORA_DO_MERCADO
    if str(imovel.get("status") or "").strip().lower() == "aluguel":
        return INDISPONIVEL_SO_ALUGUEL
    if imovel.get("aceita_permuta") is False:
        return INDISPONIVEL_SEM_PERMUTA
    return None


def canonico(codigo: Any) -> str:
    """The registry's spelling of a código (`imovel_registry.codigo_canonical`)."""
    return str(codigo or "").strip().upper()


def registros_por_codigo(client: Any, org_id: str, codigos: Iterable[str]) -> dict[str, dict]:
    """`imovel_registry` rows (Vista presence) keyed by canonical código, in chunks of 200 (one query each, URL-
    length safe; a chunk is far under the 1000-row response cap since código is unique per org)."""
    canon = sorted({canonico(c) for c in codigos if c})
    saida: dict[str, dict] = {}
    for i in range(0, len(canon), 200):
        linhas = (
            client.schema(SCHEMA).table("imovel_registry")
            .select("codigo_canonical,ativo_no_vista")
            .eq("org_id", org_id)
            .in_("codigo_canonical", canon[i:i + 200])
            .execute()
        ).data or []
        saida.update({r["codigo_canonical"]: r for r in linhas})
    return saida


def listar_ativos_para_scorer(
    client: Any,
    org_id: str,
    *,
    natureza: Optional[list[str]] = None,
    apenas_ativos: bool = True,
    indisponiveis: Optional[dict[str, str]] = None,
    percentual_modo: Optional[str] = None,
) -> tuple[list[dict], list[str]]:
    """Every matchable ativo for an org, already in the scorer's shape.

    Returns ``(ativos, codigos_nao_resolvidos)``.

    🔴 THE SECOND ELEMENT IS NOT DECORATION. An `imovel` intent whose listing
    has left the catalog (Vista de-lists, and 52 of the legacy refs are
    already gone) drops out of matching entirely. Silently, that reads as "no
    matches for this property" — indistinguishable from a real answer. Handing
    the codes back makes the caller say how many were skipped, which is what
    turns an invisible shrinkage into a number someone can act on.

    `indisponiveis`, when a dict is passed, is filled with {código: motivo} for listings that ARE in the catalog
    but out of the market for a swap (`motivo_indisponivel`); they are left out of the result, never scored.

    Four queries, never N+1: the ativos, their interests, one batched `in_` over the catalog and one over the
    registry.
    """
    q = client.schema(SCHEMA).table("permuta_ativos").select(ATIVO_FIELDS).eq("org_id", org_id)
    if natureza:
        q = q.in_("natureza", natureza)
    if apenas_ativos:
        q = q.eq("status", "ativo")
    ativos = (q.execute()).data or []
    if not ativos:
        return [], []

    ids = [a["id"] for a in ativos]
    interesses_rows = (
        client.schema(SCHEMA)
        .table("permuta_interesses")
        .select(INTERESSE_FIELDS)
        .in_("ativo_id", ids)
        .execute()
    ).data or []
    por_ativo: dict[str, list[dict]] = {}
    for row in interesses_rows:
        por_ativo.setdefault(row["ativo_id"], []).append(row)

    codigos = [a["imovel_codigo"] for a in ativos if a.get("imovel_codigo")]
    imoveis_por_codigo: dict[str, dict] = {}
    if codigos:
        imoveis = (
            client.schema(SCHEMA)
            .table("imoveis")
            .select(IMOVEL_FIELDS)
            .eq("org_id", org_id)
            .in_("codigo", codigos)
            .execute()
        ).data or []
        imoveis_por_codigo = {i["codigo"]: i for i in imoveis}
    registros = registros_por_codigo(client, org_id, imoveis_por_codigo)
    regioes = listar_regioes(client, org_id)

    saida: list[dict] = []
    nao_resolvidos: list[str] = []
    for ativo in ativos:
        codigo = ativo.get("imovel_codigo")
        if ativo.get("natureza") == "imovel" and codigo in imoveis_por_codigo:
            motivo = motivo_indisponivel(imoveis_por_codigo[codigo], registros.get(canonico(codigo)))
            if motivo:
                if indisponiveis is not None:
                    indisponiveis[codigo] = motivo
                continue
        projetado = ativo_para_scorer(
            ativo,
            imovel=imoveis_por_codigo.get(codigo) if codigo else None,
            interesses=por_ativo.get(ativo["id"], []),
            regioes=regioes,
            percentual_modo=percentual_modo,
        )
        if projetado is None:
            nao_resolvidos.append(codigo or ativo["id"])
            continue
        saida.append(projetado)

    if nao_resolvidos:
        logger.warning(
            "permutas: %d intenção(ões) sem imóvel no catálogo, fora do matching: %s",
            len(nao_resolvidos),
            ", ".join(nao_resolvidos[:10]),
        )

    return saida, nao_resolvidos


def como_oferta(ativo_scorer: dict) -> dict:
    """The same ativo seen as swap currency rather than as a listing.

    🔴 THIS IS THE PAIRING THE BUSINESS ACTUALLY RUNS ON, and erp's model does
    not have it. In the legacy corpus **77 of 82 matches are imóvel × imóvel**
    — two catalog listings whose owners each accept a swap, trading with each
    other. Only 5 pair a listing against a separately-registered permuta.

    erp only ever scores `imovel` against `permuta_*`, because in erp a
    permuta is a distinct thing a client brings. Here a listing marked "aceita
    permuta" is BOTH at once: a property someone could take, and currency
    someone is offering. The two roles are one row read from two directions.

    Flipping `natureza` is what lets the shared scorer see the second
    direction: `calcular_compatibilidade_specs` and `passa_filtros_minimos`
    both branch on the RIGHT-hand side's natureza, and with `imovel` there
    they fall through — specs score 0 for every pair and the region gate never
    applies. The property's own fields are already populated from the catalog,
    so relabelling is all that is needed; nothing is fabricated.

    Since 2026-10-26 the permutas engine (`service.gerar_matches`) no longer
    needs this: it scores pairs with `noctusai_lib.domain.real_estate.permuta`,
    which is symmetric and ignores `natureza`. The similarity engine's other
    consumer — `imovel_hub.similares_service` — still relies on it.
    """
    return {**ativo_scorer, "natureza": "permuta_imovel"}


def texto_para_embedding(ativo_scorer: dict) -> str:
    """The prose that represents what this ativo IS.

    Built from the projected dict rather than the raw row, so the imóvel side
    describes the CATALOG listing (which has areas, rooms and a description)
    and not the near-empty intent row that points at it.
    """
    partes: list[str] = []
    if ativo_scorer.get("tipo_imovel"):
        partes.append(f"Tipo: {ativo_scorer['tipo_imovel']}")

    local = ", ".join(
        p for p in (
            ativo_scorer.get("bairro"),
            ativo_scorer.get("cidade"),
            ativo_scorer.get("estado"),
        ) if p
    )
    if local:
        partes.append(f"Localização: {local}")
    if ativo_scorer.get("condominio_nome"):
        partes.append(f"Condomínio: {ativo_scorer['condominio_nome']}")

    area = ativo_scorer.get("area_privativa") or ativo_scorer.get("area_total")
    if area:
        partes.append(f"Área: {area}m²")
    for rotulo, chave in (("Quartos", "quartos"), ("Suítes", "suites"), ("Vagas", "vagas")):
        if ativo_scorer.get(chave):
            partes.append(f"{rotulo}: {ativo_scorer[chave]}")
    if ativo_scorer.get("valor"):
        partes.append(f"Valor: R$ {ativo_scorer['valor']:,.0f}".replace(",", "."))
    if ativo_scorer.get("titulo_anuncio"):
        partes.append(f"Título: {ativo_scorer['titulo_anuncio']}")
    if ativo_scorer.get("descricao_seo"):
        partes.append(f"Descrição: {ativo_scorer['descricao_seo']}")

    return " | ".join(partes)


def texto_interesses_para_embedding(ativo: dict, interesses: Iterable[dict]) -> str:
    """The prose that represents what this ativo WANTS.

    🔴 `observacoes` LEADS, and that ordering is the point of the whole
    feature. In the corpus this was built for, the structured criteria are
    nearly empty — `cidade` set on 0 of 135 legacy interest rows — while the
    sentence carries the real constraint: "casa sem escada", "rua do
    condomínio sem ladeira", "quintal amplo", "aceite 100 por cento da
    permuta". Appending the prose after a list of mostly-null fields would
    bury the only signal that exists behind padding the model has to ignore.
    """
    partes: list[str] = []

    texto_livre = (ativo.get("observacoes") or "").strip()
    if texto_livre:
        partes.append(texto_livre)

    for interesse in interesses:
        obs = (interesse.get("observacoes") or "").strip()
        if obs and obs != texto_livre:
            partes.append(obs)

        criterios: list[str] = []
        if interesse.get("tipo_imovel"):
            criterios.append(f"tipo {interesse['tipo_imovel']}")
        for chave in ("cidade", "bairro", "zona"):
            if interesse.get(chave):
                criterios.append(f"{chave} {interesse[chave]}")
        vmin, vmax = _f(interesse.get("valor_minimo")), _f(interesse.get("valor_maximo"))
        if vmax:
            criterios.append(
                f"valor entre R$ {vmin or 0:,.0f} e R$ {vmax:,.0f}".replace(",", ".")
            )
        pmin, pmax = interesse.get("percentual_min"), interesse.get("percentual_max")
        if pmin or pmax:
            criterios.append(f"permuta cobrindo de {pmin or 0}% a {pmax or 100}% do valor")
        if criterios:
            partes.append("Procura: " + ", ".join(criterios))

    if not partes:
        # An ativo that stated nothing has no interest vector. Returning "" (as
        # opposed to a generic "procura imóvel") keeps the caller from
        # embedding a sentence that would sit at a similar distance from every
        # listing and manufacture bilateral matches out of nothing.
        return ""

    return " | ".join(partes)


__all__ = [
    "ATIVO_FIELDS",
    "IMOVEL_FIELDS",
    "INTERESSE_FIELDS",
    "ativo_para_scorer",
    "como_oferta",
    "interesse_para_scorer",
    "listar_ativos_para_scorer",
    "listar_regioes",
    "motivo_indisponivel",
    "registros_por_codigo",
    "texto_interesses_para_embedding",
    "texto_para_embedding",
]
