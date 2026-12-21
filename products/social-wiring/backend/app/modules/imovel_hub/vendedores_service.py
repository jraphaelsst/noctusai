"""The sellers of an imóvel: its owner(s) and each owner's spouse, as one record a screen can read and a person can fix (owner 2026-12-21).

NO second owner store. Who owns the house is `imovel_proprietarios`; who the owner is, `clientes` (a person) or `empresas` (a company); who
they are married to, `clientes.conjuge_cliente_id` (both directions). `proprietario_cadastro` (migration 439) only holds what Vista's owner
record has that those tables have no column for. The seller belongs to the IMÓVEL: registered once, every lead of that imóvel reads it.

  ler           owners + spouses, documents MASKED
  registrar     a new owner typed by a person (an existing person of the org is linked, never copied)
  editar        fix an owner / their spouse (only the keys sent change; the same gate and stamps as the person's own page)
  desvincular   take an owner off the imóvel (the person stays)

Bringing them from Vista is `vendedores_vista`. Nothing here writes to Vista."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Optional
from uuid import UUID, uuid4

from noctusai_lib.primitives.exceptions import ConflictError, NotFoundError, ValidationError_
from noctusai_lib.primitives.phone import normalize_phone

from app.modules.imovel_hub import busca_service, proprietarios_service as donos
from app.modules.leads.services import vista_clientes_sync as vcs
from app.services import table_reads

logger = logging.getLogger(__name__)

T_CADASTRO = "proprietario_cadastro"
T_LEITURA = "imovel_vendedores_vista"
T_CLIENTES = "clientes"
T_EMPRESAS = "empresas"

ENDERECO = tuple(vcs.BLOCO_ENDERECO)
#: what a person may type about an owner or a spouse, and lands on `clientes`
CAMPOS_PESSOA = ("celular", "email", "cpf", "rg", "rg_orgao_expedidor", "data_nascimento", "estado_civil", "regime_bens", "profissao",
                 "nacionalidade", *ENDERECO)
#: ... and what lands on `proprietario_cadastro` (the owner only)
FONES_EXTRA = ("telefone_principal", "telefone_residencial", "telefone_comercial", "telefone_exterior")
CAMPOS_CADASTRO = (*FONES_EXTRA, "email_comercial", "cnh", "observacoes")
CASADOS = ("casado", "uniao_estavel")

_SELECT_PESSOA = ",".join(dict.fromkeys(["id", "nome", "nome_completo", "nome_oficial", "chave_canonica", "chave_tipo", "arquivado_em",
                                         "conjuge_cliente_id", *CAMPOS_PESSOA]))


def _t(client: Any, nome: str):
    return table_reads.table(client, nome)


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─── read ────────────────────────────────────────────────────────────────


def nome_de(p: Mapping[str, Any]) -> Optional[str]:
    return p.get("nome_oficial") or p.get("nome_completo") or p.get("nome") or None


def _telefones(p: Mapping[str, Any], cad: Mapping[str, Any]) -> list[str]:
    """Every phone we hold, the cell phone first, each number once."""
    brutos = [p.get("celular"), p.get("chave_canonica") if p.get("chave_tipo") == "telefone" else None, *(cad.get(c) for c in FONES_EXTRA)]
    out: list[str] = []
    for b in brutos:
        n = (normalize_phone(str(b)) or str(b).strip()) if b else ""
        if n and n not in out:
            out.append(n)
    return out


def _falta(p: Mapping[str, Any], fones: list[str], email: Optional[str], conjuge: bool) -> list[str]:
    """What the sale's documents will need and we do not have (a hint, never a block)."""
    falta = [k for k, v in (("telefone", fones), ("email", email), ("cpf", p.get("cpf")), ("rg", p.get("rg")), ("estado_civil", p.get("estado_civil"))) if not v]
    if p.get("estado_civil") in CASADOS and not conjuge:
        falta.append("conjuge")
    return falta


def _pessoa(p: Mapping[str, Any], cad: Mapping[str, Any], *, tem_conjuge: bool) -> dict[str, Any]:
    fones = _telefones(p, cad)
    email = p.get("email") or (p.get("chave_canonica") if p.get("chave_tipo") == "email" else None) or cad.get("email_comercial")
    return {
        "id": str(p["id"]), "nome": nome_de(p), "telefone": fones[0] if fones else None, "outros_telefones": fones[1:], "email": email,
        "cpf": vcs.mascarar("cpf", p.get("cpf")), "rg": vcs.mascarar("rg", p.get("rg")), "rg_orgao_expedidor": p.get("rg_orgao_expedidor"),
        "data_nascimento": str(p["data_nascimento"])[:10] if p.get("data_nascimento") else None,
        **{k: p.get(k) for k in ("estado_civil", "regime_bens", "profissao", "nacionalidade")},
        "endereco": {c.removeprefix("endereco_"): p.get(c) for c in ENDERECO},
        "falta": _falta(p, fones, email, tem_conjuge),
    }


def pessoas_por_id(client: Any, org_id: UUID, ids: Iterable[str]) -> dict[str, dict]:
    ids = sorted({str(i) for i in ids if i})
    return {str(r["id"]): r for r in table_reads.in_batched_rows(client, T_CLIENTES, org_id, "id", ids, select=_SELECT_PESSOA)} if ids else {}


def _cadastros(client: Any, org_id: UUID, coluna: str, ids: list[str]) -> dict[str, dict]:
    return {str(r[coluna]): r for r in table_reads.in_batched_rows(client, T_CADASTRO, org_id, coluna, ids)} if ids else {}


def leitura_do_vista(client: Any, org_id: UUID, canonico: str) -> Optional[dict[str, Any]]:
    """What the last read of Vista answered for this imóvel, or None when it was never read."""
    rows = _t(client, T_LEITURA).select("*").eq("org_id", str(org_id)).eq("codigo", canonico).limit(1).execute().data or []
    return rows[0] if rows else None


def ler(client: Any, org_id: UUID, codigo: str) -> dict[str, Any]:
    """`{no_catalogo, vendedores: [...], vista: {status, tentado_em, importado_em} | None}` of one imóvel."""
    canonico = busca_service.canonical(codigo or "")
    if not donos._no_catalogo(client, org_id, canonico):
        return {"no_catalogo": False, "vendedores": [], "vista": None}
    rows = donos._donos_do_imovel(client, org_id, canonico)
    ids = [str(r["cliente_id"]) for r in rows if r.get("cliente_id")]
    ids_pj = [str(r["empresa_id"]) for r in rows if r.get("empresa_id")]
    pessoas = pessoas_por_id(client, org_id, ids)
    conjuges = pessoas_por_id(client, org_id, (p.get("conjuge_cliente_id") for p in pessoas.values()))
    cad = {**_cadastros(client, org_id, "cliente_id", ids), **_cadastros(client, org_id, "empresa_id", ids_pj)}
    firmas = {str(r["id"]): r for r in table_reads.in_batched_rows(
        client, T_EMPRESAS, org_id, "id", ids_pj, select="id,razao_social,nome_fantasia,cnpj")} if ids_pj else {}
    linhas = []
    for r in rows:
        pessoa = pessoas.get(str(r.get("cliente_id")))
        dono_id = str(r.get("cliente_id") or r.get("empresa_id"))
        c = cad.get(dono_id) or {}
        comum = {"tipo": "pessoa" if r.get("cliente_id") else "empresa", "origem": r.get("origem"),
                 "pode_tirar": r.get("origem") in donos.ORIGENS_REMOVIVEIS, "do_vista": bool(c.get("vista_codigo")),
                 "observacoes": c.get("observacoes"), "veiculo_captacao": c.get("veiculo_captacao")}
        if r.get("cliente_id"):
            if pessoa is None or pessoa.get("arquivado_em"):
                continue
            conj = conjuges.get(str(pessoa.get("conjuge_cliente_id")))
            linhas.append({**comum, **_pessoa(pessoa, c, tem_conjuge=conj is not None), "cnpj": None,
                           "conjuge": _pessoa(conj, {}, tem_conjuge=True) if conj else None})
        else:
            f = firmas.get(dono_id)
            if f is None:
                continue
            fones = _telefones({}, c)
            linhas.append({**comum, "id": dono_id, "nome": f.get("razao_social") or f.get("nome_fantasia"), "cnpj": f.get("cnpj"),
                           "telefone": fones[0] if fones else None, "outros_telefones": fones[1:], "email": c.get("email_comercial"),
                           "conjuge": None, "falta": []})
    v = leitura_do_vista(client, org_id, canonico)
    return {"no_catalogo": True, "vendedores": linhas,
            "vista": {k: v.get(k) for k in ("status", "tentado_em", "importado_em")} if v else None}


# ─── who is this person already? ─────────────────────────────────────────


def _primeiro_nome(nome: Any) -> str:
    from app.modules.card_hub.compradores_service import chave_nome

    partes = chave_nome(nome).split()
    return partes[0] if partes else ""


def mesmo_primeiro_nome(a: Any, b: Any) -> bool:
    return bool(_primeiro_nome(a)) and _primeiro_nome(a) == _primeiro_nome(b)


def procurar_pessoa(client: Any, org_id: UUID, *, nome: Optional[str], telefones: Iterable[str] = (), emails: Iterable[str] = (),
                    cpf: Optional[str] = None) -> list[str]:
    """People of the org who are THIS person: the same CPF, else the same phone or e-mail AND the same first name (a couple, a family or a
    broker share a phone: the number alone never makes two people one). Sorted ids; more than one = a person must decide."""
    item = {"codigo": "x", "telefones": {t for t in telefones if t}, "emails": {e for e in emails if e}, "cpf": cpf}
    if not (item["telefones"] or item["emails"] or cpf):
        return []
    achados, pessoas = vcs._candidatos(client, org_id, [item])
    vias = achados.get("x", {})
    por_cpf = sorted(c for c, v in vias.items() if "cpf" in v)
    if por_cpf:
        return por_cpf
    digitos = vcs._digitos(cpf)

    def outro_cpf(c: str) -> bool:
        deles = vcs._digitos(pessoas[c].get("cpf"))
        return bool(digitos and deles and deles != digitos)

    return sorted(c for c in vias if mesmo_primeiro_nome(nome, nome_de(pessoas[c])) and not outro_cpf(c))


def criar_pessoa(client: Any, org_id: UUID, *, nome: str, celular: Optional[str], conjuge_de: Optional[str] = None) -> str:
    from app.modules.card_hub.compradores_service import criar_cliente_minimo

    return criar_cliente_minimo(client, org_id, nome=nome, celular=celular, vinculado_a=UUID(conjuge_de) if conjuge_de else None, lado="vendedor")


def casar(client: Any, org_id: UUID, a_id: str, b_id: str, *, origem: str) -> None:
    """Both directions; refuses (409) when either already names somebody else."""
    from app.modules.card_hub.compradores_service import _recusar_conjuge_ocupado
    from app.services.conjuge_vinculo import vincular_conjuge

    _recusar_conjuge_ocupado(client, org_id, a_id, b_id)
    for um, outro in ((a_id, b_id), (b_id, a_id)):
        vincular_conjuge(client, org_id, um, outro, campos={"conjuge_origem": origem, "conjuge_em": _agora()})


# ─── the owner's extra record ────────────────────────────────────────────


def cadastro_de(client: Any, org_id: UUID, coluna: str, valor: str) -> Optional[dict]:
    """The owner record by `cliente_id`, `empresa_id` or `vista_codigo` (each unique per org)."""
    rows = _t(client, T_CADASTRO).select("*").eq("org_id", str(org_id)).eq(coluna, valor).limit(1).execute().data or []
    return rows[0] if rows else None


def gravar_cadastro(client: Any, org_id: UUID, *, coluna: str, dono_id: str, campos: Mapping[str, Any], por: Optional[str]) -> None:
    """Create or patch the owner's `proprietario_cadastro` row (one per owner)."""
    atual = cadastro_de(client, org_id, coluna, dono_id)
    if atual is not None:
        if campos:
            _t(client, T_CADASTRO).update({**campos, "atualizado_por": por, "updated_at": _agora()}).eq("org_id", str(org_id)).eq("id", atual["id"]).execute()
        return
    _t(client, T_CADASTRO).insert({"id": str(uuid4()), "org_id": str(org_id), coluna: dono_id, "vista_visto": {}, "criado_por": por,
                                   "created_at": _agora(), **campos}).execute()


# ─── write (a person, through the card) ──────────────────────────────────


def _editar_pessoa(client: Any, org_id: UUID, cliente_id: str, dados: Mapping[str, Any], *, por: str, admin: bool) -> list[str]:
    """Only the keys sent. Returns the fields held back for an admin (a value read from a document is never overwritten in silence)."""
    from app.services.clientes_service import update_cliente

    campos = {k: dados[k] for k in CAMPOS_PESSOA if k in dados}
    if dados.get("nome"):
        campos.update(nome=dados["nome"], nome_completo=dados["nome"])
        if (pessoas_por_id(client, org_id, [cliente_id]).get(cliente_id) or {}).get("nome_oficial"):
            campos["nome_oficial"] = dados["nome"]               # the name a document gave is the one shown: the correction must reach it
    if not campos:
        return []
    return list(update_cliente(client, org_id, UUID(cliente_id), acting_user_id=por, is_admin=admin, **campos)["pendente_confirmacao"])


def _achar_ou_criar(client: Any, org_id: UUID, dados: Mapping[str, Any], *, conjuge_de: Optional[str] = None) -> str:
    fones = [dados.get("celular"), *(dados.get(c) for c in FONES_EXTRA)]
    achados = [c for c in procurar_pessoa(client, org_id, nome=dados.get("nome"), telefones=[f for f in fones if f],
                                          emails=[dados["email"]] if dados.get("email") else [], cpf=dados.get("cpf")) if c != conjuge_de]
    if len(achados) > 1:
        raise ConflictError("Há mais de uma pessoa cadastrada com estes dados. Junte os cadastros antes de continuar.", resource=T_CLIENTES)
    return achados[0] if achados else criar_pessoa(client, org_id, nome=dados["nome"], celular=dados.get("celular"), conjuge_de=conjuge_de)


def _salvar_conjuge(client: Any, org_id: UUID, cliente_id: str, dados: Mapping[str, Any], *, por: str, admin: bool) -> list[str]:
    dono = pessoas_por_id(client, org_id, [cliente_id])[cliente_id]
    conj = dono.get("conjuge_cliente_id")
    if not conj:
        if not dados.get("nome"):
            raise ValidationError_("Digite o nome do cônjuge.", field="conjuge.nome")
        conj = _achar_ou_criar(client, org_id, dados, conjuge_de=cliente_id)
        casar(client, org_id, cliente_id, str(conj), origem="manual")
    return [f"conjuge.{c}" for c in _editar_pessoa(client, org_id, str(conj), dados, por=por, admin=admin)]


def _salvar(client: Any, org_id: UUID, cliente_id: str, dados: Mapping[str, Any], *, por: str, admin: bool) -> list[str]:
    pendentes = _editar_pessoa(client, org_id, cliente_id, dados, por=por, admin=admin)
    extras = {k: dados[k] for k in CAMPOS_CADASTRO if k in dados}
    if extras:
        gravar_cadastro(client, org_id, coluna="cliente_id", dono_id=cliente_id, campos=extras, por=por)
    if dados.get("conjuge"):
        pendentes += _salvar_conjuge(client, org_id, cliente_id, dados["conjuge"], por=por, admin=admin)
    return pendentes


def registrar(client: Any, org_id: UUID, codigo: str, dados: Mapping[str, Any], *, por: str, admin: bool) -> list[str]:
    """A new owner of the imóvel. A person the org already knows is linked and completed, never copied. Returns the held-back fields."""
    canonico = busca_service.canonical(codigo or "")
    if not donos._no_catalogo(client, org_id, canonico):
        raise NotFoundError("imóvel", canonico)
    cliente_id = _achar_ou_criar(client, org_id, dados)
    donos._vincular(client, org_id, codigo=canonico, coluna="cliente_id", valor=cliente_id, origem=donos.ORIGEM_MANUAL, usuario_id=por)
    return _salvar(client, org_id, cliente_id, dados, por=por, admin=admin)


def _dono_do_imovel(client: Any, org_id: UUID, codigo: str, dono_id: str) -> dict:
    canonico = busca_service.canonical(codigo or "")
    achado = next((r for r in donos._donos_do_imovel(client, org_id, canonico) if dono_id in (str(r.get("cliente_id")), str(r.get("empresa_id")))), None)
    if achado is None:
        raise NotFoundError("vendedor", dono_id)
    return achado


def editar(client: Any, org_id: UUID, codigo: str, cliente_id: str, dados: Mapping[str, Any], *, por: str, admin: bool) -> list[str]:
    """Fix an owner of THIS imóvel (404 for anybody else, a company included). Returns the held-back fields."""
    if not _dono_do_imovel(client, org_id, codigo, cliente_id).get("cliente_id"):
        raise NotFoundError("vendedor", cliente_id)
    return _salvar(client, org_id, cliente_id, dados, por=por, admin=admin)


def desvincular(client: Any, org_id: UUID, codigo: str, dono_id: str, *, por: str) -> None:
    """The person stays; only the ownership ends (409 `PROPRIEDADE_DERIVADA` when a document says it)."""
    r = _dono_do_imovel(client, org_id, codigo, dono_id)
    donos.remover(client, org_id, propriedade_id=r["id"], cliente_id=r.get("cliente_id"), empresa_id=r.get("empresa_id"), usuario_id=por)


__all__ = ["CAMPOS_CADASTRO", "CAMPOS_PESSOA", "ENDERECO", "cadastro_de", "casar", "criar_pessoa", "desvincular", "editar", "gravar_cadastro", "leitura_do_vista", "ler",
           "mesmo_primeiro_nome", "nome_de", "pessoas_por_id", "procurar_pessoa", "registrar"]
