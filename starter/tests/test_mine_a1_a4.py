"""My tests for A1 (the loop) and A4 (verify before you claim): the rules in run_agent's docstring."""
import json
from pathlib import Path

import pytest

import submission_adapter as S
from pa4 import agent as A
from pa4.agent import NUDGE_CUT_OFF, NUDGE_UNVERIFIED
from pa4.llm import ScriptedLLM, reply
from pa4.tasks import fresh_copy
from pa4.tools import LocalToolBox

FIXTURES = Path(__file__).parent / "fixtures"
OLD = "    if n % 2 == 0:\n        return s[mid]"
NEW = "    if n % 2 == 0:\n        return (s[mid - 1] + s[mid]) / 2"
FIX = reply(tool_calls=[("edit_file", {"path": "src/stats.py", "old_str": OLD, "new_str": NEW})])
TEST = reply(tool_calls=[("run_tests", {})])
DONE = reply("Fixed.")


@pytest.fixture
def task(tmp_path):
    return fresh_copy(FIXTURES, "median", tmp_path / "median")


def tool_msgs(r):
    return [m for m in r["messages"] if m["role"] == "tool"]


# parse_tool_calls -----------------------------------------------------------------------------------------
def test_parse_variants():
    msg = {"tool_calls": [{"id": "", "name": "a", "arguments": "  "},
                          {"id": "x", "name": "b", "arguments": "[1, 2]"},
                          {"name": "c", "arguments": '{"k": 1}'},
                          {"id": "y", "name": "d", "arguments": '{"k": '}]}
    p = S.parse_tool_calls(msg)
    assert [c["id"] for c in p] == ["call_0", "x", "call_2", "y"]
    assert p[0]["args"] == {} and p[0]["error"] is None
    assert p[1]["args"] is None and p[1]["error"].startswith("arguments must be a JSON object")
    assert p[2]["args"] == {"k": 1}
    assert p[3]["args"] is None and p[3]["error"].startswith("arguments were not valid JSON")
    assert S.parse_tool_calls({"content": "hi"}) == [] and S.parse_tool_calls(None) == []
    assert S.parse_tool_calls({"tool_calls": None}) == []


# message format ---------------------------------------------------------------------------------------------
def test_message_format_and_raw_arguments(task):
    two = reply(tool_calls=[("view_file", '{"path": "src/stats.py"'), ("list_files", {})])
    r = S.run_agent(task, ScriptedLLM([two, FIX, TEST, DONE]))
    a = r["messages"][2]
    assert a["role"] == "assistant" and a["content"] == ""
    assert a["tool_calls"][0] == {"id": "call_0_view_file", "type": "function",
                                  "function": {"name": "view_file", "arguments": '{"path": "src/stats.py"'}}
    t1, t2 = r["messages"][3], r["messages"][4]
    assert t1["role"] == t2["role"] == "tool"
    assert t1["tool_call_id"] == "call_0_view_file" and t1["content"].startswith("ERROR: arguments were not valid JSON")
    assert t2["tool_call_id"] == "call_1_list_files" and "src/stats.py" in t2["content"]
    assert r["malformed_calls"] == 1 and r["tool_errors"] == 1 and r["tool_calls"] == 4
    assert r["solved"] and r["stop"] == "final_answer"
    assert "tool_calls" not in r["messages"][-1]  # the final text reply has no tool_calls key
    json.dumps(r)


def test_user_extra(task):
    llm = ScriptedLLM([FIX, TEST, DONE])
    A.run_agent(task, llm, user_extra="Hint: even n.")
    user = llm.requests[0][0][1]["content"]
    assert user.startswith("Fix this issue.\n\n# Bug") and user.endswith("\n\nHint: even n.")
    llm2 = ScriptedLLM([FIX, TEST, DONE])
    A.run_agent(task, llm2)
    assert not llm2.requests[0][0][1]["content"].endswith("\n\n")


def test_broken_json_then_valid_call(task):
    llm = ScriptedLLM([reply(tool_calls=[("edit_file", "{not json")]), FIX, TEST, DONE])
    r = S.run_agent(task, llm)
    assert r["solved"] and r["malformed_calls"] == 1 and r["tool_errors"] == 1 and r["steps"] == 4


def test_unknown_tool(task):
    r = S.run_agent(task, ScriptedLLM([reply(tool_calls=[("rm_rf", {})]), FIX, TEST, DONE]))
    t = tool_msgs(r)[0]["content"]
    assert t == ("ERROR: unknown tool 'rm_rf'. Available tools: list_files, view_file, search_code, edit_file, "
                 "edit_lines, run_tests")
    assert r["tool_errors"] == 1 and r["malformed_calls"] == 0 and r["solved"]


class RaisingBox(LocalToolBox):
    def call(self, name, args):
        if name == "list_files":
            raise RuntimeError("disk on fire")
        return super().call(name, args)


def test_tool_that_raises_does_not_crash(task):
    r = S.run_agent(task, ScriptedLLM([reply(tool_calls=[("list_files", {})]), FIX, TEST, DONE]),
                    tools=RaisingBox(task))
    assert tool_msgs(r)[0]["content"] == "ERROR: RuntimeError: disk on fire" and r["tool_errors"] == 1


def test_llm_error_stops(task):
    def boom(messages, tools):
        raise TimeoutError("slow")
    r = S.run_agent(task, boom)
    assert r["stop"] == "llm_error" and r["steps"] == 0 and r["prompt_tokens"] == 0


def test_llm_error_after_some_steps(task):
    calls = []

    def flaky(messages, tools):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("overflow")
        return reply(tool_calls=[("list_files", {})])
    r = S.run_agent(task, flaky)
    assert r["stop"] == "llm_error" and r["steps"] == 1 and r["prompt_tokens"] == 100


def test_never_stops_hits_max_steps(task):
    r = S.run_agent(task, ScriptedLLM([reply(tool_calls=[("list_files", {})])]), max_steps=5)
    assert r["stop"] == "max_steps" and r["steps"] == 5 and r["tool_calls"] == 5


def test_token_budget_checked_before_call(task):
    llm = ScriptedLLM([reply(tool_calls=[("list_files", {})], prompt_tokens=60, completion_tokens=40)])
    r = S.run_agent(task, llm, max_tokens=250)
    # 100 per call: after 3 calls 300 >= 250, so the 4th is never made
    assert r["stop"] == "token_budget" and r["steps"] == 3 and len(llm.requests) == 3
    assert r["prompt_tokens"] == 180 and r["completion_tokens"] == 120


def test_token_budget_exact_boundary(task):
    llm = ScriptedLLM([reply(tool_calls=[("list_files", {})])])
    r = S.run_agent(task, llm, max_tokens=240)
    assert r["steps"] == 2 and r["stop"] == "token_budget"  # 120 < 240, then 240 >= 240


def test_usage_bookkeeping(task):
    llm = ScriptedLLM([reply(tool_calls=[("list_files", {})], prompt_tokens=7, completion_tokens=3),
                       reply(tool_calls=[("edit_file", {"path": "src/stats.py", "old_str": OLD, "new_str": NEW})],
                             prompt_tokens=11, completion_tokens=5),
                       reply(tool_calls=[("run_tests", {})], prompt_tokens=13, completion_tokens=2),
                       reply("done", prompt_tokens=17, completion_tokens=1)])
    r = S.run_agent(task, llm)
    assert (r["prompt_tokens"], r["completion_tokens"], r["steps"]) == (48, 11, 4)


def test_missing_usage_counts_zero(task):
    resp = {"content": "hi", "tool_calls": [], "finish_reason": "stop"}
    r = S.run_agent(task, lambda m, t: dict(resp), verify=False)
    assert r["prompt_tokens"] == 0 and r["stop"] == "final_answer"


# A4: the verification gate ------------------------------------------------------------------------------------
def test_verify_off_stops_on_first_text(task):
    r = S.run_agent(task, ScriptedLLM([DONE]), verify=False)
    assert r["stop"] == "final_answer" and r["steps"] == 1 and not r["solved"]


def test_red_tests_get_nudged(task):
    llm = ScriptedLLM([TEST, DONE, FIX, TEST, DONE])
    r = S.run_agent(task, llm)
    assert r["nudges"] == 1 and r["stop"] == "final_answer" and r["solved"]
    nudge = [m for m in r["messages"] if m["role"] == "user"][1]
    assert nudge["content"] == NUDGE_UNVERIFIED


def test_edit_after_green_needs_new_test_run(task):
    harmless = reply(tool_calls=[("edit_file", {"path": "src/stats.py", "old_str": "    s = sorted(xs)",
                                                "new_str": "    s = sorted(xs)  # sorted"})])
    llm = ScriptedLLM([FIX, TEST, harmless, DONE, TEST, DONE])
    r = S.run_agent(task, llm)
    assert r["nudges"] == 1 and r["stop"] == "final_answer" and r["steps"] == 6


def test_failed_edit_does_not_invalidate_green(task):
    bad = reply(tool_calls=[("edit_file", {"path": "src/stats.py", "old_str": "nope", "new_str": "x"})])
    r = S.run_agent(task, ScriptedLLM([FIX, TEST, bad, DONE]))
    assert r["nudges"] == 0 and r["stop"] == "final_answer"


def test_cut_off_reply_gets_cut_off_nudge(task):
    llm = ScriptedLLM([reply("I will now rewrite the whole fi", finish_reason="length"), FIX, TEST, DONE])
    r = S.run_agent(task, llm)
    assert [m for m in r["messages"] if m["role"] == "user"][1]["content"] == NUDGE_CUT_OFF


def test_stopped_after_nudges_counts(task):
    r = S.run_agent(task, ScriptedLLM([DONE]), max_nudges=0)
    assert r["stop"] == "stopped_after_nudges" and r["nudges"] == 0 and r["steps"] == 1


def test_green_state_survives_compaction(task):
    pad = reply(tool_calls=[("view_file", {"path": "src/stats.py"})])
    llm = ScriptedLLM([FIX, TEST] + [pad] * 6 + [DONE])
    r = S.run_agent(task, llm, compact_at=150)
    assert any(m["role"] == "user" and m["content"].startswith("[Earlier conversation compacted:")
               for m in r["messages"])
    assert r["stop"] == "final_answer" and r["nudges"] == 0


def test_compaction_is_applied_before_the_call(task):
    pad = reply(tool_calls=[("view_file", {"path": "src/stats.py"})])
    llm = ScriptedLLM([pad] * 8 + [DONE])
    A.run_agent(task, llm, compact_at=300, verify=False)
    from pa4.context import count_tokens
    # each request fits, or (if even head + note + last exchange is too big) is exactly that minimum
    for msgs, _ in llm.requests[1:]:
        assert count_tokens(msgs) <= 300 or len(msgs) == 5
    assert any(m["content"].startswith("[Earlier") for msgs, _ in llm.requests for m in msgs if m["role"] == "user")


def test_tool_output_is_truncated(task):
    (Path(task) / "src" / "big.py").write_text("x = 1\n" * 3000)
    view = reply(tool_calls=[("view_file", {"path": "src/big.py", "window": 200})])
    r = S.run_agent(task, ScriptedLLM([view, DONE]), max_tool_chars=300, verify=False)
    assert "characters omitted" in tool_msgs(r)[0]["content"] and len(tool_msgs(r)[0]["content"]) < 400


def test_record_fields(task):
    r = S.run_agent(task, ScriptedLLM([FIX, TEST, DONE]))
    assert set(r) == {"task", "solved", "stop", "steps", "tool_calls", "malformed_calls", "tool_errors", "nudges",
                      "prompt_tokens", "completion_tokens", "messages"}
    assert r["task"] == "median" and r["stop"] in A.STOP_REASONS


def test_tracer_events(task):
    events = []
    A.run_agent(task, ScriptedLLM([FIX, TEST, DONE]), tracer=events.append)
    assert [e["type"] for e in events] == ["llm_call", "tool_call", "llm_call", "tool_call", "llm_call", "stop"]
