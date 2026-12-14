"""`check_config_sem_tela` -- an owner/admin config or permission endpoint with no screen.

WHY (2026-12-10, N=3 in one day, assistant product): pre-venda `PUT /equipe/{user_id}`, `PUT /configuracao` and the
owner-only processos command `processo_arquivado` shipped with an endpoint and no screen; each was fixed by writing to the
prod DB by hand. Both directions are pinned (detect / pass when consumed / pass with marker / ratchet) -- a detector that has
only seen a clean tree is unproven.
KB § PATTERNS/frontend/product-internal-wiring.md § Settings need a screen
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev.compliance import (  # noqa: E402
    check_config_sem_tela,
    config_sem_tela_stale_baseline,
    refresh_config_sem_tela_baseline,
)

REPO = Path(__file__).resolve().parents[3]

ROUTER = '''
from noctusai_lib.api.access_tiers import make_router
router = make_router(tier="service", prefix="/api/assistant/pre-venda")

{marker}@router.put("/equipe/{{user_id}}")
async def put_equipe(user_id: str):
    return {{}}

@router.get("/equipe")
async def get_equipe():
    return {{}}

@router.post("/leads")
async def post_lead():
    return {{}}
'''

FE_PUT = '''
const BASE = "/api/pre-venda";
export const salvarPapeis = (id: string, body: unknown) => api.put(`${BASE}/equipe/${id}`, body);
'''


def _w(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _be(root: Path, marker: str = "") -> None:
    _w(root, "products/sw/backend/app/modules/pre_venda/router.py", ROUTER.format(marker=marker))


def _baseline(root: Path, entries: list[str]) -> None:
    _w(root, "mcp/noctusai/tests/config_sem_tela_baseline.json", json.dumps({"entries": entries}))


class TestDetects:
    def test_config_path_write_without_screen_is_flagged(self, tmp_path):
        _be(tmp_path)
        issues = check_config_sem_tela(repo_root=tmp_path)
        assert len(issues) == 1
        assert issues[0]["severity"] == "high"
        assert "PUT /api/assistant/pre-venda/equipe/{}" in issues[0]["issue"]
        assert "NOC-REMEDIATE[config-sem-tela]" in issues[0]["issue"]  # the fix is in the message

    def test_reads_and_plain_writes_are_not_candidates(self, tmp_path):
        _be(tmp_path)
        text = "\n".join(i["issue"] for i in check_config_sem_tela(repo_root=tmp_path))
        assert "GET" not in text and "/leads" not in text

    def test_owner_guard_in_handler_is_flagged_without_a_config_path(self, tmp_path):
        _w(tmp_path, "products/sw/backend/app/r.py", '''
from fastapi import APIRouter
router = APIRouter(prefix="/api/x")
@router.post("/arquivar")
def arquivar(caller):
    if not caller.is_dono:
        raise proibido()
''')
        issues = check_config_sem_tela(repo_root=tmp_path)
        assert [i["issue"].split("`")[1] for i in issues] == ["sw:POST /api/x/arquivar"]

    def test_owner_only_command_in_role_table_is_flagged(self, tmp_path):
        _w(tmp_path, "products/sw/backend/app/domain.py", '''
ACESSO_DO_EVENTO: dict[str, str] = {
    "comentario_adicionado": "corretor_p",
    "processo_arquivado": "dono",
}
''')
        issues = check_config_sem_tela(repo_root=tmp_path)
        assert [i["issue"].split("`")[1] for i in issues] == ["sw:CMD processo_arquivado"]


class TestPasses:
    def test_consumed_by_a_frontend_call_through_the_bff_base(self, tmp_path):
        _be(tmp_path)
        _w(tmp_path, "products/assistant/frontend/src/leads/api.ts", FE_PUT)
        assert check_config_sem_tela(repo_root=tmp_path) == []

    def test_verb_must_match(self, tmp_path):
        """A GET of the same path is not a screen that edits it -- the `/configuracao` case (read-only Configuracoes)."""
        _be(tmp_path)
        _w(tmp_path, "products/assistant/frontend/src/leads/api.ts",
           'const BASE = "/api/pre-venda";\nexport const ler = () => api.get(`${BASE}/equipe/${id}`);\n')
        assert len(check_config_sem_tela(repo_root=tmp_path)) == 1

    def test_const_identifier_and_ternary_first_arg_resolve(self, tmp_path):
        _be(tmp_path)
        _w(tmp_path, "products/assistant/frontend/src/a.ts",
           'const URL = `/api/pre-venda/equipe/${id}`;\nexport const f = () => api.put(ok ? URL : "/api/pre-venda/other", {});\n')
        assert check_config_sem_tela(repo_root=tmp_path) == []

    def test_test_and_golden_files_do_not_count_as_a_screen(self, tmp_path):
        _be(tmp_path)
        _w(tmp_path, "products/assistant/frontend/src/leads/api.test.ts", FE_PUT)
        _w(tmp_path, "products/assistant/frontend/src/leads/__goldens__/g.ts", FE_PUT)
        assert len(check_config_sem_tela(repo_root=tmp_path)) == 1

    def test_command_consumed_when_the_name_is_a_frontend_literal(self, tmp_path):
        _w(tmp_path, "products/sw/backend/app/domain.py", 'ACESSO = {\n    "a": "staff",\n    "processo_arquivado": "dono",\n}\n')
        _w(tmp_path, "products/assistant/frontend/src/b.tsx", 'send("processo_arquivado");\n')
        assert check_config_sem_tela(repo_root=tmp_path) == []

    def test_reasoned_marker_passes(self, tmp_path):
        _be(tmp_path, "# NOC-REMEDIATE[config-sem-tela]: screen lands with Configuracoes; tracked: feat/assistant-configuracoes -- 2026-12-10\n")
        assert check_config_sem_tela(repo_root=tmp_path) == []

    def test_marker_without_a_tracking_destination_does_not_count(self, tmp_path):
        _be(tmp_path, "# NOC-REMEDIATE[config-sem-tela]: later -- 2026-12-10\n")
        assert len(check_config_sem_tela(repo_root=tmp_path)) == 1


class TestRatchet:
    def test_baselined_entry_is_tolerated_a_new_one_blocks(self, tmp_path):
        _be(tmp_path)
        _baseline(tmp_path, ["sw:PUT /api/assistant/pre-venda/equipe/{}"])
        assert check_config_sem_tela(repo_root=tmp_path) == []
        _w(tmp_path, "products/sw/backend/app/other.py", '@router.put("/configuracao")\ndef f():\n    pass\n')
        assert [i["issue"].split("`")[1] for i in check_config_sem_tela(repo_root=tmp_path)] == ["sw:PUT /configuracao"]

    def test_refresh_first_run_records_then_only_shrinks(self, tmp_path):
        _be(tmp_path)
        assert refresh_config_sem_tela_baseline(repo_root=tmp_path) == ["sw:PUT /api/assistant/pre-venda/equipe/{}"]
        # a new offender is never ratified by a refresh
        _w(tmp_path, "products/sw/backend/app/other.py", '@router.put("/configuracao")\ndef f():\n    pass\n')
        assert refresh_config_sem_tela_baseline(repo_root=tmp_path) == ["sw:PUT /api/assistant/pre-venda/equipe/{}"]
        # a screen lands -> the entry retires and the refresh drops it
        _w(tmp_path, "products/assistant/frontend/src/leads/api.ts", FE_PUT)
        assert config_sem_tela_stale_baseline(repo_root=tmp_path) == ["sw:PUT /api/assistant/pre-venda/equipe/{}"]
        assert refresh_config_sem_tela_baseline(repo_root=tmp_path) == []

    def test_asleep_product_is_not_scanned(self, tmp_path):
        _be(tmp_path)
        _w(tmp_path, "deploy/fleet/active-scope.txt", "other\n")
        assert check_config_sem_tela(repo_root=tmp_path) == []


class TestRealTree:
    def test_real_tree_is_clean_against_the_committed_baseline_and_fast(self):
        t = time.time()
        issues = check_config_sem_tela(repo_root=REPO)
        assert issues == [], [i["issue"][:90] for i in issues]
        assert time.time() - t < 6  # ~1s warm; slack for a cold disk cache

    def test_known_cases_are_named_in_the_baseline(self):
        entries = json.loads((REPO / "mcp/noctusai/tests/config_sem_tela_baseline.json").read_text())["entries"]
        # pre-venda equipe/configuracao + processo_arquivado/desarquivado got screens (screen-standard step 1) -> left the ratchet.
        for k in ("social-wiring:CMD processo_reaberto", "social-wiring:PUT /api/leads/ad-intake/config",
                  "social-wiring:PUT /api/notificacoes/envio/config"):
            assert k in entries
        for gone in ("social-wiring:PUT /api/assistant/pre-venda/equipe/{}", "social-wiring:PUT /api/assistant/pre-venda/configuracao",
                     "social-wiring:CMD processo_arquivado"):
            assert gone not in entries


class TestRoleLabelMapsAreNotCommandTables:
    """18281f344 regression: `PAPEL_DO_DESTINATARIO` (notice key -> human-readable recipient LABEL, used in a message prefix) and
    `_PAPEL_DO_ORG_ROLE` (org role -> role name) hold "dono" as a prose/translated value, not an owner-only command gate."""

    def test_label_map_with_dono_values_is_not_flagged(self, tmp_path):
        _w(tmp_path, "products/sw/backend/app/avisos.py", '''
PAPEL_DO_DESTINATARIO: dict[str, str] = {
    "responsavel_mudou": "responsável da etapa", "etapa_mudou": "corretor",
    "minuta_aprovada": "dono", "proposta_registrada": "dono",
}
_PAPEL_DO_ORG_ROLE = {"owner": "dono", "admin": "admin"}
''')
        assert check_config_sem_tela(repo_root=tmp_path) == []
