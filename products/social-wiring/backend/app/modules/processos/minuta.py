"""Minuta text + numbered versions (SPEC D25/D33, contract 5.8). Staff only.

The VERSION is a fact in the processo stream: `contrato_versao_gerada{versao_n}` (who/when = the event); the approval
(`minuta_aprovada`, the approver grant, in `/comandos`) carries `versao_n` and is what makes a version VIGENTE. The clause TEXT lives in
`processo_minuta_versoes` (never in an event). Every version is kept, each with its full timestamp (`criada_em`).
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Callable, Optional

from pydantic import ValidationError

from noctusai_lib.domain.event_store import NewEvent

from . import schemas
from .domain import Caller, Processo
from .errors import DomainError, conflict, forbidden, invalid, lista_422
from .service import ProcessoServico, Resultado, STREAM

#: what still lacks a document for this sale's contract (`GeradorMinuta.documentos_faltando`: the sale's files and the linked card's)
DocumentosFaltando = Callable[[Caller, Processo], list[dict[str, Any]]]
ESTADOS_EDITAVEIS = ("em_redacao", "devolvido_para_ajuste")


class MinutaServico:
    def __init__(self, base: ProcessoServico) -> None:
        self.base = base

    def _staff(self, caller: Caller, pid: str) -> Processo:
        if not caller.is_staff:
            if self.base.carregar(caller.org_id, pid).eh_participante(caller.user_id):
                raise forbidden("papel_insuficiente", exige="staff")
            raise forbidden("sem_acesso")
        return self.base.exige_acesso(caller, pid)

    # ---------------------------------------------------------------- reads

    @staticmethod
    def _estado(p: Processo, n: int) -> str:
        vigente = (p.minuta_vigente or {}).get("n")
        if vigente == n:
            return "vigente"
        return "substituida" if vigente is not None and n < vigente else "rascunho"

    def _meta(self, p: Processo, v: dict[str, Any], nomes: dict[str, dict[str, Any]], caller: Optional[Caller] = None) -> dict[str, Any]:
        por = v.get("por")
        doc = (self.base.repo.ler_documento(caller.org_id, p.id, v["documento_id"]) if caller and v.get("documento_id") else None) or {}
        return {"versao_n": v["n"], "estado": self._estado(p, v["n"]), "criada_em": v["em"],
                "redigida_por": {"user_id": por, "nome": (nomes.get(por or "") or {}).get("nome")},
                "documento_id": v.get("documento_id"), "nome": doc.get("nome"), "origem": v.get("origem")}

    def _nomes(self, caller: Caller, p: Processo) -> dict[str, dict[str, Any]]:
        return self.base._nomes(caller.org_id, {v.get("por") or "" for v in p.minuta_versoes} | {(p.minuta_vigente or {}).get("por") or ""})

    def versoes(self, caller: Caller, pid: str) -> list[dict[str, Any]]:
        p = self._staff(caller, pid)
        nomes = self._nomes(caller, p)
        return [self._meta(p, v, nomes, caller) for v in sorted(p.minuta_versoes, key=lambda v: -v["n"])]

    def _versao(self, caller: Caller, p: Processo, n: int) -> dict[str, Any]:
        v = next((x for x in p.minuta_versoes if x["n"] == n), None)
        row = self.base.repo.ler_minuta_versao(caller.org_id, p.id, n) if v else None
        if v is None or (row is None and not v.get("documento_id")):
            raise DomainError(404, "minuta_versao_nao_encontrada", "Versão do contrato não encontrada.")
        return {**self._meta(p, v, self._nomes(caller, p), caller), "clausulas": (row or {}).get("clausulas", [])}

    def versao(self, caller: Caller, pid: str, n: int) -> dict[str, Any]:
        return self._versao(caller, self._staff(caller, pid), n)

    def atual(self, caller: Caller, pid: str) -> dict[str, Any]:
        """`GET /{id}/minuta` (rev6 § 1.10): `{estado, vigente, versoes}` -- the contract is a list of FILES, newest first."""
        p = self._staff(caller, pid)
        nomes = self._nomes(caller, p)
        vig = p.minuta_vigente
        trilha = p.trilhas.get("contrato")
        return {"estado": trilha.estado if trilha else None,
                "vigente": ({"versao_n": vig["n"], "aprovada_em": vig["em"], "aprovada_por": {"user_id": vig["por"], "nome": (nomes.get(vig["por"] or "") or {}).get("nome")}} if vig else None),
                "versoes": [self._meta(p, v, nomes, caller) for v in sorted(p.minuta_versoes, key=lambda v: -v["n"])]}

    @staticmethod
    def _exige_documentos(caller: Caller, p: Processo, faltando: DocumentosFaltando) -> None:
        """Owner decision 2026-12-14: a contract made outside the generator passes the same document gate as a generated one."""
        if itens := faltando(caller, p):
            raise DomainError(422, "documentos_faltando", "Faltam documentos para o contrato.", documentos_faltando=itens)

    def criar_versao(self, caller: Caller, pid: str, corpo: dict[str, Any], chave: str, h: str, *, documentos_faltando: DocumentosFaltando) -> Resultado:
        """`POST /{id}/minuta/versoes {documento_id, expected_version}`: one CONFIRMED uploaded file becomes version n of the contract
        (`contrato_versao_gerada`, time-stamped by the event, idempotent by key; the same file never becomes two versions in a row)."""
        p = self.base.exige_gravavel(self._staff(caller, pid))
        if (r := self.base._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.VersaoDoContratoIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        if body.get("expected_version") is None:
            raise invalid("expected_version_obrigatorio")
        if body["expected_version"] != p.versao:
            raise conflict("versao_desatualizada", versao_atual=p.versao)
        trilha = p.trilhas.get("contrato")
        if p.fase != "em_andamento" or trilha is None:
            raise conflict("transicao_invalida", de=p.estado, para=None)
        if trilha.estado not in ESTADOS_EDITAVEIS:
            raise conflict("minuta_travada")
        self._exige_documentos(caller, p, documentos_faltando)
        doc_id = str(body["documento_id"])
        doc = self.base.repo.ler_documento(caller.org_id, p.id, doc_id)
        if doc is None or doc["estado"] == "removido":
            raise DomainError(404, "documento_nao_encontrado", "Documento não encontrado.")
        if doc["estado"] != "confirmado":
            raise DomainError(409, "upload_nao_confirmado", "O arquivo ainda não foi confirmado.")
        ultima = max(p.minuta_versoes, key=lambda v: v["n"], default=None)
        if ultima is not None and ultima.get("documento_id") == doc_id:
            raise conflict("versao_ja_registrada", versao_n=ultima["n"])
        n = len(p.minuta_versoes) + 1
        ev = NewEvent("contrato_versao_gerada", {"versao_n": n, "documento_id": doc_id}, event_id=str(uuid.uuid5(uuid.UUID(chave), "minuta")),
                      metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})
        out = self.base.store.append(caller.org_id, STREAM, p.id, [ev], expected_version=p.versao)
        if out.status == "conflict":
            raise conflict("versao_desatualizada", versao_atual=out.current_version)
        if out.status not in ("ok", "replayed"):
            raise DomainError(503, "servico_indisponivel")
        novo = self.base.carregar(caller.org_id, p.id)
        res = Resultado(201, {**self.base._resposta(caller, novo, novo.eventos[-1:]), "versao_n": n, "criada_em": novo.minuta_versoes[-1]["em"], "documento_id": doc_id})
        self.base._guardar(caller, chave, h, res)
        return res

    def comparar(self, caller: Caller, pid: str, de: int, para: int) -> dict[str, Any]:
        if de == para:
            raise invalid("campo_invalido", "Escolha duas versões diferentes.", chave="para")
        p = self._staff(caller, pid)
        a, b = self._versao(caller, p, de), self._versao(caller, p, para)
        ca, cb = {c["numero"]: c["texto"] for c in a["clausulas"]}, {c["numero"]: c["texto"] for c in b["clausulas"]}
        itens = [{"numero": n, "alterada": ca.get(n) != cb.get(n), "texto_de": ca.get(n), "texto_para": cb.get(n)}
                 for n in sorted(set(ca) | set(cb), key=_chave_num)]
        return {"de": {k: a[k] for k in ("versao_n", "criada_em")}, "para": {k: b[k] for k in ("versao_n", "criada_em")}, "clausulas": itens}

    # ---------------------------------------------------------------- command

    def redigir(self, caller: Caller, pid: str, corpo: dict[str, Any], chave: str, h: str, *, documentos_faltando: DocumentosFaltando) -> Resultado:
        """A hand edit of the latest version. With no version yet it WRITES the first one, so it passes the document gate; editing never does."""
        p = self.base.exige_gravavel(self._staff(caller, pid))
        if (r := self.base._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.MinutaRedigidaIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        if body.get("expected_version") is None:
            raise invalid("expected_version_obrigatorio")
        if body["expected_version"] != p.versao:
            raise conflict("versao_desatualizada", versao_atual=p.versao)
        trilha = p.trilhas.get("contrato")
        if p.fase != "em_andamento" or trilha is None:
            raise conflict("transicao_invalida", de=p.estado, para=None)
        if trilha.estado not in ESTADOS_EDITAVEIS:
            raise conflict("minuta_travada")                                     # with the approver / approved / signed
        anterior = {}
        if not p.minuta_versoes:
            self._exige_documentos(caller, p, documentos_faltando)
        else:
            ult = max(v["n"] for v in p.minuta_versoes)
            anterior = {c["numero"]: c["texto"] for c in (self.base.repo.ler_minuta_versao(caller.org_id, p.id, ult) or {"clausulas": []})["clausulas"]}
        anterior.update({c["numero"]: c["texto"] for c in body["clausulas"]})
        n = len(p.minuta_versoes) + 1
        self.base.repo.gravar_minuta_versao(caller.org_id, p.id, n, [{"numero": k, "texto": t} for k, t in sorted(anterior.items(), key=lambda kv: _chave_num(kv[0]))],
                                            caller.user_id)
        ev = NewEvent("contrato_versao_gerada", {"versao_n": n, "clausulas_alteradas": len(body["clausulas"])},
                      event_id=str(uuid.uuid5(uuid.UUID(chave), "minuta")),
                      metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})
        out = self.base.store.append(caller.org_id, STREAM, p.id, [ev], expected_version=p.versao)
        if out.status == "conflict":
            raise conflict("versao_desatualizada", versao_atual=out.current_version)
        if out.status not in ("ok", "replayed"):
            raise DomainError(503, "servico_indisponivel")
        novo = self.base.carregar(caller.org_id, p.id)
        res = Resultado(200, {"processo_id": p.id, "versao": novo.versao, "versao_n": n, "criada_em": novo.minuta_versoes[-1]["em"]})
        self.base._guardar(caller, chave, h, res)
        return res

    def antes_de_aprovar(self, caller: Caller, p: Processo, body: dict[str, Any]) -> None:
        """`minuta_aprovada` must point at a version, and it must be the LATEST one (a newer draft means the approver saw stale text)."""
        n = body.get("versao_n")
        if n is None:
            raise invalid("campo_invalido", "Informe a versão da minuta que está sendo aprovada.", chave="versao_n")
        if not any(v["n"] == n for v in p.minuta_versoes):
            raise DomainError(404, "minuta_versao_nao_encontrada", "Versão da minuta não encontrada.")
        if n != max(v["n"] for v in p.minuta_versoes):
            raise conflict("minuta_versao_desatualizada", versao_atual=max(v["n"] for v in p.minuta_versoes))


def _chave_num(n: str) -> tuple[int, str]:
    d = "".join(ch for ch in n if ch.isdigit())
    return (int(d) if d else 10**9, n)
