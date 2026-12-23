"""The operator's commands for the key: what cannot be undone is refused, and two copies are enough to bring it back."""
from __future__ import annotations

import json
import shutil

import pytest

from noctusai_lib.security.field_crypto import FakeKeyStore

from app.portal.key_ops import main


class Desk:
    def __init__(self, root) -> None:
        self.root, self.store = root, FakeKeyStore()
        self.file = root / "chave.json"
        self.env = {f"NOCTUS_FIELD_CRYPTO_{n}": str(root / d) for n, d in
                    (("SHARE_DIR_A", "a"), ("SHARE_DIR_B", "b"), ("OWNER_EXPORT_DIR", "dono"))}

    def run(self, command: str, **env) -> int:
        return main([command, "--arquivo", str(self.file)], store=lambda: self.store, env={**self.env, **env})


@pytest.fixture
def desk(tmp_path) -> Desk:
    return Desk(tmp_path)


def test_create_leaves_one_copy_of_each_ring_in_each_place_and_prints_no_key(desk, capsys):
    assert desk.run("criar") == 0
    out = capsys.readouterr()
    assert json.loads(out.out)["igual_a_chave_em_uso"] is True
    assert [len(list((desk.root / d).glob("*.share"))) for d in ("a", "b", "dono")] == [2, 2, 2]
    assert desk.file.stat().st_mode & 0o777 == 0o600
    secrets = [k["secret"] for ring in ("mk", "indice") for k in json.loads(desk.file.read_text())[ring]["keys"]]
    assert secrets and not [s for s in secrets if s in out.out + out.err]


def test_a_second_key_is_never_made(desk, capsys):
    desk.run("criar")
    first = desk.file.read_text()
    assert desk.run("criar") == 1 and desk.file.read_text() == first
    desk.file.unlink()
    assert desk.run("criar") == 1 and not desk.file.exists()
    assert "recuperar" in capsys.readouterr().err


def test_too_few_places_is_refused_and_no_key_is_left(desk):
    assert desk.run("criar", NOCTUS_FIELD_CRYPTO_SHARE_DIR_B="") == 1
    assert not desk.file.exists() and desk.store.listar_custodias() == []


def test_the_server_is_gone_the_second_place_and_the_owner_bring_it_back(desk):
    desk.run("criar")
    before = desk.file.read_text()
    desk.file.unlink()
    shutil.rmtree(desk.root / "a")
    shutil.copytree(desk.root / "dono", desk.root / "a")  # the owner's copies, put where the server's were
    assert desk.run("recuperar") == 0
    assert json.loads(desk.file.read_text())["mk"]["keys"][0]["secret"] == json.loads(before)["mk"]["keys"][0]["secret"]


def test_one_copy_alone_brings_nothing_back(desk):
    desk.run("criar")
    desk.file.unlink()
    shutil.rmtree(desk.root / "a")
    assert desk.run("recuperar") == 1 and not desk.file.exists()


def test_recover_never_writes_over_a_key_in_use(desk):
    desk.run("criar")
    before = desk.file.read_text()
    assert desk.run("recuperar") == 1 and desk.file.read_text() == before


def test_the_check_fails_when_a_copy_is_missing(desk):
    desk.run("criar")
    assert desk.run("conferir") == 0
    shutil.rmtree(desk.root / "b")
    assert desk.run("conferir") == 1


def test_the_check_fails_when_the_key_in_use_is_another_one(desk, tmp_path):
    desk.run("criar")
    other = Desk(tmp_path / "outra")
    other.root.mkdir()
    other.run("criar")
    desk.file.write_text(other.file.read_text())
    assert desk.run("conferir") == 1
