"""Partner corretores: register once, reference everywhere (migration 432, owner 2026-12-16).

Rules:
* CPF -> 11 digits through the seed check-digit rule (`cpf_dv_valido`); one row per CPF per org. A CPF that is
  already someone's is never merged silently: 409 ``PESSOA_JA_CADASTRADA`` names that person (CPF masked) and the
  screen offers to pick them.
* The agency is the partner-agency object of migration 420 (register-or-find by folded name): typing "Casa & Cia"
  when "CASA E CIA" exists reuses it.
* CPF / RG never leave this module unmasked (``mask_doc``); the edit form sends a blank one to keep the stored value.
* Archived partners stay (history names them) but are out of every picker (``obter_ativo`` refuses them).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional

from noctusai_lib.primitives.exceptions import AppException, NotFoundError, ValidationError_
from noctusai_lib.primitives.identificador import cpf_dv_valido, mask_doc, validar_cnpj

from app.modules.parceiros.repo import ParceirosRepo, agora
from app.modules.parceiros.schemas import ParceiroNovo, ParceiroPatch

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PessoaJaCadastrada(AppException):
    """409: the typed CPF already belongs to someone. Never merged silently: the screen shows that person
    (``details.pessoa``, CPF masked) and the user picks them (or corrects the CPF)."""

    def __init__(self, mensagem: str, pessoa: dict) -> None:
        super().__init__(code="PESSOA_JA_CADASTRADA", message=mensagem, status_code=409,
                         details={"pessoa": pessoa})


def _digitos(valor: Optional[str]) -> str:
    return re.sub(r"\D", "", valor or "")


def normalizar_cpf(cpf: Optional[str]) -> Optional[str]:
    """A typed CPF -> its 11 digits (seed check-digit rule), None when blank; an invalid one is a 400."""
    if cpf is None or not cpf.strip():
        return None
    digitos = _digitos(cpf)
    if not cpf_dv_valido(digitos):
        raise ValidationError_("CPF inválido.", field="cpf")
    return digitos


def limpo(texto: Optional[str]) -> Optional[str]:
    if texto is None:
        return None
    t = re.sub(r"\s+", " ", unicodedata.normalize("NFC", texto)).strip()
    return t or None


def _obrigatorio(valor: Optional[str], campo: str, rotulo: str) -> str:
    v = limpo(valor)
    if not v:
        raise ValidationError_(f"Informe {rotulo}.", field=campo)
    return v


def _nome(valor: Optional[str]) -> str:
    v = _obrigatorio(valor, "nome", "o nome completo")
    if len(v) < 2:
        raise ValidationError_("Informe o nome completo.", field="nome")
    return v


def _email(valor: Optional[str]) -> str:
    v = _obrigatorio(valor, "email", "o e-mail").lower()
    if not _EMAIL.match(v):
        raise ValidationError_("E-mail inválido.", field="email")
    return v


def _rg(valor: Optional[str]) -> str:
    return _obrigatorio(valor, "rg", "o RG").upper()


def _cnpj(valor: Optional[str]) -> Optional[str]:
    if valor is None or not valor.strip():
        return None
    v = validar_cnpj(valor)
    if not v.valido or not v.canonico:
        raise ValidationError_("CNPJ inválido.", field="imobiliaria_cnpj")
    return "".join(ch for ch in v.canonico if ch.isalnum())


def _agencia(repo: ParceirosRepo, org_id: str, nome: Optional[str], actor_id: Optional[str], *,
             criar: bool) -> dict:
    """The agency by name: the existing one with the same folded name, or a new one (``criar=False``: never writes)."""
    from app.modules.imovel_hub import parceiras_service as agencias_svc

    try:
        nome_limpo = agencias_svc.validar_nome(nome)
    except ValidationError_ as exc:
        raise ValidationError_(exc.message, field="imobiliaria") from None
    norm = agencias_svc.normalizar(nome_limpo)
    achada = next((a for a in repo.agencias.listar(org_id) if agencias_svc.normalizar(a["nome"]) == norm), None)
    if achada is not None:
        return {"id": str(achada["id"]), "nome": achada["nome"]}
    if not criar:
        return {"id": None, "nome": nome_limpo}
    feita = repo.agencias.cadastrar(org_id, nome_limpo, usuario_id=actor_id or "")
    return {"id": str(feita["id"]), "nome": feita["nome"]}


def _ja_cadastrado(p: dict, cpf: str) -> PessoaJaCadastrada:
    arquivado = bool(p.get("arquivado_em"))
    extra = " Ele(a) está arquivado(a): reative-o(a) na página Parceiros." if arquivado else \
        " Confirme se é a mesma pessoa e escolha-a na lista."
    return PessoaJaCadastrada(
        f"Este CPF já é de {p['nome']}, corretor(a) parceiro(a) já cadastrado(a).{extra}",
        {"tipo": "corretor_parceiro", "id": str(p["id"]), "nome": p["nome"], "cpf_mascarado": mask_doc(cpf),
         "arquivado": arquivado})


def _nomes_agencias(repo: ParceirosRepo, org_id: str) -> dict[str, str]:
    return {str(a["id"]): a["nome"] for a in repo.agencias.listar(org_id)}


def publico(p: dict, agencias: dict[str, str]) -> dict:
    """A partner as the API shows it: CPF / RG masked, never the digits (LGPD)."""
    ag_id = p.get("imobiliaria_parceira_id")
    return {
        "id": str(p["id"]), "nome": p["nome"], "cpf_mascarado": mask_doc(p.get("cpf")),
        "rg_mascarado": mask_doc(p.get("rg")), "email": p.get("email"), "telefone": p.get("telefone"),
        "creci": p.get("creci"),
        "imobiliaria": {"id": str(ag_id), "nome": agencias.get(str(ag_id))} if ag_id else None,
        "imobiliaria_cnpj": p.get("imobiliaria_cnpj"), "arquivado_em": p.get("arquivado_em"),
        "created_at": p.get("created_at"),
    }


def listar(repo: ParceirosRepo, org_id: str, *, arquivados: bool = False) -> dict:
    agencias = _nomes_agencias(repo, org_id)
    linhas = [p for p in repo.listar(org_id) if arquivados or not p.get("arquivado_em")]
    return {"parceiros": [publico(p, agencias) for p in linhas]}


def _existente(repo: ParceirosRepo, org_id: str, parceiro_id: str) -> dict:
    p = repo.obter(org_id, parceiro_id)
    if not p or p.get("anonimizado_em"):
        raise NotFoundError("Corretor parceiro", parceiro_id)
    return p


def obter(repo: ParceirosRepo, org_id: str, parceiro_id: str) -> dict:
    return publico(_existente(repo, org_id, parceiro_id), _nomes_agencias(repo, org_id))


def obter_ativo(repo: ParceirosRepo, org_id: str, parceiro_id: str) -> dict:
    """The raw row of a partner another module may reference now (404 when missing / archived / anonymized)."""
    p = _existente(repo, org_id, parceiro_id)
    if p.get("arquivado_em"):
        raise ValidationError_("Este corretor parceiro está arquivado. Reative-o na página Parceiros.",
                               field="parceiro_id")
    return p


def preparar(repo: ParceirosRepo, org_id: str, body: ParceiroNovo, actor_id: Optional[str], *,
             criar: bool) -> dict:
    """Validate (seed CPF rule, e-mail, CNPJ), refuse a known CPF (409), resolve the agency, and -- ``criar=True`` --
    insert. ``criar=False`` (a preview) writes nothing, but refuses exactly like the real call. Returns the raw row."""
    cpf = normalizar_cpf(body.cpf)
    if not cpf:
        raise ValidationError_("Informe o CPF.", field="cpf")
    existente = repo.por_cpf(org_id, cpf)
    if existente and not existente.get("anonimizado_em"):
        raise _ja_cadastrado(existente, cpf)
    dados = {"nome": _nome(body.nome), "cpf": cpf, "rg": _rg(body.rg), "email": _email(body.email),
             "telefone": _obrigatorio(body.telefone, "telefone", "o telefone"), "creci": limpo(body.creci),
             "imobiliaria_cnpj": _cnpj(body.imobiliaria_cnpj), "criado_por": actor_id}
    agencia = _agencia(repo, org_id, body.imobiliaria, actor_id, criar=criar)
    dados["imobiliaria_parceira_id"] = agencia["id"]
    if not criar:
        return {"id": None, **dados}
    try:
        return repo.criar(org_id, dados)
    except Exception as exc:  # the unique index lost a race: answer like the pre-check does
        if "corretores_parceiros_cpf_uq" in str(exc) or "23505" in str(exc):
            outro = repo.por_cpf(org_id, cpf)
            if outro:
                raise _ja_cadastrado(outro, cpf) from None
        raise


def criar(repo: ParceirosRepo, org_id: str, body: ParceiroNovo, actor_id: Optional[str]) -> dict:
    p = preparar(repo, org_id, body, actor_id, criar=True)
    return publico(p, _nomes_agencias(repo, org_id))


def editar(repo: ParceirosRepo, org_id: str, parceiro_id: str, body: ParceiroPatch,
           actor_id: Optional[str]) -> dict:
    atual = _existente(repo, org_id, parceiro_id)
    enviados = body.model_dump(mode="json", exclude_unset=True)
    campos: dict[str, Any] = {}
    if "nome" in enviados:
        campos["nome"] = _nome(body.nome)
    if enviados.get("cpf") and str(enviados["cpf"]).strip():
        cpf = normalizar_cpf(body.cpf)
        if cpf != atual.get("cpf"):
            outro = repo.por_cpf(org_id, cpf or "")
            if outro and str(outro["id"]) != str(atual["id"]) and not outro.get("anonimizado_em"):
                raise _ja_cadastrado(outro, cpf or "")
            campos["cpf"] = cpf
    if enviados.get("rg") and str(enviados["rg"]).strip():
        campos["rg"] = _rg(body.rg)
    if "email" in enviados:
        campos["email"] = _email(body.email)
    if "telefone" in enviados:
        campos["telefone"] = _obrigatorio(body.telefone, "telefone", "o telefone")
    if "creci" in enviados:
        campos["creci"] = limpo(body.creci)
    if "imobiliaria_cnpj" in enviados:
        campos["imobiliaria_cnpj"] = _cnpj(body.imobiliaria_cnpj)
    if "imobiliaria" in enviados:
        campos["imobiliaria_parceira_id"] = _agencia(repo, org_id, body.imobiliaria, actor_id, criar=True)["id"]
    p = repo.atualizar(org_id, parceiro_id, campos) if campos else atual
    return publico(p or atual, _nomes_agencias(repo, org_id))


def arquivar(repo: ParceirosRepo, org_id: str, parceiro_id: str, actor_id: Optional[str]) -> dict:
    atual = _existente(repo, org_id, parceiro_id)
    p = atual if atual.get("arquivado_em") else repo.atualizar(
        org_id, parceiro_id, {"arquivado_em": agora(), "arquivado_por": actor_id})
    return publico(p or atual, _nomes_agencias(repo, org_id))


def reativar(repo: ParceirosRepo, org_id: str, parceiro_id: str) -> dict:
    atual = _existente(repo, org_id, parceiro_id)
    p = repo.atualizar(org_id, parceiro_id, {"arquivado_em": None, "arquivado_por": None}) \
        if atual.get("arquivado_em") else atual
    return publico(p or atual, _nomes_agencias(repo, org_id))


__all__ = [
    "PessoaJaCadastrada", "arquivar", "criar", "editar", "limpo", "listar", "normalizar_cpf", "obter",
    "obter_ativo", "preparar", "publico", "reativar",
]
