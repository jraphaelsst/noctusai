"""Extraction of a processo's documents + the team's confirmation of what was read (owner goal 2026-12-11).

Nobody types a party's data: when a document of an extractable category is confirmed, the SAME extractor the card_hub uses reads it
in the background (`card_hub.deps._build_identity_extractor`: the org's vision provider, its key, its `ai_usage` -- the billing path),
and the team only confirms or corrects. Notes: `NOTES-extracao-minuta.md`.

The run goes through the seed document_extraction organ (`noctusai_lib.domain.document_extraction`, KB § PATTERNS/backend/
document-extraction-organ.md) -- no second mechanism: `executar_sob_orcamento` with the product's ONE per-org monthly budget
(`card_hub.extracao.orcamento`; past the limit the owner is notified and the reading goes on; only while the org's spend cannot be
read is the reading `adiada` with `orcamento_esgotado`), and one row per state
transition in the organ's `document_extraction_events` (alvo `processo_documentos`; ids + enums + cost + duration).

Facts (processo_venda stream, ids/enums only -- LGPD):
- `documento_extracao_solicitada{documento_id, extracao_id, parte, categoria, tipo_documento}` -- appended in the confirm request;
- `documento_extracao_concluida{documento_id, extracao_id, modelo, campos: {campo: confianca}, tipo_provavel?}`;
- `documento_extracao_falhou{documento_id, extracao_id, motivo}` (`arquivo_ausente` | `ilegivel` | `erro_do_leitor`);
- `documento_extracao_adiada{documento_id, extracao_id, motivo: orcamento_esgotado}` (no paid read ran: the org's spend could not be read);
- `dados_da_parte_confirmados{parte, confirmacao_id, extracao_id?, campos_confirmados, campos_corrigidos, campos_manuais}`.
The VALUES live in tenant tables (migration 426, tier org): `processo_documento_extracoes` (what was read) and
`processo_dados_confirmados` (what the team vouched for). Both append-only: a correction never overwrites the reading.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from datetime import date, datetime, timezone
from typing import Any, Callable, Optional

from pydantic import ValidationError

from noctusai_lib.domain.document_extraction import (
    Estado,
    EventLog,
    ExtractionEvent,
    OrcamentoExtracao,
    PoliticaVarredura,
    executar_sob_orcamento,
    mesclar_candidatos,
    varrer,
)
from noctusai_lib.domain.document_extraction import (
    Resultado as ResultadoExtracao,  # the organ's outcome enum (`Resultado` here is the command result of `.service`)
)
from noctusai_lib.domain.event_store import ANY_VERSION, NewEvent
from noctusai_lib.integrations.documents.leitura_paga import ERRO_ORCAMENTO_ESGOTADO

from . import schemas
from .domain import Caller, Processo
from .documentos import BUCKET, _uuid
from .errors import DomainError, forbidden, invalid, lista_422
from .service import STREAM, ProcessoServico, Resultado

logger = logging.getLogger(__name__)

#: Checklist category prefix -> the card_hub document type whose extractor reads it. The parte is the category's suffix
#: (`identidade_comprador` -> comprador). Keys are the stable `documentos_etapas.catalogo()` keys (never renamed here).
#: `identidade` is one checklist slot for RG/CPF, CNH or CIN: the declared type stays None so the seed classifies it.
CATEGORIAS_EXTRAIVEIS: dict[str, tuple[str, Optional[str]]] = {
    "identidade": ("rg", None),
    "cpf": ("cpf", "cpf"),
    "certidao_estado_civil": ("certidao_casamento", "certidao_casamento"),
    "comprovante_endereco": ("comprovante_endereco", "comprovante_endereco"),
}
#: Only the address is read off an address proof (the card's own rule: `proveniencia.fontes.TIPOS_ENDERECO`).
SO_ENDERECO = frozenset({"comprovante_endereco"})

CAMPOS_PESSOAIS: tuple[str, ...] = (
    "nome_oficial", "cpf", "rg", "rg_orgao_expedidor", "data_nascimento", "genero", "estado_civil", "regime_bens", "data_casamento",
    "nacionalidade", "profissao", "nome_mae", "nome_pai", "naturalidade",
)
CAMPOS_ENDERECO: tuple[str, ...] = (
    "endereco_logradouro", "endereco_numero", "endereco_complemento", "endereco_bairro", "endereco_cidade", "endereco_uf", "endereco_cep",
)
#: Every field a party's confirmed data may carry: the `clientes` column names the contract generator reads (one vocabulary).
CAMPOS_PARTE: tuple[str, ...] = CAMPOS_PESSOAIS + CAMPOS_ENDERECO

ROTULOS_CAMPOS: dict[str, str] = {
    "nome_oficial": "Nome completo", "cpf": "CPF", "rg": "RG", "rg_orgao_expedidor": "Órgão expedidor do RG",
    "data_nascimento": "Data de nascimento", "genero": "Gênero", "estado_civil": "Estado civil", "regime_bens": "Regime de bens",
    "data_casamento": "Data do casamento", "nacionalidade": "Nacionalidade", "profissao": "Profissão", "nome_mae": "Nome da mãe",
    "nome_pai": "Nome do pai", "naturalidade": "Naturalidade", "endereco_logradouro": "Rua", "endereco_numero": "Número",
    "endereco_complemento": "Complemento", "endereco_bairro": "Bairro", "endereco_cidade": "Cidade", "endereco_uf": "UF",
    "endereco_cep": "CEP",
}

MOTIVOS_FALHA = ("arquivo_ausente", "ilegivel", "erro_do_leitor")
#: The organ's event-log target kind for a processo document (`ExtractionEvent.alvo`).
ALVO = "processo_documentos"

#: (org_id, card document type) -> an extractor (`extract(bytes, *, mimetype, filename, titular, tipo_documento)` -> IdentityFields).
ExtratorFactory = Callable[[str, str], Any]


def extracao_da_categoria(categoria: Optional[str]) -> Optional[tuple[str, str, Optional[str]]]:
    """`(parte, card_tipo, tipo_declarado)` for an extractable checklist category, else None."""
    for prefixo, (tipo, declarado) in CATEGORIAS_EXTRAIVEIS.items():
        for parte in ("comprador", "vendedor"):
            if categoria == f"{prefixo}_{parte}":
                return parte, tipo, declarado
    return None


def _texto(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, date):
        return v.isoformat()
    s = str(v).strip()
    return s or None


def campos_lidos(fields: Any, card_tipo: str) -> dict[str, dict[str, Any]]:
    """IdentityFields -> `{campo: {valor, confianca, rotulo_documento}}` (only fields with a value). Reuses the card's ONE mapping."""
    from app.modules.card_hub.identidade_extracao_service import _valores_lidos

    out: dict[str, dict[str, Any]] = {}
    if card_tipo not in SO_ENDERECO:
        for campo, (valor, confianca, rotulo, pode) in _valores_lidos(fields).items():
            if campo in CAMPOS_PESSOAIS and pode and _texto(valor):
                out[campo] = {"valor": _texto(valor), "confianca": str(confianca or "baixa"), "rotulo_documento": rotulo}
    end = getattr(fields, "endereco", None)
    if end is not None and getattr(end, "confianca", "nenhuma") != "nenhuma":
        for campo in CAMPOS_ENDERECO:
            valor = _texto(getattr(end, campo.removeprefix("endereco_"), None))
            if valor:
                out[campo] = {"valor": valor, "confianca": str(end.confianca), "rotulo_documento": getattr(end, "rotulo", None)}
    return out


def _modelo(fields: Any) -> Optional[str]:
    rot = getattr(fields, "roteamento", None)
    return getattr(rot, "modelo_primario", None) if rot is not None else None


def _custo(fields: Any) -> Optional[float]:
    """USD the read cost, when the extractor reports it (`roteamento.usd_total`)."""
    usd = getattr(getattr(fields, "roteamento", None), "usd_total", None)
    return float(usd) if isinstance(usd, (int, float)) else None


def _motivo(fields: Any) -> str:
    erro = str(getattr(fields, "error", "") or "")
    return "ilegivel" if erro in ("unreadable", "ilegivel", "no_text", "empty") else "erro_do_leitor"


class ExtracaoServico:
    """Extraction on confirm + the team's confirmation. Staff only (same door as the documents)."""

    def __init__(self, base: ProcessoServico, storage: Any, extrator_factory: ExtratorFactory, *,
                 orcamento: Optional[OrcamentoExtracao], eventos: EventLog) -> None:
        self.base, self.storage, self.extrator_factory = base, storage, extrator_factory
        self.orcamento, self.eventos = orcamento, eventos

    def _staff(self, caller: Caller, pid: str) -> Processo:
        if not caller.is_staff:                                           # the same door as the documents and the minuta
            if self.base.carregar(caller.org_id, pid).eh_participante(caller.user_id):
                raise forbidden("papel_insuficiente", exige="staff")
            raise forbidden("sem_acesso")
        return self.base.exige_acesso(caller, pid)

    def _doc(self, caller: Caller, p: Processo, doc: str) -> dict[str, Any]:
        row = self.base.repo.ler_documento(caller.org_id, p.id, doc) if _uuid(doc) else None
        if row is None or row["estado"] == "removido":
            raise DomainError(404, "documento_nao_encontrado", "Documento não encontrado.")
        return row

    # ---------------------------------------------------------------- request (inside the confirm / re-read request)

    def solicitar(self, caller: Caller, pid: str, doc: str, *, nova: bool = False) -> Optional[dict[str, Any]]:
        """Record the request and return the job's arguments, or None (not extractable / already requested by this confirm).
        `nova` = an explicit re-read (a fresh extraction id); otherwise the id is the document's own (a double confirm runs once)."""
        p = self._staff(caller, pid)
        row = self._doc(caller, p, doc)
        if extracao_da_categoria(row.get("categoria")) is None and nova:
            raise DomainError(409, "documento_nao_extraivel", "Este tipo de documento não tem leitura automática.")
        return self._pedir(caller.org_id, p.id, row, extracao_id=str(uuid.uuid4()) if nova else str(uuid.uuid5(uuid.UUID(doc), "extracao")),
                           actor_id=caller.user_id, actor_kind="user")

    def _pedir(self, org: str, pid: str, row: dict[str, Any], *, extracao_id: str, actor_id: Optional[str], actor_kind: str) -> Optional[dict[str, Any]]:
        """`documento_extracao_solicitada` + the job's arguments; None when the category is not read or this id was already asked."""
        alvo = extracao_da_categoria(row.get("categoria"))
        if alvo is None:
            return None
        if row["estado"] != "confirmado":
            raise DomainError(409, "upload_nao_confirmado", "O arquivo ainda não chegou.")
        parte, card_tipo, declarado = alvo
        doc = str(row["documento_id"])
        data = {"documento_id": doc, "extracao_id": extracao_id, "parte": parte, "categoria": row["categoria"], "tipo_documento": card_tipo}
        out = self.base.store.append(org, STREAM, pid, [NewEvent("documento_extracao_solicitada", data,
                                     event_id=str(uuid.uuid5(uuid.UUID(extracao_id), "solicitada")),
                                     metadata={"actor_id": actor_id, "actor_kind": actor_kind, "correlation_id": extracao_id})],
                                     expected_version=ANY_VERSION)
        if out.status == "replayed":
            return None
        if out.status != "ok":
            logger.error("processos: documento_extracao_solicitada refused org=%s status=%s", org, out.status)
            raise DomainError(503, "servico_indisponivel")
        return {"org_id": org, "processo_id": pid, "documento_id": doc, "extracao_id": extracao_id, "parte": parte,
                "categoria": row["categoria"], "card_tipo": card_tipo, "tipo_declarado": declarado, "storage_key": row["storage_key"],
                "mime": row["mime"], "nome": row["nome"], "actor_id": actor_id}

    # ---------------------------------------------------------------- the background job

    def executar(self, job: dict[str, Any]) -> str:
        """Read the document under the org's extraction budget and record the outcome (row + fact + organ transition). Never raises:
        a failure is a recorded `falhou`, a refused paid read a recorded `adiada`, never silence."""
        org, pid, doc, eid = job["org_id"], job["processo_id"], job["documento_id"], job["extracao_id"]
        base_row = {"extracao_id": eid, "processo_id": pid, "documento_id": doc, "parte": job["parte"], "categoria": job["categoria"],
                    "tipo_documento": job["card_tipo"]}
        t0 = time.monotonic()

        async def rodar() -> Any:
            blob = await self.storage.get(bucket=BUCKET, key=job["storage_key"])
            if blob is None:
                return None
            titular = self._titular(org, pid, job["parte"])
            extrator = self.extrator_factory(org, job["card_tipo"])
            return await extrator.extract(blob.data, mimetype=job["mime"], filename=job["nome"], titular=titular,
                                          tipo_documento=job["tipo_declarado"])

        try:
            self._transicao(job, Estado.PENDENTE, Estado.PROCESSANDO, ResultadoExtracao.INICIADA)
            fields = asyncio.run(executar_sob_orcamento(self.orcamento, org, rodar))
        except Exception as exc:  # noqa: BLE001 -- the outcome is recorded as `falhou` + logged loud; the team can ask for a re-read
            logger.error("processos: extraction failed org=%s doc=%s: %s", org, doc, exc, exc_info=True)
            return self._falhou(job, base_row, "erro_do_leitor", t0=t0)
        if fields is None:
            return self._falhou(job, base_row, "arquivo_ausente", t0=t0)
        erro = getattr(fields, "error", None)
        if erro == ERRO_ORCAMENTO_ESGOTADO:
            return self._adiada(job, base_row, t0=t0, custo=_custo(fields))
        if erro:
            return self._falhou(job, base_row, _motivo(fields), modelo=_modelo(fields), t0=t0, custo=_custo(fields))
        campos = campos_lidos(fields, job["card_tipo"])
        modelo = _modelo(fields)
        self.base.repo.gravar_extracao(org, {**base_row, "situacao": "concluida", "campos": campos, "modelo": modelo, "motivo_falha": None})
        data: dict[str, Any] = {"documento_id": doc, "extracao_id": eid, "modelo": modelo,
                                "campos": {c: v["confianca"] for c, v in campos.items()}}
        if getattr(fields, "tipo_provavel", None):
            data["tipo_provavel"] = str(fields.tipo_provavel)
        self._fato(job, "documento_extracao_concluida", data)
        self._transicao(job, Estado.PROCESSANDO, Estado.CONCLUIDA, ResultadoExtracao.OK if campos else ResultadoExtracao.SEM_DADOS, t0=t0,
                        custo=_custo(fields))
        return "concluida"

    def _falhou(self, job: dict[str, Any], base_row: dict[str, Any], motivo: str, *, modelo: Optional[str] = None,
                t0: Optional[float] = None, custo: Optional[float] = None) -> str:
        self.base.repo.gravar_extracao(job["org_id"], {**base_row, "situacao": "falhou", "campos": {}, "modelo": modelo, "motivo_falha": motivo})
        self._fato(job, "documento_extracao_falhou", {"documento_id": job["documento_id"], "extracao_id": job["extracao_id"], "motivo": motivo})
        self._transicao(job, Estado.PROCESSANDO, Estado.FALHOU, ResultadoExtracao.ERRO, motivo=motivo, t0=t0, custo=custo)
        return "falhou"

    def _adiada(self, job: dict[str, Any], base_row: dict[str, Any], *, t0: float, custo: Optional[float]) -> str:
        """The organ refused the paid read (the org's spend could not be read): nothing was read, nothing is lost -- the recovery sweep
        (`varrer_documentos`) reads it again once the spend can be read; the team may also ask for a new read (`POST .../extracao`)."""
        motivo = ERRO_ORCAMENTO_ESGOTADO
        self.base.repo.gravar_extracao(job["org_id"], {**base_row, "situacao": "adiada", "campos": {}, "modelo": None, "motivo_falha": motivo})
        self._fato(job, "documento_extracao_adiada", {"documento_id": job["documento_id"], "extracao_id": job["extracao_id"], "motivo": motivo})
        self._transicao(job, Estado.PROCESSANDO, Estado.PENDENTE, ResultadoExtracao.ORCAMENTO_ESGOTADO, motivo=motivo, t0=t0, custo=custo)
        return "adiada"

    def _transicao(self, job: dict[str, Any], de: Estado, para: Estado, resultado: ResultadoExtracao, *, motivo: Optional[str] = None,
                   t0: Optional[float] = None, custo: Optional[float] = None) -> None:
        """One row in the organ's append-only transition log (ids + enums + cost + duration). The log never raises."""
        self.eventos.registrar(ExtractionEvent(
            org_id=str(job["org_id"]), alvo=ALVO, documento_id=str(job["documento_id"]), tipo_documento=job["card_tipo"],
            de_estado=de, para_estado=para, resultado=resultado, motivo=motivo, custo_usd=custo,
            duracao_ms=int((time.monotonic() - t0) * 1000) if t0 is not None else None,
        ))

    def _fato(self, job: dict[str, Any], tipo: str, data: dict[str, Any]) -> None:
        out = self.base.store.append(job["org_id"], STREAM, job["processo_id"], [NewEvent(tipo, data,
                                     event_id=str(uuid.uuid5(uuid.UUID(job["extracao_id"]), "resultado")),
                                     metadata={"actor_id": job["actor_id"], "actor_kind": "system", "correlation_id": job["extracao_id"]})],
                                     expected_version=ANY_VERSION)
        if out.status not in ("ok", "replayed"):
            logger.error("processos: %s refused org=%s status=%s (the row is recorded)", tipo, job["org_id"], out.status)

    def _titular(self, org: str, pid: str, parte: str) -> Any:
        """The party's already-confirmed name/CPF as a SELECTOR (a certidão names two people); None when nothing is confirmed yet."""
        dados = dados_confirmados(self.base.repo.listar_confirmacoes(org, pid)).get(parte) or {}
        nome, cpf = (dados.get("nome_oficial") or {}).get("valor"), (dados.get("cpf") or {}).get("valor")
        if not (nome or cpf):
            return None
        from noctusai_lib.integrations.documents import TitularEsperado

        return TitularEsperado(nome=nome, cpf=cpf)

    # ---------------------------------------------------------------- reads

    def ler(self, caller: Caller, pid: str, doc: str) -> dict[str, Any]:
        """The latest reading of ONE document, beside what is already confirmed for its party."""
        p = self._staff(caller, pid)
        row = self._doc(caller, p, doc)
        alvo = extracao_da_categoria(row.get("categoria"))
        if alvo is None:
            return {"documento_id": doc, "situacao": "nao_extraivel", "campos": []}
        parte = alvo[0]
        extracoes = self.base.repo.listar_extracoes(caller.org_id, p.id, doc)
        pedidos = [e for e in p.eventos if e.tipo == "documento_extracao_solicitada" and e.data.get("documento_id") == doc]
        ultima = extracoes[-1] if extracoes else None
        em_andamento = bool(pedidos) and (ultima is None or pedidos[-1].data.get("extracao_id") not in {e["extracao_id"] for e in extracoes})
        confirmados = dados_confirmados(self.base.repo.listar_confirmacoes(caller.org_id, p.id)).get(parte) or {}
        campos = []
        lidos = (ultima or {}).get("campos") or {}
        for campo in CAMPOS_PARTE:
            if campo in lidos or campo in confirmados:
                lido, conf = lidos.get(campo) or {}, confirmados.get(campo) or {}
                campos.append({"campo": campo, "rotulo": ROTULOS_CAMPOS[campo], "valor_lido": lido.get("valor"),
                               "confianca": lido.get("confianca"), "valor_confirmado": conf.get("valor"), "origem": conf.get("origem")})
        tipo_provavel = next((e.data.get("tipo_provavel") for e in reversed(p.eventos)
                              if e.tipo == "documento_extracao_concluida" and e.data.get("extracao_id") == (ultima or {}).get("extracao_id")), None)
        return {"documento_id": doc, "parte": parte, "categoria": row["categoria"],
                "situacao": "em_andamento" if em_andamento else ((ultima or {}).get("situacao") or "nao_solicitada"),
                "extracao_id": (ultima or {}).get("extracao_id"), "modelo": (ultima or {}).get("modelo"),
                "motivo_falha": (ultima or {}).get("motivo_falha"), "lida_em": (ultima or {}).get("criada_em"),
                "tipo_provavel": tipo_provavel, "campos": campos}

    def dados_das_partes(self, caller: Caller, pid: str) -> dict[str, Any]:
        p = self._staff(caller, pid)
        dados = dados_confirmados(self.base.repo.listar_confirmacoes(caller.org_id, p.id))
        return {parte: [{"campo": c, "rotulo": ROTULOS_CAMPOS[c], **dados.get(parte, {})[c]} for c in CAMPOS_PARTE if c in dados.get(parte, {})]
                for parte in ("comprador", "vendedor")}

    # ---------------------------------------------------------------- command

    def confirmar(self, caller: Caller, pid: str, parte: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        """The team vouches for a party's fields: kept as read (`extraido`), changed (`corrigido`) or typed with no reading (`manual`).
        A NEW row + a fact naming the fields; the extraction row is never touched."""
        p = self.base.exige_gravavel(self._staff(caller, pid))
        if parte not in ("comprador", "vendedor"):
            raise DomainError(404, "parte_desconhecida", "Parte desconhecida.")
        if (r := self.base._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.DadosParteConfirmadosIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        desconhecidos = sorted(set(body["campos"]) - set(CAMPOS_PARTE))
        if desconhecidos:
            raise invalid("campo_invalido", "Campo que não pertence aos dados da parte.", chave="campos", campos=desconhecidos)
        longos = sorted(c for c, v in body["campos"].items() if v is not None and len(v) > 300)
        if longos:
            raise invalid("campo_invalido", "Valor longo demais para um dado da parte.", chave="campos", campos=longos)
        lidos: dict[str, Any] = {}
        if body.get("extracao_id"):
            ext = next((e for e in self.base.repo.listar_extracoes(caller.org_id, p.id) if e["extracao_id"] == body["extracao_id"]), None)
            if ext is None or ext["parte"] != parte:
                raise DomainError(404, "extracao_nao_encontrada", "Leitura não encontrada.")
            lidos = {c: v.get("valor") for c, v in (ext.get("campos") or {}).items()}
        campos: dict[str, dict[str, Any]] = {}
        for campo, valor in body["campos"].items():
            valor = _texto(valor)
            origem = "manual" if campo not in lidos else ("extraido" if valor == lidos[campo] else "corrigido")
            campos[campo] = {"valor": valor, "origem": origem}
        confirmacao_id = str(uuid.uuid5(uuid.UUID(chave), "dados_parte"))
        self.base.repo.gravar_confirmacao(caller.org_id, {"confirmacao_id": confirmacao_id, "processo_id": p.id, "parte": parte,
                                                          "extracao_id": body.get("extracao_id"), "campos": campos, "confirmado_por": caller.user_id})
        data = {"parte": parte, "confirmacao_id": confirmacao_id, "extracao_id": body.get("extracao_id"),
                "campos_confirmados": sorted(c for c, v in campos.items() if v["origem"] == "extraido"),
                "campos_corrigidos": sorted(c for c, v in campos.items() if v["origem"] == "corrigido"),
                "campos_manuais": sorted(c for c, v in campos.items() if v["origem"] == "manual")}
        out = self.base.store.append(caller.org_id, STREAM, p.id, [NewEvent("dados_da_parte_confirmados", data, event_id=str(uuid.uuid5(uuid.UUID(chave), "confirmados")),
                                     metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})],
                                     expected_version=ANY_VERSION)
        if out.status not in ("ok", "replayed"):
            raise DomainError(503, "servico_indisponivel")
        res = Resultado(200, {"processo_id": p.id, "parte": parte, "confirmacao_id": confirmacao_id,
                              "campos": [{"campo": c, "rotulo": ROTULOS_CAMPOS[c], **v} for c, v in campos.items()]})
        self.base._guardar(caller, chave, h, res)
        return res


def dados_confirmados(confirmacoes: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]:
    """`{parte: {campo: {valor, origem, em, por}}}`: the LATEST confirmation of each field wins (rows in time order); a cleared
    field (valor None) drops out."""
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for c in confirmacoes:
        for campo, v in (c.get("campos") or {}).items():
            if v.get("valor") is None:
                out.setdefault(c["parte"], {}).pop(campo, None)
            else:
                out.setdefault(c["parte"], {})[campo] = {"valor": v["valor"], "origem": v.get("origem"), "em": c.get("confirmado_em"),
                                                         "por": c.get("confirmado_por")}
    return out


# ---------------------------------------------------------------- recovery sweep (the seed organ's `varrer`, target `processo_documentos`)

#: one run looks at this many documents at most (the oldest first)
VARREDURA_LIMITE = 50


def _instante(v: Any) -> Optional[datetime]:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


class AlvoDaVenda:
    """`AlvoVarredura` over the OPEN sales' confirmed documents of an extractable category: never asked (confirmed before reading existed, or
    the confirm's request failed), asked and never answered (the process died mid-read), or answered `falhou` / `adiada`. Attempts =
    `documento_extracao_solicitada` facts of the document (a re-read by the team counts too); past `max_tentativas` the last outcome
    stays on screen and only the team asks again. Idle = the last request (else the confirmation) older than `stale_apos`."""

    def __init__(self, servico: ExtracaoServico, politica: PoliticaVarredura, agora: Optional[datetime] = None) -> None:
        self.s, self.politica = servico, politica
        self.agora = agora or servico.base.clock()

    def candidatos(self, limite: int) -> list[dict[str, Any]]:
        base, corte = self.s.base, self.agora - self.politica.stale_apos
        linhas: list[dict[str, Any]] = []
        for org in base.repo.orgs_com_processos_abertos():
            try:
                abertos, _ = base.repo.listar_indice_abertos(org)
                vendas = base.carregar_varios(org, [r["processo_id"] for r in abertos])
            except Exception:  # noqa: BLE001 -- one org's read never stops the others; the next run tries again
                logger.exception("processos: documents of org %s not looked at by the extraction sweep", org)
                continue
            for p in vendas:
                if not p.existe or p.arquivado or p.terminal:
                    continue
                docs = [d for d in base.repo.listar_documentos(org, p.id) if d["estado"] == "confirmado" and extracao_da_categoria(d.get("categoria"))]
                if not docs:
                    continue
                lidas: dict[str, list[dict[str, Any]]] = {}
                for e in base.repo.listar_extracoes(org, p.id):
                    lidas.setdefault(str(e["documento_id"]), []).append(e)
                for d in docs:
                    if (row := self._candidato(org, p, d, lidas.get(str(d["documento_id"]), []), corte)) is not None:
                        linhas.append(row)
        return mesclar_candidatos([linhas], limite)

    def _candidato(self, org: str, p: Processo, d: dict[str, Any], lidas: list[dict[str, Any]], corte: datetime) -> Optional[dict[str, Any]]:
        doc = str(d["documento_id"])
        pedidos = [e for e in p.eventos if e.tipo == "documento_extracao_solicitada" and e.data.get("documento_id") == doc]
        if len(pedidos) >= self.politica.max_tentativas:
            return None
        respondidas = {str(e["extracao_id"]): e["situacao"] for e in lidas}
        ultima = respondidas.get(str(pedidos[-1].data.get("extracao_id"))) if pedidos else None
        if ultima == "concluida":
            return None
        desde = _instante(pedidos[-1].em) if pedidos else _instante(d.get("confirmado_em") or d.get("criado_em"))
        if desde is None or desde > corte:
            return None
        return {"id": doc, "org_id": org, "processo_id": p.id, "extracao_tentativas": len(pedidos), "ultima": ultima,
                "extracao_em": desde.isoformat(), "documento": d}

    def marcar_esgotado(self, row: dict[str, Any], tentativas: int, limite_tentativas: int) -> None:
        # never reached in practice (`candidatos` leaves an exhausted document out); kept so the organ's contract holds
        logger.warning("processos: document %s exhausted %d/%d extraction attempts (org %s)", row["id"], tentativas, limite_tentativas, row["org_id"])

    async def retomar(self, row: dict[str, Any]) -> Any:
        extracao_id = str(uuid.uuid5(uuid.UUID(row["id"]), f"varredura:{row['extracao_tentativas']}"))
        job = self.s._pedir(row["org_id"], row["processo_id"], row["documento"], extracao_id=extracao_id, actor_id=None, actor_kind="system")
        if job is None:                                             # this attempt was already asked by another run: it is running there
            return "ja_pedida"
        return await asyncio.to_thread(self.s.executar, job)

    def aguardando_orcamento(self, row: dict[str, Any]) -> bool:
        return row.get("ultima") == "adiada"


async def varrer_documentos(servico: ExtracaoServico, *, limite: int = VARREDURA_LIMITE, agora: Optional[datetime] = None) -> dict[str, Any]:
    """One recovery pass over the open sales' documents (the processos scheduler runs it hourly). Never raises on one document."""
    politica = PoliticaVarredura()
    return await varrer(AlvoDaVenda(servico, politica, agora), politica, orcamento=servico.orcamento, limite=limite)
