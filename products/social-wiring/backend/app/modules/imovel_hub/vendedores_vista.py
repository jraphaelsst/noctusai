"""Bring an imóvel's owner and the owner's spouse from Vista (the `proprietarios` relation of the listing), CPF and RG included.

Authorised by the owner on 2026-12-21, for the owners of imóveis that have a lead. It is therefore independent of the LGPD switch of the
`/clientes` sync (`importar_identidade`), which stays off.

THE RULE: a field empty here is filled; a different value of ours is KEPT and becomes one `campo_divergente` notice (the organ of the clientes
sync, `vista_cliente_avisos`), opened again only when Vista's value changes. Nothing is ever cleared, and an owner a person took off the imóvel
never comes back. `proprietario_cadastro.vista_visto` keeps a digest of every value last seen in Vista, so a later sync can tell which side
changed; this module does not decide "the latest wins".

WHO IS IT: the record already tied to this Vista owner code; else an owner this imóvel already has with the same name; else one person of the
org with the same CPF, or the same phone / e-mail and the same first name; else a new person. Several candidates = a `match_ambiguo` notice and
nothing written. A company needs its CNPJ.

NEVER requested: site login / password, bank data, credit analysis, income. NEVER written: Vista, `vista_cliente_links` (an owner code is not a
`/clientes` code, and a link there would arm the outbound capture). Logs carry codes, statuses and field NAMES only."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Mapping, Optional
from uuid import UUID

from noctusai_lib.integrations.documents import cnpj as cnpj_doc
from noctusai_lib.integrations.vista import VistaNotFound, VistaRecordUnpublished
from noctusai_lib.primitives.exceptions import ConflictError
from noctusai_lib.primitives.phone import normalize_phone
from noctusai_lib.primitives.postgrest_errors import is_unique_violation

from app.modules.imovel_hub import busca_service, proprietarios_service as donos, vendedores_service as vs
from app.modules.leads.services import vista_clientes_sync as vcs
from app.services import table_reads

logger = logging.getLogger(__name__)

LENDO, OK, SEM_PROPRIETARIO, NAO_PUBLICADO, NAO_ENCONTRADO, AMBIGUO, INCOMPLETO, ERRO = (
    "lendo", "ok", "sem_proprietario", "nao_publicado", "nao_encontrado", "ambiguo", "incompleto", "erro")
#: an interrupted read may be taken over after this long
LEITURA_PRESA = timedelta(minutes=10)
#: a listing with nothing to bring is asked again only this often (an unpublished one may be published, an owner may be typed in)
RELER_VAZIO = timedelta(days=7)
ESPERA_ERRO, ESPERA_ERRO_MAX = timedelta(minutes=5), timedelta(hours=24)

# ─── the allowlist ───────────────────────────────────────────────────────

#: `clientes` columns the clientes sync has no mapping for (each with `<col>_origem` / `<col>_em`)
EXTRAS_PESSOA = {"genero": "Sexo", "nacionalidade": "Nacionalidade", "naturalidade": "Naturalidade", "regime_bens": "RegimeCasamento"}
#: `proprietario_cadastro` columns
CADASTRO = {"telefone_principal": "FonePrincipal", "telefone_residencial": "FoneResidencial", "telefone_comercial": "FoneComercial",
            "telefone_exterior": "FoneExterior", "email_comercial": "EmailComercial", "rg_expedido_em": "RGDataExpedicao", "cnh": "CNH",
            "veiculo_captacao": "VeiculoCaptacao", "interesse": "Interesse", "status_vista": "Status", "cadastrado_no_vista_em": "DataCadastro",
            "observacoes": "Observacoes"}
#: the spouse has no record of their own in Vista: these fields of the owner's, read as if they were a person's
CONJUGE = {"NomeConjuge": "Nome", "CPFConjuge": "CPFCNPJ", "RGConjuge": "RG", "RGEmissorConjuge": "RGEmissor", "CelularConjuge": "Celular",
           "FoneresidencialConjuge": "FoneResidencial", "FoneComercialConjuge": "FoneComercial", "EmailConjuge": "EmailResidencial",
           "DataNascimentoConjuge": "DataNascimento", "ProfissaoConjuge": "Profissao", "NacionalidadeConjuge": "Nacionalidade"}
CAMPOS = list(dict.fromkeys([*(c for c in vcs.campos_vista(True) if c not in vcs.FLAGS), "TipoPessoa", "Nascimento", *EXTRAS_PESSOA.values(),
                             *CADASTRO.values(), *CONJUGE]))
assert not set(CAMPOS) & set(vcs.VISTA_PROIBIDOS), "a forbidden Vista field leaked into the owner allowlist"

_GENERO = {"m": "Masculino", "masculino": "Masculino", "f": "Feminino", "feminino": "Feminino"}
_CELULAR_BR = re.compile(r"\+55\d{2}9\d{8}")
_SELECT = f"{vs._SELECT_PESSOA},genero,naturalidade"


def digest(org_id: Any, vista_codigo: str, campo: str, valor: Any) -> Optional[str]:
    """What `vista_visto` stores for one Vista field: a digest bound to the org, the owner and the field, or None when Vista's is empty."""
    t = vcs._txt(valor)
    return hashlib.sha256(f"{org_id}|{vista_codigo}|{campo}|{t}".encode()).hexdigest() if t else None


def _regime(v: Any) -> Optional[str]:
    from app.services.estado_civil_canonico import regime_bens_canonico

    try:
        return regime_bens_canonico(vcs._txt(v))
    except ValueError:
        return None                                              # a wording the contract vocabulary does not know: never guessed


def _celular(bruto: Mapping[str, Any]) -> Optional[str]:
    """Vista's `Celular`; many owners have the cell phone typed as `FonePrincipal`."""
    if (c := normalize_phone(str(bruto.get("Celular") or ""))):
        return c
    principal = normalize_phone(str(bruto.get("FonePrincipal") or ""))
    return principal if principal and _CELULAR_BR.fullmatch(principal) else None


def mapear_pessoa(bruto: Mapping[str, Any]) -> dict[str, Any]:
    """`vcs.mapear_cliente` + the owner-only columns. `valores` = our columns, in our shape."""
    item = vcs.mapear_cliente(dict(bruto), True)
    v = item["valores"]
    if (cel := _celular(bruto)):
        v["celular"] = cel
    if "data_nascimento" not in v and (d := vcs.normalizar("data_nascimento", bruto.get("Nascimento"))):
        v["data_nascimento"] = d
    extras = {"genero": _GENERO.get(str(bruto.get("Sexo") or "").strip().lower()), "regime_bens": _regime(bruto.get("RegimeCasamento")),
              **{c: (vcs._txt(bruto.get(EXTRAS_PESSOA[c])) or "").lower() or None for c in ("nacionalidade",)},
              "naturalidade": vcs._txt(bruto.get("Naturalidade"))}
    v.update({k: x for k, x in extras.items() if x})
    return item


def mapear_cadastro(bruto: Mapping[str, Any]) -> dict[str, str]:
    saida: dict[str, str] = {}
    for coluna, campo in CADASTRO.items():
        bruta = vcs._txt(bruto.get(campo))
        if coluna.startswith("telefone_") and bruta:
            valor = normalize_phone(bruta) or bruta
        elif coluna in ("rg_expedido_em", "cadastrado_no_vista_em"):
            valor = vcs._data(bruta)
        else:
            valor = vcs.normalizar("email", bruta) if coluna == "email_comercial" else bruta
        if valor:
            saida[coluna] = valor
    return saida


# ─── the read ────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Leitura:
    status: str
    proprietarios: list[dict[str, Any]] = field(default_factory=list)
    erro: Optional[str] = None                                   # the class of the failure, never Vista's text


async def ler_do_vista(adapter: Any, codigo: str) -> Leitura:
    """One call. Every outcome of Vista is an answer here, never an exception."""
    try:
        achados = await adapter.list_imovel_proprietarios(codigo, fields=CAMPOS)
    except VistaRecordUnpublished:
        return Leitura(NAO_PUBLICADO)
    except VistaNotFound:
        return Leitura(NAO_ENCONTRADO)
    except Exception as exc:  # noqa: BLE001 -- recorded on the imóvel's row and logged; the job retries with a growing wait
        logger.error("vendedores do vista: imovel=%s read failed (%s)", codigo, type(exc).__name__)
        return Leitura(ERRO, erro=type(exc).__name__)
    return Leitura(OK, achados) if achados else Leitura(SEM_PROPRIETARIO)


# ─── one import per imóvel at a time ─────────────────────────────────────


def _quando(v: Any) -> datetime:
    d = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def na_hora(estado: Optional[Mapping[str, Any]], agora: datetime) -> bool:
    """Should the JOB read this imóvel now?"""
    if estado is None:
        return True
    passou = agora - _quando(estado["tentado_em"])
    if estado["status"] == OK:
        return False                                             # brought; keeping it fresh is the sync's work, a person can always ask again
    if estado["status"] == LENDO:
        return passou >= LEITURA_PRESA
    if estado["status"] == ERRO:
        return passou >= min(ESPERA_ERRO * 2 ** min(max(int(estado.get("tentativas") or 1) - 1, 0), 10), ESPERA_ERRO_MAX)
    return passou >= RELER_VAZIO


def reservar(client: Any, org_id: UUID, canonico: str, agora: datetime) -> bool:
    """Take the imóvel's row. False = another read is running (the job and the button never import the same owner twice at once)."""
    atual = vs.leitura_do_vista(client, org_id, canonico)
    tabela = lambda: table_reads.table(client, vs.T_LEITURA)  # noqa: E731
    if atual is None:
        try:
            tabela().insert({"org_id": str(org_id), "codigo": canonico, "status": LENDO, "tentativas": 1, "proprietarios": 0,
                             "tentado_em": agora.isoformat()}).execute()
        except Exception as exc:  # noqa: BLE001 -- only the primary key race means "somebody took it first"; anything else is a bug
            if is_unique_violation(exc):
                return False
            raise
        return True
    if atual["status"] == LENDO and agora - _quando(atual["tentado_em"]) < LEITURA_PRESA:
        return False
    tentativas = int(atual.get("tentativas") or 0) + 1 if atual["status"] in (ERRO, LENDO) else 1
    pego = tabela().update({"status": LENDO, "tentativas": tentativas, "tentado_em": agora.isoformat(), "erro": None}).eq(
        "org_id", str(org_id)).eq("codigo", canonico).eq("tentado_em", atual["tentado_em"]).execute().data
    return bool(pego)


def _fechar(client: Any, org_id: UUID, canonico: str, status: str, *, proprietarios: int = 0, erro: Optional[str] = None) -> None:
    patch: dict[str, Any] = {"status": status, "erro": erro}
    if proprietarios:
        patch.update(proprietarios=proprietarios, importado_em=datetime.now(timezone.utc).isoformat())
    table_reads.table(client, vs.T_LEITURA).update(patch).eq("org_id", str(org_id)).eq("codigo", canonico).execute()


# ─── the write ───────────────────────────────────────────────────────────


@dataclass
class _Rodada:
    client: Any
    org_id: UUID
    canonico: str
    abertos: set[tuple]
    esperando: dict[str, set[str]]
    divergencias: int = 0
    ambiguos: int = 0

    def avisar(self, vista_codigo: str, aviso: dict[str, Any]) -> bool:
        """`proprietario:<code>`: an owner's code and a `/clientes` code may be the same number for two different people."""
        return vcs._abrir(self.client, self.org_id, self.abertos, {"vista_codigo": f"proprietario:{vista_codigo}", **aviso})

    def ambiguo(self, vista_codigo: str, candidatos: Iterable[str], campo: str = "") -> None:
        if self.avisar(vista_codigo, {"tipo": vcs.TIPO_AMBIGUO, "cliente_id": None, "campo": campo, "candidatos": sorted(candidatos)}):
            self.ambiguos += 1


def _pessoa(r: _Rodada, cliente_id: str) -> Optional[dict]:
    rows = table_reads.in_batched_rows(r.client, vs.T_CLIENTES, r.org_id, "id", [cliente_id], select=_SELECT)
    return rows[0] if rows else None


def _planejar(item: dict[str, Any], pessoa: dict[str, Any]) -> tuple[dict[str, str], list[dict[str, Any]]]:
    fills, diverg = vcs.planejar(item, pessoa, True)
    for c in EXTRAS_PESSOA:
        novo, atual = item["valores"].get(c), pessoa.get(c)
        if novo and vcs.vazio(atual):
            fills[c] = novo
        elif novo and vcs._comparavel(c, atual) != vcs._comparavel(c, novo):
            diverg.append({"campo": c, "valor_nosso": str(atual), "valor_vista": novo})
    return fills, diverg


def _completar(r: _Rodada, vista_codigo: str, cliente_id: str, item: dict[str, Any], *, mudou: set[str], prefixo: str = "") -> None:
    """Fill what is empty; a different value of ours stays and becomes a notice, unless Vista still says what it said last time."""
    pessoa = _pessoa(r, cliente_id)
    if pessoa is None:
        return
    fills, diverg = vcs._sem_os_que_esperam(*_planejar(item, pessoa), r.esperando.get(cliente_id, set()))
    if fills:
        extras = {k: fills[k] for k in fills if k in EXTRAS_PESSOA}
        agora = vs._agora()
        vcs._aplicar(r.client, r.org_id, cliente_id, {**fills, **{f"{c}_origem": vcs.ORIGEM for c in extras}, **{f"{c}_em": agora for c in extras}})
    for d in diverg:
        if f"{prefixo}{d['campo']}" in mudou and r.avisar(vista_codigo, {"tipo": vcs.TIPO_DIVERGENTE, "cliente_id": cliente_id, **d}):
            r.divergencias += 1


def _visto(org_id: UUID, codigo: str, *partes: tuple[str, Mapping[str, Any]]) -> dict[str, str]:
    """`{campo: digest}` of every value Vista gave, in our column names (`conjuge.` for the spouse's)."""
    return {f"{p}{c}": h for p, valores in partes for c, v in valores.items() if (h := digest(org_id, codigo, f"{p}{c}", v))}


def _gravar_visto(r: _Rodada, coluna: str, dono_id: str, codigo: str, cadastro: Mapping[str, str], visto: Mapping[str, str]) -> None:
    """The owner's own record: fill-empty too, and what Vista says today."""
    atual = vs.cadastro_de(r.client, r.org_id, coluna, dono_id) or {}
    patch: dict[str, Any] = {c: v for c, v in cadastro.items() if vcs.vazio(atual.get(c))}
    if "status_vista" in cadastro:
        patch["status_vista"] = cadastro["status_vista"]         # Vista's own label, never ours to keep
    antes = atual.get("vista_visto") or {}
    for c, v in cadastro.items():
        nosso = atual.get(c)
        if (coluna == "cliente_id" and c in vs.CAMPOS_CADASTRO and not vcs.vazio(nosso) and vcs._comparavel(c, nosso) != vcs._comparavel(c, v)
                and antes.get(c) != visto.get(c)
                and r.avisar(codigo, {"tipo": vcs.TIPO_DIVERGENTE, "cliente_id": dono_id, "campo": c, "valor_nosso": str(nosso), "valor_vista": v})):
            r.divergencias += 1
    vs.gravar_cadastro(r.client, r.org_id, coluna=coluna, dono_id=dono_id, por=None, campos={
        **patch, "vista_visto": {**antes, **visto}, "vista_lido_em": vs._agora()})


def _amarrar(r: _Rodada, coluna: str, dono_id: str, codigo: str) -> None:
    """Tie our record to Vista's owner code at once, so an interrupted import finds the same person when it runs again."""
    atual = vs.cadastro_de(r.client, r.org_id, coluna, dono_id)
    if atual is None or not atual.get("vista_codigo"):
        vs.gravar_cadastro(r.client, r.org_id, coluna=coluna, dono_id=dono_id, campos={"vista_codigo": codigo}, por=None)


def _mesmo_nome(r: _Rodada, ids: Iterable[str], nome: str, cpf: Optional[str]) -> Optional[str]:
    """The one person of `ids` with exactly this name and no different CPF."""
    from app.modules.card_hub.compradores_service import chave_nome

    def cabe(p: dict) -> bool:
        deles = vcs._digitos(p.get("cpf"))
        return chave_nome(nome) in {chave_nome(p.get(c)) for c in ("nome", "nome_completo", "nome_oficial") if p.get(c)} and not (
            cpf and deles and deles != vcs._digitos(cpf))

    achados = [i for i, p in vs.pessoas_por_id(r.client, r.org_id, ids).items() if cabe(p)]
    return achados[0] if len(achados) == 1 else None


def _conjuge(r: _Rodada, codigo: str, dono_id: str, item: dict[str, Any], *, mudou: set[str]) -> None:
    nome = item["valores"].get("nome_completo")
    if not nome:
        return
    dono = vs.pessoas_por_id(r.client, r.org_id, [dono_id])[dono_id]
    atual = dono.get("conjuge_cliente_id")
    if atual:
        deles = vs.pessoas_por_id(r.client, r.org_id, [str(atual)]).get(str(atual)) or {}
        if vs.mesmo_primeiro_nome(nome, vs.nome_de(deles)):
            _completar(r, codigo, str(atual), item, mudou=mudou, prefixo="conjuge.")
        elif "conjuge.nome_completo" in mudou and r.avisar(codigo, {"tipo": vcs.TIPO_DIVERGENTE, "cliente_id": dono_id, "campo": "conjuge",
                                                                   "valor_nosso": vs.nome_de(deles), "valor_vista": nome}):
            r.divergencias += 1
        return
    # an earlier run that created the spouse and stopped before the marriage left them tied to the owner: that row is the spouse
    ligados = table_reads.table(r.client, vs.T_CLIENTES).select("id").eq("org_id", str(r.org_id)).eq("vinculado_a_cliente_id", dono_id).limit(50).execute().data or []
    outros = [str(d["cliente_id"]) for d in donos._donos_do_imovel(r.client, r.org_id, r.canonico) if d.get("cliente_id")]
    cid = _mesmo_nome(r, {*(str(x["id"]) for x in ligados), *outros} - {dono_id}, nome, item["cpf"])
    if cid is None:
        achados = [c for c in vs.procurar_pessoa(r.client, r.org_id, nome=nome, telefones=item["telefones"], emails=item["emails"], cpf=item["cpf"])
                   if c != dono_id]
        if len(achados) > 1:
            r.ambiguo(codigo, achados, "conjuge")
            return
        cid = achados[0] if achados else vs.criar_pessoa(r.client, r.org_id, nome=nome, celular=item["valores"].get("celular"), conjuge_de=dono_id)
    try:
        vs.casar(r.client, r.org_id, dono_id, cid, origem=vcs.ORIGEM)
    except ConflictError:                                        # that person is married to somebody else here: a person decides
        r.ambiguo(codigo, [cid], "conjuge")
        return
    _completar(r, codigo, cid, item, mudou=mudou, prefixo="conjuge.")


def _empresa(r: _Rodada, codigo: str, nome: str, documento: str, bruto: Mapping[str, Any]) -> str:
    from app.modules.empresas.dados_service import obter_ou_criar_por_cnpj

    if not cnpj_doc.is_valid(documento):
        return INCOMPLETO                                        # a company cannot be registered without its CNPJ
    firma = str(obter_ou_criar_por_cnpj(r.client, r.org_id, cnpj=documento, razao_social=nome)["id"])
    _amarrar(r, "empresa_id", firma, codigo)
    donos._vincular(r.client, r.org_id, codigo=r.canonico, coluna="empresa_id", valor=firma, origem=donos.ORIGEM_VISTA, reviver=False)
    cad = mapear_cadastro(bruto)
    if (cel := _celular(bruto)):
        cad.setdefault("telefone_principal", cel)
    _gravar_visto(r, "empresa_id", firma, codigo, cad, _visto(r.org_id, codigo, ("", {**cad, "nome_completo": nome, "cnpj": documento})))
    return OK


def _dono(r: _Rodada, bruto: Mapping[str, Any]) -> str:
    codigo, nome = vcs._txt(bruto.get("Codigo")), vcs._txt(bruto.get("Nome"))
    if not codigo or not nome:
        return INCOMPLETO
    documento = vcs._digitos(bruto.get("CPFCNPJ"))
    if len(documento) == 14 or str(bruto.get("TipoPessoa") or "").strip().lower().startswith("j"):
        return _empresa(r, codigo, nome, documento, bruto)
    item, cad = mapear_pessoa(bruto), mapear_cadastro(bruto)
    dele = mapear_pessoa({"Codigo": codigo, **{para: bruto.get(de) for de, para in CONJUGE.items()}})
    conhecido = vs.cadastro_de(r.client, r.org_id, "vista_codigo", codigo)
    cid = str(conhecido["cliente_id"]) if conhecido and conhecido.get("cliente_id") else None
    if cid is None:
        atuais = [str(d["cliente_id"]) for d in donos._donos_do_imovel(r.client, r.org_id, r.canonico) if d.get("cliente_id")]
        cid = _mesmo_nome(r, atuais, nome, item["cpf"])
    if cid is None:
        achados = vs.procurar_pessoa(r.client, r.org_id, nome=nome, telefones=item["telefones"], emails=item["emails"], cpf=item["cpf"])
        if len(achados) > 1:
            r.ambiguo(codigo, achados)
            return AMBIGUO
        cid = achados[0] if achados else vs.criar_pessoa(r.client, r.org_id, nome=nome, celular=item["valores"].get("celular"))
    _amarrar(r, "cliente_id", cid, codigo)
    donos._vincular(r.client, r.org_id, codigo=r.canonico, coluna="cliente_id", valor=cid, origem=donos.ORIGEM_VISTA, reviver=False)
    visto = _visto(r.org_id, codigo, ("", {**cad, **item["valores"]}), ("conjuge.", dele["valores"]))
    antes = (vs.cadastro_de(r.client, r.org_id, "cliente_id", cid) or {}).get("vista_visto") or {}
    mudou = {c for c, h in visto.items() if antes.get(c) != h}
    _completar(r, codigo, cid, item, mudou=mudou)
    _conjuge(r, codigo, cid, dele, mudou=mudou)
    _gravar_visto(r, "cliente_id", cid, codigo, cad, visto)      # last: an interrupted run still sees every value as new
    return OK


def registrar_leitura(client: Any, org_id: UUID, canonico: str, leitura: Leitura) -> dict[str, Any]:
    """Write what `ler_do_vista` answered, on the row `reservar` took. `{status, proprietarios, divergencias, ambiguos}`."""
    if leitura.status != OK:
        _fechar(client, org_id, canonico, leitura.status, erro=leitura.erro)
        return {"status": leitura.status, "proprietarios": 0, "divergencias": 0, "ambiguos": 0}
    try:
        from app.modules.vista_saida.registro import campos_esperando  # a change made here still on its way to Vista is not Vista's to answer

        r = _Rodada(client, org_id, canonico, vcs._avisos_abertos(client, org_id), campos_esperando(client, org_id))
        saidas = [_dono(r, p) for p in leitura.proprietarios]
    except Exception as exc:
        _fechar(client, org_id, canonico, ERRO, erro=type(exc).__name__)
        raise
    status = next((s for s in (AMBIGUO, INCOMPLETO) if s in saidas), OK)
    _fechar(client, org_id, canonico, status, proprietarios=saidas.count(OK))
    return {"status": status, "proprietarios": saidas.count(OK), "divergencias": r.divergencias, "ambiguos": r.ambiguos}


async def importar(client: Any, adapter: Any, org_id: UUID, codigo: str, *, agora: Optional[datetime] = None) -> dict[str, Any]:
    """Bring one imóvel's owners now. `{status: "lendo"}` when another read of it is running."""
    canonico = busca_service.canonical(codigo or "")
    if not await asyncio.to_thread(reservar, client, org_id, canonico, agora or datetime.now(timezone.utc)):
        return {"status": LENDO, "proprietarios": 0, "divergencias": 0, "ambiguos": 0}
    leitura = await ler_do_vista(adapter, canonico)
    return await asyncio.to_thread(registrar_leitura, client, org_id, canonico, leitura)


def pendentes(client: Any, org_id: UUID, codigos: Iterable[str], *, agora: datetime, limite: int) -> list[str]:
    """Of the leads' imóveis, the ones the job should read now (never read first), at most `limite`. Only listings of our catalog."""
    canonicos = sorted({c for x in codigos if x and (c := busca_service.canonical(str(x)))})
    if not canonicos:
        return []
    estados = {r["codigo"]: r for r in table_reads.in_batched_rows(client, vs.T_LEITURA, org_id, "codigo", canonicos, order_col="codigo")}
    devidos = [c for c in canonicos if na_hora(estados.get(c), agora)]
    if not devidos:
        return []
    catalogo = {r["codigo_canonical"] for r in table_reads.in_batched_rows(
        client, busca_service.REGISTRY_TABLE, org_id, "codigo_canonical", devidos, select="codigo_canonical", order_col="codigo_canonical")}
    return sorted((c for c in devidos if c in catalogo), key=lambda c: (c in estados, c))[:limite]


__all__ = ["CAMPOS", "Leitura", "digest", "importar", "ler_do_vista", "mapear_cadastro", "mapear_pessoa", "na_hora", "pendentes", "registrar_leitura", "reservar"]
