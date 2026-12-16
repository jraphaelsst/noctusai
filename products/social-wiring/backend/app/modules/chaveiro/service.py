"""Chaveiro rules: who may hold a key, which movement is legal from which custody state, what each event records.

State machine over ``chaves.status`` (every move = ONE intent-named event of the transition log, written with the
status in one transaction, compare-and-set on the status the screen saw):

    no_escritorio --chave_retirada--> retirada --chave_devolvida--> no_escritorio
    no_escritorio|retirada --chave_entregue_ao_proprietario--> com_proprietario
    com_proprietario --chave_recebida_do_proprietario--> no_escritorio
    no_escritorio|retirada|com_proprietario --chave_perdida--> perdida --chave_encontrada--> no_escritorio
    no_escritorio|com_proprietario|perdida --chave_baixada--> baixada          (admin)

A withdrawal and a handover to the owner carry the SIGNED TERMO (``data.termo``: storage path, sha256, signer,
signed-at) and the holder snapshot (``data.portador``: tipo + the id of where the person lives + nome -- never the
CPF: the log is append-only). A holder is always a REFERENCE: a house corretor (``lead_corretores``), a partner
corretor (``chave_corretores_parceiros``, erasable) or an owner / new owner (a SW ``cliente`` -- the people's source
of truth; created through the clientes services when missing, never copied here). A typed CPF that already belongs
to someone is never silently merged: the request is refused with that person so the user confirms who it is. ``data.prazo_devolucao`` is recorded
(NULL today) so a future deadline needs no new event shape.

Pure of HTTP and of storage: the router does the async I/O (PDF bytes -> storage) around these functions.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from noctusai_lib.primitives.exceptions import AppException, ConflictError, NotFoundError, ValidationError_
from noctusai_lib.primitives.identificador import cpf_dv_valido, mask_doc

from app.modules.chaveiro import documentos as docs
from app.modules.chaveiro.repo import ChaveiroRepo
from app.modules.chaveiro.schemas import ChaveCriarBody, ChavePatchBody, ClienteNovo, ParceiroNovo, PortadorRef

#: event type -> (legal from-states, to-state)
MOVIMENTOS: dict[str, tuple[tuple[str, ...], str]] = {
    "chave_retirada": (("no_escritorio",), "retirada"),
    "chave_devolvida": (("retirada",), "no_escritorio"),
    "chave_entregue_ao_proprietario": (("no_escritorio", "retirada"), "com_proprietario"),
    "chave_recebida_do_proprietario": (("com_proprietario",), "no_escritorio"),
    "chave_perdida": (("no_escritorio", "retirada", "com_proprietario"), "perdida"),
    "chave_encontrada": (("perdida",), "no_escritorio"),
    "chave_baixada": (("no_escritorio", "com_proprietario", "perdida"), "baixada"),
}
#: the events that name a holder (the current holder = the latest of these while the key is out)
EVENTOS_COM_PORTADOR = ("chave_retirada", "chave_entregue_ao_proprietario")
STATUS_FORA = {"retirada": "chave_retirada", "com_proprietario": "chave_entregue_ao_proprietario"}

STATUS_ROTULO = {
    "no_escritorio": "No escritório", "retirada": "Retirada", "com_proprietario": "Com o proprietário",
    "perdida": "Perdida", "baixada": "Baixada",
}
EVENTO_ROTULO = {
    "created": "Chave cadastrada", "imported_initial_state": "Chave importada",
    "chave_retirada": "Retirada", "chave_devolvida": "Devolvida ao escritório",
    "chave_entregue_ao_proprietario": "Entregue ao proprietário",
    "chave_recebida_do_proprietario": "Recebida do proprietário", "chave_perdida": "Marcada como perdida",
    "chave_encontrada": "Encontrada", "chave_baixada": "Baixada",
}
_REF_RE = re.compile(r"^\s*CH-?(\d{1,9})\s*$", re.IGNORECASE)
_NUM_RE = re.compile(r"^\s*(\d{1,9})\s*$")


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def normalizar_codigo(codigo: str) -> str:
    return (codigo or "").strip().upper()


def normalizar_referencia(texto: str) -> Optional[str]:
    """'ch-123' / 'CH-000123' / '123' -> 'CH-000123'; anything else -> None."""
    m = _REF_RE.match(texto or "") or _NUM_RE.match(texto or "")
    return docs_referencia(int(m.group(1))) if m else None


def docs_referencia(numero: int) -> str:
    return f"CH-{numero:06d}"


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


def _limpo(texto: Optional[str]) -> Optional[str]:
    if texto is None:
        return None
    t = unicodedata.normalize("NFC", texto).strip()
    return t or None


# ---------------------------------------------------------------- holders ----------------------------------------

@dataclass(frozen=True)
class Portador:
    """A resolved holder: the event snapshot (`evento`) + the private details only the termo PDF prints."""

    tipo: str
    nome: str
    corretor_id: Optional[str] = None
    parceiro_id: Optional[str] = None
    cliente_id: Optional[str] = None
    cpf: Optional[str] = None
    creci: Optional[str] = None

    @property
    def evento(self) -> dict:
        snap: dict[str, Any] = {"tipo": self.tipo, "nome": self.nome}
        for campo in ("corretor_id", "parceiro_id", "cliente_id"):
            if getattr(self, campo):
                snap[campo] = getattr(self, campo)
        return snap


class PessoaJaCadastrada(AppException):
    """409: the typed CPF already belongs to someone. Never merged silently: the screen shows that person
    (``details.pessoa``, CPF masked) and the user picks them (or corrects the CPF)."""

    def __init__(self, mensagem: str, pessoa: dict) -> None:
        super().__init__(code="PESSOA_JA_CADASTRADA", message=mensagem, status_code=409,
                         details={"pessoa": pessoa})


def parceiro_publico(p: dict) -> dict:
    """A partner corretor as lists show it: CPF masked, never the digits (LGPD)."""
    return {"id": p["id"], "nome": p["nome"], "creci": p.get("creci"), "telefone": p.get("telefone"),
            "cpf_mascarado": mask_doc(p.get("cpf"))}


def listar_parceiros(repo: ChaveiroRepo, org_id: str) -> dict:
    return {"parceiros": [parceiro_publico(p) for p in repo.listar_parceiros(org_id)]}


def _nome_cliente(c: dict) -> str:
    return (c.get("nome_oficial") or c.get("nome_completo") or c.get("nome") or "").strip() or "Sem nome"


def _cpf_impresso(valor: Optional[str]) -> Optional[str]:
    """The cliente's stored CPF (any punctuation) -> 11 digits for the termo, only when it is a real CPF."""
    d = _digitos(valor)
    return d if cpf_dv_valido(d) else None


def _nome_digitado(nome: str) -> str:
    limpo = _limpo(nome)
    if not limpo or len(limpo) < 2:
        raise ValidationError_("Informe o nome completo.", field="nome")
    return limpo


def _parceiro(repo: ChaveiroRepo, org_id: str, ref: PortadorRef, actor_id: Optional[str], criar: bool) -> Portador:
    if ref.parceiro_id:
        p = repo.obter_parceiro(org_id, ref.parceiro_id)
        if not p or p.get("anonimizado_em"):
            raise NotFoundError("Corretor parceiro", ref.parceiro_id)
    else:
        novo: ParceiroNovo = ref.novo_parceiro  # type: ignore[assignment]
        cpf = normalizar_cpf(novo.cpf)
        if cpf:
            existente = repo.parceiro_por_cpf(org_id, cpf)
            if existente and not existente.get("anonimizado_em"):
                raise PessoaJaCadastrada(
                    f"Este CPF já é de {existente['nome']}, corretor(a) parceiro(a) já cadastrado(a). "
                    "Confirme se é a mesma pessoa e escolha-a na lista.",
                    {"tipo": "corretor_parceiro", "id": existente["id"], "nome": existente["nome"],
                     "cpf_mascarado": mask_doc(cpf)})
        dados = {"nome": _nome_digitado(novo.nome), "creci": _limpo(novo.creci), "telefone": _limpo(novo.telefone),
                 "cpf": cpf, "criado_por": actor_id}
        p = repo.criar_parceiro(org_id, dados) if criar else {"id": None, **dados}
    return Portador(tipo="corretor_parceiro", nome=p["nome"], parceiro_id=str(p["id"]) if p.get("id") else None,
                    cpf=p.get("cpf"), creci=p.get("creci"))


def _cliente(repo: ChaveiroRepo, org_id: str, ref: PortadorRef, actor_id: Optional[str], criar: bool) -> Portador:
    if ref.cliente_id:
        c = repo.obter_cliente(org_id, ref.cliente_id)
        if not c:
            raise NotFoundError("Cliente", ref.cliente_id)
        return Portador(tipo=ref.tipo, nome=_nome_cliente(c), cliente_id=str(c["id"]), cpf=_cpf_impresso(c.get("cpf")))
    novo: ClienteNovo = ref.novo_cliente  # type: ignore[assignment]
    cpf = normalizar_cpf(novo.cpf)
    if cpf:
        existentes = repo.clientes_por_cpf(org_id, cpf)
        if existentes:
            e = existentes[0]
            raise PessoaJaCadastrada(
                f"Este CPF já é de {_nome_cliente(e)}, já cadastrado(a) nos clientes. "
                "Confirme se é a mesma pessoa e escolha-a.",
                {"tipo": "cliente", "id": str(e["id"]), "nome": _nome_cliente(e), "cpf_mascarado": mask_doc(cpf)})
    nome = _nome_digitado(novo.nome)
    cliente_id = (repo.criar_cliente(org_id, nome=nome, celular=_limpo(novo.celular), cpf=cpf, actor_id=actor_id)
                  if criar else None)
    return Portador(tipo=ref.tipo, nome=nome, cliente_id=cliente_id, cpf=cpf)


def resolver_portador(repo: ChaveiroRepo, org_id: str, ref: PortadorRef, actor_id: Optional[str], *,
                      criar: bool) -> Portador:
    """The holder named by the request. ``criar=False`` (the termo preview) never writes a new person, but refuses a
    CPF that already belongs to someone exactly like the real move does (the user sees it before signing)."""
    if ref.tipo == "corretor":
        c = repo.obter_corretor(org_id, ref.corretor_id or "")
        if not c:
            raise NotFoundError("Corretor", ref.corretor_id)
        if c.get("ativo") is False:
            raise ValidationError_("Este corretor está inativo.", field="corretor_id")
        return Portador(tipo="corretor", nome=c["nome"], corretor_id=str(c["id"]))
    if ref.tipo == "corretor_parceiro":
        return _parceiro(repo, org_id, ref, actor_id, criar)
    return _cliente(repo, org_id, ref, actor_id, criar)


# ---------------------------------------------------------------- keys -------------------------------------------

def _chave_ou_404(repo: ChaveiroRepo, org_id: str, chave_ref: str) -> dict:
    """By id (uuid) or by label reference ('CH-000123' / 'ch-123' / '123'); anything else is simply not a key."""
    chave = None
    if _parece_uuid(chave_ref):
        chave = repo.obter_chave(org_id, chave_ref)
    else:
        ref = normalizar_referencia(chave_ref)
        chave = repo.obter_por_referencia(org_id, ref) if ref else None
    if not chave:
        raise NotFoundError("Chave", chave_ref, feminino=True)
    return chave


def _parece_uuid(s: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", s or ""))


def _publica(chave: dict, ultimo_portador: Optional[dict] = None) -> dict:
    out = {k: chave.get(k) for k in ("id", "referencia", "numero", "codigo_imovel", "tipo", "descricao", "status",
                                     "created_at", "updated_at")}
    out["status_rotulo"] = STATUS_ROTULO.get(chave.get("status"), chave.get("status"))
    out["tipo_rotulo"] = docs.TIPO_CHAVE_ROTULO.get(chave.get("tipo"), "Chave")
    out["portador_atual"] = None
    evento_fora = STATUS_FORA.get(chave.get("status"))
    if evento_fora and ultimo_portador and ultimo_portador.get("event_type") == evento_fora:
        dados = ultimo_portador.get("data") or {}
        out["portador_atual"] = {**(dados.get("portador") or {}), "desde": ultimo_portador.get("occurred_at"),
                                 "prazo_devolucao": dados.get("prazo_devolucao")}
    return out


def _com_portadores(repo: ChaveiroRepo, org_id: str, chaves: list[dict]) -> list[dict]:
    fora = [c["id"] for c in chaves if c.get("status") in STATUS_FORA]
    ultimos = repo.ultimos_eventos(org_id, fora, EVENTOS_COM_PORTADOR) if fora else {}
    return [_publica(c, ultimos.get(str(c["id"]))) for c in chaves]


def listar(repo: ChaveiroRepo, org_id: str, *, status: Optional[str] = None, codigo_imovel: Optional[str] = None,
           q: Optional[str] = None, portador: Optional[str] = None) -> dict:
    """The keys, filtered by status / imóvel / free text (reference or imóvel code) / holder name."""
    codigo = normalizar_codigo(codigo_imovel) if codigo_imovel else None
    chaves = _com_portadores(repo, org_id, repo.listar_chaves(org_id, status=status, codigo_imovel=codigo))
    if q and q.strip():
        ref = normalizar_referencia(q)
        termo = q.strip().upper()
        chaves = [c for c in chaves if (ref and c["referencia"] == ref) or termo in (c["codigo_imovel"] or "").upper()]
    if portador and portador.strip():
        alvo = portador.strip().casefold()
        chaves = [c for c in chaves if c["portador_atual"] and alvo in (c["portador_atual"].get("nome") or "").casefold()]
    contagem: dict[str, int] = {s: 0 for s in STATUS_ROTULO}
    for c in repo.listar_chaves(org_id):
        contagem[c["status"]] = contagem.get(c["status"], 0) + 1
    return {"chaves": chaves, "total": len(chaves), "por_status": contagem}


def criar(repo: ChaveiroRepo, org_id: str, body: ChaveCriarBody, actor_id: Optional[str]) -> dict:
    codigo = normalizar_codigo(body.codigo_imovel)
    if not repo.imovel_existe(org_id, codigo):
        raise NotFoundError("Imóvel", codigo)
    criadas = []
    for _ in range(body.quantidade):
        out = repo.criar_chave(org_id, {"codigo_imovel": codigo, "tipo": body.tipo, "descricao": _limpo(body.descricao),
                                        "status": "no_escritorio", "criada_por": actor_id}, actor_id=actor_id)
        if not out.ok:
            raise ConflictError(f"Não foi possível cadastrar a chave ({out.code}).", resource="chave")
        chave = repo.obter_chave(org_id, out.event["entity_id"])
        criadas.append(_publica(chave))
    return {"chaves": criadas}


def editar(repo: ChaveiroRepo, org_id: str, chave_ref: str, body: ChavePatchBody) -> dict:
    chave = _chave_ou_404(repo, org_id, chave_ref)
    campos = body.model_dump(mode="json", exclude_unset=True)
    if "descricao" in campos:
        campos["descricao"] = _limpo(campos["descricao"])
    if campos:
        chave = repo.atualizar_chave(org_id, chave["id"], campos) or chave
    return obter(repo, org_id, chave["id"])


def _evento_publico(e: dict) -> dict:
    dados = dict(e.get("data") or {})
    termo = dados.get("termo")
    return {
        "id": e["id"], "seq": e.get("seq"), "tipo": e["event_type"],
        "rotulo": EVENTO_ROTULO.get(e["event_type"], e["event_type"]),
        "de": e.get("from_state"), "para": e.get("to_state"), "quando": e.get("occurred_at"),
        "ator_id": e.get("actor_id"), "portador": dados.get("portador"), "observacao": dados.get("observacao"),
        "finalidade": dados.get("finalidade"), "prazo_devolucao": dados.get("prazo_devolucao"),
        "termo": ({"assinado_em": termo.get("assinado_em"), "assinante": termo.get("assinante_nome")} if termo else None),
    }


def obter(repo: ChaveiroRepo, org_id: str, chave_ref: str) -> dict:
    chave = _chave_ou_404(repo, org_id, chave_ref)
    historico = repo.historico(org_id, chave["id"])
    ultimo = next((e for e in reversed(historico) if e["event_type"] in EVENTOS_COM_PORTADOR), None)
    return {"chave": _publica(chave, ultimo), "historico": [_evento_publico(e) for e in reversed(historico)],
            "acoes": acoes_possiveis(chave["status"])}


def acoes_possiveis(status: str) -> list[str]:
    return [tipo for tipo, (de, _para) in MOVIMENTOS.items() if status in de]


def buscar(repo: ChaveiroRepo, org_id: str, termo: str) -> dict:
    """The label scan / the search box: a key reference opens that key; an imóvel code lists its keys."""
    ref = normalizar_referencia(termo)
    if ref:
        chave = repo.obter_por_referencia(org_id, ref)
        if chave:
            return {"tipo": "chave", "referencia": chave["referencia"], "chaves": _com_portadores(repo, org_id, [chave])}
    codigo = normalizar_codigo(termo)
    chaves = _com_portadores(repo, org_id, repo.listar_chaves(org_id, codigo_imovel=codigo)) if codigo else []
    return {"tipo": "imovel" if chaves else "nada", "codigo_imovel": codigo or None, "chaves": chaves}


# ---------------------------------------------------------------- movements ------------------------------------------

def _checar(chave: dict, tipo: str) -> str:
    de, para = MOVIMENTOS[tipo]
    if chave["status"] not in de:
        raise ConflictError(
            f"A chave {chave['referencia']} está '{STATUS_ROTULO.get(chave['status'], chave['status'])}': "
            f"não é possível '{EVENTO_ROTULO[tipo].lower()}' agora.", resource="chave")
    return para


def _transicionar(repo: ChaveiroRepo, org_id: str, chave: dict, tipo: str, dados: dict, actor_id: Optional[str],
                  event_id: Optional[str] = None) -> dict:
    para = _checar(chave, tipo)
    out = repo.transicionar(org_id, chave["id"], de=chave["status"], para=para, tipo=tipo, dados=dados,
                            actor_id=actor_id, event_id=event_id)
    if not out.ok:
        if out.code == "stale_state":
            raise ConflictError("A chave acabou de mudar de situação. Atualize a tela e tente de novo.",
                                resource="chave")
        raise ConflictError(f"Movimento recusado ({out.code}).", resource="chave")
    return obter(repo, org_id, chave["id"])


def movimento_simples(repo: ChaveiroRepo, org_id: str, chave_ref: str, tipo: str, observacao: Optional[str],
                      actor_id: Optional[str]) -> dict:
    """Return / receive back / lost / found / write-off: no termo, just who and when (+ an optional note)."""
    if tipo in ("chave_retirada", "chave_entregue_ao_proprietario"):
        raise ValidationError_("Este movimento exige o termo assinado.")
    chave = _chave_ou_404(repo, org_id, chave_ref)
    dados: dict[str, Any] = {}
    if _limpo(observacao):
        dados["observacao"] = _limpo(observacao)
    if tipo == "chave_devolvida":
        hist = repo.historico(org_id, chave["id"])
        ultimo = next((e for e in reversed(hist) if e["event_type"] == "chave_retirada"), None)
        if ultimo:  # who brought it back = who had it (the clerk is the actor)
            dados["portador"] = (ultimo.get("data") or {}).get("portador")
            dados["retirada_event_id"] = ultimo["id"]
    return _transicionar(repo, org_id, chave, tipo, dados, actor_id)


@dataclass(frozen=True)
class TermoPreparado:
    chave: dict
    tipo: str
    portador: Portador
    dados_termo: docs.DadosTermo


ACAO_EVENTO = {"retirar": "chave_retirada", "entregar_proprietario": "chave_entregue_ao_proprietario"}


def preparar_termo(repo: ChaveiroRepo, org_id: str, chave_ref: str, acao: str, ref: PortadorRef,
                   finalidade: Optional[str], actor_id: Optional[str], *, criar_portador: bool,
                   momento: Optional[datetime] = None) -> TermoPreparado:
    chave = _chave_ou_404(repo, org_id, chave_ref)
    tipo = ACAO_EVENTO[acao]
    _checar(chave, tipo)
    if tipo == "chave_entregue_ao_proprietario" and ref.tipo not in ("proprietario", "novo_proprietario"):
        raise ValidationError_("A chave só é entregue ao proprietário (ou ao novo proprietário).", field="tipo")
    portador = resolver_portador(repo, org_id, ref, actor_id, criar=criar_portador)
    imob = repo.imobiliaria_principal(org_id)
    nome_imob = (imob.get("nome_fantasia") or imob.get("razao_social")) if imob else None
    dados = docs.DadosTermo(
        acao=acao, referencia=chave["referencia"], tipo_chave=chave["tipo"], descricao=chave.get("descricao"),
        codigo_imovel=chave["codigo_imovel"], portador_tipo=portador.tipo, portador_nome=portador.nome,
        portador_cpf=portador.cpf, portador_creci=portador.creci, imobiliaria=nome_imob,
        finalidade=_limpo(finalidade), momento=momento or _agora())
    return TermoPreparado(chave=chave, tipo=tipo, portador=portador, dados_termo=dados)


def previa_termo(prep: TermoPreparado) -> dict:
    return {"titulo": docs.termo_titulo(prep.dados_termo.acao), "paragrafos": docs.termo_paragrafos(prep.dados_termo)}


def termo_storage_key(org_id: str, chave_id: str, event_id: str) -> str:
    return f"chaveiro/{org_id}/{chave_id}/termos/{event_id}.pdf"


def registrar_movimento_assinado(repo: ChaveiroRepo, org_id: str, prep: TermoPreparado, *, event_id: str,
                                 termo_path: str, termo_sha256: str, observacao: Optional[str],
                                 actor_id: Optional[str]) -> dict:
    dados: dict[str, Any] = {
        "portador": prep.portador.evento,
        "termo": {"path": termo_path, "sha256": termo_sha256, "assinado_em": prep.dados_termo.momento.isoformat(),
                  "assinante_nome": prep.portador.nome, "meio": "assinatura_na_tela"},
        "finalidade": prep.dados_termo.finalidade,
    }
    if prep.tipo == "chave_retirada":
        dados["prazo_devolucao"] = None  # no deadline yet (owner 2026-12-16); the shape is ready for one
    if _limpo(observacao):
        dados["observacao"] = _limpo(observacao)
    return _transicionar(repo, org_id, prep.chave, prep.tipo, dados, actor_id, event_id=event_id)


def termo_do_evento(repo: ChaveiroRepo, org_id: str, chave_ref: str, event_id: str) -> dict:
    """The stored termo of one event of this key (path + sha256), or 404."""
    chave = _chave_ou_404(repo, org_id, chave_ref)
    for e in repo.historico(org_id, chave["id"]):
        if e["id"] == event_id and (e.get("data") or {}).get("termo"):
            return {"chave": chave, "termo": e["data"]["termo"]}
    raise NotFoundError("Termo", event_id)


def etiquetas(repo: ChaveiroRepo, org_id: str, *, ids: list[str], codigo_imovel: Optional[str],
              url_base: str) -> list[docs.Etiqueta]:
    if ids:
        chaves = [_chave_ou_404(repo, org_id, i) for i in ids]
    elif codigo_imovel:
        chaves = [c for c in repo.listar_chaves(org_id, codigo_imovel=normalizar_codigo(codigo_imovel))
                  if c["status"] != "baixada"]
    else:
        raise ValidationError_("Escolha as chaves ou o imóvel das etiquetas.")
    if not chaves:
        raise NotFoundError("Chave", codigo_imovel, feminino=True)
    base = url_base.rstrip("/")
    return [docs.Etiqueta(referencia=c["referencia"], codigo_imovel=c["codigo_imovel"], tipo_chave=c["tipo"],
                          url=f"{base}/chaveiro/{c['referencia']}") for c in chaves]
