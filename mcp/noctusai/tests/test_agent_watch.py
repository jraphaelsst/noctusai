"""Colocated tests for noctus.dev.agent_watch (scaffolded) - core driven through the
executor seam; nothing in this repo is monkeypatched."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import agent_watch as mod  # noqa: E402


class TestAgentWatch:
    def test_core_through_the_seam(self):
        def seam():
            return {"rows": [1]}

        out = mod.agent_watch(executor=seam)
        assert out == {"ok": True, "status": "ok", "rows": [1]}


    def test_failing_executor_is_not_ok(self):
        def seam():
            return {"ok": False, "status": "error", "error": "boom"}

        assert mod.agent_watch(executor=seam)["ok"] is False

    def test_registered_under_the_dev_namespace(self):
        seen = {}

        class _Server:
            def tool(self, *, name, description):
                seen["name"], seen["description"] = name, description
                return lambda fn: fn

        mod.register(_Server())
        assert seen["name"] == "noctus.dev.agent_watch"
        assert seen["description"].strip()
