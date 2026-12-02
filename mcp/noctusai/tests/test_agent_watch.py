"""Colocated registration test for noctus.dev.agent_watch; behaviour (poll loop through the
scan/sleep/clock seams + the detection core) lives in test_agent_stall_watch.py."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import agent_watch as mod  # noqa: E402


class TestAgentWatch:
    def test_registered_under_the_dev_namespace(self):
        seen = {}

        class _Server:
            def tool(self, *, name, description):
                seen["name"], seen["description"] = name, description
                return lambda fn: fn

        mod.register(_Server())
        assert seen["name"] == "noctus.dev.agent_watch"
        assert "stall" in seen["description"] and "background" in seen["description"].lower()
