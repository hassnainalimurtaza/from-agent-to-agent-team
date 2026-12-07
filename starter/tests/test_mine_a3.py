"""My tests for A3: every rule in the docstrings of tools.py and context.py."""
from pathlib import Path

import pytest

import submission_adapter as S
from pa4 import context as C
from pa4 import tools as T
from pa4.tasks import ToolError, fresh_copy

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def task(tmp_path):
    return fresh_copy(FIXTURES, "median", tmp_path / "median")


def write(task, rel, text):
    p = Path(task) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


# view_file ----------------------------------------------------------------------------------------------
def test_view_clamps_start_and_window(task):
    write(task, "src/ten.py", "".join(f"x{i} = {i}\n" for i in range(1, 11)))
    assert S.view_file(task, "src/ten.py", start=99, window=3).splitlines()[0] == "src/ten.py (lines 10-10 of 10)"
    assert S.view_file(task, "src/ten.py", start=-5, window=0).splitlines() == ["src/ten.py (lines 1-1 of 10)",
                                                                               "   1 | x1 = 1"]
    out = S.view_file(task, "src/ten.py", start=4, window=500)
    assert out.splitlines()[0] == "src/ten.py (lines 4-10 of 10)" and out.splitlines()[1] == "   4 | x4 = 4"


def test_view_window_max(task):
    write(task, "big.txt", "".join(f"{i}\n" for i in range(300)))
    assert S.view_file(task, "big.txt", 1, 1000).splitlines()[0] == "big.txt (lines 1-200 of 300)"


def test_view_empty_missing_dir_hidden(task):
    write(task, "src/empty.py", "")
    assert S.view_file(task, "src/empty.py") == "src/empty.py (empty file)"
    with pytest.raises(ToolError, match="no such file: src/nope.py"):
        S.view_file(task, "src/nope.py")
    with pytest.raises(ToolError, match="no such file: src"):
        S.view_file(task, "src")
    with pytest.raises(ToolError):
        S.view_file(task, "tests/test_stats.py")


# search_code --------------------------------------------------------------------------------------------
def test_search_hits_order_and_cut(task):
    write(task, "src/b.py", "    foo = 1  \nbar\nfoo()\n")
    write(task, "src/a.py", "x = 'foo" + "z" * 300 + "'\n")
    lines = S.search_code(task, "foo").splitlines()
    assert lines[0].startswith("src/a.py:1: x = 'foo") and len(lines[0]) == len("src/a.py:1: ") + 200
    assert lines[1:] == ["src/b.py:1: foo = 1", "src/b.py:3: foo()"]


def test_search_case_sensitive_and_no_tests(task):
    assert S.search_code(task, "MEDIAN") == "no matches for 'MEDIAN'"
    assert all(not l.startswith("tests/") for l in S.search_code(task, "median").splitlines())


def test_search_max_hits_and_errors(task):
    write(task, "src/many.py", "".join("hit\n" for _ in range(5)))
    out = S.search_code(task, "hit", max_hits=2).splitlines()
    assert out == ["src/many.py:1: hit", "src/many.py:2: hit", "[... 3 more matches]"]
    with pytest.raises(ToolError):
        S.search_code(task, "")
    (Path(task) / "src/bin.dat").write_bytes(b"\xff\xfehit\x00")
    assert "bin.dat" not in S.search_code(task, "hit")


# edit_file ----------------------------------------------------------------------------------------------
def test_edit_file_match_counts(task):
    p = write(task, "src/d.py", "a = 1\na = 1\n")
    for old, k in (("a = 1", 2), ("zzz", 0), ("", 0)):
        with pytest.raises(ToolError, match=f"old_str must match exactly once, found {k} matches"):
            S.edit_file(task, "src/d.py", old, "b")
    assert p.read_text() == "a = 1\na = 1\n"
    with pytest.raises(ToolError, match="no such file: src/x.py"):
        S.edit_file(task, "src/x.py", "a", "b")


def test_edit_file_reverts_syntax_error(task):
    p = write(task, "src/m.py", "def f():\n    return 1\n\n\nx = 2\n")
    with pytest.raises(ToolError) as e:
        S.edit_file(task, "src/m.py", "x = 2", "x = (2")
    assert str(e.value).startswith("edit reverted: syntax error") and "line 5" in str(e.value)
    assert p.read_text() == "def f():\n    return 1\n\n\nx = 2\n"


def test_edit_file_non_python_not_checked(task):
    write(task, "notes.txt", "x = 2\n")
    assert S.edit_file(task, "notes.txt", "x = 2", "x = (2") == "OK: edited notes.txt"


# edit_lines ---------------------------------------------------------------------------------------------
def test_edit_lines_replace_delete_insert(task):
    p = write(task, "src/l.py", "a = 1\nb = 2\nc = 3\n")
    assert S.edit_lines(task, "src/l.py", 2, 2, "b = 20\nbb = 21") == "OK: replaced lines 2-2 of src/l.py (2 new lines)"
    assert p.read_text() == "a = 1\nb = 20\nbb = 21\nc = 3\n"
    assert S.edit_lines(task, "src/l.py", 2, 3, "") == "OK: replaced lines 2-3 of src/l.py (0 new lines)"
    assert p.read_text() == "a = 1\nc = 3\n"
    assert S.edit_lines(task, "src/l.py", 1, 0, "z = 0\n") == "OK: replaced lines 1-0 of src/l.py (1 new lines)"
    assert p.read_text() == "z = 0\na = 1\nc = 3\n"
    assert S.edit_lines(task, "src/l.py", 4, 3, "d = 4") == "OK: replaced lines 4-3 of src/l.py (1 new lines)"
    assert p.read_text() == "z = 0\na = 1\nc = 3\nd = 4\n"


def test_edit_lines_append_after_line_without_newline(task):
    p = write(task, "src/n.py", "a = 1")
    S.edit_lines(task, "src/n.py", 2, 1, "b = 2")
    assert p.read_text() == "a = 1\nb = 2\n"


@pytest.mark.parametrize("start,end", [(0, 0), (5, 5), (2, 0), (1, 4), (3, 1)])
def test_edit_lines_invalid_ranges(task, start, end):
    p = write(task, "src/r.py", "a = 1\nb = 2\nc = 3\n")
    with pytest.raises(ToolError):
        S.edit_lines(task, "src/r.py", start, end, "x = 1")
    assert p.read_text() == "a = 1\nb = 2\nc = 3\n"


def test_edit_lines_reverts_syntax_error(task):
    p = write(task, "src/s.py", "a = 1\nb = 2\n")
    with pytest.raises(ToolError) as e:
        S.edit_lines(task, "src/s.py", 2, 2, "b = = 2")
    assert str(e.value).startswith("edit reverted: syntax error") and "line 2" in str(e.value)
    assert p.read_text() == "a = 1\nb = 2\n"


def test_toolbox_turns_errors_into_strings(task):
    tb = T.LocalToolBox(task)
    assert tb.call("view_file", {"path": "nope.py"}) == "ERROR: no such file: nope.py"
    assert tb.call("view_file", {"pth": "x"}).startswith("ERROR: bad arguments")


# specs --------------------------------------------------------------------------------------------------
def test_specs_match_signatures():
    import inspect
    for spec in T.TOOL_SPECS:
        f = spec["function"]
        params = list(inspect.signature(T.TOOL_FUNCTIONS[f["name"]]).parameters.values())[1:]
        assert list(f["parameters"]["properties"]) == [p.name for p in params]
        assert f["parameters"]["required"] == [p.name for p in params if p.default is inspect.Parameter.empty]
        assert f["description"]


# truncate_output ----------------------------------------------------------------------------------------
def test_truncate_exact():
    assert S.truncate_output("abc", 3) == "abc"
    assert S.truncate_output("abcdefg", 4) == "ab\n[... 3 characters omitted ...]\nfg"
    assert S.truncate_output("abcdefg", 5) == "ab\n[... 3 characters omitted ...]\nfg"


# compact_history ----------------------------------------------------------------------------------------
def asst(call_id, name, args="{}"):
    return {"role": "assistant", "content": "",
            "tool_calls": [{"id": call_id, "type": "function", "function": {"name": name, "arguments": args}}]}


def tool(call_id, content):
    return {"role": "tool", "tool_call_id": call_id, "content": content}


def count_msgs(msgs):  # 1 token per message: easy to reason about
    return len(msgs)


CONVO = [
    {"role": "system", "content": "sys"},
    {"role": "user", "content": "task"},
    asst("1", "view_file"), tool("1", "file"),
    asst("2", "run_tests"), tool("2", "passed: 1, failed: 2, errors: 0\nE assert"),
    asst("3", "view_file"), tool("3", "file"),
    asst("4", "edit_file"), tool("4", "OK: edited"),
]


def test_compact_fits_returns_copy():
    out = S.compact_history(CONVO, 100, count_msgs)
    assert out == CONVO and out is not CONVO


def test_compact_drops_middle_keeps_valid_tail():
    before = [dict(m) for m in CONVO]
    out = S.compact_history(CONVO, 7, count_msgs)  # head 2 + note 1 + tail 4
    assert CONVO == before  # never mutates
    assert out[:2] == CONVO[:2] and out[3:] == CONVO[6:]
    note = out[2]
    assert note["role"] == "user" and note["content"].startswith(C.COMPACT_PREFIX)
    assert "4 messages removed" in note["content"]
    assert "tools used: view_file x1, run_tests x1" in note["content"]
    assert "last test result: passed: 1, failed: 2, errors: 0" in note["content"]


def test_compact_tail_never_starts_with_tool():
    out = S.compact_history(CONVO, 6, count_msgs)  # tail of 3 would start with a tool message -> tail of 2
    assert out[3]["role"] == "assistant" and len(out) == 5
    assert "6 messages removed" in out[2]["content"]


def test_compact_nothing_fits_keeps_last_message():
    out = S.compact_history(CONVO, 1, count_msgs)
    assert out[-1] == CONVO[-1] and out[-2] == CONVO[-2] and out[2]["content"].startswith(C.COMPACT_PREFIX)


def test_compact_no_test_line_when_no_test_dropped():
    convo = CONVO[:4] + [asst("9", "view_file"), tool("9", "x"), asst("10", "view_file"), tool("10", "y")]
    out = S.compact_history(convo, 5, count_msgs)
    assert "last test result" not in out[2]["content"] and "tools used: view_file x2" in out[2]["content"]


def test_compact_default_counter():
    big = CONVO[:2] + [asst(str(i), "view_file") if i % 2 == 0 else tool(str(i - 1), "x" * 4000) for i in range(20)]
    out = C.compact_history(big, 3000)
    assert C.count_tokens(out) <= 3000 and out[3]["role"] == "assistant"
