"""`VistaDeliveryHandler` -- the outbox organ's `DeliveryHandler` for destination `vista` (ADR one-agentic-ops §D).

The outbox owns the queue, the idempotency, the retries and the audit; this owns the ONE question "what does Vista do with this
message, and what did it answer". It goes only through `VistaCRMAdapter` (per-org adapter, per-org rate bucket, key redaction at
the client boundary), so every owner rule of a Vista write holds here: `motivo` + `autor` (the message's own) are required, and a
dated note is left in the record's internal observations (vista.md § 4.8).

Operation matrix (payload keys):

    imoveis.atualizar        PUT /imoveis/detalhes + dated ObsVenda/ObsLocacao   {codigo, campos, finalidade?, canal?, conversa_url?, rotulos?}
    imoveis.fotos            POST /imoveis/fotos  + dated note                   {codigo, fotos: {chave: url}, finalidade?, canal?}
    lead.enviar              POST /lead                                          {lead: {nome, mensagem, veiculo, email|fone, ...}}
    clientes.atualizar       PUT /clientes/detalhes + dated Observacoes          {codigo, campos, canal?, conversa_url?, rotulos?}
    cliente.criar            POST /clientes/detalhes (refuses a duplicate)       {campos: {Nome, FonePrincipal, Interesse, VeiculoCaptacao, ...}}
    cliente.criar_via_lead   POST /lead, then the client code (echoed, else searched by e-mail/phone)
                                                                                 {nome, mensagem, veiculo, email|fone, ...lead keys}
    agenda.*  (and anything else)  -> nao_suportado (no write route on this tenant; the consumer opens a demand)

`cliente.criar` is THE way to create a client (proven live 2026-12-21): a phone Vista already holds is refused, nothing is written on
that client and its code comes back (`existente`). `cliente.criar_via_lead` posts a LEAD instead: Vista matches loosely and overwrites
the source label of the client it finds, so a new consumer does not start there. It returns `{"cliente_codigo", "existente", "corretor", "resolvido_por"}` so the consumer
writes its `vista_cliente_links` row.

Retry classes (canon §5 -- no blind retry of a write whose outcome is unknown):
- throttle (429 / RetryLater) -> transitorio, honouring Retry-After;
- timeout / 5xx / transport -> transitorio for the lead operations (Vista de-duplicates the client, so a re-post lands on the
  same one), INCERTO for imoveis.atualizar / imoveis.fotos / clientes.atualizar (a re-send could duplicate the note or the
  photos) -> dead letter, a human checks Vista and re-queues (see the reconcile marker on `_classificar`);
- validation / permission / not found / not configured / field refused -> definitivo.
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Mapping, Optional, Sequence

from noctusai_lib.domain.outbox.types import DeliveryResult, Mensagem
from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.vista.client import (
    VistaConfigError,
    VistaError,
    VistaFieldNotAvailable,
    VistaMissingParameter,
    VistaNotFound,
    VistaPermissionDenied,
    VistaRateLimited,
    VistaRecordUnpublished,
    VistaTimeout,
    VistaUpstreamError,
)
from noctusai_lib.integrations.vista.protocol import VistaCRMAdapter

logger = logging.getLogger(__name__)

DESTINO_VISTA = "vista"
OP_IMOVEIS_ATUALIZAR = "imoveis.atualizar"
OP_IMOVEIS_FOTOS = "imoveis.fotos"
OP_LEAD_ENVIAR = "lead.enviar"
OP_CLIENTES_ATUALIZAR = "clientes.atualizar"
OP_CLIENTE_CRIAR = "cliente.criar"
OP_CLIENTE_CRIAR_VIA_LEAD = "cliente.criar_via_lead"
OPERACOES = (OP_IMOVEIS_ATUALIZAR, OP_IMOVEIS_FOTOS, OP_LEAD_ENVIAR, OP_CLIENTES_ATUALIZAR, OP_CLIENTE_CRIAR, OP_CLIENTE_CRIAR_VIA_LEAD)
#: re-sending after an unknown outcome lands on the same Vista client (a creation is refused as a duplicate; a lead is matched)
RETRY_SAFE = (OP_LEAD_ENVIAR, OP_CLIENTE_CRIAR, OP_CLIENTE_CRIAR_VIA_LEAD)
#: the lead keys `cliente.criar_via_lead` forwards (anything else in the payload is ignored, never sent)
LEAD_KEYS = ("nome", "mensagem", "veiculo", "email", "fone", "anuncio", "interesse", "midia")

AdapterForOrg = Callable[[str], VistaCRMAdapter]


class PayloadInvalido(ValueError):
    """The message's payload does not carry what the operation needs (a producer bug: definitive)."""


def _exigir(payload: Mapping[str, Any], chave: str, tipo: type) -> Any:
    valor = payload.get(chave)
    if not isinstance(valor, tipo) or not valor:
        raise PayloadInvalido(f"payload.{chave} ausente ou inválido para esta operação")
    return valor


def _opcionais(payload: Mapping[str, Any], *chaves: str) -> dict[str, Any]:
    return {k: payload[k] for k in chaves if payload.get(k) is not None}


class VistaDeliveryHandler:
    """`DeliveryHandler` for `vista`. `adapter_for_org(org_id)` returns that org's adapter -- in production
    `lambda org: get_vista_adapter_for_org(VistaCredentialResolver(...), org)` (credentials per org, never `.env`)."""

    destino = DESTINO_VISTA

    def __init__(self, adapter_for_org: AdapterForOrg, *, fonte: str = "NoctusAI", retry_seguro: Sequence[str] = RETRY_SAFE) -> None:
        """`retry_seguro` = the operations a timeout/5xx may re-send on its own. Pass `()` when a duplicated lead in the agency's
        list is worse than a person checking (the client is de-duplicated by Vista, the lead entry is not proven to be)."""
        self._adapter_for_org = adapter_for_org
        self._fonte = fonte
        self._retry_seguro = tuple(retry_seguro)

    def suporta(self, operacao: str) -> bool:
        return operacao in OPERACOES

    async def entregar(self, mensagem: Mensagem) -> DeliveryResult:
        if not self.suporta(mensagem.operacao):
            return DeliveryResult.nao_suportado(f"Vista não tem rota de escrita para {mensagem.operacao}")
        try:
            adapter = self._adapter_for_org(mensagem.org_id)
            return await self._operar(adapter, mensagem)
        except PayloadInvalido as exc:
            return DeliveryResult.definitivo(str(exc))
        except (VistaError, ValueError, rate_limit.RetryLater) as exc:
            return _classificar(exc, reenvio_seguro=mensagem.operacao in self._retry_seguro)

    async def _operar(self, adapter: VistaCRMAdapter, m: Mensagem) -> DeliveryResult:
        p, op = m.payload, m.operacao
        nota = {"motivo": m.motivo, "autor": m.autor, "fonte": str(p.get("fonte") or self._fonte)}
        if op == OP_IMOVEIS_ATUALIZAR:
            codigo, campos = _exigir(p, "codigo", str), _exigir(p, "campos", Mapping)
            linha = await adapter.atualizar_imovel(
                codigo, dict(campos), canal=str(p.get("canal") or "NoctusAI"), **nota,
                **_opcionais(p, "finalidade", "conversa_url", "rotulos"))
            return DeliveryResult.entregue({"codigo": codigo, "nota": linha})
        if op == OP_IMOVEIS_FOTOS:
            codigo, fotos = _exigir(p, "codigo", str), _exigir(p, "fotos", Mapping)
            r = await adapter.cadastrar_fotos_imovel(
                codigo, dict(fotos), canal=str(p.get("canal") or "NoctusAI"), **nota, **_opcionais(p, "finalidade"))
            resposta = {"codigo": codigo, "fotos": dict(r.ok), "falhas": dict(r.falhas), "nota": r.nota}
            if not r.ok:
                return DeliveryResult.definitivo("Vista não conseguiu baixar nenhuma das fotos (URLs inacessíveis?)", resposta)
            if r.nota_erro:  # the photos landed: NOT retried (a re-send duplicates them); the missing note is surfaced
                logger.warning("outbox %s: photos landed on %s but the Vista note did not (%s)", m.id, codigo, r.nota_erro)
                resposta["aviso"] = f"nota_nao_gravada: {r.nota_erro}"
            return DeliveryResult.entregue(resposta)
        if op == OP_LEAD_ENVIAR:
            lead = _exigir(p, "lead", Mapping)
            r = await adapter.enviar_lead(dict(lead))
            return DeliveryResult.entregue({"cliente_codigo": r.cliente_codigo, "existente": r.existente, "corretor": r.corretor})
        if op == OP_CLIENTES_ATUALIZAR:
            codigo, campos = str(_exigir(p, "codigo", (str, int))), _exigir(p, "campos", Mapping)
            linha = await adapter.atualizar_cliente(
                codigo, dict(campos), canal=str(p.get("canal") or "NoctusAI"), **nota, **_opcionais(p, "conversa_url", "rotulos"))
            return DeliveryResult.entregue({"codigo": codigo, "nota": linha})
        if op == OP_CLIENTE_CRIAR:
            novo = await adapter.criar_cliente(dict(_exigir(p, "campos", Mapping)))
            return DeliveryResult.entregue({"cliente_codigo": novo.codigo, "existente": novo.existente})
        # OP_CLIENTE_CRIAR_VIA_LEAD
        lead = {k: p[k] for k in LEAD_KEYS if p.get(k)}
        r = await adapter.enviar_lead(lead)
        resposta: dict[str, Any] = {"cliente_codigo": r.cliente_codigo, "existente": r.existente, "corretor": r.corretor,
                                    "resolvido_por": "resposta" if r.cliente_codigo else None}
        if r.cliente_codigo:
            return DeliveryResult.entregue(resposta)
        achados = await adapter.buscar_clientes(**({"email": lead["email"]} if lead.get("email") else {"fone": lead.get("fone")}))
        if len(achados) == 1:
            resposta.update(cliente_codigo=achados[0]["Codigo"], resolvido_por="busca")
            return DeliveryResult.entregue(resposta)
        # The lead WAS accepted; which client it landed on is unknown (0 or several matches): a human links it.
        motivo = "nenhum cliente encontrado" if not achados else f"{len(achados)} clientes com o mesmo contato"
        return DeliveryResult.incerto(f"lead aceito pelo Vista mas o código do cliente não foi resolvido ({motivo})", resposta)


# clientes: the first consumer (social-wiring `modules/vista_saida`, 2026-12-14) re-reads the client through `get_cliente` after an
# unknown-outcome PUT and reports `entregue` when the fields already hold our values.
# NOC-REMEDIATE[outbox-vista-reconcile-read]: the same re-read for imoveis.atualizar; destination: the first slice that queues an
# imóvel write (SW still PUTs the two prices directly, `vista_divergencias.enviar_ao_vista`) — 2026-11-30
def _classificar(exc: BaseException, *, reenvio_seguro: bool) -> DeliveryResult:
    """A Vista refusal as an outbox verdict. Error texts are already key-redacted at the `VistaClient` boundary."""
    texto = f"{type(exc).__name__}: {exc}"[:400]
    if isinstance(exc, rate_limit.RetryLater):
        return DeliveryResult.transitorio(texto, retry_after_s=float(getattr(exc, "delay", 0) or 0) or None)
    if isinstance(exc, VistaRateLimited):
        return DeliveryResult.transitorio(texto, retry_after_s=exc.retry_after)
    if isinstance(exc, (VistaConfigError, VistaPermissionDenied, VistaNotFound, VistaRecordUnpublished, VistaFieldNotAvailable,
                        VistaMissingParameter, ValueError)):
        return DeliveryResult.definitivo(texto)
    desconhecido = isinstance(exc, VistaTimeout) or (isinstance(exc, VistaUpstreamError) and (exc.status == 0 or exc.status >= 500))
    if desconhecido:
        if reenvio_seguro:
            return DeliveryResult.transitorio(texto)
        return DeliveryResult.incerto(texto)
    return DeliveryResult.definitivo(texto)  # any other 4xx / soft error: Vista said no


def classificar_leitura(exc: BaseException) -> DeliveryResult:
    """The verdict of a failed Vista READ done before a write (nothing was sent, so an unknown outcome is safe to retry)."""
    return _classificar(exc, reenvio_seguro=True)


def vista_outbox_handler(
    adapter_for_org: AdapterForOrg, *, fonte: str = "NoctusAI", retry_seguro: Sequence[str] = RETRY_SAFE,
) -> VistaDeliveryHandler:
    """Factory (the one seam a consumer reaches for)."""
    return VistaDeliveryHandler(adapter_for_org, fonte=fonte, retry_seguro=retry_seguro)


__all__ = [
    "AdapterForOrg", "DESTINO_VISTA", "LEAD_KEYS", "OPERACOES", "OP_CLIENTES_ATUALIZAR", "OP_CLIENTE_CRIAR", "OP_CLIENTE_CRIAR_VIA_LEAD",
    "OP_IMOVEIS_ATUALIZAR", "OP_IMOVEIS_FOTOS", "OP_LEAD_ENVIAR", "PayloadInvalido", "RETRY_SAFE", "VistaDeliveryHandler",
    "classificar_leitura", "vista_outbox_handler",
]
