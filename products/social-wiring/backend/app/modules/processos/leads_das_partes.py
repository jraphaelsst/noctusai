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
from datetime import date, timedelta
from typing import Any, Iterable, Mapping, Optional, Protocol, Sequence
from uuid import UUID, uuid4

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
#: How far back a consulta attached to nobody is still offered to a linked person.
DIAS_CERTIDOES_SOLTAS = 30


def dobrar(texto: Optional[str]) -> str:
    return re.sub(r"\s+", " ", fold_accents(texto or "").casefold()).strip()


def digitos(texto: Optional[str]) -> str:
    return re.sub(r"\D", "", texto or "")


# --------------------------------------------------------------------------- masks (LGPD: a list never hands out a whole number)


def mascarar_cpf(valor: Optional[str]) -> Optional[str]:
    from app.modules.card_hub.favorecidos_service import mascarar_documento

    return mascarar_documento(valor) if len(digitos(valor)) == 11 else None


def mascarar_documento_qualquer(valor: Optional[str]) -> Optional[str]:
    """A CPF masked as everywhere; a CNPJ (a company's, not personal data) keeps its root and hides the rest."""
    d = digitos(valor)
    if len(d) == 11:
        return mascarar_cpf(d)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/••••-••" if len(d) == 14 else None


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
    lead_id: Optional[str] = None

    def publico(self) -> dict[str, Any]:
        """The masked wire shape of a person (a dropdown option, a linked party)."""
        return {"cliente_id": self.cliente_id, "nome": self.nome, "telefone": mascarar_telefone(self.telefone), "email": mascarar_email(self.email),
                "cpf": mascarar_cpf(self.cpf), "rg": mascarar_rg(self.rg), "lead_status": self.lead_status, "corretor": self.corretor, "lead_em": self.lead_em,
                "lead_id": self.lead_id}


@dataclass(frozen=True)
class DocumentoSW:
    """One file SW holds for a person: an upload on the person (`cliente`, typed by the card) or the file of a certidão the team emitted."""

    origem: str          # cliente | certidao
    id: str
    cliente_id: str
    tipo: str            # the card's document type, or the certidão tipo
    nome: Optional[str] = None
    criado_em: Optional[str] = None


@dataclass(frozen=True)
class ConsultaSolta:
    """A certidão consulta nobody was attached to: the team emitted certidões for a CPF/CNPJ before saying whose they were."""

    id: str
    nome: Optional[str]
    documento: Optional[str]
    tipo_documento: Optional[str]
    criado_em: Optional[str] = None
    total: int = 0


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

    def cadastrar(self, org_id: str, nome: str, contato: Optional[str], codigo_imovel: str, hoje: date) -> PessoaSW:
        """A NEW lead of the org about `codigo_imovel` through SW's own manual-lead entry (its person resolved/created by SW the same way);
        returns that person. Never a second copy of anyone: SW dedupes by contact."""

    def consultas_soltas(self, org_id: str, desde: str) -> list[ConsultaSolta]:
        """Certidão consultas of the org since `desde` attached to NOBODY (no person, no party, no company), not deleted."""

    def vincular_consulta(self, org_id: str, consulta_id: str, cliente_id: str, usuario_id: Optional[str]) -> None:
        """Attach one consulta to a person through SW's own link (the same path as the certidões screen)."""


# --------------------------------------------------------------------------- fake


@dataclass
class FakeLeadsSW:
    """In memory. `gente` is keyed by `(org_id, cliente_id)`; `arquivos` by `(org_id, cliente_id)`; certidões ride on `certidoes_de`."""

    gente: dict[tuple[str, str], PessoaSW] = field(default_factory=dict)
    arquivos: dict[tuple[str, str], list[DocumentoSW]] = field(default_factory=dict)
    certidoes_de: dict[tuple[str, str], list[Any]] = field(default_factory=dict)
    acessos: list[tuple[str, str, str]] = field(default_factory=list)
    soltas: dict[str, list[ConsultaSolta]] = field(default_factory=dict)          # org -> consultas attached to nobody
    vinculadas: list[tuple[str, str, str]] = field(default_factory=list)          # (org, consulta, cliente)
    cadastros: list[tuple[str, str, Optional[str], str]] = field(default_factory=list)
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

    def cadastrar(self, org_id, nome, contato, codigo_imovel, hoje):
        self.cadastros.append((org_id, nome, contato, codigo_imovel))
        mesmo = next((p for (o, _), p in self.gente.items() if o == org_id and contato and digitos(contato) and digitos(p.telefone) == digitos(contato)), None)
        if mesmo is not None:                                       # SW dedupes by contact: the same person, a new lead
            return mesmo
        telefone = contato if contato and "@" not in contato else None
        return self.adicionar(org_id, PessoaSW(str(uuid4()), nome, telefone, contato if contato and "@" in contato else None,
                                               lead_status="novo", lead_em=hoje.isoformat(), lead_id=str(uuid4())))

    def consultas_soltas(self, org_id, desde):
        return [c for c in self.soltas.get(org_id, []) if (c.criado_em or "") >= desde]

    def vincular_consulta(self, org_id, consulta_id, cliente_id, usuario_id):
        self.soltas[org_id] = [c for c in self.soltas.get(org_id, []) if c.id != consulta_id]
        self.vinculadas.append((org_id, consulta_id, cliente_id))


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
                lead_em=lead.get("created_at"), lead_id=str(lead["id"]) if lead.get("id") else None)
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

    def cadastrar(self, org_id, nome, contato, codigo_imovel, hoje):
        from app.modules.leads.schemas import LeadCreate
        from app.modules.leads.services.lead_entrada import criar_lead_manual
        from app.services import table_reads

        row, _ = criar_lead_manual(self.c, UUID(org_id), LeadCreate(data_entrada=hoje, codigo_imovel=codigo_imovel, cliente_nome=nome, contato=contato))
        # `criar_lead_manual` attaches the person synchronously (`attach_lead_now`): read the row back for the person it resolved to
        lido = (table_reads.table(self.c, "leads").select("id,cliente_id").eq("org_id", org_id).eq("id", str(row["id"])).limit(1).execute()).data or []
        cliente_id = (lido[0].get("cliente_id") if lido else None) or row.get("cliente_id")
        if not cliente_id:
            raise LookupError("lead sem pessoa")
        return self.pessoas(org_id, [str(cliente_id)])[str(cliente_id)]

    def consultas_soltas(self, org_id, desde):
        from app.services import table_reads

        linhas = (table_reads.table(self.c, "certidao_consultas").select("id,nome,documento,tipo_documento,created_at,total_certidoes")
                  .eq("org_id", org_id).is_("cliente_id", "null").is_("atendimento_parte_id", "null").is_("empresa_id", "null")
                  .is_("excluida_em", "null").gte("created_at", desde).order("created_at", desc=True).limit(500).execute()).data or []
        return [ConsultaSolta(str(r["id"]), r.get("nome"), r.get("documento"), r.get("tipo_documento"), r.get("created_at"), int(r.get("total_certidoes") or 0))
                for r in linhas]

    def vincular_consulta(self, org_id, consulta_id, cliente_id, usuario_id):
        from app.modules.certidoes.routers.certidoes import vincular_consulta_ao_cliente

        vincular_consulta_ao_cliente(self.c, UUID(org_id), consulta_id, cliente_id)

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
    certidoes: dict[str, Optional[str]] = {}
    for d in documentos:
        if d.origem == "cliente":
            por_tipo = clientes.setdefault(d.cliente_id, {})
            por_tipo[d.tipo] = (*por_tipo.get(d.tipo, ()), d.id)
        else:
            certidoes[d.id] = d.criado_em          # the age of a certidão whose issue date is unknown
    return Arquivos(clientes=clientes, certidoes=frozenset(certidoes), certidoes_em=certidoes)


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


def _validar(modelo: Any, corpo: Mapping[str, Any]) -> Any:
    import json

    from pydantic import ValidationError

    from .errors import lista_422

    try:
        return modelo.model_validate(corpo)
    except ValidationError as exc:
        raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None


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
                    "lead_vinculado_id": v.get("lead_id"), "como": v.get("como"), "em": v.get("em"), "por": (quem.get(v.get("por")) or {}).get("nome")}

        sugestao = gente.get(caso_cliente) if caso_cliente else None
        return {"comprador": [linha(v) for v in vs["comprador"]], "vendedor": [linha(v) for v in vs["vendedor"]],
                "sugestao_comprador": sugestao.publico() if sugestao is not None and not sugestao.unificado_para else None,
                "atendimento_sugerido": self._atendimento_sugerido(caller.org_id, p, sorted(ids)), "versao": p.versao}

    # ------------------------------------------------------------------ the person's atendimentos

    def _atendimentos(self, org_id: str, cliente_ids: Sequence[str]) -> dict[str, list[Any]]:
        """`{cliente_id: [open Atendimento]}` (newest first) of these people: the card_hub side of each person."""
        if self.base.atendimentos is None or not cliente_ids:
            return {}
        out: dict[str, list[Any]] = {}
        for a in self.base.atendimentos.do_lead(org_id, list(cliente_ids), []):
            if a.aberto:
                out.setdefault(str(a.cliente_id), []).append(a)
        return {c: sorted(xs, key=lambda a: a.criado_em or "", reverse=True) for c, xs in out.items()}

    def _atendimento_sugerido(self, org_id: str, p: Any, cliente_ids: Sequence[str]) -> Optional[dict[str, Any]]:
        """While the sale has no atendimento, the ONE open atendimento of its linked people about the sale's property (a suggestion; the team
        links it with `atendimento_vinculado`). None when there are none, or more than one: then the team picks in "Atendimento desta venda"."""
        if p.atendimento or not p.imovel_codigo:
            return None
        do_imovel = {a.id: a for xs in self._atendimentos(org_id, cliente_ids).values() for a in xs if a.e_do_imovel(p.imovel_codigo)}
        if len(do_imovel) != 1:
            return None
        a = next(iter(do_imovel.values()))
        return {"atendimento_id": a.id, "cliente_id": a.cliente_id, "cliente_nome": a.cliente_nome, "imoveis": list(a.imoveis), "criado_em": a.criado_em}

    def buscar(self, caller: Any, pid: str, q: Optional[str]) -> dict[str, Any]:
        """The dropdown: up to `MAX_CANDIDATOS` people of the org matching `q`, each saying on which side of THIS sale they already are."""
        p = self.base._staff(caller, pid)
        termo = (q or "").strip()
        if self.leads is None or len(dobrar(termo)) < MIN_BUSCA:
            return {"candidatos": []}
        ligados = {v["cliente_id"]: lado for lado, vs in vinculados(p).items() for v in vs}
        achados = self.leads.buscar(caller.org_id, termo, MAX_CANDIDATOS)
        # each option says which atendimento(s) the person has, and whether one is about THIS sale's property: two people with the same name
        # are told apart by the negotiation they are in
        atds = self._atendimentos(caller.org_id, [x.cliente_id for x in achados])

        def atendimento(a: Any) -> dict[str, Any]:
            return {"atendimento_id": a.id, "imoveis": list(a.imoveis), "criado_em": a.criado_em, "do_imovel": a.e_do_imovel(p.imovel_codigo)}

        return {"candidatos": [{**x.publico(), "lado_nesta_venda": ligados.get(x.cliente_id),
                                "atendimentos": [atendimento(a) for a in atds.get(x.cliente_id, [])[:3]],
                                "atendimento_do_imovel": sum(1 for a in atds.get(x.cliente_id, []) if a.e_do_imovel(p.imovel_codigo)) > 0}
                               for x in achados]}

    def cadastrar(self, caller: Any, pid: str, corpo: Mapping[str, Any]) -> dict[str, Any]:
        """Nobody found: the person is created IN Social Wiring (a manual lead about the sale's property, SW resolving the person and deduping
        by contact) and handed back to be linked. The Assistant keeps no copy."""
        from .errors import invalid
        from .schemas import CadastroLeadIn

        p = self.base._staff(caller, pid)                     # who may, before what was sent
        body = _validar(CadastroLeadIn, corpo)
        nome = re.sub(r"\s+", " ", body.nome).strip()
        contato = (body.telefone or "").strip() or (body.email or "").strip() or None
        if len(dobrar(nome)) < MIN_BUSCA:
            raise invalid("campo_invalido", chave="nome")
        if contato is None:
            raise invalid("cadastro_sem_contato")
        if not p.imovel_codigo:
            raise invalid("venda_sem_imovel")
        if self.leads is None:
            raise invalid("lead_nao_encontrado")
        try:
            pessoa = self.leads.cadastrar(caller.org_id, nome, contato, p.imovel_codigo, self.base.hoje())
        except LookupError:
            raise invalid("lead_nao_encontrado") from None
        ligados = {v["cliente_id"]: lado for lado, vs in vinculados(p).items() for v in vs}
        return {**pessoa.publico(), "lado_nesta_venda": ligados.get(pessoa.cliente_id)}

    # ------------------------------------------------------------------ certidões emitted before anyone said whose they were

    def _oferta(self, caller: Any, p: Any) -> list[dict[str, Any]]:
        if self.leads is None:
            return []
        lados = {v["cliente_id"]: lado for lado, vs in vinculados(p).items() for v in vs}
        if not lados:
            return []
        gente = self.leads.pessoas(caller.org_id, sorted(lados))
        desde = (self.base.hoje() - timedelta(days=DIAS_CERTIDOES_SOLTAS)).isoformat()
        out: list[dict[str, Any]] = []
        for c in self.leads.consultas_soltas(caller.org_id, desde):
            for pessoa in gente.values():
                motivo = ("documento" if digitos(c.documento) and digitos(c.documento) == digitos(pessoa.cpf)
                          else "nome" if dobrar(c.nome) and dobrar(c.nome) == dobrar(pessoa.nome) else None)
                if motivo:
                    out.append({"consulta_id": c.id, "nome": c.nome, "documento": mascarar_documento_qualquer(c.documento), "tipo_documento": c.tipo_documento,
                                "criado_em": c.criado_em, "certidoes": c.total, "motivo": motivo,
                                "para": {"cliente_id": pessoa.cliente_id, "nome": pessoa.nome, "lado": lados[pessoa.cliente_id]}})
        return out

    def certidoes_soltas(self, caller: Any, pid: str) -> dict[str, Any]:
        """Certidão consultas of the last days attached to nobody whose CPF/CNPJ or name matches a linked person: OFFERED, never attached
        by itself (two people may share a name)."""
        return {"consultas": self._oferta(caller, self.base._staff(caller, pid))}

    def vincular_certidao(self, caller: Any, pid: str, consulta_id: str, corpo: Mapping[str, Any]) -> dict[str, Any]:
        """The team confirms one offer: the consulta is attached to that person through SW's own link; its certidões then count here."""
        from .errors import DomainError
        from .schemas import VincularCertidaoIn

        p = self.base._staff(caller, pid)
        cliente_id = str(_validar(VincularCertidaoIn, corpo).cliente_id)
        if not any(o["consulta_id"] == consulta_id and o["para"]["cliente_id"] == cliente_id for o in self._oferta(caller, p)):
            raise DomainError(404, "certidao_solta_nao_encontrada")
        self.leads.vincular_consulta(caller.org_id, consulta_id, cliente_id, caller.user_id)
        return {"consulta_id": consulta_id, "cliente_id": cliente_id}

    def documentos(self, caller: Any, pid: str) -> dict[str, Any]:
        """The checklist rows the linked people's SW files answer, each with its files (to open from the sale)."""
        from .documentos_card import linhas_das_pessoas

        p = self.base._staff(caller, pid)
        pessoas, docs = leitura_dos_lados(self.leads, caller.org_id, p)
        linhas = linhas_das_pessoas(pessoas, [x for xs in pessoas.values() for x in xs], arquivos_de(docs), hoje=self.base.hoje())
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
    "ConsultaSolta", "DocumentoSW", "FakeLeadsSW", "PartesDaVenda", "LADOS", "LeadsSW", "MAX_CANDIDATOS", "MAX_POR_LADO", "MIN_BUSCA", "ORIGENS", "PessoaDoLead", "PessoaSW",
    "SupabaseLeadsSW", "arquivos_de", "leitura_dos_lados", "mascarar_cpf", "mascarar_email", "mascarar_rg", "mascarar_telefone", "pessoas_dos_lados",
    "resumo_dos_documentos", "vinculados",
]
