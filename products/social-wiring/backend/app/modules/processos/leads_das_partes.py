"""The people of a sale, linked to their Social Wiring lead (owner decision 2026-12-16: SW is the source of truth for people).

Each person who buys or sells is ONE `clientes` row of the org (the person every lead row resolves to, the owner of the card's documents and of
the certidões the team emitted). The link is a fact on the sale's stream: `parte_vinculada_ao_lead{lado, cliente_id}` adds a person to a side,
`vinculo_da_parte_corrigido{lado, cliente_id, novo_cliente_id|null}` swaps or removes one. Ids and enums only: the person's data stays in SW and is
read when shown.

This module is where those people are FOUND (one search box: name, phone, e-mail, CPF or RG) and READ (their documents and certidões), behind a
Protocol + Fake + Supabase seam. The real client is the service role, so EVERY read filters by org: a person of another org is "not found".
The lists hand out MASKED contact and document numbers (LGPD): enough for the team to tell two homonyms apart, never the whole number.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Optional, Protocol, Sequence
from uuid import UUID

from noctusai_lib.primitives.accents import fold_accents

logger = logging.getLogger(__name__)

LADOS = ("comprador", "vendedor")
#: People a side may hold (couples, co-owners, heirs): beyond that it is a mistake, not a sale.
MAX_POR_LADO = 10
# NOC-REMEDIATE[processo-partes-lead-obrigatorio]: a negotiation may still open without both sides linked (owner: not now) — 2026-12-16
#: Options the dropdown lists.
MAX_CANDIDATOS = 10
#: The shortest search worth running (a name fragment; numbers have their own floor in `identificadores`).
MIN_BUSCA = 3
ORIGENS = ("cliente", "certidao")


def dobrar(texto: Optional[str]) -> str:
    return re.sub(r"\s+", " ", fold_accents(texto or "").casefold()).strip()


def digitos(texto: Optional[str]) -> str:
    return re.sub(r"\D", "", texto or "")


# --------------------------------------------------------------------------- masks (LGPD: a list never hands out a whole number)


def mascarar_cpf(valor: Optional[str]) -> Optional[str]:
    from app.modules.card_hub.favorecidos_service import mascarar_documento

    return mascarar_documento(valor) if len(digitos(valor)) == 11 else None


def mascarar_rg(valor: Optional[str]) -> Optional[str]:
    limpo = re.sub(r"[^0-9A-Za-z]", "", valor or "").upper()
    return f"•••{limpo[-3:]}" if len(limpo) >= 5 else None


def mascarar_telefone(valor: Optional[str]) -> Optional[str]:
    d = digitos(valor)
    return f"•••• {d[-4:]}" if len(d) >= 8 else None


def mascarar_email(valor: Optional[str]) -> Optional[str]:
    if not valor or "@" not in valor:
        return None
    nome, dominio = valor.strip().split("@", 1)
    return f"{nome[:1]}•••@{dominio}" if nome and dominio else None


# --------------------------------------------------------------------------- the shapes


@dataclass(frozen=True)
class PessoaSW:
    """One person of the org, as the sale needs to SHOW and CHOOSE them. `unificado_para` = merged into another person (never chosen)."""

    cliente_id: str
    nome: Optional[str] = None
    telefone: Optional[str] = None
    email: Optional[str] = None
    cpf: Optional[str] = None
    rg: Optional[str] = None
    conjuge_cliente_id: Optional[str] = None
    unificado_para: Optional[str] = None
    #: the person's most recent lead: its status, its broker's name and when it came in
    lead_status: Optional[str] = None
    corretor: Optional[str] = None
    lead_em: Optional[str] = None

    def publico(self) -> dict[str, Any]:
        """The masked wire shape of a person (a dropdown option, a linked party)."""
        return {"cliente_id": self.cliente_id, "nome": self.nome, "telefone": mascarar_telefone(self.telefone), "email": mascarar_email(self.email),
                "cpf": mascarar_cpf(self.cpf), "rg": mascarar_rg(self.rg), "lead_status": self.lead_status, "corretor": self.corretor, "lead_em": self.lead_em}


@dataclass(frozen=True)
class DocumentoSW:
    """One file SW holds for a person: an upload on the person (`cliente`, typed by the card) or the file of a certidão the team emitted."""

    origem: str          # cliente | certidao
    id: str
    cliente_id: str
    tipo: str            # the card's document type, or the certidão tipo
    nome: Optional[str] = None
    criado_em: Optional[str] = None


@dataclass
class PessoaDoLead:
    """A linked person in the shape `documentos_card` reads (`cliente_id`, `conjuge_cliente_id`, `certidoes`, the names)."""

    cliente_id: str
    nome: Optional[str] = None
    nome_cadastro: Optional[str] = None
    conjuge_cliente_id: Optional[str] = None
    certidoes: list[Any] = field(default_factory=list)


class LeadsSW(Protocol):
    def buscar(self, org_id: str, termo: str, limite: int) -> list[PessoaSW]:
        """The org's people whose name, phone, e-mail, CPF or RG matches `termo` (case, accents and punctuation ignored), merged ones left out."""

    def pessoas(self, org_id: str, ids: Sequence[str]) -> dict[str, PessoaSW]:
        """`{cliente_id: PessoaSW}` for the ids that are people OF THIS ORG."""

    def certidoes(self, org_id: str, cliente_ids: Sequence[str]) -> dict[str, list[Any]]:
        """`{cliente_id: [Certidao]}`: every certidão result the team emitted for these people (the card generator's own `Certidao`)."""

    def documentos(self, org_id: str, cliente_ids: Sequence[str]) -> list[DocumentoSW]:
        """The files SW holds for exactly these people: their uploads (not deleted) and the stored file of each of their certidões."""

    async def acesso(self, org_id: str, documento: DocumentoSW, usuario_id: Optional[str]) -> dict[str, Any]:
        """A short-lived signed URL for one file of `documentos`, the access logged like on SW's own screens."""


# --------------------------------------------------------------------------- fake


@dataclass
class FakeLeadsSW:
    """In memory. `gente` is keyed by `(org_id, cliente_id)`; `arquivos` by `(org_id, cliente_id)`; certidões ride on `certidoes_de`."""

    gente: dict[tuple[str, str], PessoaSW] = field(default_factory=dict)
    arquivos: dict[tuple[str, str], list[DocumentoSW]] = field(default_factory=dict)
    certidoes_de: dict[tuple[str, str], list[Any]] = field(default_factory=dict)
    acessos: list[tuple[str, str, str]] = field(default_factory=list)
    falha: Optional[Exception] = None

    def adicionar(self, org_id: str, p: PessoaSW, *, arquivos: Iterable[DocumentoSW] = (), certidoes: Iterable[Any] = ()) -> PessoaSW:
        self.gente[(org_id, p.cliente_id)] = p
        self.arquivos[(org_id, p.cliente_id)] = list(arquivos)
        self.certidoes_de[(org_id, p.cliente_id)] = list(certidoes)
        return p

    def buscar(self, org_id, termo, limite):
        if self.falha:
            raise self.falha
        alvo, nums = dobrar(termo), digitos(termo)
        achados = []
        for (org, _), p in self.gente.items():
            if org != org_id or p.unificado_para:
                continue
            textos = [dobrar(p.nome), dobrar(p.email)]
            numeros = [digitos(p.telefone), re.sub(r"[^0-9A-Za-z]", "", (p.cpf or "")), re.sub(r"[^0-9A-Za-z]", "", (p.rg or "")).upper()]
            if any(alvo and alvo in t for t in textos) or (len(nums) >= 4 and any(nums in n for n in numeros)):
                achados.append(p)
        return sorted(achados, key=lambda p: dobrar(p.nome))[:limite]

    def pessoas(self, org_id, ids):
        return {i: p for i in map(str, ids) if (p := self.gente.get((org_id, i))) is not None}

    def certidoes(self, org_id, cliente_ids):
        return {c: list(self.certidoes_de.get((org_id, c), [])) for c in cliente_ids if (org_id, c) in self.gente}

    def documentos(self, org_id, cliente_ids):
        return [d for c in cliente_ids for d in self.arquivos.get((org_id, c), [])]

    async def acesso(self, org_id, documento, usuario_id):
        self.acessos.append((org_id, documento.origem, documento.id))
        return {"url": f"https://arquivos.invalid/{documento.origem}/{documento.id}", "expires_at": None}


# --------------------------------------------------------------------------- real


class SupabaseLeadsSW:
    """Over `clientes` (+ `leads` for the lead's status and broker, `cliente_documentos`, the certidões service). `storage` signs the URLs."""

    COLUNAS = "id,nome,nome_oficial,celular,chave_canonica,chave_tipo,email,cpf,rg,conjuge_cliente_id"

    def __init__(self, client: Any, storage: Any = None) -> None:
        self.c, self.storage = client, storage

    def _ids_por_nome(self, org_id: str, alvo: str) -> set[str]:
        """ILIKE knows no accents: a letter that may carry one is matched as "any letter", and the exact folded comparison is done here
        (the same trick as `atendimentos.SupabaseAtendimentos.por_nome`)."""
        from app.services import table_reads

        padrao = "".join("_" if c in "aeioucn%_\\" else c for c in alvo)
        out: set[str] = set()
        for coluna in ("nome", "nome_oficial"):
            linhas = (table_reads.table(self.c, "clientes").select("id,nome,nome_oficial").eq("org_id", org_id).ilike(coluna, f"%{padrao}%")
                      .order("id").limit(500).execute()).data or []
            out |= {str(r["id"]) for r in linhas if alvo in dobrar(r.get("nome")) or alvo in dobrar(r.get("nome_oficial"))}
        return out

    def _ids_por_telefone(self, org_id: str, nums: str) -> set[str]:
        """A phone typed any way ("(11) 98765-4321") against the stored E.164 (`+5511987654321`): the digits, in order, with anything between."""
        from app.services import table_reads

        if len(nums) < 8:
            return set()
        padrao = "%".join(nums[-9:]) if len(nums) >= 9 else "%".join(nums)
        out: set[str] = set()
        for coluna in ("celular", "chave_canonica"):
            linhas = (table_reads.table(self.c, "clientes").select("id").eq("org_id", org_id).ilike(coluna, f"%{padrao}%").limit(200).execute()).data or []
            out |= {str(r["id"]) for r in linhas}
        return out

    def buscar(self, org_id, termo, limite):
        from app.services.clientes_service import _ids_matching_termo

        texto = (termo or "").strip()
        alvo = dobrar(texto)
        if len(alvo) < MIN_BUSCA:
            return []
        # name / celular / e-mail (raw ILIKE) + CPF / RG (the trigger-kept `documentos_chave`): the board's own search, unchanged
        ids = _ids_matching_termo(self.c, UUID(org_id), texto)
        if any(ch.isalpha() for ch in alvo):
            ids |= self._ids_por_nome(org_id, alvo)
        ids |= self._ids_por_telefone(org_id, digitos(texto))
        achados = [p for p in self.pessoas(org_id, sorted(ids)).values() if not p.unificado_para]
        # the most recent lead first: the person being negotiated with now is usually the newest
        return sorted(achados, key=lambda p: (p.lead_em or "", dobrar(p.nome)), reverse=True)[:limite]

    def pessoas(self, org_id, ids):
        from app.services import table_reads

        ids = sorted({str(i) for i in ids if i})
        if not ids:
            return {}
        org = UUID(org_id)
        linhas = table_reads.in_batched_rows(self.c, "clientes", org, "id", ids)
        fusoes = {str(r["cliente_id_absorvido"]): str(r["cliente_id_sobrevivente"])
                  for r in table_reads.in_batched_rows(self.c, "cliente_merges", org, "cliente_id_absorvido", ids)
                  if r.get("cliente_id_sobrevivente") and not r.get("desfeito_em")}
        leads: dict[str, dict[str, Any]] = {}
        for r in table_reads.in_batched_rows(self.c, "leads", org, "cliente_id", ids):
            atual = leads.get(str(r["cliente_id"]))
            if atual is None or str(r.get("created_at") or "") > str(atual.get("created_at") or ""):
                leads[str(r["cliente_id"])] = r
        corretores = {str(r["id"]): r.get("nome")
                      for r in table_reads.in_batched_rows(self.c, "lead_corretores", org, "id", sorted({str(r["corretor_id"]) for r in leads.values() if r.get("corretor_id")}))}
        out: dict[str, PessoaSW] = {}
        for r in linhas:
            i, lead = str(r["id"]), leads.get(str(r["id"])) or {}
            out[i] = PessoaSW(
                cliente_id=i, nome=r.get("nome_oficial") or r.get("nome"),
                telefone=r.get("celular") or (r.get("chave_canonica") if r.get("chave_tipo") == "telefone" else None),
                email=r.get("email") or (r.get("chave_canonica") if r.get("chave_tipo") == "email" else None),
                cpf=r.get("cpf"), rg=r.get("rg"), conjuge_cliente_id=str(r["conjuge_cliente_id"]) if r.get("conjuge_cliente_id") else None,
                unificado_para=fusoes.get(i), lead_status=lead.get("status"), corretor=corretores.get(str(lead.get("corretor_id"))),
                lead_em=lead.get("created_at"))
        return out

    def certidoes(self, org_id, cliente_ids):
        from app.modules.card_hub.contrato_gerador.carregador import _certidao
        from app.modules.certidoes import service as certidoes_svc

        return {c: [_certidao(r) for r in certidoes_svc.certidoes_por_cliente(self.c, UUID(org_id), c)] for c in sorted(set(cliente_ids))}

    def documentos(self, org_id, cliente_ids):
        from app.modules.certidoes import service as certidoes_svc
        from app.modules.certidoes.service import is_storage_key
        from app.services import table_reads

        org, ids = UUID(org_id), sorted({str(c) for c in cliente_ids if c})
        if not ids:
            return []
        out = [DocumentoSW("cliente", str(r["id"]), str(r["cliente_id"]), r["tipo_documento"], r.get("nome_original"), r.get("created_at"))
               for r in table_reads.in_batched_rows(self.c, "cliente_documentos", org, "cliente_id", ids) if not r.get("deleted_at")]
        for c in ids:
            out += [DocumentoSW("certidao", str(r["id"]), c, r["tipo"], r.get("nome_display") or r.get("arquivo_nome"), r.get("created_at"))
                    for r in certidoes_svc.certidoes_por_cliente(self.c, org, c) if is_storage_key(r.get("arquivo_url"))]
        return out

    async def acesso(self, org_id, documento, usuario_id):
        from app.modules.card_hub import documentos_service as do_cliente
        from app.modules.certidoes import service as certidoes_svc

        usuario = UUID(usuario_id) if usuario_id else None
        if documento.origem == "cliente":
            return await do_cliente.get_documento_url(self.c, self.storage, UUID(org_id), UUID(documento.cliente_id), UUID(documento.id), usuario_id=usuario)
        r = await certidoes_svc.mint_resultado_url(self.c, self.storage, UUID(org_id), documento.id, usuario_id=usuario)
        if not r or r.get("error"):
            raise LookupError("certidão sem arquivo")
        return r


# --------------------------------------------------------------------------- the people of a sale


def vinculados(p: Any) -> dict[str, list[dict[str, Any]]]:
    """`{lado: [{cliente_id, como, em, por}]}` in force on the sale (the fold keeps it in `Processo.partes_leads`)."""
    return {lado: list((getattr(p, "partes_leads", None) or {}).get(lado, [])) for lado in LADOS}


def pessoas_dos_lados(leads: LeadsSW, org_id: str, p: Any) -> dict[str, list[PessoaDoLead]]:
    """The linked people of each side with their certidões, in `documentos_card`'s shape. A person no longer found reads as nobody."""
    por_lado = {lado: [v["cliente_id"] for v in vs] for lado, vs in vinculados(p).items()}
    todos = sorted({c for ids in por_lado.values() for c in ids})
    if not todos:
        return {lado: [] for lado in LADOS}
    gente, certidoes = leads.pessoas(org_id, todos), leads.certidoes(org_id, todos)
    return {lado: [PessoaDoLead(c, gente[c].nome, None, gente[c].conjuge_cliente_id, certidoes.get(c, [])) for c in ids if c in gente]
            for lado, ids in por_lado.items()}


def arquivos_de(documentos: Iterable[DocumentoSW]) -> Any:
    """The `documentos_card.Arquivos` of the linked people: uploads by person and type, the certidão results that have a file."""
    from .atendimentos import Arquivos

    clientes: dict[str, dict[str, tuple[str, ...]]] = {}
    certidoes: set[str] = set()
    for d in documentos:
        if d.origem == "cliente":
            por_tipo = clientes.setdefault(d.cliente_id, {})
            por_tipo[d.tipo] = (*por_tipo.get(d.tipo, ()), d.id)
        else:
            certidoes.add(d.id)
    return Arquivos(clientes=clientes, certidoes=frozenset(certidoes))


def leitura_dos_lados(leads: Optional[LeadsSW], org_id: str, p: Any) -> tuple[dict[str, list[PessoaDoLead]], list[DocumentoSW]]:
    """The linked people and every file SW holds for them (one read of each)."""
    if leads is None:
        return {lado: [] for lado in LADOS}, []
    pessoas = pessoas_dos_lados(leads, org_id, p)
    ids = [x.cliente_id for xs in pessoas.values() for x in xs]
    return pessoas, (leads.documentos(org_id, ids) if ids else [])


def resumo_dos_documentos(linhas: Mapping[str, Any], documentos: Sequence[DocumentoSW], pessoas: Mapping[str, list[PessoaDoLead]]) -> list[dict[str, Any]]:
    """The checklist rows the linked people answer, each with the files that answer it (to open from the sale) and the person's name."""
    from .documentos_card import resumo

    por_id = {d.id: d for d in documentos}
    nomes = {x.cliente_id: x.nome for xs in pessoas.values() for x in xs}
    return [{**r, "documentos": [{"origem": d.origem, "documento_id": d.id, "cliente_id": d.cliente_id, "pessoa": nomes.get(d.cliente_id),
                                  "tipo": d.tipo, "nome": d.nome, "criado_em": d.criado_em}
                                 for i in r["documento_ids"] if (d := por_id.get(i)) is not None]}
            for r in resumo(linhas)]


class PartesDaVenda:
    """The reads of the parties' leads, staff only (the links are written as commands of the sale, `service.comando`)."""

    def __init__(self, base: Any) -> None:
        self.base = base

    @property
    def leads(self) -> Optional[LeadsSW]:
        return self.base.leads_sw

    def vinculos(self, caller: Any, pid: str) -> dict[str, Any]:
        """Who each side is, with their SW person masked, and the person the proposal came from when no buyer is linked yet (a suggestion: the
        team confirms it, nothing is linked by itself)."""
        p = self.base._staff(caller, pid)
        vs = vinculados(p)
        ids = {v["cliente_id"] for lado in LADOS for v in vs[lado]}
        caso_cliente = None
        if not vs["comprador"] and p.caso_id:
            caso_cliente = self.base.lead.carregar(p.org_id, p.caso_id).cliente_id
        gente = self.leads.pessoas(caller.org_id, sorted(ids | ({caso_cliente} if caso_cliente else set()))) if self.leads is not None else {}
        quem = self.base._nomes(caller.org_id, {v["por"] for lado in LADOS for v in vs[lado] if v.get("por")})

        def linha(v: dict[str, Any]) -> dict[str, Any]:
            pessoa = gente.get(v["cliente_id"])
            return {**(pessoa.publico() if pessoa else {"cliente_id": v["cliente_id"], "nome": None}), "encontrado": pessoa is not None,
                    "como": v.get("como"), "em": v.get("em"), "por": (quem.get(v.get("por")) or {}).get("nome")}

        sugestao = gente.get(caso_cliente) if caso_cliente else None
        return {"comprador": [linha(v) for v in vs["comprador"]], "vendedor": [linha(v) for v in vs["vendedor"]],
                "sugestao_comprador": sugestao.publico() if sugestao is not None and not sugestao.unificado_para else None,
                "versao": p.versao}

    def buscar(self, caller: Any, pid: str, q: Optional[str]) -> dict[str, Any]:
        """The dropdown: up to `MAX_CANDIDATOS` people of the org matching `q`, each saying on which side of THIS sale they already are."""
        p = self.base._staff(caller, pid)
        termo = (q or "").strip()
        if self.leads is None or len(dobrar(termo)) < MIN_BUSCA:
            return {"candidatos": []}
        ligados = {v["cliente_id"]: lado for lado, vs in vinculados(p).items() for v in vs}
        return {"candidatos": [{**x.publico(), "lado_nesta_venda": ligados.get(x.cliente_id)} for x in self.leads.buscar(caller.org_id, termo, MAX_CANDIDATOS)]}

    def documentos(self, caller: Any, pid: str) -> dict[str, Any]:
        """The checklist rows the linked people's SW files answer, each with its files (to open from the sale)."""
        from .documentos_card import linhas_das_pessoas

        p = self.base._staff(caller, pid)
        pessoas, docs = leitura_dos_lados(self.leads, caller.org_id, p)
        linhas = linhas_das_pessoas(pessoas, [x for xs in pessoas.values() for x in xs], arquivos_de(docs))
        return {"linhas": resumo_dos_documentos(linhas, docs, pessoas)}

    def documento(self, caller: Any, pid: str, origem: str, doc: str) -> DocumentoSW:
        """One file of a person linked to THIS sale; anything else is the same 404 (never says another person's file exists)."""
        from .errors import DomainError

        p = self.base._staff(caller, pid)
        ids = [v["cliente_id"] for vs in vinculados(p).values() for v in vs]
        if origem not in ORIGENS:
            ids = []
        achado = next((d for d in (self.leads.documentos(caller.org_id, ids) if self.leads is not None and ids else [])
                       if d.origem == origem and d.id == doc), None)
        if achado is None:
            raise DomainError(404, "documento_do_lead_nao_encontrado")
        return achado


__all__ = [
    "DocumentoSW", "FakeLeadsSW", "PartesDaVenda", "LADOS", "LeadsSW", "MAX_CANDIDATOS", "MAX_POR_LADO", "MIN_BUSCA", "ORIGENS", "PessoaDoLead", "PessoaSW",
    "SupabaseLeadsSW", "arquivos_de", "leitura_dos_lados", "mascarar_cpf", "mascarar_email", "mascarar_rg", "mascarar_telefone", "pessoas_dos_lados",
    "resumo_dos_documentos", "vinculados",
]
