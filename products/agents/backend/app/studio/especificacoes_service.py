"""THE one validator of an org's spec values (Julia-line CONTRACT §E2): the studio PUT, the channel/SW PUT, the
compiler re-validation and readiness all call :func:`validar`. Pure (no IO); the settings are read only by
:func:`config_atual`, at call time, and handed down explicitly (no module-level singletons).

Rollout (``SPEC_VALIDATION_MODE``): ``report`` accepts every write and surfaces each invalid stored value as an
``aviso`` ``spec_org_invalida`` (readiness + the org view); ``block`` answers 422 on write, a ``bloqueante`` in
readiness, and the compiler drops the invalid value. Either way nothing is silent.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from noctusai_lib.primitives.accents import fold_accents

from app.studio.especificacoes import conflitos_com_regras_fixas
from app.studio.models import SPEC_TIPOS_TEXTO_LIVRE, ConfigValidacao
from app.studio.spec_formatos import ContextoSpec, SpecInvalida, Violacao, dividir_itens, validar_valor

__all__ = [
    "CHAVES_EDITAVEIS_PELA_ORG", "chave_editavel_pela_org", "ConfigValidacao", "ResultadoValidacao", "VOCABULARIO_LISTA", "ValoresOrg", "config_atual", "preparar", "validar",
    "violacoes_armazenadas",
]

CHAVE_DOMINIOS = "dominios_permitidos"

#: The org-spec keys an org's OWN admin may write (owner decision 2026-11-18: an org's business knowledge and contacts are
#: org-owned data, edited in Social Wiring). CLOSED: every other declared key (identity/legal data, readiness criteria,
#: anything that shapes how the agent behaves) stays staff-only through the platform route. Declared here, next to the
#: validators of the same values, and read by the channel PUT, the channel GET (``editavel_pela_org``) and the SW editors;
#: a test pins that each one is declared by the shipped Julia definition.
CHAVES_EDITAVEIS_PELA_ORG: frozenset[str] = frozenset({
    "conhecimento_venda", "conhecimento_locacao", "conhecimento_politicas", "operacoes_atendidas", "titulo_profissional",
    "contatos_oficiais",
})


def chave_editavel_pela_org(chave: str) -> bool:
    return chave in CHAVES_EDITAVEIS_PELA_ORG

#: Specs whose items come from a CLOSED vocabulary (``{chave: valid items}``). ``operacoes_atendidas`` (Lais study A2):
#: what the agency attends, so the opener can skip the operation question and a captation lead is routed.
VOCABULARIO_LISTA: Mapping[str, tuple[str, ...]] = {
    "operacoes_atendidas": ("compra", "locacao", "administrativo", "captacao"),
}


def _forma_vocabulario(item: str) -> str:
    return fold_accents(item.casefold()).strip()


def _fora_do_vocabulario(chave: str, norm: str) -> Violacao | None:
    """``None`` when every item of the list ``norm`` is in the key's vocabulary (accent- and case-insensitive)."""
    validos = VOCABULARIO_LISTA[chave]
    fora = [i for i in dividir_itens(norm) if _forma_vocabulario(i) not in validos]
    if not fora:
        return None
    return Violacao(
        "spec_formato_invalido", "valor_fora_do_vocabulario",
        f"{chave}: valores aceitos: {', '.join(validos)} (recebido: {', '.join(fora)}).", chave)


def _canonico_vocabulario(norm: str) -> str:
    return ", ".join(dict.fromkeys(_forma_vocabulario(i) for i in dividir_itens(norm)))


def _host_do_social_wiring() -> str | None:
    """The public host of social-wiring, derived from the product URL roster (``PRODUCT_URL_SOCIAL_WIRING`` /
    ``PRODUCT_URL_PATTERN`` -- the same source the SW client uses). The org's privacy notice is SW's own public page
    (``/privacidade/<slug>``, Julia-line CONTRACT), so a ``url`` spec may always point there; deriving it means no
    deploy has to repeat the host in ``SPEC_HOSTS_PUBLICOS`` by hand (the 2026-12-01 go-live was blocked by exactly
    that gap). ``None`` when the roster does not name social-wiring here: only the explicit setting then applies."""
    from noctusai_lib.config.product_urls import resolve_product_url

    try:
        url = resolve_product_url("social-wiring")
    except ValueError:
        return None
    # plain string parsing: this module is on the channel-turn path, which imports no HTTP-capable library (urllib
    # included -- tests/channels/test_julia_sem_links_externos.py)
    resto = url.split("://", 1)[-1]
    host = resto.split("/", 1)[0].rsplit("@", 1)[-1].split(":", 1)[0].strip().lower()
    return host or None


def config_atual() -> ConfigValidacao:
    """The deployment's settings, read at call time: ``SPEC_HOSTS_PUBLICOS`` plus social-wiring's own public host."""
    from app.config import settings

    hosts = [h.strip().lower() for h in settings.spec_hosts_publicos.split(",") if h.strip()]
    sw = _host_do_social_wiring()
    if sw and sw not in hosts:
        hosts.append(sw)
    return ConfigValidacao(modo=settings.spec_validation_mode, hosts_publicos=tuple(hosts))


@dataclass(frozen=True)
class ResultadoValidacao:
    #: ``{chave: value}`` — normalized when valid; the NFKC-trimmed raw text when not (report mode stores it).
    valores: dict[str, str]
    violacoes: tuple[Violacao, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.violacoes

    @property
    def invalidas(self) -> dict[str, tuple[Violacao, ...]]:
        out: dict[str, list[Violacao]] = {}
        for v in self.violacoes:
            out.setdefault(v.chave, []).append(v)
        return {k: tuple(v) for k, v in out.items()}


def _dominios_do_contexto(declaradas: Mapping[str, str], valores: Mapping[str, str]) -> tuple[str, ...]:
    raw = valores.get(CHAVE_DOMINIOS, "")
    if not isinstance(raw, str) or not raw.strip() or declaradas.get(CHAVE_DOMINIOS) != "dominios":
        return ()
    try:
        return tuple(x.strip() for x in validar_valor("dominios", raw).split(",") if x.strip())
    except SpecInvalida:
        return ()


def validar(
    declaradas: Mapping[str, str], valores: Mapping[str, str], *,
    armazenados: Mapping[str, str] | None = None, config: ConfigValidacao | None = None,
) -> ResultadoValidacao:
    """Validate ``valores`` (``{chave: valor}``) against ``declaradas`` (``{chave: tipo}``).

    ``armazenados`` = the org's already stored values: a ``url`` is checked against the org's
    ``dominios_permitidos`` (the value in ``valores`` wins over the stored one). A blank value is the
    "clear" gesture and passes. An undeclared key is the caller's concern (``spec_nao_declarada``)."""
    config = config or ConfigValidacao()
    ctx = ContextoSpec(
        dominios_permitidos=_dominios_do_contexto(declaradas, {**(armazenados or {}), **valores}),
        hosts_publicos=config.hosts_publicos,
    )
    saida: dict[str, str] = {}
    viol: list[Violacao] = []
    for chave, valor in valores.items():
        tipo = declaradas.get(chave)
        if tipo is None or not isinstance(valor, str) or not valor.strip():
            saida[chave] = valor.strip() if isinstance(valor, str) else valor
            continue
        try:
            norm = validar_valor(tipo, valor, ctx)
        except SpecInvalida as exc:
            viol += [Violacao(v.codigo, v.motivo, f"{chave}: {v.mensagem}", chave) for v in exc.violacoes]
            saida[chave] = valor.strip()
            continue
        if chave in VOCABULARIO_LISTA:
            fora = _fora_do_vocabulario(chave, norm)
            if fora is not None:
                viol.append(fora)
                saida[chave] = valor.strip()
                continue
            norm = _canonico_vocabulario(norm)
        saida[chave] = norm
        conflitos = conflitos_com_regras_fixas(norm)
        if conflitos:
            viol.append(Violacao(
                "spec_conflita_com_regra_fixa", "regra_fixa",
                f"{chave}: o texto contradiz uma regra fixa da plataforma ({', '.join(conflitos)}).", chave,
            ))
    return ResultadoValidacao(saida, tuple(viol))


def violacoes_armazenadas(
    declaradas: Mapping[str, str], armazenados: Mapping[str, str], *, config: ConfigValidacao | None = None,
) -> tuple[Violacao, ...]:
    """Re-validate what is ALREADY stored (readiness, org view, compiler)."""
    return validar(declaradas, armazenados, config=config).violacoes


@dataclass(frozen=True)
class ValoresOrg:
    """An org's stored values, ready to be put in front of a model (compiler + skill reader use the SAME object)."""

    #: ``{chave: canonical value}``; in block mode an invalid value is dropped (report mode keeps it, as fenced data).
    valores: dict[str, str]
    #: Keys whose value is free text (or undeclared): NEVER inlined -- ``[dado: chave]`` + the data section (E3).
    fenced: frozenset[str]
    invalidas: dict[str, tuple[Violacao, ...]]
    #: ``{chave: canonical value}`` of ONLY the values that passed validation, in EVERY mode (``report`` included).
    #: Anything that BUILDS A RULE from a value (link/contact allowlists, the compiler's inlined typed values)
    #: reads this, never ``valores``: report mode keeps an invalid text as fenced data, it never trusts it.
    limpos: Mapping[str, str] = None  # type: ignore[assignment]


def preparar(declaradas: Mapping[str, str], armazenados: Mapping[str, str], config: ConfigValidacao) -> ValoresOrg:
    res = validar(declaradas, {k: v for k, v in armazenados.items() if isinstance(v, str)}, config=config)
    invalidas = res.invalidas
    fenced_tipo = lambda k: declaradas.get(k) is None or declaradas[k] in SPEC_TIPOS_TEXTO_LIVRE  # noqa: E731
    # an invalid TYPED value (dominios, contatos, cnpj, url...) is inlined raw by the compiler, so it is dropped in
    # every mode; an invalid FREE-TEXT value survives in report mode only as fenced data (never inlined).
    valores = {
        k: v for k, v in res.valores.items()
        if not (k in invalidas and (config.bloqueia or not fenced_tipo(k)))
    }
    fenced = frozenset(k for k in valores if fenced_tipo(k))
    limpos = {k: v for k, v in res.valores.items() if k not in invalidas and k in declaradas}
    return ValoresOrg(valores, fenced, invalidas, limpos)
