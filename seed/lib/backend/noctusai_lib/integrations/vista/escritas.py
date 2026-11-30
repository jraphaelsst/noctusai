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
    "FotosCadastradas", "LeadEnviado", "MENSAGEM_CADASTRO_ENCONTRADO", "descricao_fotos", "exigir_um_criterio",
    "parse_fotos_resposta", "parse_lead_resposta",
]
