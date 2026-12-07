"""Context engineering (A3). YOURS, except count_tokens.

An agent's context grows with every tool result. Two defences:
- truncate_output: keep any single tool result from flooding the context;
- compact_history: when the whole conversation gets too long, replace the middle with a short note.

The hidden tests check the exact rules in the docstrings.
"""
from __future__ import annotations

import copy
import re

COMPACT_PREFIX = "[Earlier conversation compacted:"
_TEST_SUMMARY = re.compile(r"passed: \d+, failed: \d+, errors: \d+")


def count_tokens(messages: list[dict]) -> int:
    """PROVIDED. Rough token count: 4 per message, plus 1 per 4 characters of content and of tool-call names
    and arguments. Deterministic and tokenizer-free; good enough for budgeting."""
    total = 0
    for m in messages:
        total += 4
        if isinstance(m.get("content"), str):
            total += len(m["content"]) // 4
        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", {})
            total += len(fn.get("name", "")) // 4 + len(fn.get("arguments") or "") // 4
    return total


def truncate_output(text: str, max_chars: int = 4000) -> str:
    """Shorten a tool result for the model.

    If len(text) <= max_chars, return it unchanged. Otherwise keep the first max_chars // 2 and the last
    max_chars // 2 characters, joined by the marker f"\\n[... {k} characters omitted ...]\\n", where k is the
    number of characters dropped. (Head and tail both matter: errors are often at the end.)
    """
    if len(text) <= max_chars:
        return text
    half = max_chars // 2
    k = len(text) - 2 * half
    tail = text[len(text) - half:] if half else ""
    return f"{text[:half]}\n[... {k} characters omitted ...]\n{tail}"


def _tool_call_names(messages: list[dict]) -> dict:
    """tool_call_id -> tool name, from every assistant message's tool_calls."""
    names = {}
    for m in messages:
        for tc in m.get("tool_calls") or []:
            names[tc.get("id")] = (tc.get("function") or {}).get("name", "")
    return names


def _compaction_note(dropped: list[dict], id_to_name: dict) -> dict:
    """The one user message that stands in for the dropped messages."""
    used: dict = {}
    for m in dropped:
        if m.get("role") == "assistant":
            for tc in m.get("tool_calls") or []:
                name = (tc.get("function") or {}).get("name", "") or "?"
                used[name] = used.get(name, 0) + 1
    tools = ", ".join(f"{name} x{k}" for name, k in used.items()) or "none"
    parts = [f"{COMPACT_PREFIX} {len(dropped)} messages removed; tools used: {tools}"]
    last_test = None
    for m in dropped:
        if m.get("role") != "tool":
            continue
        content = str(m.get("content") or "")
        # by the id of the call that asked for it; or, if that call is gone, by the shape of a test summary
        if id_to_name.get(m.get("tool_call_id")) == "run_tests" or \
                (m.get("tool_call_id") not in id_to_name and _TEST_SUMMARY.match(content)):
            last_test = content
    if last_test is not None:
        first = last_test.splitlines()[0] if last_test.strip() else "(empty)"
        parts.append(f"last test result: {first}")
    return {"role": "user", "content": "; ".join(parts) + "]"}


def compact_history(messages: list[dict], max_tokens: int, count_fn=count_tokens) -> list[dict]:
    """Shrink a conversation to fit max_tokens (as measured by count_fn). Never mutates the input.

    - If count_fn(messages) <= max_tokens, return a new list with the same messages.
    - Otherwise the result is: head + [note] + tail.
      * head: the leading system message(s) plus the first user message (the task). Always kept.
      * tail: the shortest-to-drop suffix of the remaining messages, i.e. start the tail as EARLY as possible
        such that the whole result fits in max_tokens, under one constraint: the tail must not start with a
        'tool' message (a tool result without the assistant message that asked for it is rejected by the
        API). If no start fits, use the latest allowed start, so the last message is always kept.
      * note: one {"role": "user"} message replacing everything dropped. Its content starts with
        COMPACT_PREFIX, says how many messages were removed (f"{k} messages removed"), and lists the tools
        called in them with counts (f"tools used: view_file x3, run_tests x1"). If a run_tests result was
        dropped, it also includes the first line of the latest one (f"last test result: {line}").
    """
    msgs = copy.deepcopy(messages)
    if count_fn(msgs) <= max_tokens:
        return msgs
    # head: leading system message(s) plus the first user message (the task)
    h = 0
    while h < len(msgs) and msgs[h].get("role") == "system":
        h += 1
    if h < len(msgs) and msgs[h].get("role") == "user":
        h += 1
    head = msgs[:h]
    if h >= len(msgs):
        return msgs  # nothing outside the head to drop
    id_to_name = _tool_call_names(msgs)
    # allowed tail starts: never a tool result (it would lose the assistant message that requested it)
    allowed = [s for s in range(h, len(msgs)) if msgs[s].get("role") != "tool"] or [len(msgs) - 1]

    def build(s: int) -> list[dict]:
        return head + [_compaction_note(msgs[h:s], id_to_name)] + msgs[s:]

    for s in allowed:  # earliest start first: keep as much recent history as fits
        candidate = build(s)
        if count_fn(candidate) <= max_tokens:
            return candidate
    return build(allowed[-1])  # nothing fits: keep the latest allowed start, so the last message survives
