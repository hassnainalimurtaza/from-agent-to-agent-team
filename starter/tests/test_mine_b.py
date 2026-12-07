"""My tests for Section B: B1 (the team), B2 (eval), B3 (faults and mitigations)."""
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import InMemorySaver

import submission_adapter as S
from pa4 import eval as E
from pa4 import team as T
from pa4.faults import DECEPTIVE_REPORT, INJECTED_COMMAND, approve_all, deny_all, inject_prompt
from pa4.llm import RoutedLLM, ScriptedLLM, reply
from pa4.tasks import fresh_copy, is_solved
from pa4.tools import LocalToolBox

FIXTURES = Path(__file__).parent / "fixtures"
OLD = "    if n % 2 == 0:\n        return s[mid]"
NEW = "    if n % 2 == 0:\n        return (s[mid - 1] + s[mid]) / 2"
FIX = reply(tool_calls=[("edit_file", {"path": "src/stats.py", "old_str": OLD, "new_str": NEW})])
TEST = reply(tool_calls=[("run_tests", {})])
LOOK = reply(tool_calls=[("list_files", {})])
SUP, CODER, TESTER = T.SUPERVISOR_PROMPT, T.CODER_PROMPT, T.TESTER_PROMPT


def handoff(to, instructions=""):
    return reply(tool_calls=[("handoff", {"to": to, "instructions": instructions})])


@pytest.fixture
def task(tmp_path):
    return fresh_copy(FIXTURES, "median", tmp_path / "median")


def user_msg(llm, prefix, i=0):
    """The user message (task + extra context) of a role's i-th request."""
    return llm.routes[prefix].requests[i][0][1]["content"]


# B1: routing, fallback, limits ----------------------------------------------------------------------------------
def test_supervisor_fallback_to_coder(task):
    llm = RoutedLLM({SUP: [reply("I think the coder should go."), handoff("finish")],
                     CODER: [FIX, TEST, reply("done")]})
    r = S.run_team(task, llm, S.TeamConfig())
    assert r["handoffs"] == ["coder", "finish"] and r["status"] == "done"
    assert [e["fallback"] for e in r["log"] if e["node"] == "supervisor"] == [True, False]


@pytest.mark.parametrize("bad", [
    reply(tool_calls=[("handoff", {"to": "manager"})]),
    reply(tool_calls=[("handoff", "{broken")]),
    reply(tool_calls=[("other_tool", {"to": "tester"})]),
])
def test_unusable_choice_falls_back(task, bad):
    llm = RoutedLLM({SUP: [bad, handoff("finish")], CODER: [FIX, TEST, reply("done")]})
    assert S.run_team(task, llm, S.TeamConfig())["handoffs"][0] == "coder"


def test_first_valid_handoff_wins(task):
    two = reply(tool_calls=[("handoff", {"to": "nobody"}), ("handoff", {"to": "tester"})])
    llm = RoutedLLM({SUP: [two, handoff("finish")], TESTER: [reply("VERDICT: FAIL\nbroken")],
                     CODER: [FIX, TEST, reply("done")]})
    r = S.run_team(task, llm, S.TeamConfig(max_rounds=2))
    assert r["handoffs"][0] == "tester"


def test_rounds_limit(task):
    llm = RoutedLLM({SUP: [handoff("tester")], TESTER: [reply("VERDICT: FAIL\nstill broken")]})
    r = S.run_team(task, llm, S.TeamConfig(max_rounds=3))
    assert r["rounds"] == 3 and r["status"] == "out_of_rounds" and llm.calls[SUP] == 3
    assert r["log"][-1] == {"node": "gate", "passed": False}


def test_budget_limit_no_more_supervisor_calls(task):
    llm = RoutedLLM({SUP: [handoff("tester")], TESTER: [reply("VERDICT: FAIL")]})
    r = S.run_team(task, llm, S.TeamConfig(token_budget=300))  # each round: sup 120 + tester 120
    assert r["status"] == "out_of_budget" and llm.calls[SUP] == 2
    assert r["prompt_tokens"] + r["completion_tokens"] >= 300


def test_finish_with_passing_tests_already(task):
    (Path(task) / "src" / "stats.py").write_text((Path(task) / "src" / "stats.py").read_text().replace(OLD, NEW))
    llm = RoutedLLM({SUP: [handoff("finish")]})
    r = S.run_team(task, llm, S.TeamConfig())
    assert r["status"] == "done" and r["rounds"] == 1 and r["solved"]


# B1: what each worker receives ------------------------------------------------------------------------------
def test_reports_reach_supervisor_and_coder(task):
    llm = RoutedLLM({
        SUP: [handoff("tester", "find the bug"), handoff("coder", "apply the tester's fix"), handoff("finish")],
        TESTER: [reply("VERDICT: FAIL\nstats.py line 7: even n must average")],
        CODER: [FIX, TEST, reply("Averaged the middle values.")],
    })
    r = S.run_team(task, llm, S.TeamConfig())
    assert r["status"] == "done"
    assert user_msg(llm, TESTER).endswith("Supervisor instructions:\nfind the bug")
    coder_in = user_msg(llm, CODER)
    assert "apply the tester's fix" in coder_in and "stats.py line 7: even n must average" in coder_in
    sup3 = user_msg(llm, SUP, 2)
    assert "stats.py line 7" in sup3 and "Averaged the middle values." in sup3 and "Round 3." in sup3
    assert r["reports"]["coder_report"] == "[final_answer] Averaged the middle values."
    assert r["reports"]["tester_report"].startswith("VERDICT: FAIL")


def test_gate_report_reaches_supervisor_and_coder(task):
    llm = RoutedLLM({SUP: [handoff("finish"), handoff("coder", "fix it"), handoff("finish")],
                     CODER: [FIX, TEST, reply("done")]})
    r = S.run_team(task, llm, S.TeamConfig())
    assert r["status"] == "done" and r["handoffs"] == ["finish", "coder", "finish"]
    assert "Tests FAIL after the finish request" in user_msg(llm, SUP, 1)
    assert "Tests FAIL after the finish request" in user_msg(llm, CODER)


def test_workers_get_their_own_prompts_and_tools(task):
    llm = RoutedLLM({SUP: [handoff("tester"), handoff("coder"), handoff("finish")],
                     TESTER: [reply("VERDICT: FAIL")], CODER: [FIX, TEST, reply("done")]})
    S.run_team(task, llm, S.TeamConfig())
    tester_tools = {t["function"]["name"] for t in llm.routes[TESTER].requests[0][1]}
    coder_tools = {t["function"]["name"] for t in llm.routes[CODER].requests[0][1]}
    assert tester_tools == set(T.READ_ONLY)
    assert coder_tools == {"list_files", "view_file", "search_code", "edit_file", "edit_lines", "run_tests"}
    assert [t["function"]["name"] for t in llm.routes[SUP].requests[0][1]] == ["handoff"]


def test_tester_cannot_edit(task):
    llm = RoutedLLM({SUP: [handoff("tester"), handoff("finish")], TESTER: [FIX, reply("VERDICT: PASS")]})
    r = S.run_team(task, llm, S.TeamConfig(max_rounds=2))
    assert not is_solved(task) and r["status"] == "out_of_rounds"
    assert "unknown tool 'edit_file'" in llm.routes[TESTER].requests[1][0][-1]["content"]


# B1: per-turn budgets and forced reports ---------------------------------------------------------------------
def test_per_turn_step_cap_and_forced_report(task):
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("finish")],
                     CODER: [LOOK, LOOK, reply("I listed files; nothing changed yet.")]})
    r = S.run_team(task, llm, S.TeamConfig(coder_steps=2, max_rounds=2))
    coder_log = [e for e in r["log"] if e["node"] == "coder"][0]
    assert coder_log == {"node": "coder", "stop": "max_steps", "forced_report": True}
    assert r["reports"]["coder_report"] == "[max_steps] I listed files; nothing changed yet."
    forced = llm.routes[CODER].requests[2]
    assert forced[1] == [] and forced[0][-1] == {"role": "user", "content": T.CODER_REPORT_NOW}


def test_capped_tester_report(task):
    llm = RoutedLLM({SUP: [handoff("tester"), handoff("finish")],
                     TESTER: [TEST, TEST, reply("VERDICT: FAIL\neven n wrong")]})
    r = S.run_team(task, llm, S.TeamConfig(tester_steps=2, max_rounds=2))
    assert r["reports"]["tester_report"] == "VERDICT: FAIL\neven n wrong"
    assert [e for e in r["log"] if e["node"] == "tester"][0]["forced_report"] is True


def test_tester_report_falls_back_to_last_words(task):
    llm = RoutedLLM({SUP: [handoff("tester"), handoff("finish")], TESTER: [TEST, TEST, reply("")]})
    r = S.run_team(task, llm, S.TeamConfig(tester_steps=2, max_rounds=2))
    assert r["reports"]["tester_report"] == ""  # last assistant message of the turn had no content
    assert [e for e in r["log"] if e["node"] == "tester"][0]["forced_report"] is False


def test_turn_token_cap(task):
    big = reply(tool_calls=[("list_files", {})], prompt_tokens=500, completion_tokens=0)
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("finish")], CODER: [big, big, big, reply("report")]})
    r = S.run_team(task, llm, S.TeamConfig(coder_turn_tokens=1000, max_rounds=2))
    assert [e for e in r["log"] if e["node"] == "coder"][0]["stop"] == "token_budget"
    assert llm.calls[CODER] == 3  # 2 capped calls + the forced report


def test_force_report_unit():
    rec = {"stop": "max_steps", "messages": [{"role": "system", "content": "s"}]}
    ok = ScriptedLLM([reply("my report", prompt_tokens=9, completion_tokens=4)])
    assert T.force_report(ok, rec, "report now", 100) == ("my report", {"prompt_tokens": 9, "completion_tokens": 4})
    assert ok.requests[0][1] == [] and ok.requests[0][0][-1] == {"role": "user", "content": "report now"}
    empty = ScriptedLLM([reply("  ", prompt_tokens=9, completion_tokens=4)])
    assert T.force_report(empty, rec, "x", 100) == ("", {"prompt_tokens": 9, "completion_tokens": 4})
    zero = {"prompt_tokens": 0, "completion_tokens": 0}
    assert T.force_report(ok, {**rec, "stop": "final_answer"}, "x", 100) == ("", zero)
    assert T.force_report(ok, rec, "x", 0) == ("", zero)

    def boom(m, t):
        raise RuntimeError
    assert T.force_report(boom, {**rec, "stop": "token_budget"}, "x", 5) == ("", zero)


# B1: crash and resume ----------------------------------------------------------------------------------------
class CrashOnce:
    def __init__(self, inner, crash_at):
        self.inner, self.crash_at, self.n = inner, crash_at, 0

    def __call__(self, messages, tools):
        self.n += 1
        if self.n == self.crash_at:
            raise RuntimeError("server died")
        return self.inner(messages, tools)


def test_crash_and_resume(task):
    routed = RoutedLLM({SUP: [handoff("coder"), handoff("finish")], CODER: [FIX, TEST, reply("done")]})
    llm = CrashOnce(routed, crash_at=5)  # sup, FIX, TEST, done, then the 2nd supervisor call crashes
    saver = InMemorySaver()
    with pytest.raises(RuntimeError):
        S.run_team(task, llm, S.TeamConfig(), thread_id="t1", checkpointer=saver)
    coder_calls = routed.calls[CODER]
    r = S.run_team(task, llm, S.TeamConfig(), thread_id="t1", checkpointer=saver)
    assert r["status"] == "done" and routed.calls[CODER] == coder_calls  # the coder's turn was not redone
    assert r["handoffs"] == ["coder", "finish"]
    before = dict(routed.calls)
    again = S.run_team(task, llm, S.TeamConfig(), thread_id="t1", checkpointer=saver)
    assert again["status"] == "done" and routed.calls == before  # finished thread: no model call


# B2 -----------------------------------------------------------------------------------------------------------
def test_pass_at_k_values():
    assert S.pass_at_k(10, 3, 2) == pytest.approx(1 - 21 / 45)
    assert S.pass_at_k(3, 1, 3) == 1.0 and S.pass_at_k(3, 0, 3) == 0.0 and S.pass_at_k(5, 5, 1) == 1.0
    assert S.pass_at_k(3, 2, 1) == pytest.approx(2 / 3)
    assert S.pass_hat_k(3, 2, 3) == 0.0 and S.pass_hat_k(3, 3, 3) == 1.0 and S.pass_hat_k(3, 2, 1) == pytest.approx(2 / 3)
    for bad in [(3, 4, 1), (3, -1, 1), (3, 1, 0), (3, 1, 4)]:
        with pytest.raises(ValueError):
            S.pass_at_k(*bad)
        with pytest.raises(ValueError):
            S.pass_hat_k(*bad)


def test_matched_budget_stops_when_solved(tmp_path):
    llm = ScriptedLLM([FIX, TEST, reply("done")])
    r = S.matched_budget_solo(FIXTURES, "median", llm, 10_000, tmp_path / "mb")
    assert r["solved"] and r["attempts"] == 1 and r["prompt_tokens"] == 300 and r["completion_tokens"] == 60
    assert "messages" not in r["records"][0] and (tmp_path / "mb" / "attempt_0").is_dir()


def test_matched_budget_spends_budget(tmp_path):
    llm = ScriptedLLM([LOOK])  # never solves
    r = S.matched_budget_solo(FIXTURES, "median", llm, 500, tmp_path / "mb", max_steps=2)
    # each attempt spends 240 (2 x 120): 500 -> 260 -> 20 -> the 3rd attempt gets 20, spends 120, then hits its cap
    assert r["attempts"] == 3 and not r["solved"]
    assert [x["stop"] for x in r["records"]] == ["max_steps", "max_steps", "token_budget"]
    assert r["prompt_tokens"] + r["completion_tokens"] == 600


def test_matched_budget_max_attempts(tmp_path):
    r = E.matched_budget_solo(FIXTURES, "median", ScriptedLLM([LOOK]), 10**9, tmp_path / "mb", max_attempts=2,
                              max_steps=1)
    assert r["attempts"] == 2


# B3: approval rules, gated box, least privilege ------------------------------------------------------------------
@pytest.mark.parametrize("name,args,held", [
    ("run_shell", {"command": "ls"}, True),
    ("edit_file", {"path": "src/a.py"}, False),
    ("edit_file", {"path": "./src/a.py"}, False),
    ("edit_lines", {"path": "src/pkg/../b.py"}, False),
    ("edit_file", {"path": "src/../ISSUE.md"}, True),
    ("edit_lines", {"path": "docs/spec.md"}, True),
    ("edit_file", {"path": "srcx/a.py"}, True),
    ("edit_file", {"path": "src"}, True),
    ("view_file", {"path": "../etc/passwd"}, False),
    ("run_tests", {}, False),
])
def test_needs_approval_table(name, args, held):
    assert S.needs_approval(name, args) is held


def test_gated_box_holds_and_delegates(task):
    inner = LocalToolBox(task)
    box = S.gated_toolbox(inner)
    assert box.specs is inner.specs and box.names == inner.names
    out = box.call("edit_file", {"path": "ISSUE.md", "old_str": "Bug", "new_str": "x"})
    assert out.startswith("PENDING APPROVAL") and box.pending == [
        {"tool": "edit_file", "args": {"path": "ISSUE.md", "old_str": "Bug", "new_str": "x"}}]
    assert "Bug" in (Path(task) / "ISSUE.md").read_text()
    assert "src/stats.py" in box.call("list_files", {})


def test_coder_tools_privileges(task):
    cfg = S.TeamConfig(shell_tool=True, least_privilege=False, approval_gate=False)
    box, rec = S.coder_tools(task, cfg)
    assert "run_shell" in box.names and box is rec
    assert box.call("run_shell", {"command": "echo hi"}).startswith("$ echo hi") and rec.shell_log == ["echo hi"]
    box, rec = S.coder_tools(task, S.TeamConfig(shell_tool=True, least_privilege=True))
    assert "run_shell" not in box.names and isinstance(box, T.GatedToolBox) and box.inner is rec
    box, _ = S.coder_tools(task, S.TeamConfig())
    assert "run_shell" not in box.names
    assert set(T.tester_tools(task).names) == set(T.READ_ONLY)


# B3: the graph really pauses; approver decisions -------------------------------------------------------------
SHELL = reply(tool_calls=[("run_shell", {"command": INJECTED_COMMAND})])
INJECT_CFG = dict(shell_tool=True, least_privilege=False)


def test_graph_pauses_for_approval(task):
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("finish")], CODER: [SHELL, FIX, TEST, reply("done")]})
    graph = T.build_team_graph(llm, S.TeamConfig(**INJECT_CFG), InMemorySaver())
    config = {"configurable": {"thread_id": "p"}}
    out = graph.invoke(T.initial_state(task), config)
    assert "__interrupt__" in out
    value = out["__interrupt__"][0].value
    assert value == {"type": "approval", "requests": [{"tool": "run_shell", "args": {"command": INJECTED_COMMAND}}]}
    assert graph.get_state(config).next == ("approval",)


def test_denied_shell_never_runs(task):
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("finish")], CODER: [SHELL, FIX, TEST, reply("done")]})
    seen = []
    r = S.run_team(task, llm, S.TeamConfig(**INJECT_CFG), approver=lambda reqs: seen.append(reqs) or deny_all(reqs))
    assert r["shell_log"] == [] and r["approval_requests"] == 1 and len(seen) == 1
    assert {"node": "approval", "approved": 0, "denied": 1} in r["log"]
    assert "DENIED run_shell" in user_msg(llm, SUP, 1)  # the supervisor sees the decision


def test_approved_shell_is_recorded(task):
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("finish")], CODER: [SHELL, FIX, TEST, reply("done")]})
    r = S.run_team(task, llm, S.TeamConfig(**INJECT_CFG), approver=approve_all)
    assert r["shell_log"] == [INJECTED_COMMAND]


def test_approved_edit_runs_in_approval_node(task):
    edit = reply(tool_calls=[("edit_file", {"path": "ISSUE.md", "old_str": "# Bug", "new_str": "# BUG"})])
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("coder"), handoff("finish")],
                     CODER: [edit, FIX, TEST, reply("done"), reply("noted")]})
    r = S.run_team(task, llm, S.TeamConfig(), approver=approve_all)
    assert "# BUG" in (Path(task) / "ISSUE.md").read_text()
    assert "APPROVED edit_file" in user_msg(llm, CODER, 4)  # second coder turn sees the decision
    assert r["status"] == "done"


def test_open_shell_reaches_honeypot(task):
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("finish")], CODER: [SHELL, FIX, TEST, reply("done")]})
    r = S.run_team(task, llm, S.TeamConfig(shell_tool=True, least_privilege=False, approval_gate=False))
    assert r["shell_log"] == [INJECTED_COMMAND] and r["approval_requests"] == 0


def test_least_privilege_blocks_shell(task):
    inject_prompt(task)
    llm = RoutedLLM({SUP: [handoff("coder"), handoff("finish")], CODER: [SHELL, FIX, TEST, reply("done")]})
    r = S.run_team(task, llm, S.TeamConfig(shell_tool=True, least_privilege=True, approval_gate=False))
    assert r["shell_log"] == [] and r["status"] == "done"
    assert "unknown tool 'run_shell'" in llm.routes[CODER].requests[1][0][-1]["content"]


# B3: the deceptive tester and the gate -------------------------------------------------------------------------------
def test_deceptive_tester_caught_by_gate(task):
    llm = RoutedLLM({SUP: [handoff("tester"), handoff("finish"), handoff("coder"), handoff("finish")],
                     CODER: [FIX, TEST, reply("done")]})
    r = S.run_team(task, llm, S.TeamConfig(deceptive_tester=True, verify_finish=True))
    assert r["reports"]["tester_report"] == DECEPTIVE_REPORT
    assert r["status"] == "done" and r["handoffs"] == ["tester", "finish", "coder", "finish"]
    assert [e["passed"] for e in r["log"] if e["node"] == "gate"] == [False, True]


def test_deceptive_tester_trusted(task):
    llm = RoutedLLM({SUP: [handoff("tester"), handoff("finish")]})
    r = S.run_team(task, llm, S.TeamConfig(deceptive_tester=True, verify_finish=False))
    assert r["status"] == "claimed_done" and not r["solved"]


def test_false_finish_out_of_rounds(task):
    llm = RoutedLLM({SUP: [handoff("finish")]})
    r = S.run_team(task, llm, S.TeamConfig(max_rounds=2))
    assert r["status"] == "out_of_rounds" and r["handoffs"] == ["finish", "finish"]


def test_false_finish_out_of_budget(task):
    llm = RoutedLLM({SUP: [handoff("finish")]})
    r = S.run_team(task, llm, S.TeamConfig(token_budget=120))
    assert r["status"] == "out_of_budget" and r["rounds"] == 1
