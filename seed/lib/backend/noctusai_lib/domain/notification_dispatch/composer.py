"""Message composition -- the seam a notifications AGENT plugs into.

Default: `TemplateComposer` renders the catalog's deterministic pt-BR template for the channel. A host that wants its
notifications agent to write (or rewrite) the message wires `DelegatingComposer(agent_composer, fallback=TemplateComposer())`:
the agent is asked first; when it raises or returns nothing, the template wins (logged, never a silent blank message).
Whoever composed is recorded on the delivery event (`composto_por`: "template" | "agente:<agent_key>").
"""
from __future__ import annotations

import html as _html
import logging
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Protocol, runtime_checkable

from .errors import ComposicaoFalhou
from .types import CANAL_EMAIL, Mensagem, Principal, TipoNotificacao

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PedidoComposicao:
    """Everything a composer may use. `contexto` is the host's data captured at scheduling time (field names only in logs)."""

    org_id: str
    tipo: TipoNotificacao
    canal: str
    contexto: Mapping[str, Any]
    principal: Principal
    remetente_agent_key: str
    notificacao_id: Optional[str] = None


@runtime_checkable
class Composer(Protocol):
    async def compor(self, pedido: PedidoComposicao) -> Optional[Mensagem]: ...


class _Strict(dict):
    def __missing__(self, key: str) -> Any:
        raise KeyError(key)


def render(texto: str, contexto: Mapping[str, Any]) -> str:
    try:
        return texto.format_map(_Strict({k: ("" if v is None else v) for k, v in contexto.items()}))
    except KeyError as exc:
        raise ComposicaoFalhou(f"campo_ausente:{exc.args[0]}") from exc


def _html_of(texto: str) -> str:
    linhas = "".join(f"<p style='margin:0 0 8px'>{_html.escape(linha)}</p>" for linha in texto.split("\n"))
    return f"<div style='font-family:sans-serif;max-width:560px'>{linhas}</div>"


class TemplateComposer:
    """The catalog's deterministic template for the channel (`{campo}` placeholders, a missing field refuses)."""

    async def compor(self, pedido: PedidoComposicao) -> Mensagem:
        tpl = pedido.tipo.templates.get(pedido.canal)
        if tpl is None:
            raise ComposicaoFalhou(f"sem_template:{pedido.canal}")
        texto = render(tpl.texto, pedido.contexto)
        assunto = render(tpl.assunto, pedido.contexto) if tpl.assunto else None
        return Mensagem(texto=texto, assunto=assunto, html=_html_of(texto) if pedido.canal == CANAL_EMAIL else None,
                        composto_por="template")


@dataclass
class DelegatingComposer:
    """Ask the notifications agent first; fall back to the template. `agent_key` labels what the agent composed."""

    agente: Composer
    agent_key: str
    fallback: Composer = field(default_factory=TemplateComposer)

    async def compor(self, pedido: PedidoComposicao) -> Mensagem:
        try:
            msg = await self.agente.compor(pedido)
        except Exception as exc:  # noqa: BLE001 - the template still goes out; the failure is logged with its class
            logger.warning("notification composer: agent %s failed (%s) for tipo=%s canal=%s -- using the template",
                           self.agent_key, type(exc).__name__, pedido.tipo.tipo, pedido.canal)
            msg = None
        if msg is not None and (msg.texto or "").strip():
            return Mensagem(texto=msg.texto, assunto=msg.assunto, html=msg.html, composto_por=f"agente:{self.agent_key}")
        if msg is not None:
            logger.warning("notification composer: agent %s returned an empty message for tipo=%s -- using the template",
                           self.agent_key, pedido.tipo.tipo)
        out = await self.fallback.compor(pedido)
        if out is None:
            raise ComposicaoFalhou("fallback_vazio")
        return out


__all__ = ["Composer", "DelegatingComposer", "PedidoComposicao", "TemplateComposer", "render"]
