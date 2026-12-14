"""The Anthropic wire carries a ROLLING prompt-cache breakpoint on the conversation, not only on the system block.

Anthropic caches the prefix up to a `cache_control` block (tools -> system -> messages). A breakpoint on the system
block alone re-bills the whole conversation + every tool result of a tool loop at the full input price on every call;
a `cache=True` non-system message puts a second breakpoint on the LAST block of that message, so the next call (the
next tool-loop iteration, or the next turn) reads everything up to it from the cache.
"""
from __future__ import annotations

import copy
import json

from noctusai_lib.integrations.llm import ChatMessage, ToolCall, ToolResult, ToolSpec
from noctusai_lib.integrations.llm.providers.anthropic_provider import build_anthropic_request

_TOOLS = [ToolSpec("handoff", "Passa para humano", {"type": "object", "properties": {"motivo": {"type": "string"}}})]


def _breakpoints(payload: dict) -> int:
    n = 0
    system = payload["system"]
    if isinstance(system, list):
        n += sum(1 for b in system if "cache_control" in b)
    for m in payload["messages"]:
        if isinstance(m["content"], list):
            n += sum(1 for b in m["content"] if "cache_control" in b)
    return n


def _norm_content(messages):
    """A string content IS a single text block (the API's own shorthand): compare the two forms as one."""
    out = copy.deepcopy(messages)
    for m in out:
        if isinstance(m.get("content"), str):
            m["content"] = [{"type": "text", "text": m["content"]}]
    return out


def _strip(obj):
    """The prefix as the cache sees it: breakpoint markers do not count toward the hash."""
    o = copy.deepcopy(obj)
    stack = [o]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            cur.pop("cache_control", None)
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return o


def test_cached_user_message_gets_a_breakpoint_on_its_last_block():
    msgs = [ChatMessage.system("PROMPT", cache=True), ChatMessage("user", "Olá", cache=True)]
    payload = build_anthropic_request(msgs, _TOOLS, model="claude-sonnet-5-5")
    assert payload["messages"][-1]["content"] == [
        {"type": "text", "text": "Olá", "cache_control": {"type": "ephemeral"}}
    ]
    assert _breakpoints(payload) == 2  # system + rolling; Anthropic allows 4


def test_cached_tool_result_message_marks_the_merged_user_message_last_block():
    call = ToolCall("c1", "handoff", {"motivo": "x"})
    msgs = [
        ChatMessage.system("PROMPT", cache=True), ChatMessage.user("Olá"), ChatMessage.assistant("", [call]),
        ChatMessage("tool", "ok", tool_call_id="c1", cache=True),
    ]
    payload = build_anthropic_request(msgs, _TOOLS, model="claude-sonnet-5-5")
    last = payload["messages"][-1]
    assert last["role"] == "user" and last["content"][-1]["type"] == "tool_result"
    assert last["content"][-1]["cache_control"] == {"type": "ephemeral"}
    assert _breakpoints(payload) == 2


def test_no_flag_no_breakpoint_on_the_conversation():
    payload = build_anthropic_request(
        [ChatMessage.system("PROMPT", cache=True), ChatMessage.user("Olá")], _TOOLS, model="claude-sonnet-5-5")
    assert payload["messages"][-1]["content"] == "Olá"
    assert _breakpoints(payload) == 1


def test_prefix_up_to_the_previous_breakpoint_is_byte_identical_on_the_next_call():
    sys_ = ChatMessage.system("PROMPT", cache=True)
    ctx = ChatMessage.system("## Estado\nData: 2026-12-11 10:00")
    turn1 = [sys_, ctx, ChatMessage("user", "Olá", cache=True)]
    turn2 = [sys_, ctx, ChatMessage.user("Olá"), ChatMessage.assistant("Oi!"), ChatMessage("user", "Quero comprar", cache=True)]
    p1 = build_anthropic_request(turn1, _TOOLS, model="claude-sonnet-5-5")
    p2 = build_anthropic_request(turn2, _TOOLS, model="claude-sonnet-5-5")
    assert json.dumps(_strip(p1["tools"] if "tools" in p1 else [])) == json.dumps(_strip(p2["tools"]))
    assert json.dumps(_strip(p1["system"])) == json.dumps(_strip(p2["system"]))
    n = len(p1["messages"])
    assert json.dumps(_strip(_norm_content(p1["messages"]))) == json.dumps(_strip(_norm_content(p2["messages"][:n])))
