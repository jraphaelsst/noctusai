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
ORIGENS = ("cliente", "certidao", "imovel")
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
    #: the person's own record (`clientes.estado_civil`): the qualification asks for a spouse when it calls for one
    estado_civil: Optional[str] = None

    def publico(self) -> dict[str, Any]:
        """The masked wire shape of a person (a dropdown option, a linked party)."""
        return {"cliente_id": self.cliente_id, "nome": self.nome, "telefone": mascarar_telefone(self.telefone), "email": mascarar_email(self.email),
                "cpf": mascarar_cpf(self.cpf), "rg": mascarar_rg(self.rg), "lead_status": self.lead_status, "corretor": self.corretor, "lead_em": self.lead_em,
                "lead_id": self.lead_id, "estado_civil": self.estado_civil}


@dataclass(frozen=True)
class EmpresaSW:
    """One company of the org (`empresas`, its own box: cadastro, sócios, documents). The CNPJ is a company's, not personal data; lists still
    show only its root (the house mask), the full number on the company's own page."""

    empresa_id: str
    cnpj: Optional[str] = None
    razao_social: Optional[str] = None
    nome_fantasia: Optional[str] = None

    def publico(self) -> dict[str, Any]:
        return {"empresa_id": self.empresa_id, "nome": self.razao_social or self.nome_fantasia, "razao_social": self.razao_social,
                "nome_fantasia": self.nome_fantasia, "cnpj": mascarar_documento_qualquer(self.cnpj)}


@dataclass(frozen=True)
class DocumentoSW:
    """One file SW holds in an owner box of this sale: an upload on the person (`cliente`, typed by the card), the file of a certidão the team
    emitted (`certidao`), or a paper of the property (`imovel`: nobody's, `cliente_id` None)."""

    origem: str          # cliente | certidao | imovel
    id: str
    cliente_id: Optional[str]
    tipo: str            # the card's document type, or the certidão tipo
    nome: Optional[str] = None
    criado_em: Optional[str] = None
    imovel_codigo: Optional[str] = None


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
    estado_civil: Optional[str] = None


class LeadsSW(Protocol):
    def buscar(self, org_id: str, termo: str, limite: int) -> list[PessoaSW]:
        """The org's people whose name, phone, e-mail, CPF or RG matches `termo` (case, accents and punctuation ignored), merged ones left out."""

    def pessoas(self, org_id: str, ids: Sequence[str]) -> dict[str, PessoaSW]:
        """`{cliente_id: PessoaSW}` for the ids that are people OF THIS ORG."""

    def certidoes(self, org_id: str, cliente_ids: Sequence[str]) -> dict[str, list[Any]]:
        """`{cliente_id: [Certidao]}`: every certidão result the team emitted for these people (the card generator's own `Certidao`)."""

    def documentos(self, org_id: str, cliente_ids: Sequence[str]) -> list[DocumentoSW]:
        """The files SW holds for exactly these people: their uploads (not deleted) and the stored file of each of their certidões."""

    def documentos_do_imovel(self, org_id: str, codigo: str) -> list[DocumentoSW]:
        """The files of the property's own box that count for a sale (origem `imovel`)."""

    async def acesso(self, org_id: str, documento: DocumentoSW, usuario_id: Optional[str]) -> dict[str, Any]:
        """A short-lived signed URL for one file of `documentos`, the access logged like on SW's own screens."""

    def cadastrar(self, org_id: str, nome: str, contato: Optional[str], codigo_imovel: str, hoje: date) -> PessoaSW:
        """A NEW lead of the org about `codigo_imovel` through SW's own manual-lead entry (its person resolved/created by SW the same way);
        returns that person. Never a second copy of anyone: SW dedupes by contact."""

    def consultas_soltas(self, org_id: str, desde: str) -> list[ConsultaSolta]:
        """Certidão consultas of the org since `desde` attached to NOBODY (no person, no party, no company), not deleted."""

    def vincular_consulta(self, org_id: str, consulta_id: str, cliente_id: str, usuario_id: Optional[str]) -> None:
        """Attach one consulta to a person through SW's own link (the same path as the certidões screen)."""

    def empresas(self, org_id: str, ids: Sequence[str]) -> dict[str, EmpresaSW]:
        """`{empresa_id: EmpresaSW}` for the ids that are companies OF THIS ORG."""

    def buscar_empresas(self, org_id: str, termo: str, limite: int) -> list[EmpresaSW]:
        """The org's companies whose razão social, nome fantasia or CNPJ matches `termo`."""

    def cadastrar_empresa(self, org_id: str, cnpj: str, razao_social: str, usuario_id: Optional[str]) -> EmpresaSW:
        """The company of `cnpj` IN Social Wiring, created when the org has none (SW's one creation path, `empresas.dados_service.
        obter_ou_criar_por_cnpj`): never a second copy of a company."""

    def proprietarios_do_imovel(self, org_id: str, codigo: str) -> list[dict[str, Any]]:
        """The imóvel's registered owners in force (`imovel_proprietarios`, migration 183): `[{tipo: pessoa|empresa, id, origem,
        processo_id}]`, oldest first; empty when the código is not in the org's catalog."""

    def registrar_proprietario(self, org_id: str, codigo: str, tipo: str, id_: str, processo_id: str, usuario_id: Optional[str]) -> Optional[str]:
        """Register a seller of a sale as the imóvel's owner (origem `venda`, migration 436), the row and its `proprietario_vinculado`
        event in one transaction. Idempotent: an owner already in force (any origem) is left as it is and None comes back."""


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
    do_imovel: dict[tuple[str, str], list[DocumentoSW]] = field(default_factory=dict)   # (org, código) -> the property's files
    firmas: dict[tuple[str, str], EmpresaSW] = field(default_factory=dict)        # (org, empresa_id) -> company
    donos: dict[tuple[str, str], list[dict[str, Any]]] = field(default_factory=dict)  # (org, código) -> owner rows (`imovel_proprietarios`)
    eventos_de_dono: list[dict[str, Any]] = field(default_factory=list)            # the `proprietario_vinculado` events written
    falha: Optional[Exception] = None

    def adicionar_dono(self, org_id: str, codigo: str, tipo: str, id_: str, *, origem: str = "manual") -> None:
        self.donos.setdefault((org_id, codigo), []).append({"tipo": tipo, "id": str(id_), "origem": origem, "processo_id": None, "vivo": True})

    def proprietarios_do_imovel(self, org_id, codigo):
        return [{k: v for k, v in d.items() if k != "vivo"} for d in self.donos.get((org_id, codigo), []) if d["vivo"]]

    def registrar_proprietario(self, org_id, codigo, tipo, id_, processo_id, usuario_id):
        linhas = self.donos.setdefault((org_id, codigo), [])
        atual = next((d for d in linhas if d["tipo"] == tipo and d["id"] == str(id_)), None)
        if atual is not None and atual["vivo"]:
            return None
        if atual is None:
            linhas.append({"tipo": tipo, "id": str(id_), "origem": "venda", "processo_id": str(processo_id), "vivo": True})
        else:
            atual.update(origem="venda", processo_id=str(processo_id), vivo=True)
        self.eventos_de_dono.append({"evento": "proprietario_vinculado", "codigo": codigo, "tipo": tipo, "id": str(id_),
                                     "processo_id": str(processo_id), "por": usuario_id})
        return "proprietario_vinculado"

    def adicionar_empresa(self, org_id: str, e: EmpresaSW) -> EmpresaSW:
        self.firmas[(org_id, e.empresa_id)] = e
        return e

    def empresas(self, org_id, ids):
        return {i: e for i in map(str, ids) if (e := self.firmas.get((org_id, i))) is not None}

    def buscar_empresas(self, org_id, termo, limite):
        alvo, nums = dobrar(termo), digitos(termo)
        achadas = [e for (org, _), e in self.firmas.items() if org == org_id
                   and ((alvo and (alvo in dobrar(e.razao_social) or alvo in dobrar(e.nome_fantasia))) or (len(nums) >= 4 and nums in digitos(e.cnpj)))]
        return sorted(achadas, key=lambda e: dobrar(e.razao_social))[:limite]

    def cadastrar_empresa(self, org_id, cnpj, razao_social, usuario_id):
        mesma = next((e for (o, _), e in self.firmas.items() if o == org_id and digitos(e.cnpj) == digitos(cnpj)), None)
        return mesma or self.adicionar_empresa(org_id, EmpresaSW(str(uuid4()), digitos(cnpj), razao_social))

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

    def documentos_do_imovel(self, org_id, codigo):
        return list(self.do_imovel.get((org_id, codigo), []))

    def receber(self, org_id: str, caixa: str, dono: str, id_: str, tipo: str, nome: Optional[str], criado_em: Optional[str]) -> None:
        """A file the checklist filed in an owner box (`caixas.FakeCaixas`): from now on every sale of that owner reads it."""
        if caixa == "pessoa":
            self.arquivos.setdefault((org_id, dono), []).append(DocumentoSW("cliente", id_, dono, tipo, nome, criado_em))
        elif caixa == "imovel":
            self.do_imovel.setdefault((org_id, dono), []).append(DocumentoSW("imovel", id_, None, tipo, nome, criado_em, dono))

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

    COLUNAS = "id,nome,nome_oficial,celular,chave_canonica,chave_tipo,email,cpf,rg,conjuge_cliente_id,estado_civil"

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
                lead_em=lead.get("created_at"), lead_id=str(lead["id"]) if lead.get("id") else None, estado_civil=r.get("estado_civil"))
        return out

    def empresas(self, org_id, ids):
        from app.services import table_reads

        ids = sorted({str(i) for i in ids if i})
        if not ids:
            return {}
        return {str(r["id"]): EmpresaSW(str(r["id"]), r.get("cnpj"), r.get("razao_social"), r.get("nome_fantasia"))
                for r in table_reads.in_batched_rows(self.c, "empresas", UUID(org_id), "id", ids)}

    def buscar_empresas(self, org_id, termo, limite):
        from app.services import table_reads

        texto, nums = (termo or "").strip(), digitos(termo)
        achadas: dict[str, EmpresaSW] = {}
        consultas = []
        if len(nums) >= 4:
            consultas.append(("cnpj", f"%{nums}%"))
        if any(ch.isalpha() for ch in texto):
            padrao = "".join("_" if c in "aeioucn%_\\" else c for c in dobrar(texto))
            consultas += [("razao_social", f"%{padrao}%"), ("nome_fantasia", f"%{padrao}%")]
        for coluna, padrao in consultas:
            for r in (table_reads.table(self.c, "empresas").select("id,cnpj,razao_social,nome_fantasia").eq("org_id", org_id)
                      .ilike(coluna, padrao).order("id").limit(200).execute()).data or []:
                e = EmpresaSW(str(r["id"]), r.get("cnpj"), r.get("razao_social"), r.get("nome_fantasia"))
                if coluna == "cnpj" or dobrar(texto) in dobrar(e.razao_social) or dobrar(texto) in dobrar(e.nome_fantasia):
                    achadas[e.empresa_id] = e
        return sorted(achadas.values(), key=lambda e: dobrar(e.razao_social))[:limite]

    def proprietarios_do_imovel(self, org_id, codigo):
        from app.modules.imovel_hub import proprietarios_service

        return proprietarios_service.donos_para_a_venda(self.c, UUID(org_id), codigo)

    def registrar_proprietario(self, org_id, codigo, tipo, id_, processo_id, usuario_id):
        from app.modules.imovel_hub import proprietarios_service

        return proprietarios_service.vincular_da_venda(self.c, UUID(org_id), codigo=codigo, tipo=tipo, id_=id_, processo_id=processo_id,
                                                       usuario_id=usuario_id)

    def cadastrar_empresa(self, org_id, cnpj, razao_social, usuario_id):
        from app.modules.empresas.dados_service import obter_ou_criar_por_cnpj

        r = obter_ou_criar_por_cnpj(self.c, UUID(org_id), cnpj=cnpj, razao_social=razao_social, confirmado_por=usuario_id)
        return EmpresaSW(str(r["id"]), r.get("cnpj"), r.get("razao_social"), r.get("nome_fantasia"))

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

    def documentos_do_imovel(self, org_id, codigo):
        from .atendimentos import arquivos_do_imovel

        return [DocumentoSW("imovel", str(r["id"]), None, r["tipo_documento"], r.get("nome_original"), r.get("created_at"), str(r["codigo"]))
                for r in arquivos_do_imovel(self.c, UUID(org_id), codigo)]

    def cadastrar(self, org_id, nome, contato, codigo_imovel, hoje):
        from app.modules.leads.schemas import LeadCreate
        from app.modules.leads.services.lead_entrada import criar_lead_manual
        from app.services import table_reads

        row, _ = criar_lead_manual(self.c, UUID(org_id), LeadCreate(data_entrada=hoje, codigo_imovel=codigo_imovel, cliente_nome=nome, contato=contato),
                                   porta="venda")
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
        if documento.origem == "imovel":
            from app.modules.imovel_hub import documentos_service as do_imovel

            return await do_imovel.url_do_documento(self.c, self.storage, UUID(org_id), documento.imovel_codigo, UUID(documento.id), usuario_id=usuario)
        r = await certidoes_svc.mint_resultado_url(self.c, self.storage, UUID(org_id), documento.id, usuario_id=usuario)
        if not r or r.get("error"):
            raise LookupError("certidão sem arquivo")
        return r


# --------------------------------------------------------------------------- the people of a sale


def vinculados(p: Any) -> dict[str, list[dict[str, Any]]]:
    """`{lado: [{cliente_id, como, em, por}]}` in force on the sale (the fold keeps it in `Processo.partes_leads`)."""
    return {lado: list((getattr(p, "partes_leads", None) or {}).get(lado, [])) for lado in LADOS}


def conjuges_da_venda(p: Any) -> dict[str, str]:
    """`{cliente_id: spouse cliente_id}` recorded IN THIS SALE (both directions). The person's global `clientes.conjuge_cliente_id` is never
    read here: a person may be married to X in one sale and to Y in another (owner 2026-12-16)."""
    out: dict[str, str] = {}
    for e in getattr(p, "envolvidos", None) or []:
        if e["papel"] == "conjuge":
            out[e["de_id"]], out[e["id"]] = e["id"], e["de_id"]
    return out


def pessoas_dos_lados(leads: LeadsSW, org_id: str, p: Any) -> dict[str, list[PessoaDoLead]]:
    """The linked people of each side with their certidões, in `documentos_card`'s shape, plus each side's spouses recorded IN THIS SALE under
    `conjuge_<lado>` (their own box: their uploads and certidões are theirs). A person no longer found reads as nobody."""
    por_lado = {lado: [v["cliente_id"] for v in vs] for lado, vs in vinculados(p).items()}
    casais = conjuges_da_venda(p)
    for lado in LADOS:
        por_lado[f"conjuge_{lado}"] = [casais[c] for c in por_lado[lado] if c in casais]
    todos = sorted({c for ids in por_lado.values() for c in ids})
    if not todos:
        return {k: [] for k in por_lado}
    gente, certidoes = leads.pessoas(org_id, todos), leads.certidoes(org_id, todos)
    return {k: [PessoaDoLead(c, gente[c].nome, None, casais.get(c), certidoes.get(c, []), gente[c].estado_civil) for c in ids if c in gente]
            for k, ids in por_lado.items()}


def arquivos_de(documentos: Iterable[DocumentoSW]) -> Any:
    """The `documentos_card.Arquivos` of the sale's owner boxes: uploads by person and type, the certidão results that have a file, the
    property's files by type."""
    from .atendimentos import Arquivos

    clientes: dict[str, dict[str, tuple[str, ...]]] = {}
    certidoes: dict[str, Optional[str]] = {}
    imovel: dict[str, tuple[str, ...]] = {}
    enviados: dict[str, Optional[str]] = {}
    for d in documentos:
        if d.origem != "certidao":
            enviados[d.id] = d.criado_em
        if d.origem == "imovel":
            imovel[d.tipo] = (*imovel.get(d.tipo, ()), d.id)
        elif d.origem == "cliente":
            por_tipo = clientes.setdefault(d.cliente_id, {})
            por_tipo[d.tipo] = (*por_tipo.get(d.tipo, ()), d.id)
        else:
            certidoes[d.id] = d.criado_em          # the age of a certidão whose issue date is unknown
    return Arquivos(clientes=clientes, imovel=imovel, certidoes=frozenset(certidoes), certidoes_em=certidoes, enviados_em=enviados)


def leitura_dos_lados(leads: Optional[LeadsSW], org_id: str, p: Any) -> tuple[dict[str, list[PessoaDoLead]], list[DocumentoSW]]:
    """The linked people and every file SW holds for them and for the sale's property (one read of each)."""
    if leads is None:
        return {lado: [] for lado in LADOS}, []
    pessoas = pessoas_dos_lados(leads, org_id, p)
    ids = [x.cliente_id for xs in pessoas.values() for x in xs]
    return pessoas, [*(leads.documentos(org_id, ids) if ids else []), *(leads.documentos_do_imovel(org_id, p.imovel_codigo) if p.imovel_codigo else [])]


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

    # ------------------------------------------------------------------ everyone of the sale (owner 2026-12-16)

    def envolvidos(self, caller: Any, pid: str) -> dict[str, Any]:
        """The participant tree of the sale (each party with its spouse IN THIS SALE, procuradores, representantes; anuentes / intervenientes
        apart), the qualification warnings once the proposal is accepted (`envolvidos.pendencias_de_qualificacao`: the estado civil first,
        then the missing spouse -- never a block) and, per party with no spouse here, the spouses recorded in OTHER sales of the org: a
        SUGGESTION ("casada com X na venda Z: é o mesmo cônjuge?"), nothing is copied by itself."""
        from . import envolvidos as env

        p = self.base._staff(caller, pid)
        envs = list(p.envolvidos)
        pessoas_ids, empresas_ids = env.ids(envs, "pessoa"), env.ids(envs, "empresa")
        gente = self.leads.pessoas(caller.org_id, pessoas_ids) if self.leads is not None and pessoas_ids else {}
        firmas = self.leads.empresas(caller.org_id, empresas_ids) if self.leads is not None and empresas_ids else {}
        quem = self.base._nomes(caller.org_id, {e["por"] for e in envs if e.get("por")})
        qualificacao = p.estado == "em_andamento"
        sugestoes = self._sugestoes_de_conjuge(caller.org_id, p, envs, gente)
        pendencias = (env.pendencias_de_qualificacao(envs, {c: x.estado_civil for c, x in gente.items()}, {c: x.nome for c, x in gente.items()})
                      if qualificacao else [])
        return {**env.arvore(envs, {c: x.publico() for c, x in gente.items()}, {i: x.publico() for i, x in firmas.items()}, quem),
                "qualificacao": {"aberta": qualificacao, "trilha": env.TRILHA_QUALIFICACAO, "pendencias": pendencias},
                "sugestoes_de_conjuge": sugestoes, "sugestoes_de_vendedor": self._sugestoes_de_vendedor(caller.org_id, p, envs),
                "versao": p.versao}

    def _sugestoes_de_vendedor(self, org_id: str, p: Any, envs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """The imóvel's registered owners (`imovel_proprietarios`) not yet a party of this sale, each with its masked public shape: OFFERED as
        sellers (one click links them, `parte_vinculada_ao_lead` / `participante_vinculado`), never linked by themselves (owner 2026-12-18).
        `conjuge` = the spouse on the owner's own record, named so the team knows who else signs (owner 2026-12-21)."""
        from . import envolvidos as env

        if self.leads is None or not p.imovel_codigo:
            return []
        sugeridos = env.sugestoes_de_vendedor(self.leads.proprietarios_do_imovel(org_id, p.imovel_codigo), envs)
        if not sugeridos:
            return []
        pessoas = self.leads.pessoas(org_id, [s["id"] for s in sugeridos if s["tipo"] == "pessoa"])
        firmas = self.leads.empresas(org_id, [s["id"] for s in sugeridos if s["tipo"] == "empresa"])
        casados = {i: c for i, x in pessoas.items() if (c := x.conjuge_cliente_id)}
        conjuges = self.leads.pessoas(org_id, sorted(set(casados.values()))) if casados else {}
        out: list[dict[str, Any]] = []
        for s in sugeridos:
            achado = pessoas.get(s["id"]) if s["tipo"] == "pessoa" else firmas.get(s["id"])
            if achado is None or getattr(achado, "unificado_para", None):
                continue                                  # a record merged away or gone is never offered (its survivor is its own row)
            conj = conjuges.get(casados.get(s["id"], ""))
            out.append({**achado.publico(), **s, "conjuge": conj.publico() if conj is not None and not conj.unificado_para else None})
        return out

    def _sugestoes_de_conjuge(self, org_id: str, p: Any, envs: list[dict[str, Any]], gente: Mapping[str, PessoaSW]) -> list[dict[str, Any]]:
        from . import envolvidos as env

        repo = getattr(self.base, "repo", None)
        if repo is None or self.leads is None:
            return []
        out: list[dict[str, Any]] = []
        sem_conjuge = [e for e in envs if e["papel"] in LADOS and e["tipo"] == "pessoa" and env.conjuge_de(envs, e["id"]) is None]
        no_cadastro = {e["id"]: c for e in sem_conjuge if (x := gente.get(e["id"])) is not None and (c := x.conjuge_cliente_id)}
        do_cadastro = self.leads.pessoas(org_id, sorted(set(no_cadastro.values()))) if no_cadastro else {}
        for e in sem_conjuge:
            # the spouse on the person's OWN record first (owner 2026-12-21: the seller's spouse comes with the property's owner)
            registrado = do_cadastro.get(no_cadastro.get(e["id"], ""))
            if registrado is not None and not registrado.unificado_para:
                out.append({"cliente_id": e["id"], "nome": gente[e["id"]].nome, "lado": e["papel"], "conjuge": registrado.publico(), "processo_id": None,
                            "regime_de_bens": None, "data_casamento": None})
            outras = [i for i in repo.processos_do_envolvido(org_id, "pessoa", e["id"]) if i != p.id]
            if not outras:
                continue
            streams = {x.id: x.envolvidos for x in self.base.carregar_varios(org_id, outras)}
            vistos = env.conjuges_em_outras_vendas(streams, e["id"], exceto=p.id)
            nomes = self.leads.pessoas(org_id, sorted({v["conjuge_id"] for v in vistos}))
            for v in vistos:
                conj = nomes.get(v["conjuge_id"])
                if conj is None or conj.unificado_para:
                    continue
                if registrado is not None and v["conjuge_id"] == registrado.cliente_id:
                    # the same person said twice: one suggestion, with what the other sale knew (regime, date)
                    out[:] = [s for s in out if not (s["cliente_id"] == e["id"] and s["processo_id"] is None)]
                out.append({"cliente_id": e["id"], "nome": (gente.get(e["id"]).nome if gente.get(e["id"]) else None), "lado": e["papel"],
                            "conjuge": conj.publico(), "processo_id": v["processo_id"], "regime_de_bens": v["regime_de_bens"],
                            "data_casamento": v["data_casamento"]})
        return out

    def buscar_empresas(self, caller: Any, pid: str, q: Optional[str]) -> dict[str, Any]:
        """The company dropdown (razão social, nome fantasia or CNPJ), each saying on which side of THIS sale it already is."""
        from . import envolvidos as env

        p = self.base._staff(caller, pid)
        termo = (q or "").strip()
        if self.leads is None or len(dobrar(termo)) < MIN_BUSCA:
            return {"candidatos": []}
        ligadas = {e["id"]: e["papel"] for e in p.envolvidos if e["tipo"] == "empresa" and e["papel"] in env.LADOS}
        return {"candidatos": [{**x.publico(), "lado_nesta_venda": ligadas.get(x.empresa_id)}
                               for x in self.leads.buscar_empresas(caller.org_id, termo, MAX_CANDIDATOS)]}

    def cadastrar_empresa(self, caller: Any, pid: str, corpo: Mapping[str, Any]) -> dict[str, Any]:
        """No company found: it is created IN Social Wiring by its CNPJ (validated with the seed's own check) and handed back to be linked.
        A CNPJ the org already has returns that company (never a second copy)."""
        from noctusai_lib.integrations.documents.cnpj import is_valid, normalize

        from .errors import invalid
        from .schemas import CadastroEmpresaIn

        self.base._staff(caller, pid)
        body = _validar(CadastroEmpresaIn, corpo)
        cnpj = normalize(body.cnpj)
        if not is_valid(cnpj):
            raise invalid("cnpj_invalido")
        razao = re.sub(r"\s+", " ", body.razao_social).strip()
        if len(dobrar(razao)) < MIN_BUSCA:
            raise invalid("campo_invalido", chave="razao_social")
        if self.leads is None:
            raise invalid("empresa_nao_encontrada")
        return self.leads.cadastrar_empresa(caller.org_id, cnpj, razao, caller.user_id).publico()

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
        """The checklist rows the files of the owner boxes answer (the linked people's and the property's), each with its files (to open from the
        sale), and which of this sale's own uploads still have no owner (`sem_dono`: they count all the same; linking the party files them)."""
        from .caixas import sem_dono
        from .documentos_card import linhas_das_pessoas

        p = self.base._staff(caller, pid)
        pessoas, docs = leitura_dos_lados(self.leads, caller.org_id, p)
        linhas = linhas_das_pessoas(pessoas, [x for xs in pessoas.values() for x in xs], arquivos_de(docs), hoje=self.base.hoje())
        return {"linhas": resumo_dos_documentos(linhas, docs, pessoas),
                "sem_dono": [r["documento_id"] for r in self.base.repo.listar_documentos(caller.org_id, p.id) if sem_dono(r)]}

    def documento(self, caller: Any, pid: str, origem: str, doc: str) -> DocumentoSW:
        """One file of a person of THIS sale (a linked party or the spouse recorded in it) or of its property; anything else is the same 404
        (never says another person's file exists)."""
        from .errors import DomainError

        p = self.base._staff(caller, pid)
        docs = leitura_dos_lados(self.leads, caller.org_id, p)[1] if origem in ORIGENS else []
        achado = next((d for d in docs if d.origem == origem and d.id == doc), None)
        if achado is None:
            raise DomainError(404, "documento_do_lead_nao_encontrado")
        return achado


__all__ = [
    "ConsultaSolta", "DocumentoSW", "EmpresaSW", "conjuges_da_venda", "FakeLeadsSW", "PartesDaVenda", "LADOS", "LeadsSW", "MAX_CANDIDATOS", "MAX_POR_LADO", "MIN_BUSCA", "ORIGENS", "PessoaDoLead", "PessoaSW",
    "SupabaseLeadsSW", "arquivos_de", "leitura_dos_lados", "mascarar_cpf", "mascarar_email", "mascarar_rg", "mascarar_telefone", "pessoas_dos_lados",
    "resumo_dos_documentos", "vinculados",
]
