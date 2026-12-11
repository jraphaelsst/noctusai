"""input_fingerprint: pay only for work whose input (or scope) changed."""
from noctusai_lib.primitives.input_fingerprint import (
    Item, fingerprint, is_current, plan_work,
)

ESC = ("openai", "m1")


def test_fingerprint_is_stable_and_normalised():
    assert fingerprint("  casa  ") == fingerprint("casa")
    assert fingerprint("é") == fingerprint("é")  # NFC
    assert fingerprint("Casa") != fingerprint("casa")


def test_current_needs_sha_scope_and_result():
    sha = fingerprint("x")
    ok = dict(texto="x", sha_guardado=sha, escopo=ESC, escopo_guardado=ESC)
    assert is_current(**ok)
    assert not is_current(**{**ok, "texto": "y"})
    assert not is_current(**{**ok, "sha_guardado": None})
    assert not is_current(**{**ok, "escopo_guardado": ("gemini", "m1")})
    assert not is_current(**{**ok, "tem_resultado": False})


def test_plan_splits_spend_reuse_and_empty():
    plan = plan_work(
        [
            Item("feito", "a", fingerprint("a"), ESC, True),
            Item("mudou", "b2", fingerprint("b"), ESC, True),
            Item("novo", "c"),
            Item("vazio", "  "),
            Item("orfao", None, fingerprint("d"), ESC, True),
        ],
        escopo=ESC,
    )
    assert plan.reaproveitados == ["feito"]
    assert {t.chave: t.refazendo for t in plan.todo} == {"mudou": True, "novo": False}
    assert plan.vazios == ["vazio", "orfao"] and plan.orfaos == ["orfao"]
    assert {t.chave: t.sha for t in plan.todo}["mudou"] == fingerprint("b2")


def test_forcar_redoes_everything_with_text_only():
    plan = plan_work(
        [Item("a", "a", fingerprint("a"), ESC, True), Item("v", "")], escopo=ESC, forcar=True
    )
    assert [t.chave for t in plan.todo] == ["a"] and plan.vazios == ["v"]
