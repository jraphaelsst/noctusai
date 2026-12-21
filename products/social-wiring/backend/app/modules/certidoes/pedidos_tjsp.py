"""TJSP, both ends of a pedido: record it (e-SAJ and e-Proc), then fetch its PDF
(e-SAJ only — the e-Proc certidão arrives by e-mail and a person attaches it).

`service._process_single_certidao` makes the billed pedido call; this module
decides what its answer means (`registrar_pedido`) and, from the certidões
sweep, asks for the PDF until it is out (`buscar_pedidos`). The PDF is stored
and read through `service.process_manual_extraction` — the SAME reader a manual
upload goes through, so the homonym wording of a CPF certidão keeps working.

Vendor facts (docs read 2026-12-18): `obter-certidao` takes numero_pedido +
cpf/cnpj + pedido_data (ISO) and answers `certidao_codigo`,
`conseguiu_emitir_certidao_negativa`, `emissao_data`, `site_receipt`. What it
answers while the PDF is not out yet is not documented, so ANY answer without a
certidão means "not yet" until the attempts run out — except a missing
parameter (606), which a retry cannot fix.
"""
from __future__ import annotations

import asyncio
import html as html_lib
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

import httpx
from noctusai_lib.integrations.documents.certidao_resultado import ler_resultado_certidao
from noctusai_lib.integrations.storage import StorageBackend
from noctusai_lib.primitives.tasks import schedule_coro

from app.modules.certidoes import aprendizado, service
from app.modules.certidoes import pedido_estado as estado
from app.modules.certidoes.registry import (
    CERTIDOES_CONFIG,
    _parse_date_br,
    config_for,
    e_erro_parametro_obrigatorio,
)

logger = logging.getLogger(__name__)

RESULTADOS, CONSULTAS = service.RESULTADOS, service.CONSULTAS

#: Rows fetched per sweep tick — each is one billed call.
BUSCA_LIMITE = 20
_TAREFA_BUSCA = "certidoes_busca_pedidos"

_COLUNAS = "id, consulta_id, org_id, tipo, nome_display, status, arquivo_url, " \
    "resultado_origem, confirmado_por, numero, emitida_em, resultado, " + ", ".join(estado.PEDIDO_COLUNAS)


def _linha(db, resultado_id: str) -> Optional[dict]:
    rows = db.table(RESULTADOS).select(_COLUNAS).eq("id", resultado_id).execute().data or []
    return rows[0] if rows else None


def _item(raw: Any) -> dict:
    data = raw.get("data") if isinstance(raw, dict) else None
    return data[0] if isinstance(data, list) and data and isinstance(data[0], dict) else {}


# --------------- Before the call ---------------


def reivindicar(db, resultado_id: str, consulta: dict, agora: datetime) -> bool:
    """May this row's pedido call go out now? `True` = the row is ours
    (`processando`, cooldown stamped). `False` = nothing to call: a human
    already filled it, a pedido is open, or another run took it.

    The claim is one conditional UPDATE, so two workers can never both send
    the (billed, non-idempotent) pedido."""
    row = _linha(db, resultado_id)
    if row is None:
        return False
    if estado.preenchida(row):
        if row.get("status") == "na_fila":
            lida = row.get("arquivo_url") or (row.get("numero") and row.get("emitida_em"))
            db.table(RESULTADOS).update({
                "status": "sucesso" if row.get("resultado") and lida else "pendente",
                "erro_mensagem": None,
            }).eq("id", resultado_id).eq("status", "na_fila").execute()
        return False
    if row.get("pedido_numero"):
        return False
    existente = _pedido_do_mesmo_documento(db, row, consulta, agora)
    if existente:
        _gravar_aguardando(
            db, resultado_id, row["tipo"], existente["pedido_numero"],
            existente["pedido_data"], agora, de_status=("na_fila", "pendente"),
        )
        logger.info("certidoes: resultado %s reuses the open pedido of %s", resultado_id, existente["id"])
        return False
    momento = agora.isoformat()
    tomada = (
        db.table(RESULTADOS).update({
            "status": "processando", "erro_mensagem": None,
            "api_requested_at": momento, "pedido_solicitado_em": momento,
        }).eq("id", resultado_id).in_("status", ["na_fila", "pendente"])
        .is_("pedido_numero", "null").execute()
    ).data
    return bool(tomada)


def _pedido_do_mesmo_documento(db, row: dict, consulta: dict, agora: datetime) -> Optional[dict]:
    """A still-useful pedido of the same tipo for the same CPF/CNPJ in this org
    (another card, a cancelled cell): reuse it instead of paying for a second.
    A pedido whose fetch ran out, or a discarded one, is not reused."""
    documento = consulta.get("documento")
    org_id = consulta.get("org_id")
    if not documento or not org_id:
        return None
    consultas = service._all_rows(
        lambda ini, fim: (
            db.table(CONSULTAS).select("id, documento").eq("org_id", str(org_id))
            .eq("documento", documento).is_("excluida_em", "null").order("id")
            .range(ini, fim).execute().data
        ),
        "certidao_consultas do mesmo documento",
    )
    candidatos: list[dict] = []
    for lote in service.in_batches([c["id"] for c in consultas], size=50):
        candidatos += (
            db.table(RESULTADOS).select(_COLUNAS).eq("org_id", str(org_id)).eq("tipo", row["tipo"])
            .in_("consulta_id", lote).is_("excluida_em", "null")
            .order("created_at", desc=True).limit(200).execute()
        ).data or []
    vivos = [
        c for c in candidatos
        if c["id"] != row["id"] and not estado.preenchida(c) and c.get("status") != "sucesso"
        and estado.pedido_recente(c, agora)
        and int(c.get("pedido_tentativas") or 0) < estado.MAX_TENTATIVAS_BUSCA
        and not any(estado.pedido_atendido(c, o) for o in candidatos)
    ]
    return max(vivos, key=lambda c: str(c.get("pedido_data") or "")) if vivos else None


# --------------- The pedido's answer ---------------


def registrar_pedido(db, config: dict, result: dict, resultado_id: str, agora: datetime) -> None:
    """Write what the pedido call answered: the protocol and "waiting", or an
    error. Never `sucesso` — not even for a 612, which for a certidão lookup
    means "nada consta" but for a pedido means nothing was requested."""
    raw = result.get("raw_response")
    item = _item(raw)
    numero = str(item.get("numero_pedido") or "").strip()
    if not result.get("success") or not numero:
        if raw is None:
            mensagem = estado.MSG_PEDIDO_SEM_RESPOSTA
        else:
            mensagem = result.get("error") or estado.MSG_PEDIDO_SEM_NUMERO
        (
            db.table(RESULTADOS)
            .update({"status": "erro", "erro_mensagem": mensagem, "api_response": raw})
            .eq("id", resultado_id).eq("status", "processando").is_("arquivo_url", "null").execute()
        )
        return
    data = (
        _parse_date_br(item.get("pedido_data"))
        or _parse_date_br(item.get("normalized_pedido_data"))
        or estado.dia_local(agora).isoformat()
    )
    # The protocol was paid for: keep it even if the cell was cancelled or
    # filled while the call was in flight. Only the STATUS is conditional.
    db.table(RESULTADOS).update({"pedido_numero": numero, "pedido_data": data}).eq(
        "id", resultado_id
    ).execute()
    _gravar_aguardando(
        db, resultado_id, config["tipo"], numero, data, agora,
        de_status=("processando",), extra={"api_response": raw},
    )


def _gravar_aguardando(
    db, resultado_id: str, tipo: str, numero: str, data: Any, agora: datetime,
    *, de_status: tuple[str, ...], extra: Optional[dict] = None,
) -> None:
    db.table(RESULTADOS).update({
        **(extra or {}), **campos_aguardando(tipo, numero, data, agora),
    }).eq("id", resultado_id).in_("status", list(de_status)).is_("arquivo_url", "null").execute()


def campos_aguardando(
    tipo: str, numero: str, data: Any, agora: datetime, *, buscar_ja: bool = False,
) -> dict:
    """The columns of a row whose pedido is open: the fetch starts over, or —
    when the court e-mails the certidão — the cell waits for a person."""
    if estado.e_pedido_por_email(tipo):
        return {
            "status": "pendente",
            "pedido_numero": numero,
            "pedido_data": str(data)[:10],
            "pedido_tentativas": None,
            "pedido_proxima_em": None,
            "erro_mensagem": estado.msg_aguardando(tipo, numero, data),
        }
    return {
        "status": "na_fila",
        "pedido_numero": numero,
        "pedido_data": str(data)[:10],
        "pedido_tentativas": 0,
        "pedido_proxima_em": (agora if buscar_ja else estado.proxima_busca(0, agora)).isoformat(),
        "erro_mensagem": estado.msg_aguardando(tipo, numero, data),
    }


# --------------- Fetching the PDF (the sweep) ---------------


def _instante(valor: Any) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")) if valor else None
    except ValueError:
        return None


def _vencidos(db, agora: datetime) -> list[dict]:
    """Rows whose next fetch is due, oldest due first."""
    tipos = [c["tipo"] for c in CERTIDOES_CONFIG if c.get("endpoint_busca")]
    rows = (
        db.table(RESULTADOS).select(_COLUNAS).in_("tipo", tipos).eq("status", "na_fila")
        .is_("excluida_em", "null").lte("pedido_proxima_em", agora.isoformat())
        .order("pedido_proxima_em").limit(BUSCA_LIMITE).execute()
    ).data or []
    return [
        r for r in rows
        if r.get("pedido_numero") and not estado.preenchida(r)
        and (quando := _instante(r.get("pedido_proxima_em"))) and quando <= agora
    ]


async def buscar_pedidos(
    db,
    storage: StorageBackend,
    *,
    agora: Optional[datetime] = None,
    token_for: Optional[Callable[[Optional[str]], Optional[str]]] = None,
    http_client_factory: Optional[Callable[[], Any]] = None,
    extract_text: Optional[Callable[..., Any]] = None,
    analyze: Optional[Callable[..., Any]] = None,
    analyze_estrutura: Optional[Callable[..., Any]] = None,
    core_db: Any = None,
) -> int:
    """One fetch attempt for every pedido that is due. Returns how many certidões
    arrived. One row failing never stops the others."""
    agora = agora or datetime.now(timezone.utc)
    vencidos = _vencidos(db, agora)
    if not vencidos:
        return 0
    token_for = token_for or service._get_infosimples_token
    chegaram = 0
    async with (http_client_factory or httpx.AsyncClient)() as http:
        for row in vencidos:
            try:
                chegaram += await _buscar_um(
                    db, storage, http, row, agora, token_for=token_for,
                    seams={"extract_text": extract_text, "analyze": analyze,
                           "analyze_estrutura": analyze_estrutura},
                    core_db=core_db,
                )
            except Exception as exc:  # noqa: BLE001 - one row never sinks the rest
                logger.error("certidoes: busca do resultado %s falhou: %s", row["id"], type(exc).__name__)
    return chegaram


async def _buscar_um(
    db, storage, http, row: dict, agora: datetime, *, token_for, seams: dict, core_db: Any,
) -> int:
    rid, consulta_id, org_id = row["id"], row["consulta_id"], row.get("org_id")
    consulta = (
        db.table(CONSULTAS).select("*").eq("id", consulta_id).is_("excluida_em", "null")
        .execute().data or [None]
    )[0]
    token = token_for(org_id)
    if not consulta or not token:
        logger.warning("certidoes: busca do resultado %s adiada (sem %s)", rid,
                       "token" if consulta else "consulta")
        db.table(RESULTADOS).update(
            {"pedido_proxima_em": (agora + timedelta(days=1)).isoformat()}
        ).eq("id", rid).execute()
        return 0

    # Count the attempt BEFORE the billed call: a crash mid-call must not
    # repeat it on every tick, and a second worker's claim must fail.
    feitas = int(row.get("pedido_tentativas") or 0)
    tentativa = feitas + 1
    if not (
        db.table(RESULTADOS).update({
            "pedido_tentativas": tentativa,
            "pedido_proxima_em": estado.proxima_busca(tentativa, agora).isoformat(),
        }).eq("id", rid).eq("status", "na_fila").eq("pedido_tentativas", feitas).execute()
    ).data:
        return 0

    config = config_for(row["tipo"])
    busca = {
        **config, "endpoint": config["endpoint_busca"], "params_fn": config["params_fn_busca"],
    }
    result = await service._fetch_certidao(
        busca, {**consulta, "pedido_numero": row["pedido_numero"], "pedido_data": row["pedido_data"]},
        token, http,
    )
    aprendizado.registrar(db, result.get("observacoes") or [], resultado_id=rid)
    service._lancar_custo(org_id, row["tipo"], result.get("raw_response"), rid, core_db)

    pdf = await _pdf_da_certidao(row["tipo"], result, http)
    if pdf is None:
        definitivo = not result.get("success") and e_erro_parametro_obrigatorio(result.get("raw_response"))
        if definitivo or tentativa >= estado.MAX_TENTATIVAS_BUSCA:
            motivo = result.get("error") or result.get("nada_consta")
            (
                db.table(RESULTADOS).update({
                    "status": "erro", "pedido_proxima_em": None,
                    "erro_mensagem": (
                        f"Não foi possível buscar o PDF do pedido nº {row['pedido_numero']}: {motivo}"
                        if definitivo else
                        estado.msg_busca_esgotada(row["pedido_numero"], row["pedido_data"], motivo)
                    ),
                }).eq("id", rid).eq("status", "na_fila").execute()
            )
            service._atualizar_status_consulta(consulta_id, org_id, db)
        return 0
    return await _guardar_e_ler(db, storage, row, result, pdf, seams)


def _texto_do_html(corpo: bytes) -> str:
    sem_tags = re.sub(r"(?is)<(script|style).*?</\1>|<[^>]+>", " ", corpo.decode("utf-8", "replace"))
    return re.sub(r"[ \t]+", " ", html_lib.unescape(sem_tags))


# NOC-REMEDIATE[tjsp-esaj-resposta-real]: confirm on the first live answers what
# obter-certidao returns while the PDF is not out, and that its site_receipt is
# the certidão itself; until then both shapes below are accepted — 2026-12-21
async def _pdf_da_certidao(tipo: str, result: dict, http) -> Optional[bytes]:
    """The certidão's PDF bytes, or `None` = not out yet. A page that is only a
    receipt ("pedido em andamento") must not close the cell: a PDF counts when
    the answer names the certidão, an HTML page only when the reader finds a
    verdict printed in it."""
    if not result.get("success") or result.get("nada_consta") or not result.get("file_url"):
        return None
    item = _item(result.get("raw_response"))
    baixado = await service._download_file(result["file_url"], http)
    if not baixado:
        return None
    corpo, _content_type = baixado
    if corpo[:5] == b"%PDF-":
        if str(item.get("certidao_codigo") or "").strip():
            return corpo
        logger.warning("certidoes: obter-certidao (%s) devolveu um PDF sem certidao_codigo", tipo)
        return None
    if ler_resultado_certidao(tipo, _texto_do_html(corpo)) is None:
        return None
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(service._convert_html_to_pdf, corpo),
            timeout=service.HTML_TO_PDF_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError:
        logger.error("certidoes: HTML->PDF de %s passou do tempo", tipo)
        return None


async def _guardar_e_ler(db, storage, row: dict, result: dict, pdf: bytes, seams: dict) -> int:
    rid, consulta_id, org_id, tipo = row["id"], row["consulta_id"], row.get("org_id"), row["tipo"]
    chave = await service._persist_pdf(pdf, storage, org_id, consulta_id, tipo)
    if not chave:
        return 0  # storage refused it; the next attempt fetches it again
    # Only onto a row still waiting: an upload (or a typed value) that landed
    # during the call wins, and the copy just stored is dropped.
    atual = _linha(db, rid)
    tomada = bool(atual) and not estado.preenchida(atual) and bool((
        db.table(RESULTADOS).update({
            "status": "processando",
            "api_requested_at": datetime.now(timezone.utc).isoformat(),
            "arquivo_url": chave, "arquivo_nome": f"{tipo}.pdf",
            "api_response": result.get("raw_response"),
            "erro_mensagem": None, "pedido_proxima_em": None,
        }).eq("id", rid).eq("status", "na_fila").is_("arquivo_url", "null").execute()
    ).data)
    if not tomada:
        logger.info("certidoes: resultado %s foi preenchido durante a busca; PDF descartado", rid)
        await service.delete_storage_files([{"arquivo_url": chave}], storage)
        return 0
    await service.process_manual_extraction(
        pdf_bytes=pdf, resultado_id=rid, consulta_id=consulta_id,
        nome_display=row.get("nome_display") or tipo, org_id=org_id, db=db, tipo=tipo,
        **{k: v for k, v in seams.items() if v is not None},
    )
    _completar_com_a_resposta(db, rid, _item(result.get("raw_response")))
    return 1


def _completar_com_a_resposta(db, resultado_id: str, item: dict) -> None:
    """The number and date the source states fill what the PDF read left empty."""
    atual = _linha(db, resultado_id)
    if not atual or atual.get("confirmado_por") or atual.get("resultado_origem") == "manual":
        return
    patch = {
        "numero": atual.get("numero") or str(item.get("certidao_codigo") or "").strip() or None,
        "emitida_em": atual.get("emitida_em") or _parse_date_br(item.get("emissao_data")),
    }
    patch = {k: v for k, v in patch.items() if v and not atual.get(k)}
    if patch:
        db.table(RESULTADOS).update(patch).eq("id", resultado_id).execute()


def _busca_em_curso() -> bool:
    try:
        return any(t.get_name() == _TAREFA_BUSCA and not t.done() for t in asyncio.all_tasks())
    except RuntimeError:  # no running loop
        return False


def agendar_busca_pedidos(
    db, storage: StorageBackend, *, agora: Optional[datetime] = None,
    schedule: Optional[Callable[..., Any]] = None,
) -> bool:
    """Fire-and-forget `buscar_pedidos` when a fetch is due — called by the
    5-minute sweep. One run at a time per process; `True` when one started."""
    agora = agora or datetime.now(timezone.utc)
    if _busca_em_curso() or not _vencidos(db, agora):
        return False
    (schedule or schedule_coro)(buscar_pedidos(db, storage), logger=logger, name=_TAREFA_BUSCA)
    return True


__all__ = [
    "agendar_busca_pedidos",
    "buscar_pedidos",
    "campos_aguardando",
    "registrar_pedido",
    "reivindicar",
]
