"""Step 1 of making swap suggestions reliable (2026-12-08 evaluation on live data).

Pins four behaviours:
* a listing out of the market (delisted in Vista, rental only, owner does not accept a swap) is never matched,
  and the run says why;
* a pair a person decided stays decided in BOTH orientations, and a stale reverse suggestion is pruned;
* the Vista sync offers every listing Vista marks as accepting a swap, and pauses/reactivates only its own rows;
* the daily job is registered and one org failing does not stop the others.

The client is an in-memory PostgREST stand-in passed as the argument the code already takes; nothing of ours is
patched. Its `range` is honest, because the code pages past the 1000-row cap.
"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from uuid import UUID

from app.modules.permutas import adapter
from app.modules.permutas import scheduler as job
from app.modules.permutas import service as svc
from app.modules.permutas.vista_sync import sincronizar_vista

ORG = UUID("00000000-0000-4000-8000-0000000000cc")


class _Q:
    def __init__(self, db: "_Db", table: str):
        self.db, self.table, self.preds, self.op, self.payload = db, table, [], "select", None
        self.ordem: list[str] = []
        self.faixa: tuple[int, int] | None = None

    def select(self, *_a, **_k):
        return self

    def order(self, col, *_a, **_k):
        self.ordem.append(col)
        return self

    def range(self, start, end):
        self.faixa = (start, end)
        return self

    def eq(self, col, val):
        self.preds.append(lambda r, c=col, v=val: str(r.get(c)) == str(v))
        return self

    def neq(self, col, val):
        self.preds.append(lambda r, c=col, v=val: str(r.get(c)) != str(v))
        return self

    def in_(self, col, vals):
        vals = {str(v) for v in vals}
        self.preds.append(lambda r, c=col: str(r.get(c)) in vals)
        return self

    def upsert(self, rows, on_conflict=None):
        self.op, self.payload = "upsert", rows
        return self

    def insert(self, rows):
        self.op, self.payload = "insert", rows
        return self

    def update(self, patch):
        self.op, self.payload = "update", patch
        return self

    def delete(self):
        self.op = "delete"
        return self

    def execute(self):
        rows = self.db.rows.setdefault(self.table, [])
        if self.op in ("upsert", "insert"):
            novos = [{"id": f"novo-{len(rows) + i}", **r} for i, r in enumerate(self.payload)]
            rows.extend(novos)
            return SimpleNamespace(data=novos)
        hit = [r for r in rows if all(p(r) for p in self.preds)]
        if self.op == "update":
            for r in hit:
                r.update(self.payload)
            return SimpleNamespace(data=[dict(r) for r in hit])
        if self.op == "delete":
            self.db.rows[self.table] = [r for r in rows if r not in hit]
            return SimpleNamespace(data=[dict(r) for r in hit])
        for col in reversed(self.ordem):
            hit = sorted(hit, key=lambda r, c=col: str(r.get(c)))
        if self.faixa:
            hit = hit[self.faixa[0]:self.faixa[1] + 1]
        return SimpleNamespace(data=[dict(r) for r in hit])


class _Db:
    def __init__(self, **rows):
        self.rows = rows

    def schema(self, _s):
        return self

    def table(self, t):
        return _Q(self, t)


def _ativo(id_, codigo, tel, origem="manual", status="ativo"):
    return {"id": id_, "org_id": str(ORG), "natureza": "imovel", "imovel_codigo": codigo,
            "status": status, "origem": origem, "proprietario_telefone": tel}


def _imovel(codigo, categoria="Apartamento", valor=1_000_000, status="Venda", aceita=None):
    return {"codigo": codigo, "org_id": str(ORG), "categoria": categoria, "valor_venda": valor,
            "bairro": "Tamboré", "cidade": "Barueri", "uf": "SP", "status": status, "aceita_permuta": aceita}


def _registro(codigo, ativo_no_vista):
    return {"org_id": str(ORG), "codigo_canonical": codigo.upper(), "ativo_no_vista": ativo_no_vista}


# ── Availability ────────────────────────────────────────────────────────────


def test_motivo_indisponivel():
    assert adapter.motivo_indisponivel(_imovel("A"), None) is None
    assert adapter.motivo_indisponivel(_imovel("A"), _registro("A", True)) is None
    assert adapter.motivo_indisponivel(_imovel("A"), _registro("A", False)) == "fora_do_vista"
    assert adapter.motivo_indisponivel(_imovel("A", status="Aluguel"), None) == "so_aluguel"
    assert adapter.motivo_indisponivel(_imovel("A", status="Venda e Aluguel"), None) is None
    assert adapter.motivo_indisponivel(_imovel("A", aceita=False), None) == "nao_aceita_permuta"
    # NULL is "unknown", never "no".
    assert adapter.motivo_indisponivel(_imovel("A", aceita=None), None) is None


def _db_quatro():
    # Four same-type, same-place listings of four owners: every pair would match if all were available.
    return _Db(
        permuta_ativos=[
            _ativo("a1", "A1", "11900000001"),
            _ativo("a2", "A2", "11900000002"),
            _ativo("fora", "F1", "11900000003"),
            _ativo("aluguel", "L1", "11900000004"),
            _ativo("nao", "N1", "11900000005"),
        ],
        permuta_interesses=[],
        imoveis=[
            _imovel("A1"), _imovel("A2"), _imovel("F1"),
            _imovel("L1", status="Aluguel"), _imovel("N1", aceita=False),
        ],
        imovel_registry=[_registro("A1", True), _registro("F1", False)],
        permuta_matches=[],
    )


def test_indisponiveis_nunca_entram_no_matching_e_sao_reportados():
    db = _db_quatro()
    r = svc.gerar_matches(db, ORG)

    envolvidos = {i for m in db.rows["permuta_matches"] for i in (m["ativo_origem_id"], m["ativo_destino_id"])}
    assert envolvidos <= {"a1", "a2"}
    assert r["imoveis_avaliados"] == 2
    assert r["imoveis_indisponiveis"] == {"F1": "fora_do_vista", "L1": "so_aluguel", "N1": "nao_aceita_permuta"}


# ── Decided pairs, both orientations ───────────────────────────────────────


def test_par_decidido_na_orientacao_inversa_nao_volta_e_a_duplicata_e_podada():
    db = _db_quatro()
    # A broker rejected the pair stored as a2 → a1 (the non-canonical orientation, as legacy rows often are),
    # and an older run left the canonical a1 → a2 as a fresh suggestion.
    db.rows["permuta_matches"] = [
        {"id": "dec", "org_id": str(ORG), "ativo_origem_id": "a2", "ativo_destino_id": "a1",
         "etapa": "rejeitado", "origem": "motor"},
        {"id": "dup", "org_id": str(ORG), "ativo_origem_id": "a1", "ativo_destino_id": "a2",
         "etapa": "sugerido", "origem": "motor"},
    ]
    r = svc.gerar_matches(db, ORG)

    restantes = {m["id"]: m for m in db.rows["permuta_matches"]}
    assert set(restantes) == {"dec"}
    assert restantes["dec"]["etapa"] == "rejeitado"
    assert r["encontrados"] == 1 and r["gravados"] == 0 and r["protegidos"] == 1
    assert r["removidos_obsoletos"] == 1


# ── Vista sync ──────────────────────────────────────────────────────────────


def _db_vista():
    return _Db(
        imoveis=[
            _imovel("V1", aceita=True),                     # available, not registered → inserted
            _imovel("V2", aceita=True),                     # already registered by a person → untouched
            _imovel("V3", aceita=True, status="Aluguel"),   # rental only → not inserted
            _imovel("V4", aceita=True),                     # delisted → not inserted, its vista row paused
            _imovel("V5", aceita=True),                     # back on the market → its paused vista row reactivated
            _imovel("V6", aceita=None),                     # Vista never said → not offered
        ],
        imovel_registry=[_registro("V4", False), _registro("V5", True)],
        permuta_ativos=[
            _ativo("p2", "V2", "11900000002", origem="manual", status="pausado"),
            _ativo("p4", "V4", None, origem="vista", status="ativo"),
            _ativo("p5", "V5", None, origem="vista", status="pausado"),
            _ativo("p7", "V7", None, origem="vista", status="ativo"),  # Vista dropped the flag → paused
            _ativo("p8", "V8", "11900000008", origem="permutas_legacy", status="ativo"),  # never touched here
        ],
    )


def test_sincronizar_vista_insere_pausa_e_reativa_so_o_que_e_seu():
    db = _db_vista()
    r = sincronizar_vista(db, ORG)

    por_codigo = {a["imovel_codigo"]: a for a in db.rows["permuta_ativos"]}
    assert r == {"inseridos": 1, "pausados": 2, "reativados": 1}
    assert por_codigo["V1"]["origem"] == "vista" and por_codigo["V1"]["status"] == "ativo"
    assert por_codigo["V1"]["natureza"] == "imovel"
    assert "V3" not in por_codigo and "V6" not in por_codigo
    assert por_codigo["V2"]["status"] == "pausado"   # a person's row: their call
    assert por_codigo["V4"]["status"] == "pausado"
    assert por_codigo["V5"]["status"] == "ativo"
    assert por_codigo["V7"]["status"] == "pausado"
    assert por_codigo["V8"]["status"] == "ativo"


def test_sincronizar_vista_e_idempotente():
    db = _db_vista()
    sincronizar_vista(db, ORG)
    assert sincronizar_vista(db, ORG) == {"inseridos": 0, "pausados": 0, "reativados": 0}


def test_leitura_vazia_do_catalogo_nao_pausa_nada():
    db = _db_vista()
    db.rows["imoveis"] = []
    assert sincronizar_vista(db, ORG) == {"inseridos": 0, "pausados": 0, "reativados": 0}
    assert {a["status"] for a in db.rows["permuta_ativos"] if a["origem"] == "vista"} == {"ativo", "pausado"}


async def _nao_chamado(*_a, **_k):
    raise AssertionError("embedder must not run in this test")


#: DI seams for tests that are not about embeddings: no real provider is ever resolved or called.
_SEM_PROVEDOR = {"provider_resolver": lambda _org: "openai", "embedder": _nao_chamado}


# ── Daily job ───────────────────────────────────────────────────────────────


def test_job_registrado_no_scheduler():
    from noctusai_lib.api import scheduler as seed_scheduler

    seed_scheduler.reset_for_testing()
    job.configure()
    spec = next(s for s in seed_scheduler.job_specs() if s.job == job.JOB_MATCHING)
    assert spec.cron == job.CRON_MATCHING
    seed_scheduler.reset_for_testing()


def test_uma_org_falhando_nao_para_as_outras():
    boa = _db_quatro()

    class _Quebrado(_Db):
        def table(self, t):
            raise RuntimeError("boom")

    saida = job.rodar(boa, [str(ORG)], **_SEM_PROVEDOR)
    assert saida[str(ORG)]["gravados"] >= 1
    falha = job.rodar(_Quebrado(), ["outra"], **_SEM_PROVEDOR)
    assert "erro" in falha["outra"]


def test_matching_diario_roda_com_fontes_injetadas():
    db = _db_quatro()
    asyncio.run(job.matching_diario(lambda: (db, [str(ORG)]), sementes=_SEM_PROVEDOR))
    assert db.rows["permuta_matches"]


# ── Step 2: embeddings in the daily run ─────────────────────────────────────


def _db_com_desejo():
    """a1 states a want, a2 states none: a1 can be vectorised, a2 cannot (by design)."""
    db = _db_quatro()
    db.rows["permuta_interesses"] = [
        {"id": "i1", "ativo_id": "a1", "org_id": str(ORG), "tipo": "imovel", "observacoes": "quintal amplo"},
    ]
    return db


def test_job_embute_pendentes_entre_o_sync_e_o_matching_e_conta_sem_texto():
    db = _db_com_desejo()
    chamadas: list[int] = []

    async def embedder(textos, **_k):
        chamadas.append(len(textos))
        return [[0.0] * 1536 for _ in textos]

    saida = job.rodar(db, [str(ORG)], provider_resolver=lambda _o: "openai", embedder=embedder)

    v = saida[str(ORG)]["vetores"]
    assert v["disponivel"] is True and v["processados"] == 1
    assert v["sem_texto"] >= 1 and v["provedor"] == "openai"
    assert chamadas == [2]
    assert saida[str(ORG)]["gravados"] >= 1   # matching still ran after embedding


def test_falha_de_embedding_nao_para_o_matching_e_e_reportada():
    db = _db_com_desejo()

    async def quebrado(_textos, **_k):
        raise RuntimeError("chave ausente")

    saida = job.rodar(db, [str(ORG)], provider_resolver=lambda _o: "openai", embedder=quebrado)

    v = saida[str(ORG)]["vetores"]
    assert v["disponivel"] is False
    assert v["motivo"].startswith("semantic layer unavailable:") and "chave ausente" in v["motivo"]
    assert v["ativos_sem_vetor"] == 5
    assert saida[str(ORG)]["gravados"] >= 1 and "erro" not in saida[str(ORG)]


def test_embutir_pendentes_atribui_o_custo_ao_processo_permutas_embeddings():
    from noctusai_lib.integrations.llm import attribution

    vistos: list[str | None] = []

    async def embedder(textos, **_k):
        vistos.append(attribution.current_attribution().feature)
        return [[0.0] * 1536 for _ in textos]

    from app.modules.permutas import embeddings as emb

    asyncio.run(emb.embutir_pendentes(_db_com_desejo(), ORG, provider_resolver=lambda _o: "openai", embedder=embedder))
    assert vistos == ["permutas.embeddings"]
