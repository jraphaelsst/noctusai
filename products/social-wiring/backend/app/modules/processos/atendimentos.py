"""The card_hub side of a sale: which atendimento holds the negotiation, and its contract data (owner decision 2026-12-14).

A `processo_venda` is linked to ONE atendimento by a fact on its own stream (`atendimento_vinculado`, corrected by
`vinculo_do_atendimento_corrigido`); this module is where that atendimento is FOUND and READ. Nothing is copied into the processo: the card's
data is read when the contract is evaluated or generated, through the card's own loader (`contrato_gerador.carregador`).

Protocol + Fake + Real (house shape). The real client is the service role, so EVERY read here filters by org: an atendimento of another org is
"not found", never an error that tells it exists.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Mapping, Optional, Protocol, Sequence
from uuid import UUID

from noctusai_lib.primitives.accents import fold_accents

logger = logging.getLogger(__name__)

#: A merged atendimento points at the one that absorbed it; the chain is followed this far (a longer one is refused as broken).
MAX_FUSOES = 5
#: People a name search looks at (the screen lists far fewer).
MAX_PESSOAS = 500


def _dobrado(texto: Optional[str]) -> str:
    return fold_accents(texto or "").casefold().strip()


def canonico(codigo: Optional[str]) -> Optional[str]:
    """The property code as the catalog spells it (`busca_service.canonical`: trimmed, upper case)."""
    return codigo.strip().upper() if codigo and codigo.strip() else None


@dataclass(frozen=True)
class ContratoDoCard:
    id: str
    titulo: Optional[str] = None
    criado_em: Optional[str] = None


@dataclass(frozen=True)
class Atendimento:
    id: str
    cliente_id: str
    cliente_nome: Optional[str] = None
    #: the property of the negotiation, when the card already says which one is being sold
    imovel_negociado: Optional[str] = None
    #: every property linked to the atendimento, the main one first
    imoveis: tuple[str, ...] = ()
    criado_em: Optional[str] = None
    substituida_por: Optional[str] = None
    arquivado: bool = False
    #: live contracts (not deleted, not cancelled), newest first
    contratos: tuple[ContratoDoCard, ...] = ()
    #: it came from the lead of this sale (its person or its lead row), not only from the property
    pelo_lead: bool = False

    @property
    def aberto(self) -> bool:
        return self.substituida_por is None and not self.arquivado

    def e_do_imovel(self, codigo: Optional[str]) -> bool:
        """It is about this property: the one being negotiated when the card says so, else any property linked to it."""
        alvo = canonico(codigo)
        if alvo is None:
            return False
        if self.imovel_negociado:
            return canonico(self.imovel_negociado) == alvo
        return alvo in {canonico(c) for c in self.imoveis}

    def e_de_outro_imovel(self, codigo: Optional[str]) -> bool:
        """The card negotiates ANOTHER property than the sale's: its contract data is not this sale's."""
        alvo = canonico(codigo)
        return alvo is not None and bool(self.imovel_negociado) and canonico(self.imovel_negociado) != alvo


@dataclass(frozen=True)
class PessoaDoCard:
    """One person who SIGNS on a side of the card's negotiation (the titular buys; `atendimento_partes` with the side's main role). Read to link
    the sale's parties (`vinculo_automatico.partes_do_card`): ids + what a match needs, never stored anywhere."""

    cliente_id: str
    nome: Optional[str] = None
    nome_cadastro: Optional[str] = None
    cpf: Optional[str] = None


#: the role that signs on each side of a card's negotiation (`card_hub.compradores_service.PAPEL_PADRAO_POR_LADO`)
PAPEL_PRINCIPAL = {"comprador": "comprador", "vendedor": "proprietario"}


@dataclass(frozen=True)
class Conferencia:
    """The card's own check before a contract (`service.precondicao_gerar`): readings that contradict each other, and machine readings nobody
    looked at yet. Labels only, never the values."""

    conflitos: tuple[str, ...] = ()
    a_conferir: tuple[str, ...] = ()


@dataclass(frozen=True)
class Arquivos:
    """The files a card holds, ids only. `certidoes` maps a certidão result to its own file (a result typed without a file is not here)."""

    clientes: Mapping[str, Mapping[str, tuple[str, ...]]] = field(default_factory=dict)      # cliente_id -> card type -> document ids
    atendimento: Mapping[str, tuple[str, ...]] = field(default_factory=dict)                 # card type -> document ids
    imovel: Mapping[str, tuple[str, ...]] = field(default_factory=dict)                      # card type -> document ids
    certidoes: frozenset[str] = frozenset()                                                  # certidão result ids that have a file
    #: certidão result id -> when its file entered the system: the age of a certidão whose issue date is unknown (`documentos_etapas.vencimento_certidao`)
    certidoes_em: Mapping[str, Any] = field(default_factory=dict)
    #: file id (`clientes` / `imovel`) -> when it entered the system: a certidão filed as a plain upload ages from there (it has no issue date)
    enviados_em: Mapping[str, Any] = field(default_factory=dict)


class Atendimentos(Protocol):
    def do_lead(self, org_id: str, cliente_ids: Sequence[str], lead_ids: Sequence[str]) -> list[Atendimento]:
        """The atendimentos of the lead's person and of its lead rows; a merged one is answered by the one that absorbed it."""

    def do_imovel(self, org_id: str, codigo: str) -> list[Atendimento]:
        """The atendimentos about this property (linked or negotiated), merged ones left out."""

    def por_nome(self, org_id: str, nome: str) -> list[Atendimento]:
        """The atendimentos of the people whose name contains `nome` (case and accents ignored), merged ones left out."""

    def por_id(self, org_id: str, atendimento_id: str) -> Optional[Atendimento]:
        """One atendimento OF THIS ORG, or None."""

    def dados(self, org_id: str, atendimento: Atendimento, contrato_id: Optional[str], usuario_id: Optional[str]) -> Any:
        """The card's `DadosContrato` of this atendimento (and of this contract, when there is one)."""

    def conferir(self, org_id: str, dados: Any, usuario_id: Optional[str], politica: Any) -> Conferencia:
        """What the card itself would ask before generating from `dados`."""

    def arquivos(self, org_id: str, atendimento: Atendimento, cliente_ids: Sequence[str], codigo: Optional[str], certidao_ids: Sequence[str]) -> Arquivos:
        """The files the card holds for exactly these people, this property and these certidão results. Ids only; nobody else is read."""

    def partes(self, org_id: str, atendimento: Atendimento) -> dict[str, list[PessoaDoCard]]:
        """`{lado: [PessoaDoCard]}`: who signs on each side of this atendimento OF THIS ORG (the titular first on the buyer's side)."""

    def qualificar(self, org_id: str, pessoas: Sequence[str], empresas: Sequence[str], usuario_id: Optional[str]) -> tuple[dict[str, Any], dict[str, Any]]:
        """`({cliente_id: Pessoa}, {empresa_id: ParteJuridica})`: the card generator's reading of these people and companies OF THIS ORG
        (the ones a sale names -- spouse, procurador, representante, company party -- that its card does not hold). Unknown ids are left out
        (the caller stops the contract by name); role and side are the caller's to set."""


def escolher_automatico(candidatos: Iterable[Atendimento], codigo: Optional[str]) -> Optional[Atendimento]:
    """The ONE open atendimento of the lead about the sale's property. None when there is none or more than one: the team then chooses."""
    servem = {a.id: a for a in candidatos if a.aberto and a.e_do_imovel(codigo)}
    return next(iter(servem.values())) if len(servem) == 1 else None


@dataclass
class FakeAtendimentos:
    """In-memory card hub. `linhas` is keyed by `(org_id, atendimento_id)`; `leads` says which lead rows opened each atendimento."""

    linhas: dict[tuple[str, str], Atendimento] = field(default_factory=dict)
    leads: dict[tuple[str, str], tuple[str, ...]] = field(default_factory=dict)
    contratos_dados: dict[tuple[str, Optional[str]], Any] = field(default_factory=dict)
    conferencia: Conferencia = field(default_factory=Conferencia)
    guardados: dict[str, Arquivos] = field(default_factory=dict)          # atendimento id -> every file its card holds, whoever it belongs to
    clientes_lidos: list[tuple[str, ...]] = field(default_factory=list)
    qualificados: dict[str, Any] = field(default_factory=dict)          # cliente_id -> the card loader's `Pessoa`
    empresas: dict[str, Any] = field(default_factory=dict)              # empresa_id -> the card loader's `ParteJuridica`
    falha: Optional[Exception] = None
    lidos: list[tuple[str, Optional[str]]] = field(default_factory=list)
    lados: dict[str, dict[str, list[PessoaDoCard]]] = field(default_factory=dict)   # atendimento id -> who signs on each side

    def adicionar(self, org_id: str, a: Atendimento, *, leads: Sequence[str] = ()) -> Atendimento:
        self.linhas[(org_id, a.id)] = a
        self.leads[(org_id, a.id)] = tuple(leads)
        return a

    def _sobrevivente(self, org_id: str, a: Optional[Atendimento]) -> Optional[Atendimento]:
        for _ in range(MAX_FUSOES):
            if a is None or a.substituida_por is None:
                return a
            a = self.linhas.get((org_id, a.substituida_por))
        return None

    def do_lead(self, org_id, cliente_ids, lead_ids):
        if self.falha:
            raise self.falha
        pessoas, leads, out = set(cliente_ids), set(lead_ids), {}
        for (org, aid), a in self.linhas.items():
            if org == org_id and (a.cliente_id in pessoas or leads & set(self.leads[(org, aid)])):
                if (vivo := self._sobrevivente(org_id, a)) is not None:
                    out[vivo.id] = replace(vivo, pelo_lead=True)
        return list(out.values())

    def do_imovel(self, org_id, codigo):
        return [a for (org, _), a in self.linhas.items() if org == org_id and a.substituida_por is None and a.e_do_imovel(codigo)]

    def por_nome(self, org_id, nome):
        return [a for (org, _), a in self.linhas.items() if org == org_id and a.substituida_por is None and _dobrado(nome) in _dobrado(a.cliente_nome)]

    def por_id(self, org_id, atendimento_id):
        return self.linhas.get((org_id, str(atendimento_id)))

    def dados(self, org_id, atendimento, contrato_id, usuario_id):
        self.lidos.append((atendimento.id, contrato_id))
        return self.contratos_dados[(atendimento.id, contrato_id)]

    def conferir(self, org_id, dados, usuario_id, politica):
        return self.conferencia

    def arquivos(self, org_id, atendimento, cliente_ids, codigo, certidao_ids):
        self.clientes_lidos.append(tuple(cliente_ids))
        if (org_id, atendimento.id) not in self.linhas or atendimento.id not in self.guardados:
            return Arquivos()
        tudo = self.guardados[atendimento.id]
        return replace(tudo, clientes={c: t for c, t in tudo.clientes.items() if c in set(cliente_ids)}, imovel=tudo.imovel if codigo else {},
                       certidoes=tudo.certidoes & set(certidao_ids))

    def partes(self, org_id, atendimento):
        if (org_id, atendimento.id) not in self.linhas:
            return {}
        return {lado: list(xs) for lado, xs in self.lados.get(atendimento.id, {}).items()}

    def qualificar(self, org_id, pessoas, empresas, usuario_id):
        return ({c: self.qualificados[c] for c in pessoas if c in self.qualificados}, {e: self.empresas[e] for e in empresas if e in self.empresas})


class SupabaseAtendimentos:
    def __init__(self, client: Any) -> None:
        self.c = client

    # -- rows

    def _linhas(self, org_id: str, coluna: str, valores: Iterable[str]) -> list[dict[str, Any]]:
        from app.services import table_reads

        ids = sorted({str(v) for v in valores if v})
        return table_reads.in_batched_rows(self.c, "atendimentos", UUID(org_id), coluna, ids) if ids else []

    def _montar(self, org_id: str, linhas: Iterable[dict[str, Any]], *, pelo_lead: bool = False) -> list[Atendimento]:
        """The rows as `Atendimento`s: one batched read per side table, however many rows."""
        from app.modules.imovel_hub.atendimento_imoveis_service import codigos_por_atendimento
        from app.services import table_reads

        por_id = {str(r["id"]): r for r in linhas}
        ids = sorted(por_id)
        if not ids:
            return []
        org = UUID(org_id)
        imoveis = codigos_por_atendimento(self.c, org, ids)
        negociado = {str(r["atendimento_id"]): r.get("imovel_codigo")
                     for r in table_reads.in_batched_rows(self.c, "atendimento_negociacao", org, "atendimento_id", ids, order_col="atendimento_id")}
        pessoas = {str(r["id"]): r.get("nome_oficial") or r.get("nome")
                   for r in table_reads.in_batched_rows(self.c, "clientes", org, "id", sorted({str(r["cliente_id"]) for r in por_id.values() if r.get("cliente_id")}))}
        contratos: dict[str, list[dict[str, Any]]] = {}
        for r in table_reads.in_batched_rows(self.c, "atendimento_contratos", org, "atendimento_id", ids):
            if not r.get("deleted_at") and r.get("status") != "cancelado":
                contratos.setdefault(str(r["atendimento_id"]), []).append(r)
        return [Atendimento(
            id=i, cliente_id=str(r["cliente_id"]) if r.get("cliente_id") else "", cliente_nome=pessoas.get(str(r.get("cliente_id"))),
            imovel_negociado=negociado.get(i) or None, imoveis=tuple(imoveis.get(i, ())), criado_em=r.get("created_at"),
            substituida_por=str(r["substituida_por"]) if r.get("substituida_por") else None, arquivado=bool(r.get("arquivado")),
            contratos=tuple(ContratoDoCard(str(k["id"]), k.get("titulo"), k.get("created_at"))
                            for k in sorted(contratos.get(i, []), key=lambda k: str(k.get("created_at") or ""), reverse=True)),
            pelo_lead=pelo_lead,
        ) for i, r in por_id.items()]

    def _sobreviventes(self, org_id: str, linhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        vivos, pendentes = {}, linhas
        for _ in range(MAX_FUSOES + 1):
            vivos.update({str(r["id"]): r for r in pendentes if not r.get("substituida_por")})
            alvos = {str(r["substituida_por"]) for r in pendentes if r.get("substituida_por")} - set(vivos)
            if not alvos:
                return list(vivos.values())
            pendentes = self._linhas(org_id, "id", alvos)
        logger.error("processos: merged atendimentos chain longer than %d (org %s): %d left out", MAX_FUSOES, org_id, len(pendentes))
        return list(vivos.values())

    # -- the port

    def do_lead(self, org_id, cliente_ids, lead_ids):
        from app.modules.pre_venda.fontes import SupabaseFontes

        pessoas = {str(c) for c in cliente_ids if c}
        fontes = SupabaseFontes(self.c)
        pessoas |= {s for s in (fontes.unificado_para(org_id, c) for c in sorted(pessoas)) if s}      # the person may have been merged into another
        linhas = [*self._linhas(org_id, "cliente_id", pessoas), *self._linhas(org_id, "lead_id", lead_ids)]
        return self._montar(org_id, self._sobreviventes(org_id, linhas), pelo_lead=True)

    def do_imovel(self, org_id, codigo):
        from app.services import table_reads

        alvo, org = canonico(codigo), UUID(org_id)
        if alvo is None:
            return []
        ids = {str(r["atendimento_id"]) for r in table_reads.paged_rows(self.c, "atendimento_imoveis", org, eq_filters={"codigo": alvo})
               if r.get("deleted_at") is None}
        ids |= {str(r["atendimento_id"])
                for r in table_reads.paged_rows(self.c, "atendimento_negociacao", org, eq_filters={"imovel_codigo": alvo},
                                             order_col="atendimento_id", id_key="atendimento_id")}
        vivos = [r for r in self._linhas(org_id, "id", ids) if not r.get("substituida_por")]
        return [a for a in self._montar(org_id, vivos) if a.e_do_imovel(alvo)]

    def por_nome(self, org_id, nome):
        from app.services import table_reads

        alvo = _dobrado(nome)
        if not alvo:
            return []
        # ILIKE knows no accents: a letter that may carry one is matched as "any letter", and the exact comparison is done here
        padrao = "".join("_" if c in "aeioucn%_\\" else c for c in alvo)
        linhas = (table_reads.table(self.c, "clientes").select("id, nome, nome_oficial").eq("org_id", org_id).ilike("nome", f"%{padrao}%")
                  .order("id").limit(MAX_PESSOAS).execute()).data or []
        if len(linhas) == MAX_PESSOAS:
            logger.warning("processos: name search hit the %d people cap (org %s): some were not looked at", MAX_PESSOAS, org_id)
        ids = [str(r["id"]) for r in linhas if alvo in _dobrado(r.get("nome")) or alvo in _dobrado(r.get("nome_oficial"))]
        return self._montar(org_id, [r for r in self._linhas(org_id, "cliente_id", ids) if not r.get("substituida_por")])

    def por_id(self, org_id, atendimento_id):
        achados = self._montar(org_id, self._linhas(org_id, "id", [str(atendimento_id)]))
        return achados[0] if achados else None

    def dados(self, org_id, atendimento, contrato_id, usuario_id):
        from app.modules.card_hub.contrato_gerador.carregador import carregar

        # The card's people carry the spouse of their global record; `qualificacao_minuta` puts the sale's own facts (spouse, procurador,
        # representante, company party) on top and says which spouse still comes from here (owner 2026-12-16: the spouse is per sale).
        dados, lido = carregar(self.c, UUID(org_id), UUID(atendimento.cliente_id), UUID(contrato_id) if contrato_id else None,
                               usuario_id=usuario_id, atendimento_id=UUID(atendimento.id))
        if str(lido) != atendimento.id:                                # the loader validates it; a different deal here would be a silent swap
            raise RuntimeError("card loader answered another atendimento")
        return dados

    def conferir(self, org_id, dados, usuario_id, politica):
        from app.modules.card_hub.contrato_gerador.service import precondicao_gerar
        from app.modules.card_hub.contrato_gerador.validacao_extracao import ExtracaoPendenteValidacao

        def rotulos(itens: Iterable[dict[str, Any]]) -> tuple[str, ...]:
            return tuple(dict.fromkeys(" — ".join(x for x in (i.get("grupo"), i.get("rotulo")) if x) for i in itens))

        try:
            pendentes = precondicao_gerar(self.c, UUID(org_id), dados, usuario_id=usuario_id, politica=politica)
        except ExtracaoPendenteValidacao as exc:
            d = exc.details or {}
            return Conferencia(conflitos=rotulos([*(d.get("conflitos") or []), *(d.get("pendentes") or [])]))
        return Conferencia(a_conferir=rotulos(i for i in pendentes if i.get("secao") != "corroborado"))

    def qualificar(self, org_id, pessoas, empresas, usuario_id):
        from noctusai_lib.primitives.exceptions import NotFoundError

        from app.modules.card_hub.contrato_gerador.carregador import _certidao, _certidoes_da_empresa, _pessoa
        from app.modules.card_hub.contrato_gerador.dados import ParteJuridica
        from app.modules.empresas.dados_service import get_empresa

        org, gente, firmas = UUID(org_id), {}, {}
        for cid in pessoas:
            try:
                gente[cid] = _pessoa(self.c, org, str(cid), "", "", None)     # the card's own reader of a person (org-scoped)
            except NotFoundError:
                logger.warning("processos: a person the sale names is not in the org (org %s)", org_id)
        for eid in empresas:
            r = get_empresa(self.c, org, UUID(str(eid)))
            if r is None:
                logger.warning("processos: a company the sale names is not in the org (org %s)", org_id)
                continue
            firmas[eid] = ParteJuridica(parte_id="", empresa_id=str(eid), lado="", papel="", razao_social=r.get("razao_social") or r.get("nome_fantasia"),
                                        cnpj=r.get("cnpj"), nire=r.get("nire"), situacao_cadastral=r.get("situacao_cadastral"),
                                        certidoes=[_certidao(x) for x in _certidoes_da_empresa(self.c, org, str(eid))])
        return gente, firmas

    def partes(self, org_id, atendimento):
        from app.services import table_reads

        org = UUID(org_id)
        if self.por_id(org_id, atendimento.id) is None:              # of another org (or gone): nobody
            return {}
        linhas = [(r["lado"], str(r["cliente_id"])) for r in table_reads.in_batched_rows(self.c, "atendimento_partes", org, "atendimento_id", [atendimento.id])
                  if r.get("cliente_id") and r.get("papel") == PAPEL_PRINCIPAL.get(r.get("lado"))]
        if atendimento.cliente_id:
            linhas.insert(0, ("comprador", atendimento.cliente_id))
        gente = {str(r["id"]): r for r in table_reads.in_batched_rows(self.c, "clientes", org, "id", sorted({c for _, c in linhas}))}
        out: dict[str, list[PessoaDoCard]] = {}
        for lado, cid in dict.fromkeys(linhas):
            r = gente.get(cid)
            if r is not None:
                out.setdefault(lado, []).append(PessoaDoCard(cid, r.get("nome_oficial"), r.get("nome"), r.get("cpf")))
        return out

    def arquivos(self, org_id, atendimento, cliente_ids, codigo, certidao_ids):
        from app.modules.card_hub.financiamento_service import STORE as DO_ATENDIMENTO
        from app.modules.certidoes.service import is_storage_key
        from app.services import table_reads

        org, clientes = UUID(org_id), {}
        for r in table_reads.in_batched_rows(self.c, "cliente_documentos", org, "cliente_id", sorted(set(cliente_ids))) if cliente_ids else []:
            if not r.get("deleted_at"):
                clientes.setdefault(str(r["cliente_id"]), []).append(r)
        imovel = arquivos_do_imovel(self.c, org, codigo)
        resultados = table_reads.in_batched_rows(self.c, "certidao_resultados", org, "id", sorted(set(certidao_ids))) if certidao_ids else []
        return Arquivos(
            clientes={c: _por_tipo(linhas) for c, linhas in clientes.items()},
            atendimento=_por_tipo(DO_ATENDIMENTO.listar_linhas(self.c, org, atendimento.id)),
            imovel=_por_tipo(imovel),
            certidoes=frozenset(str(r["id"]) for r in resultados if is_storage_key(r.get("arquivo_url"))),    # a link at the issuer is not a file here
            certidoes_em={str(r["id"]): r.get("created_at") for r in resultados},
            enviados_em={str(r["id"]): r.get("created_at") for linhas in (*clientes.values(), imovel) for r in linhas})


def arquivos_do_imovel(client: Any, org: UUID, codigo: Optional[str]) -> list[dict[str, Any]]:
    """The files of the property's box that count for a sale: a closed matrícula, or one only for viewing, is not the certidão the contract is
    made from (the generator's own rule)."""
    from app.modules.card_hub.contrato_gerador.derivacao import TIPO_VISUALIZACAO
    from app.modules.imovel_hub import documentos_service as do_imovel

    return [r for r in (do_imovel._linhas_do_imovel(client, org, codigo) if codigo else [])
            if not (r["tipo_documento"] == "matricula" and (r.get("matricula_encerrada") or r.get("tipo_documento_matricula") == TIPO_VISUALIZACAO))]


def _por_tipo(linhas: Iterable[dict[str, Any]]) -> dict[str, tuple[str, ...]]:
    out: dict[str, tuple[str, ...]] = {}
    for r in linhas:
        out[r["tipo_documento"]] = (*out.get(r["tipo_documento"], ()), str(r["id"]))
    return out


__all__ = ["Arquivos", "Atendimento", "Atendimentos", "Conferencia", "ContratoDoCard", "FakeAtendimentos", "PAPEL_PRINCIPAL", "PessoaDoCard", "SupabaseAtendimentos", "canonico", "escolher_automatico"]
