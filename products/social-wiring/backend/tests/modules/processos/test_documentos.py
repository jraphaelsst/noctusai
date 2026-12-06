"""D26 documents: metadata -> bytes -> confirm (event once) -> list -> short signed URL with an access log. Staff only; strict 401/403."""
from __future__ import annotations

import asyncio
import uuid

from .conftest import CORRETOR_A, GILSON, JOSI, ORG

BYTES = b"%PDF-1.4 comprovante do sinal"


def meta(**over):
    base = {"parte": "comprador", "tipo": "pessoal", "nome": "comprovante-sinal.pdf", "mime": "application/pdf", "tamanho_bytes": len(BYTES),
            "trilha": "sinal", "evidencia": "sinal_comprovante"}
    base.update(over)
    return base


def enviar(mundo, pid, user=GILSON, **over):
    r = mundo.post(f"/{pid}/documentos/uploads", meta(**over), user)
    assert r.status_code == 201, r.text
    return r.json()["data"]["documento_id"]


def put_bytes(mundo, pid, doc, dados=BYTES, user=GILSON, mime="application/pdf"):
    return mundo.chamar("PUT", f"/{pid}/documentos/{doc}/conteudo", user, raw=dados, headers={"Content-Type": mime})


def test_full_flow_event_once_list_and_signed_url_with_access_log(mundo):
    pid = mundo.processo_em_andamento()
    doc = enviar(mundo, pid)
    assert mundo.get(f"/{pid}/documentos").json()["data"][0]["estado"] == "pendente"
    assert mundo.post(f"/{pid}/documentos/{doc}/confirmar", {}).status_code == 409           # bytes not there yet
    assert put_bytes(mundo, pid, doc).status_code == 200
    antes = mundo.servico.carregar(ORG, pid).versao
    r = mundo.post(f"/{pid}/documentos/{doc}/confirmar", {})
    assert r.status_code == 200 and r.json()["data"]["estado"] == "confirmado"
    again = mundo.post(f"/{pid}/documentos/{doc}/confirmar", {})                                # double click: same answer, no 2nd event
    assert again.status_code == 200
    p = mundo.servico.carregar(ORG, pid)
    assert p.versao == antes + 1 and [e.tipo for e in p.eventos].count("documento_anexado") == 1
    ev = [e for e in p.eventos if e.tipo == "documento_anexado"][0]
    assert "comprovante-sinal" not in str(ev.data) and ev.data["evidencia"] == "sinal_comprovante"       # no file name / text in the event
    lista = mundo.get(f"/{pid}/documentos?evidencia=sinal_comprovante").json()
    assert lista["total"] == 1 and lista["data"][0]["nome"] == "comprovante-sinal.pdf"
    assert mundo.get(f"/{pid}/documentos?trilha=registro").json()["total"] == 0
    a = mundo.post(f"/{pid}/documentos/{doc}/acesso", {}, JOSI)
    assert a.status_code == 200 and a.json()["data"]["url"]
    assert [x["user_id"] for x in mundo.repo.listar_acessos_documento(ORG, doc)] == [JOSI]        # every issuance is logged
    assert asyncio.run(mundo.storage.get(bucket="social-wiring-documentos", key=f"{ORG}/processos/{pid}/{doc}")).data == BYTES


def test_upload_idempotent_by_key_and_validations(mundo):
    pid = mundo.registrar()
    chave = str(uuid.uuid4())
    a = mundo.post(f"/{pid}/documentos/uploads", meta(), chave=chave)
    b = mundo.post(f"/{pid}/documentos/uploads", meta(), chave=chave)
    assert a.json() == b.json() and b.headers.get("Idempotent-Replayed") == "true"
    assert len(mundo.get(f"/{pid}/documentos").json()["data"]) == 1
    r = mundo.post(f"/{pid}/documentos/uploads", meta(tamanho_bytes=60 * 1024 * 1024))
    assert r.status_code == 413 and r.json()["code"] == "arquivo_grande"
    assert mundo.post(f"/{pid}/documentos/uploads", meta(trilha="inexistente")).status_code == 422
    assert mundo.post(f"/{pid}/documentos/uploads", meta(evidencia="qualquer")).status_code == 422
    assert mundo.post(f"/{pid}/documentos/uploads", meta(extra="x")).status_code == 422
    doc = a.json()["data"]["documento_id"]
    assert put_bytes(mundo, pid, doc, b"curto").status_code == 422                                # size must match what was declared
    assert put_bytes(mundo, pid, doc, mime="text/plain").status_code == 422


def test_corretor_and_strangers_never_touch_documents(mundo):
    pid = mundo.registrar(CORRETOR_A)
    doc = enviar(mundo, pid)
    put_bytes(mundo, pid, doc)
    mundo.post(f"/{pid}/documentos/{doc}/confirmar", {})
    for r in (mundo.get(f"/{pid}/documentos", CORRETOR_A), mundo.post(f"/{pid}/documentos/uploads", meta(), CORRETOR_A),
              mundo.post(f"/{pid}/documentos/{doc}/acesso", {}, CORRETOR_A), put_bytes(mundo, pid, doc, user=CORRETOR_A)):
        assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert mundo.get(f"/{uuid.uuid4()}/documentos").status_code == 404
    assert mundo.post(f"/{pid}/documentos/{uuid.uuid4()}/acesso", {}).status_code == 404
    assert mundo.post(f"/{pid}/documentos/nao-e-uuid/acesso", {}).status_code == 404
