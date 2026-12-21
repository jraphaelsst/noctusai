"""Documents of a processo (SPEC D14/D26, contract 5.9): metadata row + bytes in the EXISTING private bucket + the fact `documento_anexado`.

Flow (the storage Protocol has no signed-upload verb, so the bytes pass through SW; the BFF streams them server to server):
`POST /documentos/uploads` (metadata, pending row) -> `PUT /documentos/{id}/conteudo` (bytes into the private bucket, size checked) ->
`POST /documentos/{id}/confirmar` (object verified, event appended once). `POST /documentos/{id}/acesso` issues a SHORT (<= 60 s)
signed URL after the role+participation check and logs EVERY issuance. Staff only (dono/admin); a corretor never touches documents.
The event carries ids/enums only: no file name, no free text.

WHERE THE FILE LIVES (owner 2026-12-18, `caixas`): confirming it files it in its owner's box -- the person's papers and certidões on the person,
the property's on the imóvel, a company's on the empresa -- by reference, the row here staying as the receipt; only what is born of the deal
(sinal, ITBI, contrato) stays on the sale. No owner known yet = nothing refused: it stays here, marked `sem_dono`, and is filed by itself when the
party is linked (`ProcessoServico.guardar_nas_caixas`).

A checklist document (`categoria` set) records WHO SHOULD HAVE COLLECTED it and, optionally, who handed it over and how -- the lead's
vocabulary and rule (`app.modules.documentos_coleta`), so the lead and the sale read the same way. The screen pre-fills the processo's broker
(`GET /documentos/coleta`: the roster broker whose login is the case's corretor).
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from pydantic import ValidationError

from noctusai_lib.domain.event_store import ANY_VERSION, NewEvent
from noctusai_lib.domain.real_estate import processo_venda as pack

from app.modules import documentos_coleta as coleta

from . import documentos_etapas, schemas
from .caixas import sem_dono
from .domain import Caller
from .errors import DomainError, forbidden, invalid, lista_422
from .service import ProcessoServico, Resultado, STREAM
import json

logger = logging.getLogger(__name__)

BUCKET = "social-wiring-documentos"          # existing private bucket (migration 057); key = {org}/processos/{processo}/{documento}
MAX_BYTES = 50 * 1024 * 1024
#: What a sale folder holds: PDF, photos/scans and Word files. Anything else (an executable, a script, an archive) is refused at the metadata step.
MIMES_ACEITOS = frozenset({"application/pdf", "image/jpeg", "image/png", "image/webp", "image/heic", "application/msword",
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document"})
URL_TTL_S = 60


def _chave_storage(org_id: str, processo_id: str, documento_id: str) -> str:
    return f"{org_id}/processos/{processo_id}/{documento_id}"


class DocumentoServico:
    def __init__(self, base: ProcessoServico, storage: Any, corretores: Any = None) -> None:
        """`corretores`: the org's broker roster (`corretores(org) -> [{id, nome, ativo}]`, `corretor_do_usuario(org, user) -> id|None`; the
        lead's `pre_venda.fontes`). None = no roster: a checklist upload that names a broker is refused, `escritorio` still works."""
        self.base, self.storage, self.corretores = base, storage, corretores

    def _roster(self, org_id: str) -> list[dict[str, Any]]:
        return self.corretores.corretores(org_id) if self.corretores is not None else []

    # ---------------------------------------------------------------- guards

    def _staff(self, caller: Caller, pid: str):
        if not caller.is_staff:
            if self.base.carregar(caller.org_id, pid).eh_participante(caller.user_id):
                raise forbidden("papel_insuficiente", exige="staff")
            raise forbidden("sem_acesso")
        return self.base.exige_acesso(caller, pid)

    def _doc(self, caller: Caller, pid: str, doc: str) -> dict[str, Any]:
        row = self.base.repo.ler_documento(caller.org_id, pid, doc) if _uuid(doc) else None
        if row is None or row["estado"] == "removido":
            raise DomainError(404, "documento_nao_encontrado", "Documento não encontrado.")
        return row

    # ---------------------------------------------------------------- commands

    def iniciar(self, caller: Caller, pid: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        p = self.base.exige_gravavel(self._staff(caller, pid))
        if (r := self.base._replay(caller, chave, h)) is not None:
            return r
        if isinstance(corpo, dict) and corpo.get("tamanho_bytes") == 0:
            raise DomainError(422, "campo_invalido", "O arquivo está vazio. Escolha outro arquivo.",
                              campos=[{"chave": "tamanho_bytes", "mensagem": "O arquivo está vazio."}])      # rev7 L11
        try:
            body = schemas.DocumentoIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        if body["tamanho_bytes"] > MAX_BYTES:
            raise DomainError(413, "arquivo_grande", "O arquivo passa de 50 MB.")
        if body["mime"] not in MIMES_ACEITOS:
            raise DomainError(422, "tipo_arquivo_nao_aceito", "Este tipo de arquivo não é aceito. Envie PDF, foto (JPG, PNG) ou Word.")
        if body["trilha"] is not None:
            try:
                pack.trilha(body["trilha"])
            except KeyError:
                raise invalid("campo_invalido", "Trilha desconhecida.", chave="trilha") from None
        if body["subetapa"] and not body["trilha"]:
            raise invalid("campo_invalido", "Informe a trilha da etapa.", chave="trilha")
        body = {**body, **{k: (str(v) if v is not None else None) for k, v in coleta.campos_de(body).items()}}
        try:
            coleta.validar(body, coleta.ativos(self._roster(caller.org_id)), exige_responsavel=body.get("categoria") is not None)
        except coleta.ColetaRecusada as r:
            raise DomainError(422, r.codigo, r.mensagem, campos=r.campos) from None
        doc = str(uuid.uuid5(uuid.UUID(chave), "documento"))
        self.base.repo.gravar_documento(caller.org_id, {
            "documento_id": doc, "processo_id": p.id, **body, "estado": "pendente", "enviado_por": caller.user_id,
            "storage_key": _chave_storage(caller.org_id, p.id, doc)})
        res = Resultado(201, {"documento_id": doc, "estado": "pendente",
                              "upload": {"method": "PUT", "path": f"/api/assistant/processos/{p.id}/documentos/{doc}/conteudo",
                                         "content_type": body["mime"], "expires_at": (self.base.clock() + timedelta(minutes=15)).isoformat()}})
        self.base._guardar(caller, chave, h, res)
        return res

    def conteudo(self, caller: Caller, pid: str, doc: str, dados: bytes, content_type: Optional[str]) -> dict[str, Any]:
        self.base.exige_gravavel(self._staff(caller, pid))
        row = self._doc(caller, pid, doc)
        if row["estado"] != "pendente":
            raise DomainError(409, "documento_ja_confirmado", "Este documento já foi confirmado.")
        if len(dados) != int(row["tamanho_bytes"]):
            raise invalid("campo_invalido", "O tamanho do arquivo não confere com o informado.", chave="tamanho_bytes")
        if (content_type or "").split(";")[0].strip() != row["mime"]:
            raise invalid("campo_invalido", "O tipo do arquivo não confere com o informado.", chave="mime")
        asyncio.run(self.storage.put(bucket=BUCKET, key=row["storage_key"], data=dados, content_type=row["mime"]))
        return {"documento_id": doc, "recebido_bytes": len(dados)}

    def confirmar(self, caller: Caller, pid: str, doc: str, chave: str) -> dict[str, Any]:
        p = self.base.exige_gravavel(self._staff(caller, pid))
        row = self._doc(caller, pid, doc)
        if row["estado"] == "confirmado":
            return self._publico(row)                                  # a double click answers the same
        blob = asyncio.run(self.storage.get(bucket=BUCKET, key=row["storage_key"]))
        if blob is None or len(blob.data) != int(row["tamanho_bytes"]):
            raise DomainError(409, "upload_nao_confirmado", "O arquivo ainda não chegou.")
        data = {"documento_id": doc, "parte": row["parte"], "tipo": row["tipo"], "categoria": row.get("categoria"), "trilha": row.get("trilha"),
                "subetapa": row.get("subetapa"), "evidencia": row.get("evidencia"), "sha256": hashlib.sha256(blob.data).hexdigest(),
                **coleta.campos_de(row)}
        out = self.base.store.append(caller.org_id, STREAM, p.id, [NewEvent("documento_anexado", data, event_id=str(uuid.uuid5(uuid.UUID(doc), "anexado")),
                                     metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})],
                                     expected_version=ANY_VERSION)
        if out.status not in ("ok", "replayed"):
            logger.error("processos: documento_anexado refused org=%s status=%s", caller.org_id, out.status)
            raise DomainError(503, "servico_indisponivel")
        self.base.repo.marcar_documento(caller.org_id, doc, "confirmado")
        row = {**row, "estado": "confirmado"}
        if self.base.guardar_nas_caixas(caller.org_id, p.id, caller.user_id):      # filed in its owner's box; else it stays here, "sem dono definido"
            row = {**(self.base.repo.ler_documento(caller.org_id, p.id, doc) or row), "estado": "confirmado"}
        return self._publico(row)

    def marcar(self, caller: Caller, pid: str, corpo: dict[str, Any], chave: str) -> dict[str, Any]:
        """rev10: mark ONE row of the stage checklist (received without a file / not applicable / back to missing). A mark never blocks a step."""
        p = self.base.exige_gravavel(self._staff(caller, pid))
        try:
            body = schemas.DocumentoMarcaIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        if body["categoria"] not in documentos_etapas.todas_as_chaves():
            raise invalid("campo_invalido", "Documento desconhecido.", chave="categoria")
        out = self.base.store.append(caller.org_id, STREAM, p.id, [NewEvent("documento_marcado", body, event_id=str(uuid.uuid5(uuid.UUID(chave), "marca")),
                                     metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})],
                                     expected_version=ANY_VERSION)
        if out.status not in ("ok", "replayed"):
            logger.error("processos: documento_marcado refused org=%s status=%s", caller.org_id, out.status)
            raise DomainError(503, "servico_indisponivel")
        return body

    # ---------------------------------------------------------------- reads

    def _publico(self, r: dict[str, Any]) -> dict[str, Any]:
        return {k: r.get(k) for k in ("documento_id", "parte", "tipo", "categoria", "trilha", "subetapa", "evidencia", "nome", "mime",
                                      "tamanho_bytes", "estado", "enviado_por", *coleta.CAMPOS, "criado_em", "confirmado_em", "caixa")} | {"sem_dono": sem_dono(r)}

    def coleta(self, caller: Caller, pid: str) -> dict[str, Any]:
        """What the upload form needs to say who should have collected a document: the roster (active brokers), the broker of THIS case
        on that roster (`corretor_id`, the pre-filled choice; None = no roster broker has that login -> the screen pre-fills the office) and
        the channels."""
        p = self._staff(caller, pid)
        roster = self._roster(caller.org_id)
        meu = None
        if p.corretor_user_id and self.corretores is not None:
            meu = self.corretores.corretor_do_usuario(caller.org_id, p.corretor_user_id)
        return {"corretor_id": meu, "corretores": [{"id": str(c["id"]), "nome": c.get("nome"), "ativo": bool(c.get("ativo", True))} for c in roster],
                "canais": list(coleta.CANAIS)}

    def listar(self, caller: Caller, pid: str, trilha: Optional[str], evidencia: Optional[str]) -> list[dict[str, Any]]:
        p = self._staff(caller, pid)
        rows = self.base.repo.listar_documentos(caller.org_id, p.id)
        return [self._publico(r) for r in rows if (trilha is None or r.get("trilha") == trilha) and (evidencia is None or r.get("evidencia") == evidencia)]

    def acesso(self, caller: Caller, pid: str, doc: str) -> dict[str, Any]:
        p = self._staff(caller, pid)
        row = self._doc(caller, pid, doc)
        if row["estado"] != "confirmado":
            raise DomainError(409, "upload_nao_confirmado", "O arquivo ainda não foi confirmado.")
        self.base.repo.registrar_acesso_documento(caller.org_id, p.id, doc, caller.user_id)     # log FIRST: no URL without a trace
        url = asyncio.run(self.storage.signed_url(bucket=BUCKET, key=row["storage_key"], expires_in_seconds=URL_TTL_S))
        return {"url": url, "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=URL_TTL_S)).isoformat(), "nome": row["nome"]}


def _uuid(v: str) -> bool:
    try:
        uuid.UUID(str(v))
        return True
    except ValueError:
        return False
