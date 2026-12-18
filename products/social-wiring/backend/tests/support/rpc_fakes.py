"""Fakes of product SQL functions, for `MockSupabaseClient.rpc` (which only
replays `set_rpc_data` and cannot execute SQL).

Each fake reimplements the function's CONTRACT over the mock's own table data;
the real SQL is pinned structurally by its migration test.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from noctusai_lib.primitives import identificador
from noctusai_lib.testing import MockSelectBuilder


def _norm(valor: Any) -> str | None:
    """Python twin of `social_wiring.chave_busca_documento('cpf', ...)` (187,
    over the seed's `identificador_chave_busca`) — the key `clientes_por_cpf`
    matches on; it superseded 097's `normalizar_documento()` (a CPF's key is
    the same eleven digits either way)."""
    return identificador.chave_busca("cpf", valor)


def clientes_por_cpf(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 185 `social_wiring.clientes_por_cpf(p_org_id, p_cpfs)`, as
    re-keyed by 187."""
    chaves = {k for k in map(_norm, params.get("p_cpfs") or []) if k}
    rows = client.table("clientes").select("*").execute().data or []
    achados = [
        r
        for r in rows
        if str(r.get("org_id")) == str(params["p_org_id"])
        and r.get("cpf")
        and _norm(r["cpf"]) in chaves
    ]
    achados.sort(key=lambda r: (str(r.get("created_at") or ""), str(r.get("id"))))
    return MockSelectBuilder(achados)


def reordenar_negociacao_parcelas(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 195 `social_wiring.reordenar_negociacao_parcelas(p_org_id,
    p_atendimento_id, p_parcela_ids, p_usuario_id)`: refuses unless the ids are
    exactly the atendimento's current parcela set, then sets `ordem` to each
    id's 0-based position. Returns the count of rows whose `ordem` changed."""
    tabela = "atendimento_negociacao_parcelas"
    org, aid = str(params["p_org_id"]), str(params["p_atendimento_id"])
    ids = [str(i) for i in params.get("p_parcela_ids") or []]
    atuais = [
        r
        for r in client.table(tabela).select("*").execute().data or []
        if str(r.get("org_id")) == org and str(r.get("atendimento_id")) == aid
    ]
    if len(set(ids)) != len(ids) or set(ids) != {str(r["id"]) for r in atuais}:
        raise ValueError("22023: a nova ordem deve listar exatamente as parcelas atuais")
    alterados = 0
    for pos, pid in enumerate(ids):
        atual = next(r for r in atuais if str(r["id"]) == pid)
        if atual.get("ordem") != pos:
            client.table(tabela).update(
                {"ordem": pos, "updated_por": params.get("p_usuario_id")}
            ).eq("id", pid).execute()
            alterados += 1
    return MockSelectBuilder([alterados])


def cs_brain_append(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 224 `social_wiring.cs_brain_append(p_brain, p_org, p_block)`:
    one statement appends the block (separated by a rule when the brain already
    has content), bumps `content_version` and returns the new version; over
    200 000 chars the table CHECK raises `check_violation` (nothing truncated);
    an unknown brain / org raises `no_data_found`."""
    brain, org, block = str(params["p_brain"]), str(params["p_org"]), params["p_block"]
    rows = [
        r
        for r in client.table("cs_brains").select("*").execute().data or []
        if str(r.get("id")) == brain and str(r.get("org_id")) == org
    ]
    if not rows:
        raise ValueError("P0002: cs_brain_append: brain not found")
    atual = rows[0]
    content = atual.get("content") or ""
    novo = block if not content.strip() else content + "\n\n---\n\n" + block
    if len(novo) > 200_000:
        raise ValueError('23514: new row violates check constraint "cs_brains_content_check"')
    versao = (atual.get("content_version") or 0) + 1
    client.table("cs_brains").update({"content": novo, "content_version": versao}).eq("id", brain).execute()
    return MockSelectBuilder([versao])


def reservar_transcricao(client: Any, params: dict) -> MockSelectBuilder:
    """`social_wiring.reservar_transcricao(...)` (migrations 225/229, daily caps removed by 343):
    the atomic load gate + insert. Same limits, order and codes as the SQL (transcription-contract.md
    section 3): per user 2 in flight and 120/h; global queue depth 20 (503). No daily usage quota
    (owner 2026-11-14). Refunded rows never count toward the hourly window."""
    tabela = "transcricoes"
    agora = datetime.now(timezone.utc)
    # migration 229: every voice counter sees only origem = 'usuario' (library rows never 429 a voice answer)
    rows = [r for r in (client.table(tabela).select("*").execute().data or []) if (r.get("origem") or "usuario") == "usuario"]

    def quando(r: dict) -> datetime:
        return datetime.fromisoformat(str(r["criado_em"]))

    def nega(codigo: str, http: int, retry: int) -> MockSelectBuilder:
        return MockSelectBuilder([{"ok": False, "codigo": codigo, "http": http, "retry_after_s": retry}])

    def alivio(janela: list[dict], horas: int) -> int:
        mais_antigo = min(quando(r) for r in janela)
        return max(60, int((mais_antigo + timedelta(hours=horas) - agora).total_seconds()) + 1)

    user, org = str(params["p_user"]), str(params["p_org"])
    dur = float(params["p_duracao_s"])
    meus = [r for r in rows if str(r["user_id"]) == user]

    if sum(1 for r in meus if r["status"] in ("na_fila", "processando")) >= 2:
        return nega("limite_usuario", 429, 60)
    hora = [r for r in meus if not r.get("minutos_reembolsados") and quando(r) > agora - timedelta(hours=1)]
    if len(hora) >= 120:
        return nega("limite_usuario", 429, alivio(hora, 1))
    if sum(1 for r in rows if r["status"] in ("na_fila", "processando")) >= 20:
        return nega("fila_cheia", 503, 120)

    row = {
        "id": params["p_id"], "org_id": org, "user_id": user,
        "contexto_tipo": params["p_contexto_tipo"], "contexto_ref": params["p_contexto_ref"],
        "storage_path": params["p_storage_path"], "bytes": params["p_bytes"], "duracao_s": dur,
        "formato": params["p_formato"], "status": "na_fila", "texto": None, "erro_codigo": None,
        "modelo": None, "rtf": None, "criado_em": agora.isoformat(), "iniciado_em": None,
        "concluido_em": None, "audio_apagado_em": None, "minutos_reembolsados": False,
        "hook_aplicado_em": None, "origem": "usuario",
    }
    client.table(tabela).insert(row).execute()
    return MockSelectBuilder([{"ok": True, "row": row}])


def reservar_transcricao_biblioteca(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 229 `social_wiring.reservar_transcricao_biblioteca(...)`: the library lane's
    own gate + insert (geracao-contract 3.4). Counters see only origem = 'biblioteca': <= 180 s
    per reel (422), <= 5 queued/processing (503). No daily budget (migration 343, owner 2026-11-14)."""
    tabela = "transcricoes"
    agora = datetime.now(timezone.utc)
    rows = [r for r in (client.table(tabela).select("*").execute().data or []) if r.get("origem") == "biblioteca"]
    org, dur = str(params["p_org"]), float(params["p_duracao_s"])

    def nega(codigo: str, http: int, retry: int) -> MockSelectBuilder:
        return MockSelectBuilder([{"ok": False, "codigo": codigo, "http": http, "retry_after_s": retry}])

    if dur > 180:
        return nega("reel_longo", 422, 0)
    if sum(1 for r in rows if r["status"] in ("na_fila", "processando")) >= 5:
        return nega("fila_biblioteca_cheia", 503, 120)

    row = {
        "id": params["p_id"], "org_id": org, "user_id": str(params["p_user"]),
        "contexto_tipo": "biblioteca_viral", "contexto_ref": params["p_contexto_ref"],
        "storage_path": params["p_storage_path"], "bytes": params["p_bytes"], "duracao_s": dur,
        "formato": params["p_formato"], "status": "na_fila", "texto": None, "erro_codigo": None,
        "modelo": None, "rtf": None, "criado_em": agora.isoformat(), "iniciado_em": None,
        "concluido_em": None, "audio_apagado_em": None, "minutos_reembolsados": False,
        "hook_aplicado_em": None, "origem": "biblioteca",
    }
    client.table(tabela).insert(row).execute()
    return MockSelectBuilder([{"ok": True, "row": row}])



_LIMITE_CHAVES = frozenset({
    "headline_lotes_dia_usuario", "headlines_sugeridas_por_dia_marca", "roteiros_dia_usuario",
    "legendas_dia_usuario", "chat_mensagens_dia_usuario", "chat_mensagens_dia_org",
})


def cs_limite_geracao_definir(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 361 `social_wiring.cs_limite_geracao_definir(p_org, p_chave, p_valor, p_ator)`: upserts (or, with
    `p_valor` NULL, deletes) the org's `public.org_settings` row and, when the value changed, appends ONE
    `cs_limite_geracao_eventos` row; returns `{anterior, novo, mudou}`. Unknown key / value < 1 raise `22023`."""
    org, chave, valor, ator = str(params["p_org"]), params["p_chave"], params.get("p_valor"), params.get("p_ator")
    if chave not in _LIMITE_CHAVES or (valor is not None and valor < 1):
        raise ValueError("22023: cs_limite_geracao_definir: invalid argument")
    linhas = [
        r for r in client.table("org_settings").select("*").execute().data or []
        if str(r.get("org_id")) == org and r.get("key") == chave
    ]
    texto = str(linhas[0].get("value") or "") if linhas else ""
    anterior = int(texto) if texto.isdigit() and 1 <= int(texto) <= 999_999_999 else None
    if valor is None:
        client.table("org_settings").delete().eq("org_id", org).eq("key", chave).execute()
    elif linhas:
        client.table("org_settings").update({"value": str(valor)}).eq("org_id", org).eq("key", chave).execute()
    else:
        client.table("org_settings").insert(
            {"org_id": org, "key": chave, "value": str(valor), "is_secret": False}
        ).execute()
    mudou = anterior != valor
    if mudou:
        client.table("cs_limite_geracao_eventos").insert({
            "org_id": org, "chave": chave, "evento": "limite_restaurado" if valor is None else "limite_definido",
            "valor_anterior": anterior, "valor_novo": valor, "ator_id": ator,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }).execute()
    return MockSelectBuilder([{"anterior": anterior, "novo": valor, "mudou": mudou}])


def _uma(client: Any, tabela: str, **filtros: Any) -> list[dict]:
    return [r for r in client.table(tabela).select("*").execute().data or []  # postgrest-unbounded-ok: in-memory test double
            if all(str(r.get(k)) == str(v) for k, v in filtros.items())]


def empresa_socio_registrar(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 434 `social_wiring.empresa_socio_registrar(...)`: the participation row (insert, update, or revive a dismissed one) AND one
    `empresa_eventos` row in one call; an unchanged link returns `{id, evento: null}` and writes nothing. A person / company of another org
    raises by name (`pessoa_nao_encontrada` / `empresa_nao_encontrada`)."""
    org, empresa, cliente = str(params["p_org"]), str(params["p_empresa"]), str(params["p_cliente"])
    if not _uma(client, "empresas", id=empresa, org_id=org):
        raise ValueError("P0002: empresa_nao_encontrada")
    if not _uma(client, "clientes", id=cliente, org_id=org):
        raise ValueError("P0002: pessoa_nao_encontrada")
    novo = {"papeis": list(params["p_papeis"]), "participacao_pct": params.get("p_pct"), "desde": params.get("p_desde"), "ate": params.get("p_ate")}
    [atual] = _uma(client, "cliente_empresa_participacoes", cliente_id=cliente, empresa_id=empresa) or [None]
    if atual is None:
        pid = str(uuid4())
        client.table("cliente_empresa_participacoes").insert({"id": pid, "org_id": org, "cliente_id": cliente, "empresa_id": empresa,
                                                              "origem": "manual", "descartado_em": None, **novo}).execute()
        evento = "socio_vinculado"
    else:
        pid = atual["id"]
        if all(atual.get(k) == v for k, v in novo.items()) and not atual.get("descartado_em"):
            return MockSelectBuilder([{"id": pid, "evento": None}])
        evento = "socio_vinculado" if atual.get("descartado_em") else "socio_alterado"
        client.table("cliente_empresa_participacoes").update({**novo, "descartado_em": None, "descartado_por": None}).eq("id", pid).execute()
    client.table("empresa_eventos").insert({"id": str(uuid4()), "org_id": org, "empresa_id": empresa, "evento": evento, "cliente_id": cliente,
                                            "dados": novo, "por": params.get("p_por"),
                                            "quando": datetime.now(timezone.utc).isoformat()}).execute()
    return MockSelectBuilder([{"id": pid, "evento": evento}])


def empresa_socio_desvincular(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 434 `social_wiring.empresa_socio_desvincular(...)`: dismisses the link in force and appends `socio_desvinculado`."""
    org, empresa, cliente = str(params["p_org"]), str(params["p_empresa"]), str(params["p_cliente"])
    linhas = [r for r in _uma(client, "cliente_empresa_participacoes", org_id=org, cliente_id=cliente, empresa_id=empresa) if not r.get("descartado_em")]
    if not linhas:
        return MockSelectBuilder([{"id": None, "evento": None}])
    agora = datetime.now(timezone.utc).isoformat()
    client.table("cliente_empresa_participacoes").update({"descartado_em": agora, "descartado_por": params.get("p_por")}).eq("id", linhas[0]["id"]).execute()
    client.table("empresa_eventos").insert({"id": str(uuid4()), "org_id": org, "empresa_id": empresa, "evento": "socio_desvinculado",
                                            "cliente_id": cliente, "dados": {}, "por": params.get("p_por"), "quando": agora}).execute()
    return MockSelectBuilder([{"id": linhas[0]["id"], "evento": "socio_desvinculado"}])


def _historico_dono(client: Any, org: str, codigo: str, acao: str, por: Any, chave: str, dados: dict) -> None:
    client.table("imovel_historico").insert({"id": str(uuid4()), "org_id": org, "codigo_canonical": codigo,
                                             "ocorrido_em": datetime.now(timezone.utc).isoformat(),
                                             "origem": "usuario" if por else "sistema", "acao": acao, "campo": "proprietario",
                                             chave: dados, "ator_user_id": por}).execute()


def imovel_proprietario_vincular(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 436 `social_wiring.imovel_proprietario_vincular(...)`: an owner in force is left as it is (`evento: null`); a soft-deleted
    pair is revived only when `p_reviver`; else a new row. The row AND one `imovel_historico` `proprietario_vinculado` in one call."""
    org, codigo = str(params["p_org"]), str(params["p_codigo"]).strip().upper()
    cliente, empresa = params.get("p_cliente"), params.get("p_empresa")
    if (cliente is None) == (empresa is None):
        raise ValueError("22023: dono_pessoa_xor_empresa")
    if not _uma(client, "imovel_registry", org_id=org, codigo_canonical=codigo):
        raise ValueError("P0002: imovel_nao_encontrado")
    if cliente and not _uma(client, "clientes", id=cliente, org_id=org):
        raise ValueError("P0002: pessoa_nao_encontrada")
    if empresa and not _uma(client, "empresas", id=empresa, org_id=org):
        raise ValueError("P0002: empresa_nao_encontrada")
    coluna, valor = ("cliente_id", str(cliente)) if cliente else ("empresa_id", str(empresa))
    linhas = _uma(client, "imovel_proprietarios", org_id=org, codigo=codigo, **{coluna: valor})
    vivo = next((r for r in linhas if r.get("deleted_at") is None), None)
    if vivo is not None:
        return MockSelectBuilder([{"id": vivo["id"], "evento": None}])
    morto = max(linhas, key=lambda r: str(r.get("created_at") or ""), default=None)
    if morto is not None and not params.get("p_reviver"):
        return MockSelectBuilder([{"id": None, "evento": None}])
    origem, por = params["p_origem"], params.get("p_por")
    processo = params.get("p_processo") if origem == "venda" else None
    if morto is not None:
        rid = morto["id"]
        client.table("imovel_proprietarios").update({"deleted_at": None, "origem": origem, "processo_id": processo, "created_by": por}).eq(
            "id", rid).execute()
    else:
        rid = str(uuid4())
        client.table("imovel_proprietarios").insert({"id": rid, "org_id": org, "codigo": codigo, "cliente_id": cliente, "empresa_id": empresa,
                                                     "origem": origem, "processo_id": processo, "created_by": por,
                                                     "created_at": datetime.now(timezone.utc).isoformat(), "deleted_at": None}).execute()
    _historico_dono(client, org, codigo, "proprietario_vinculado", por, "valor_novo",
                    {"proprietario_id": rid, "tipo": "pessoa" if cliente else "empresa", "cliente_id": cliente, "empresa_id": empresa,
                     "origem": origem, "processo_id": params.get("p_processo")})
    return MockSelectBuilder([{"id": rid, "evento": "proprietario_vinculado"}])


def imovel_proprietario_desvincular(client: Any, params: dict) -> MockSelectBuilder:
    """Migration 436 `social_wiring.imovel_proprietario_desvincular(...)`: soft-deletes the row in force and appends
    `proprietario_desvinculado`; nothing in force => `{id: null, evento: null}`."""
    org, rid = str(params["p_org"]), str(params["p_id"])
    [r] = [x for x in _uma(client, "imovel_proprietarios", org_id=org, id=rid) if x.get("deleted_at") is None] or [None]
    if r is None:
        return MockSelectBuilder([{"id": None, "evento": None}])
    client.table("imovel_proprietarios").update({"deleted_at": datetime.now(timezone.utc).isoformat()}).eq("id", rid).execute()
    _historico_dono(client, org, str(r["codigo"]), "proprietario_desvinculado", params.get("p_por"), "valor_anterior",
                    {"proprietario_id": rid, "tipo": "pessoa" if r.get("cliente_id") else "empresa", "cliente_id": r.get("cliente_id"),
                     "empresa_id": r.get("empresa_id"), "origem": r.get("origem"), "processo_id": r.get("processo_id")})
    return MockSelectBuilder([{"id": rid, "evento": "proprietario_desvinculado"}])
