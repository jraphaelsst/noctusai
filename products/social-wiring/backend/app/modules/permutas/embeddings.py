"""Vectorises what each ativo IS and what it WANTS.

Two vectors per ativo, and both are required for a pair to score semantically:

    embedding             the profile — what is on offer
    embedding_interesses  the wants — what would be accepted

🔴 BOTH, OR NEITHER COUNTS. The lib's bilateral similarity needs all four
vectors across a pair and returns 0.0 if any is missing, so writing only the
profile — which is what erp effectively did — buys nothing at all. This module
therefore always writes them as a pair, and records `embedding_atualizado_em`
so a half-written row is distinguishable from an unprocessed one.

🔴 AN ATIVO THAT STATED NO INTEREST GETS NO INTEREST VECTOR.
`texto_interesses_para_embedding` returns "" when the person wrote nothing,
and embedding an empty (or a generic stand-in) string would place that ativo
at roughly equal distance from every listing — which the composite would then
read as moderate compatibility with the entire catalog. Those rows keep
scoring on rules alone, which is the honest answer for someone who has not
said what they want.
"""
# NOC-REMEDIATE[retrieval-organ]: local pgvector embedding copy (vectors stored ON permuta_ativos, bilateral profile/interest scoring, not a chunk corpus) — fold onto noctusai_lib.integrations.retrieval once the organ grows a row-attached scoring mode (KB § PATTERNS/backend/retrieval-organ.md) — 2026-11-09
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from noctusai_lib.integrations.llm import attribution, generate_embeddings_batch
from noctusai_lib.primitives.input_fingerprint import Item, plan_work

from app.modules.permutas import adapter
from app.services.api_keys_store import resolve_embedding_provider

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
ATIVOS = "permuta_ativos"

#: 🔴 THE COLUMN WIDTH, AND IT IS NOT NEGOTIABLE PER-PROVIDER.
#: `permuta_ativos.embedding` / `embedding_interesses` are
#: `extensions.vector(1536)` (migration 101). Every provider below must be
#: asked for EXACTLY this width. Changing it is a migration, not a config edit
#: — and re-embedding under a different width invalidates every stored vector,
#: because cosine similarity across two embedding spaces is noise rather than
#: a weaker signal.
DIMENSOES = 1536

#: Which model each provider uses for this corpus.
#:
#: 🔴 THE TWO ARE NOT INTERCHANGEABLE BY DEFAULT. OpenAI's
#: `text-embedding-3-small` is natively 1536. Gemini's `gemini-embedding-001`
#: returns **3072** unless asked otherwise — writing that into a
#: `vector(1536)` column fails at the INSERT, a layer away from the setting
#: that chose it. Gemini supports Matryoshka truncation, so the width is
#: requested explicitly below; that plumbing had to be added to the seed
#: provider (it accepted no config at all) before this switch could work.
MODELOS: dict[str, str] = {
    "openai": "text-embedding-3-small",
    "gemini": "gemini-embedding-001",
}

#: Providers that need the width stated explicitly. OpenAI's parameter is
#: `dimensions` and its default already matches, so passing this vendor's
#: spelling to it would be an unknown kwarg reaching the OpenAI SDK.
_PRECISA_DIMENSAO = frozenset({"gemini"})

#: How many texts go in one provider round-trip. The whole registry is a few
#: hundred rows, so this is about staying under the provider's request-size
#: cap rather than about throughput.
LOTE = 64


def _conferir_dimensoes(vetores: list[list[float]], provedor: str, modelo: str) -> None:
    """Refuse a batch whose width does not match the column. Loudly.

    🔴 THE ALTERNATIVE IS SILENT CORRUPTION OF THE WHOLE SEMANTIC LAYER.
    A wrong-width vector either fails at the INSERT with a message about a
    column (nothing about the provider that caused it), or — if a future
    caller ever pads or truncates to make it fit — lands a vector that is
    numerically valid and semantically meaningless. Cosine similarity would
    keep returning plausible numbers forever, and the matches would quietly
    get worse with nothing to read in any log.
    """
    if not vetores:
        return
    largura = len(vetores[0])
    if largura != DIMENSOES:
        raise ValueError(
            f"{provedor}/{modelo} devolveu vetores de {largura} dimensões, mas as "
            f"colunas são vector({DIMENSOES}). Nenhum vetor foi gravado. "
            f"Ajuste o modelo/largura em MODELOS ou migre as colunas — nunca "
            f"trunque o vetor para caber."
        )


async def embutir_ativos(
    client: Any,
    org_id: UUID,
    *,
    apenas_pendentes: bool = True,
    ativo_ids: Optional[list[UUID]] = None,
    provider_resolver: Callable[[str], str] = resolve_embedding_provider,
    embedder: Callable[..., Any] = generate_embeddings_batch,
) -> dict:
    """Generate and store both vectors for the org's ativos.

    🔴 `provider_resolver` / `embedder` ARE DI SEAMS, NOT TEST SUGAR.
    They exist so a test can substitute the operator's pick and the provider
    call by PASSING them, rather than reaching into this module and rebinding
    its globals. Monkeypatching our own attributes would mean the test no
    longer exercises the wiring it claims to cover — the real call path stays
    untested while the assertions pass. (`KB § PATTERNS/compliance/testing.md`;
    same shape as `resolve_vision_provider`'s `store`/`resolver` seams.)
    Production callers pass neither and get the real chain.

    NEVER PAY TWICE FOR THE SAME TEXT, NEVER KEEP A VECTOR OF OLD TEXT.
    Each side (profile / wants) is "done" iff the sha256 of its CURRENT text
    equals the stored `embedding_*texto_sha` AND the row's provider+model match
    (`noctusai_lib.primitives.input_fingerprint`). The texts are rebuilt here on
    every run from the catalog listing and `permuta_interesses`, so an edit
    anywhere upstream is caught and an unrelated edit costs nothing: nothing
    clears vectors on write any more. Only the side whose fingerprint differs
    is sent to the provider (a provider/model change redoes both: they share
    one space per row). `apenas_pendentes=False` forces every side with text.
    """
    projetados, nao_resolvidos = adapter.listar_ativos_para_scorer(client, str(org_id))
    por_id = {p["id"]: p for p in projetados}

    q = (
        client.schema(SCHEMA)
        .table(ATIVOS)
        .select(
            "id,observacoes,embedding,embedding_interesses,"
            "embedding_provider,embedding_modelo,"
            "embedding_texto_sha,embedding_interesses_texto_sha"
        )
        .eq("org_id", str(org_id))
        .eq("status", "ativo")
    )
    if ativo_ids:
        q = q.in_("id", [str(i) for i in ativo_ids])
    linhas = (q.execute()).data or []

    interesses_rows = (
        client.schema(SCHEMA)
        .table("permuta_interesses")
        .select(adapter.INTERESSE_FIELDS)
        .eq("org_id", str(org_id))
        .execute()
    ).data or []
    interesses_por_ativo: dict[str, list[dict]] = {}
    # Sorted by id: PostgREST gives no order guarantee, and the text (hence its
    # fingerprint) is built in row order. An unstable order would re-bill an
    # unchanged ativo whenever the database returned its interests shuffled.
    for row in sorted(interesses_rows, key=lambda r: str(r.get("id"))):
        interesses_por_ativo.setdefault(row["ativo_id"], []).append(row)

    # 🔴 RESOLVED BEFORE THE FILTER, not after — the filter depends on it.
    # A row is only "done" relative to a PROVIDER, so deciding what to skip
    # requires knowing which vendor we are about to embed with. Resolved ONCE
    # per run either way: a setting changed mid-run would embed half the
    # corpus in one space and half in another.
    provedor = provider_resolver(str(org_id))
    modelo = MODELOS.get(provedor)
    if modelo is None:
        raise ValueError(
            f"Provedor de embeddings {provedor!r} não tem modelo mapeado em "
            f"MODELOS ({sorted(MODELOS)})."
        )

    escopo = (provedor, modelo)
    lados = {
        "perfil": ("embedding", "embedding_texto_sha"),
        "desejo": ("embedding_interesses", "embedding_interesses_texto_sha"),
    }
    # (ativo_id, lado, texto, sha): one entry per side that must be paid for.
    pendentes: list[tuple[str, str, str, str]] = []
    reembutidos_ids: set[str] = set()
    reaproveitados = 0
    limpar: list[tuple[str, dict]] = []  # vectors whose input text vanished
    sem_texto = 0
    # Rows with nothing to pay for under the current provider (dev's `ja_prontos`).
    ja_prontos = 0
    for linha in linhas:
        projetado = por_id.get(linha["id"])
        if projetado is None:
            # Unresolvable against the catalog: already reported by the
            # adapter. Embedding it would vectorise an empty property.
            continue

        textos = {
            "perfil": adapter.texto_para_embedding(projetado),
            "desejo": adapter.texto_interesses_para_embedding(
                linha, interesses_por_ativo.get(linha["id"], [])
            ),
        }
        escopo_guardado = (linha.get("embedding_provider"), linha.get("embedding_modelo"))
        plano = plan_work(
            [
                Item(
                    chave=lado,
                    texto=textos[lado],
                    sha_guardado=linha.get(col_sha),
                    escopo_guardado=escopo_guardado,
                    tem_resultado=bool(linha.get(col_vec)),
                )
                for lado, (col_vec, col_sha) in lados.items()
            ],
            escopo=escopo,
            forcar=not apenas_pendentes,
        )

        # A vector whose input text is now empty is stale by definition:
        # clear it (free) rather than keep scoring against text that is gone.
        if plano.orfaos:
            payload: dict = {}
            for lado in plano.orfaos:
                payload[lados[lado][0]] = None
                payload[lados[lado][1]] = None
            limpar.append((linha["id"], payload))

        # The pair rule: a side with no text means the row is not embedded at
        # all (see module docstring); never pay for one half.
        if plano.vazios:
            sem_texto += 1
            continue
        reaproveitados += len(plano.reaproveitados)
        if not plano.todo:
            ja_prontos += 1
            continue
        for t in plano.todo:
            pendentes.append((linha["id"], t.chave, t.texto, t.sha))
            if t.refazendo:
                reembutidos_ids.add(linha["id"])

    for ativo_id, payload in limpar:
        (
            client.schema(SCHEMA).table(ATIVOS).update(payload)
            .eq("org_id", str(org_id)).eq("id", ativo_id).execute()
        )

    reembutidos = len(reembutidos_ids)
    base = {
        "provedor": provedor,
        "modelo": modelo,
        "dimensoes": DIMENSOES,
        # Embedded vs reused is counted in TEXTS (what is billed), not rows.
        "textos_embutidos": 0,
        "textos_reaproveitados": reaproveitados,
        "vetores_limpos": len(limpar),
        "nao_resolvidos": len(nao_resolvidos),
        # Rows already embedded with this provider + unchanged text: nothing to pay.
        "ja_prontos": ja_prontos,
    }

    if not pendentes:
        return {**base, "processados": 0, "reembutidos": 0, "pendentes": 0,
                "sem_texto": sem_texto}

    extra = {"output_dimensionality": DIMENSOES} if provedor in _PRECISA_DIMENSAO else {}
    logger.info(
        "permutas.embutir_ativos org=%s provedor=%s modelo=%s dims=%d candidatos=%d",
        org_id, provedor, modelo, DIMENSOES, len(pendentes),
    )

    processados_ids: set[str] = set()
    textos_embutidos = 0
    agora = datetime.now(timezone.utc).isoformat()
    for inicio in range(0, len(pendentes), LOTE):
        fatia = pendentes[inicio:inicio + LOTE]
        # One call for every text in the slice: the batch endpoint takes an
        # array, and a per-text loop is what turns a few hundred rows into a
        # few hundred HTTP requests and a rate-limit storm.
        vetores = await embedder(
            [texto for _, _, texto, _ in fatia],
            model=modelo, provider=provedor, org_id=str(org_id), **extra,
        )
        _conferir_dimensoes(vetores, provedor, modelo)

        # One UPDATE per ativo, carrying every side of it in this slice.
        por_ativo: dict[str, dict] = {}
        for (ativo_id, lado, _texto, sha), vetor in zip(fatia, vetores):
            col_vec, col_sha = lados[lado]
            por_ativo.setdefault(ativo_id, {}).update({col_vec: vetor, col_sha: sha})
            textos_embutidos += 1
        for ativo_id, payload in por_ativo.items():
            (
                client.schema(SCHEMA)
                .table(ATIVOS)
                .update({
                    **payload,
                    "embedding_atualizado_em": agora,
                    # Written in the SAME statement as the vectors and shas. A
                    # separate update could fail on its own and leave a vector
                    # whose space or text nothing records.
                    "embedding_provider": provedor,
                    "embedding_modelo": modelo,
                })
                .eq("org_id", str(org_id))
                .eq("id", ativo_id)
                .execute()
            )
            processados_ids.add(ativo_id)

    logger.info(
        "permutas.embutir_ativos org=%s provedor=%s textos_embutidos=%d "
        "textos_reaproveitados=%d ativos=%d vetores_limpos=%d",
        org_id, provedor, textos_embutidos, reaproveitados,
        len(processados_ids), len(limpar),
    )
    return {
        **base,
        "textos_embutidos": textos_embutidos,
        # Ativos written this run.
        "processados": len(processados_ids),
        # How many of `processados` replaced an existing vector (text or
        # provider changed) rather than filling an empty one.
        "reembutidos": reembutidos,
        "pendentes": 0,
        "sem_texto": sem_texto,
    }


FEATURE_USO = "permutas.embeddings"


def _contar_sem_vetor(client: Any, org_id: UUID) -> Optional[int]:
    """How many active ativos lack a vector pair. None when even that read fails."""
    try:
        linhas = (
            client.schema(SCHEMA).table(ATIVOS).select("id,embedding,embedding_interesses")
            .eq("org_id", str(org_id)).eq("status", "ativo").execute()
        ).data or []
    except Exception:  # noqa: BLE001 -- the count is diagnostics for an already-reported failure
        logger.warning("permutas.embeddings: could not count ativos without vectors", exc_info=True)
        return None
    return sum(1 for r in linhas if not (r.get("embedding") and r.get("embedding_interesses")))


async def embutir_pendentes(
    client: Any,
    org_id: UUID,
    *,
    provider_resolver: Callable[[str], str] = resolve_embedding_provider,
    embedder: Callable[..., Any] = generate_embeddings_batch,
) -> dict:
    """Embed what is pending, attributed to `permutas.embeddings`, never raising.

    Used by the daily job and by "Gerar": matching must run whether or not the
    semantic layer can. A failure is NOT swallowed — it comes back as
    `{"disponivel": False, "motivo": "semantic layer unavailable: <reason>",
    "ativos_sem_vetor": n}` and is logged at error level, so the caller and the
    broker both see that this run scored on rules alone.
    """
    try:
        with attribution.llm_usage_context(feature=FEATURE_USO, org_id=str(org_id)):
            resumo = await embutir_ativos(
                client, org_id, apenas_pendentes=True,
                provider_resolver=provider_resolver, embedder=embedder,
            )
        return {"disponivel": True, "motivo": None, **resumo}
    except Exception as exc:  # noqa: BLE001 -- surfaced in the result + logged loud; matching must still run
        motivo = f"semantic layer unavailable: {exc}"
        logger.error("permutas.embeddings org=%s %s", org_id, motivo, exc_info=True)
        return {
            "disponivel": False,
            "motivo": motivo,
            "ativos_sem_vetor": _contar_sem_vetor(client, org_id),
        }


__all__ = ["DIMENSOES", "FEATURE_USO", "LOTE", "MODELOS", "embutir_ativos", "embutir_pendentes"]
