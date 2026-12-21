"""Domain results of the adapter-level Vista WRITES (`VistaCRMAdapter.enviar_lead` / `.cadastrar_fotos_imovel`).

Vista JSON stops here: the two parsers turn Vista's reply into a small frozen value the consumer (the outbox Vista handler,
a product) depends on. Shared by `FakeVistaAdapter` and `VistaRESTAdapter`, so both read the same shapes the same way.

Wire shapes (vista.md § 4.7, derived on the sandbox tenant):

- `POST /lead` -> `200 {"message": "Ok.", "Codigo": <cliente>, "Corretor": <id>}` for a NEW client, or
  `{"message": "O cadastro foi encontrado.", ...}` when Vista matched an existing one (it de-duplicates by e-mail/phone).
  A body carrying `status >= 400` is Vista's soft error on a 200 and raises.
- `POST /imoveis/fotos` -> `200`/`207` with `{"Fotos": {"<key>": {...CodigoFoto...} | ["<erro>", ...]}}`: a list is that key's
  failure (nothing created), a dict its success.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

from .client import VistaUpstreamError

#: Vista's de-duplication reply: the lead matched an existing client.
MENSAGEM_CADASTRO_ENCONTRADO = "O cadastro foi encontrado."


@dataclass(frozen=True)
class LeadEnviado:
    """`POST /lead` accepted. `cliente_codigo` is the Vista client the lead landed on (None when Vista did not echo it --
    the caller resolves it by search); `existente` = Vista matched an existing client instead of creating one."""

    cliente_codigo: Optional[str]
    corretor: Optional[str]
    existente: bool
    mensagem: str = ""


@dataclass(frozen=True)
class FotosCadastradas:
    """`POST /imoveis/fotos` answered. `ok`: key -> Vista's `CodigoFoto` (None when absent); `falhas`: key -> Vista's error text.
    `nota` is the dated line left in `ObsVenda`/`ObsLocacao`; `nota_erro` is set when the photos landed but the note PUT failed
    (the photos are NOT undone -- the caller must surface it)."""

    status: int
    ok: Mapping[str, Optional[str]] = field(default_factory=dict)
    falhas: Mapping[str, str] = field(default_factory=dict)
    nota: Optional[str] = None
    nota_erro: Optional[str] = None


def _str_or_none(value: Any) -> Optional[str]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return str(value)


@dataclass(frozen=True)
class ClienteCriado:
    """`POST /clientes/detalhes` answered. `existente` = Vista REFUSED to create: it already has a client with this phone, and `codigo`
    is that client's (None when the refusal did not name it). Nothing was written on it."""

    codigo: Optional[str]
    existente: bool


def parse_cliente_criado(data: Any) -> ClienteCriado:
    """The creation reply. Vista sends the duplicate refusal as `{"status": 400, "message": [text, {"Cliente_codigo": ...}]}`; any other
    soft error raises `VistaUpstreamError`, and so does a success that names no client."""
    corpo = data if isinstance(data, Mapping) else {}
    mensagem = corpo.get("message")
    if isinstance(mensagem, list):
        for parte in mensagem:
            if isinstance(parte, Mapping) and "Cliente_codigo" in parte:
                return ClienteCriado(codigo=_str_or_none(parte.get("Cliente_codigo")), existente=True)
    status = corpo.get("status")
    codigo = _str_or_none(corpo.get("Codigo"))
    if str(status or "200").isdigit() and int(status or 200) >= 400:
        raise VistaUpstreamError(int(status), "a criação do cliente foi recusada", "/clientes/detalhes")
    if codigo is None:
        raise VistaUpstreamError(200, "a criação do cliente não devolveu o código", "/clientes/detalhes")
    return ClienteCriado(codigo=codigo, existente=False)


def cliente_recusado(exc: VistaUpstreamError) -> Optional[ClienteCriado]:
    """The duplicate refusal inside an HTTP 400, or None when the 400 is about something else."""
    if exc.status != 400:
        return None
    try:
        lido = parse_cliente_criado(json.loads(exc.body))
    except (ValueError, VistaUpstreamError):
        return None
    return lido if lido.existente else None


def parse_lead_resposta(data: Any) -> LeadEnviado:
    """The `/lead` reply as a `LeadEnviado`; a soft error (`status >= 400` in a 200 body) raises `VistaUpstreamError`."""
    corpo = data if isinstance(data, Mapping) else {}
    status = corpo.get("status")
    if isinstance(status, int) and status >= 400:
        raise VistaUpstreamError(status, str(corpo.get("message"))[:200], "/lead")
    mensagem = str(corpo.get("message") or "")
    return LeadEnviado(
        cliente_codigo=_str_or_none(corpo.get("Codigo")),
        corretor=_str_or_none(corpo.get("Corretor")),
        existente=mensagem.strip() == MENSAGEM_CADASTRO_ENCONTRADO,
        mensagem=mensagem,
    )


def parse_fotos_resposta(status: int, data: Any, chaves: Any) -> FotosCadastradas:
    """Per-key verdicts of a `/imoveis/fotos` reply. A key Vista did not mention is a failure (never assumed attached)."""
    fotos = data.get("Fotos") if isinstance(data, Mapping) else None
    fotos = fotos if isinstance(fotos, Mapping) else {}
    ok: dict[str, Optional[str]] = {}
    falhas: dict[str, str] = {}
    for chave in chaves:
        item = fotos.get(chave)
        if isinstance(item, Mapping):
            ok[chave] = _str_or_none(item.get("CodigoFoto"))
        elif isinstance(item, list) and item:
            falhas[chave] = "; ".join(str(x) for x in item)[:300]
        else:
            falhas[chave] = "Vista não informou o resultado desta foto"
    return FotosCadastradas(status=status, ok=ok, falhas=falhas)


def descricao_fotos(resultado: FotosCadastradas) -> str:
    """What the note says about a photo upload: `fotos +2 (foto1, foto2)`."""
    chaves = ", ".join(resultado.ok)
    return f"fotos +{len(resultado.ok)} ({chaves})"


def exigir_um_criterio(email: Optional[str], fone: Optional[str]) -> None:
    """`buscar_clientes` takes exactly one of `email` / `fone` (a search on both would AND them, which is not the intent)."""
    if bool((email or "").strip()) == bool((fone or "").strip()):
        raise ValueError("buscar_clientes needs exactly one of `email` / `fone`")


__all__ = [
    "ClienteCriado", "FotosCadastradas", "LeadEnviado", "MENSAGEM_CADASTRO_ENCONTRADO", "cliente_recusado", "descricao_fotos", "exigir_um_criterio",
    "parse_cliente_criado", "parse_fotos_resposta", "parse_lead_resposta",
]
