"""Documents of a LEAD (stage map 2026-12-11): the lead-stage checklist, the upload, the signed access, the carry-over into the sale, and the
read of who should have collected what.

Same mechanics as the sale's documents (`processos.documentos`, never imported for its guards): metadata row (pending) -> bytes into the
EXISTING private bucket (`{org}/pre_venda/{caso}/{documento}`) -> confirm (object verified, event `documento_anexado` appended ONCE on the
case stream) -> a SHORT signed URL, every issuance logged. The event carries ids/enums only: no file name, no free text (LGPD).

Who may upload at which lead stage is DATA (`pre_venda_config.conteudo.documentos.enviar`, default `catalogo.ENVIO_DOCUMENTOS_PADRAO`): the
office staff always, the lead's own broker (`lead_corretores.user_id`) only where the operation turned it on. A staff upload records WHO SHOULD
HAVE COLLECTED the file (`responsavel_coleta_*`) and, optionally, who handed it over and how (`recebido_de_corretor_id`, `canal`).
A missing document never blocks a step: the checklist and the per-command warnings are advisory (`documentos_etapas.avisos_lead`).

When the lead becomes a sale (`registrar_proposta`), every confirmed file is carried into the sale BY REFERENCE: a `processo_documentos` row
pointing at the SAME storage object (no byte copy) + a `documento_anexado` on the sale's stream with the same `categoria`, so the sale's
checklist shows it received. Ids are deterministic (uuid5), so a retry carries nothing twice.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from pydantic import ValidationError

from noctusai_lib.domain.event_store import ANY_VERSION, NewEvent
from noctusai_lib.domain.real_estate.processo_venda import PROCESSO_VENDA_STREAM_TYPE as PROCESSO_STREAM

from app.modules import documentos_coleta as coleta
from app.modules.processos import caixas, documentos_etapas as de

from . import catalogo as cat, schemas
from .domain import Caller, Caso, hoje_de
from .service import Resultado, _juntos
from .errors import conflito, erro, invalido, lista_422, nao_encontrado, proibido

logger = logging.getLogger(__name__)

BUCKET = "social-wiring-documentos"          # the existing private bucket (migration 057), the sale's documents share it
MAX_BYTES = 50 * 1024 * 1024
MIMES_ACEITOS = frozenset({"application/pdf", "image/jpeg", "image/png", "image/webp", "image/heic", "application/msword",
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document"})
URL_TTL_S = 60
_CAMPOS_DO_FATO = ("documento_id", "categoria", "parte", "tipo", "etapa", "etapa_do_caso", "sha256", "responsavel_coleta_tipo",
                   "responsavel_coleta_corretor_id", "recebido_de_corretor_id", "canal")


def chave_storage(org_id: str, caso_id: str, documento_id: str) -> str:
    return f"{org_id}/pre_venda/{caso_id}/{documento_id}"


def _uuid(v: Any) -> bool:
    try:
        uuid.UUID(str(v))
        return True
    except ValueError:
        return False


def etapa_da_categoria(categoria: str) -> str:
    """The FIRST lead stage of the catalog whose rows carry `categoria` (where the template says it is collected)."""
    cats = de.catalogo()
    return next(e for e, _, _ in de.ETAPAS_LEAD if any(i["chave"] == categoria for i in cats[e]))


def dados_do_lead(caso: Caso, pessoa: dict[str, Any]) -> dict[str, bool]:
    """The data rows the record already answers (nobody types them in a checklist)."""
    return {"nome_comprador": bool(pessoa.get("nome")), "telefone_comprador": bool(pessoa.get("telefone")),
            "modalidade": caso.forma_pagamento in cat.FORMAS_PAGAMENTO, "email_comprador": bool(pessoa.get("email"))}


def levar_ao_processo(*, store: Any, processos_repo: Any, docs_repo: Any, org_id: str, caso: Caso, processo_id: str, actor_id: str,
                      correlation_id: str) -> int:
    """Carry every confirmed file of the lead into the sale `processo_id` (by reference). Returns how many were carried (0 = none to carry).
    A sale stream that does not exist yet is NOT created here: logged, nothing carried (the files stay on the lead)."""
    fatos = [e["data"] for e in caso.eventos if e["tipo"] == cat.EVENTO_DOCUMENTO and e["data"].get("documento_id")]
    if not fatos:
        return 0
    if not store.load(org_id, PROCESSO_STREAM, processo_id).events:
        logger.warning("pre_venda: proposal %s has no sale stream yet -- %d lead document(s) of case %s not carried", processo_id, len(fatos), caso.id)
        return 0
    eventos = []
    for f in fatos:
        row = docs_repo.ler_documento(org_id, caso.id, f["documento_id"])
        if row is None or row["estado"] != "confirmado":
            continue
        pdoc = str(uuid.uuid5(uuid.UUID(f["documento_id"]), f"processo:{processo_id}"))
        processos_repo.gravar_documento(org_id, {
            "documento_id": pdoc, "processo_id": processo_id, "parte": row["parte"], "tipo": row["tipo"], "categoria": row["categoria"],
            "trilha": None, "subetapa": None, "evidencia": None, "nome": row["nome"], "mime": row["mime"], "tamanho_bytes": row["tamanho_bytes"],
            "storage_key": row["storage_key"], "estado": "confirmado", "enviado_por": row["enviado_por"], "confirmado_em": row.get("confirmado_em"),
            **coleta.campos_de(row),
            **({k: row[k] for k in ("caixa", "caixa_documento_id", "caixa_em")} if row.get("caixa_documento_id") else {})})   # already filed: same box
        data = {"documento_id": pdoc, "parte": row["parte"], "tipo": row["tipo"], "categoria": row["categoria"], "trilha": None, "subetapa": None,
                "evidencia": None, "sha256": f.get("sha256"), "origem": "lead", "caso_id": caso.id, "origem_documento_id": f["documento_id"],
                **coleta.campos_de(f)}
        eventos.append(NewEvent("documento_anexado", data, event_id=str(uuid.uuid5(uuid.UUID(pdoc), "anexado")),
                                metadata={"actor_id": actor_id, "actor_kind": "user", "correlation_id": correlation_id}))
    if not eventos:
        return 0
    out = store.append(org_id, PROCESSO_STREAM, processo_id, eventos, expected_version=ANY_VERSION)
    if out.status not in ("ok", "replayed"):
        logger.error("pre_venda: carrying lead documents into sale refused org=%s status=%s", org_id, out.status)
        raise erro(503, "servico_indisponivel")
    return len(eventos)


class DocumentoLeadServico:
    def __init__(self, base: Any, storage: Any, processos_repo: Any = None) -> None:
        self.base, self.storage, self.processos_repo = base, storage, processos_repo

    # ---------------------------------------------------------------- who

    def _corretor_do_caller(self, caller: Caller) -> Optional[str]:
        return self.base.fontes.corretor_do_usuario(caller.org_id, caller.user_id)

    def _abrir(self, caller: Caller, caso_id: str) -> tuple[Caso, set[str], Optional[str]]:
        """The case + the caller's upload roles on it (stored roles, plus `corretor` when it is the lead's broker). Not visible -> 404."""
        caso = self.base.carregar(caller.org_id, caso_id)
        if not caso.existe:
            raise nao_encontrado()
        papeis = set(caller.papeis)
        meu = None
        if not caller.ve_tudo:
            meu = self._corretor_do_caller(caller)
            if not meu or meu != caso.corretor_id:
                raise nao_encontrado()                          # a broker sees only the leads assigned to him
            papeis.add(cat.PAPEL_CORRETOR)
        return caso, papeis, meu

    @staticmethod
    def _pode_enviar(cfg: schemas.ConfigConteudo, papeis: set[str], etapa: Optional[str]) -> bool:
        if etapa is None:
            return False
        if cat.DONO in papeis:
            return True
        return any(etapa in cfg.documentos.enviar.get(p, ()) for p in papeis)

    def _gravavel(self, caller: Caller, caso_id: str) -> tuple[Caso, set[str], Optional[str], schemas.ConfigConteudo, str]:
        caso, papeis, meu = self._abrir(caller, caso_id)
        _, cfg, existe = self.base.config(caller.org_id)
        if not (existe and cfg.ativo):
            raise proibido("modulo_desligado")
        etapa = de.etapa_do_lead(caso.situacao, caso.forma_pagamento) if caso.aberto or caso.situacao == "proposta" else None
        if etapa is None:
            raise conflito("transicao_invalida")                # a closed lead takes no file
        if not self._pode_enviar(cfg, papeis, etapa):
            raise proibido()
        return caso, papeis, meu, cfg, etapa

    def _doc(self, caller: Caller, caso: Caso, doc: str) -> dict[str, Any]:
        row = self.base.repo.ler_documento(caller.org_id, caso.id, doc) if _uuid(doc) else None
        if row is None or row["estado"] == "removido":
            raise erro(404, "documento_nao_encontrado", "Documento não encontrado.")
        return row

    # ---------------------------------------------------------------- reads

    def _publico(self, r: dict[str, Any]) -> dict[str, Any]:
        return {k: r.get(k) for k in ("documento_id", "categoria", "parte", "tipo", "etapa", "nome", "mime", "tamanho_bytes", "estado", "enviado_por",
                                      *coleta.CAMPOS,
                                      "criado_em", "confirmado_em")}

    def ler(self, caller: Caller, caso_id: str) -> dict[str, Any]:
        """The lead-stage checklist (what is still missing per stage, so the office asks the broker for exactly that), the files, the stage
        the lead is collecting now, the per-command warnings and whether the caller may upload now."""
        caso, papeis, _ = self._abrir(caller, caso_id)
        pessoas, rows, (_, cfg, existe) = _juntos(
            lambda: self.base.fontes.pessoas(caller.org_id, [caso.cliente_id] if caso.cliente_id else []),
            lambda: self.base.repo.listar_documentos(caller.org_id, caso.id), lambda: self.base.config(caller.org_id))
        linhas = de.checklist_lead(caso.eventos, de.caso_do_lead(caso), dados_do_lead(caso, pessoas.get(caso.cliente_id or "", {})),
                                  hoje=hoje_de(self.base.clock()))
        etapa = de.etapa_do_lead(caso.situacao, caso.forma_pagamento) if caso.aberto or caso.situacao == "proposta" else None
        return {"caso_id": caso.id, "etapa_atual": etapa, "etapas": linhas, "avisos": de.avisos_lead(linhas),
                "documentos": [self._publico(r) for r in rows if r["estado"] == "confirmado"],
                "pode_enviar": bool(existe and cfg.ativo and self._pode_enviar(cfg, papeis, etapa)),
                "corretor_id": caso.corretor_id, "canais": list(coleta.CANAIS)}

    def acesso(self, caller: Caller, caso_id: str, doc: str) -> dict[str, Any]:
        caso, _, _ = self._abrir(caller, caso_id)
        row = self._doc(caller, caso, doc)
        if row["estado"] != "confirmado":
            raise erro(409, "upload_nao_confirmado", "O arquivo ainda não foi confirmado.")
        self.base.repo.registrar_acesso_documento(caller.org_id, caso.id, doc, caller.user_id)     # log FIRST: no URL without a trace
        url = asyncio.run(self.storage.signed_url(bucket=BUCKET, key=row["storage_key"], expires_in_seconds=URL_TTL_S))
        return {"url": url, "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=URL_TTL_S)).isoformat(), "nome": row["nome"]}

    def responsabilidades(self, caller: Caller) -> dict[str, Any]:
        """The responsibility map the office's choices build (staff only): per catalog stage x category, how many confirmed files were the
        broker's job vs the office's; per broker, how many he should have collected vs how many he actually handed over."""
        if not caller.ve_tudo:
            raise nao_encontrado()
        rows = [r for r in self.base.repo.listar_documentos_da_org(caller.org_id) if r["estado"] == "confirmado"]
        nomes = {c["id"]: c["nome"] for c in self.base.fontes.corretores(caller.org_id)}
        celulas: dict[tuple[str, str], dict[str, int]] = {}
        por_corretor: dict[str, dict[str, int]] = {}
        for r in rows:
            c = celulas.setdefault((r["etapa"], r["categoria"]), {"corretor": 0, "escritorio": 0})
            c[r["responsavel_coleta_tipo"]] += 1
            if r.get("responsavel_coleta_corretor_id"):
                por_corretor.setdefault(str(r["responsavel_coleta_corretor_id"]), {"deveria_coletar": 0, "entregou": 0})["deveria_coletar"] += 1
            if r.get("recebido_de_corretor_id"):
                por_corretor.setdefault(str(r["recebido_de_corretor_id"]), {"deveria_coletar": 0, "entregou": 0})["entregou"] += 1
        ordem = {e: n for n, (e, _, _) in enumerate(de.ETAPAS_LEAD)}
        return {"total": len(rows),
                "por_categoria_etapa": [{"etapa": e, "categoria": k, **v, "total": v["corretor"] + v["escritorio"]}
                                        for (e, k), v in sorted(celulas.items(), key=lambda x: (ordem.get(x[0][0], 99), x[0][1]))],
                "por_corretor": [{"corretor_id": cid, "nome": nomes.get(cid), **v} for cid, v in sorted(por_corretor.items(), key=lambda x: (nomes.get(x[0]) or "", x[0]))]}

    # ---------------------------------------------------------------- commands

    def iniciar(self, caller: Caller, caso_id: str, corpo: dict[str, Any], chave: str, h: str) -> Any:
        caso, papeis, meu, _, etapa_caso = self._gravavel(caller, caso_id)
        if (r := self.base._replay(caller, chave, h)) is not None:
            return r
        if isinstance(corpo, dict) and corpo.get("tamanho_bytes") == 0:
            raise invalido("campo_invalido", "O arquivo está vazio. Escolha outro arquivo.", campos=[{"chave": "tamanho_bytes", "mensagem": "O arquivo está vazio."}])
        try:
            body = schemas.DocumentoLeadIn.model_validate(corpo).model_dump(mode="json")
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        if body["tamanho_bytes"] > MAX_BYTES:
            raise erro(413, "arquivo_grande", "O arquivo passa de 50 MB.")
        if body["mime"] not in MIMES_ACEITOS:
            raise invalido("tipo_arquivo_nao_aceito", "Este tipo de arquivo não é aceito. Envie PDF, foto (JPG, PNG) ou Word.")
        item = de.categorias_do_lead().get(body["categoria"])
        if item is None:
            raise invalido("campo_invalido", "Documento desconhecido nesta etapa do lead.", campos=[{"chave": "categoria", "mensagem": "Documento desconhecido."}])
        so_corretor = papeis == {cat.PAPEL_CORRETOR} or (cat.PAPEL_CORRETOR in papeis and not caller.ve_tudo)
        if so_corretor:                                         # the broker's own upload: he collected it and handed it over himself
            body.update(coleta.do_corretor(meu))
        else:
            try:
                coleta.validar(body, coleta.ativos(self.base.fontes.corretores(caller.org_id)))
            except coleta.ColetaRecusada as r:
                raise invalido(r.codigo, r.mensagem, campos=r.campos) from None
        doc = str(uuid.uuid5(uuid.UUID(chave), "documento"))
        self.base.repo.gravar_documento(caller.org_id, {
            "documento_id": doc, "caso_id": caso.id, "parte": item["parte"], "tipo": "certidao" if item["tipo"] == "certidao" else "pessoal",
            "categoria": body["categoria"], "etapa": etapa_da_categoria(body["categoria"]), "etapa_do_caso": etapa_caso, "nome": body["nome"],
            "mime": body["mime"], "tamanho_bytes": body["tamanho_bytes"], "estado": "pendente", "enviado_por": caller.user_id,
            "storage_key": chave_storage(caller.org_id, caso.id, doc),
            **coleta.campos_de(body)})
        res = Resultado(201, {"documento_id": doc, "estado": "pendente",
                                        "upload": {"method": "PUT", "path": f"/api/assistant/pre-venda/{caso.id}/documentos/{doc}/conteudo",
                                                   "content_type": body["mime"], "expires_at": (self.base.clock() + timedelta(minutes=15)).isoformat()}})
        self.base._guardar(caller, chave, h, res)
        return res

    def conteudo(self, caller: Caller, caso_id: str, doc: str, dados: bytes, content_type: Optional[str]) -> dict[str, Any]:
        caso, _, _, _, _ = self._gravavel(caller, caso_id)
        row = self._doc(caller, caso, doc)
        if row["estado"] != "pendente":
            raise erro(409, "documento_ja_confirmado", "Este documento já foi confirmado.")
        if len(dados) != int(row["tamanho_bytes"]):
            raise invalido("campo_invalido", "O tamanho do arquivo não confere com o informado.", campos=[{"chave": "tamanho_bytes", "mensagem": "Tamanho diferente."}])
        if (content_type or "").split(";")[0].strip() != row["mime"]:
            raise invalido("campo_invalido", "O tipo do arquivo não confere com o informado.", campos=[{"chave": "mime", "mensagem": "Tipo diferente."}])
        asyncio.run(self.storage.put(bucket=BUCKET, key=row["storage_key"], data=dados, content_type=row["mime"]))
        return {"documento_id": doc, "recebido_bytes": len(dados)}

    def confirmar(self, caller: Caller, caso_id: str, doc: str, chave: str) -> dict[str, Any]:
        caso, _, _, _, _ = self._gravavel(caller, caso_id)
        row = self._doc(caller, caso, doc)
        if row["estado"] == "confirmado":
            return self._publico(row)                                  # a double click answers the same
        blob = asyncio.run(self.storage.get(bucket=BUCKET, key=row["storage_key"]))
        if blob is None or len(blob.data) != int(row["tamanho_bytes"]):
            raise erro(409, "upload_nao_confirmado", "O arquivo ainda não chegou.")
        data = {k: row.get(k) for k in _CAMPOS_DO_FATO if k != "sha256"}
        data["sha256"] = hashlib.sha256(blob.data).hexdigest()
        out = self.base.store.append(caller.org_id, cat.STREAM, caso.id, [NewEvent(cat.EVENTO_DOCUMENTO, data, event_id=str(uuid.uuid5(uuid.UUID(doc), "anexado")),
                                     metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})], expected_version=ANY_VERSION)
        if out.status not in ("ok", "replayed"):
            logger.error("pre_venda: documento_anexado refused org=%s status=%s", caller.org_id, out.status)
            raise erro(503, "servico_indisponivel")
        self.base.repo.marcar_documento(caller.org_id, doc, "confirmado")
        self._na_caixa(caller, caso, {**row, "estado": "confirmado"})
        if caso.processos and self.processos_repo is not None:    # the lead is already a sale: the new file goes there too
            atual = self.base.carregar(caller.org_id, caso.id)
            for pid in atual.processos:
                levar_ao_processo(store=self.base.store, processos_repo=self.processos_repo, docs_repo=self.base.repo, org_id=caller.org_id,
                                  caso=atual, processo_id=pid, actor_id=caller.user_id, correlation_id=chave)
                if self.base.guardar_da_venda is not None:
                    self.base.guardar_da_venda(caller.org_id, pid, caller.user_id)
        return self._publico({**row, "estado": "confirmado"})

    def _na_caixa(self, caller: Caller, caso: Caso, row: dict[str, Any]) -> None:
        """The buyer's papers go to the lead's PERSON right away (the lead already says who it is), so they answer in every sale of that person.
        The property's wait for the sale, which says which property it is. Never refuses the upload: a failure is logged and the sale files it."""
        if self.base.caixas is None or not caso.cliente_id:
            return
        d = caixas.destino(row, [{"papel": "comprador", "lado": "comprador", "tipo": "pessoa", "id": caso.cliente_id}], None)
        if d is None or d.sujeitos is None:
            return
        try:
            self.base.caixas.guardar(caller.org_id, caixas.DOCS_DO_LEAD, row["documento_id"], d, movido=False, por=caller.user_id)
        except Exception:  # noqa: BLE001 -- the upload is already a fact; the file stays on the lead, readable
            logger.exception("pre_venda: file %s of case %s not filed in its box (org %s)", row["documento_id"], caso.id, caller.org_id)
