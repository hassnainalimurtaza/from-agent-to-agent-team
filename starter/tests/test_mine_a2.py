"""My tests for A2: the MCP server and the two conversions."""
import asyncio
from pathlib import Path

import pytest
from mcp import types
from mcp.shared.memory import create_connected_server_and_client_session

import submission_adapter as S
from pa4 import tools as T
from pa4.llm import ScriptedLLM, reply
from pa4.mcp_bridge import MCPToolBox
from pa4.tasks import fresh_copy

FIXTURES = Path(__file__).parent / "fixtures"
OLD = "    if n % 2 == 0:\n        return s[mid]"
NEW = "    if n % 2 == 0:\n        return (s[mid - 1] + s[mid]) / 2"


@pytest.fixture
def task(tmp_path):
    return fresh_copy(FIXTURES, "median", tmp_path / "median")


def raw_session(server, coro_fn):
    async def go():
        async with create_connected_server_and_client_session(server) as session:
            return await coro_fn(session)
    return asyncio.run(go())


def test_schemas_match_tool_specs(task):
    server = S.build_mcp_server(task)
    assert server.name == "pa4-tools"
    listed = raw_session(server, lambda s: s.list_tools()).tools
    by_name = {t.name: t for t in listed}
    for spec in T.TOOL_SPECS:
        f = spec["function"]
        t = by_name[f["name"]]
        assert t.description == f["description"]
        props = t.inputSchema.get("properties", {})
        assert list(props) == list(f["parameters"]["properties"])
        assert sorted(t.inputSchema.get("required", [])) == sorted(f["parameters"]["required"])
        for name, p in props.items():
            assert p["type"] == f["parameters"]["properties"][name]["type"]
    vf = by_name["view_file"].inputSchema["properties"]
    assert vf["start"]["default"] == 1 and vf["window"]["default"] == T.VIEW_DEFAULT
    assert by_name["search_code"].inputSchema["properties"]["max_hits"]["default"] == 30


def test_tool_error_is_mcp_error(task):
    server = S.build_mcp_server(task)
    res = raw_session(server, lambda s: s.call_tool("view_file", {"path": "missing.py"}))
    assert res.isError and "no such file: missing.py" in res.content[0].text
    ok = raw_session(server, lambda s: s.call_tool("list_files", {}))
    assert not ok.isError and "src/stats.py" in ok.content[0].text


def test_mcp_tools_to_openai_copies():
    schema = {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]}
    tools = [types.Tool(name="t", description=None, inputSchema=schema)]
    out = S.mcp_tools_to_openai(tools)
    assert out == [{"type": "function", "function": {"name": "t", "description": "", "parameters": schema}}]
    out[0]["function"]["parameters"]["properties"]["b"] = {}
    assert "b" not in tools[0].inputSchema["properties"]


def test_call_result_to_text():
    r = types.CallToolResult(content=[types.TextContent(type="text", text="a"),
                                      types.ImageContent(type="image", data="", mimeType="image/png"),
                                      types.TextContent(type="text", text="b")], isError=False)
    assert S.call_result_to_text(r) == "a\n[image content omitted]\nb"
    e = types.CallToolResult(content=[types.TextContent(type="text", text="boom")], isError=True)
    assert S.call_result_to_text(e) == "ERROR: boom"


def test_agent_solves_over_mcp(task):
    llm = ScriptedLLM([reply(tool_calls=[("view_file", {"path": "src/stats.py"})]),
                       reply(tool_calls=[("edit_file", {"path": "src/stats.py", "old_str": OLD, "new_str": NEW})]),
                       reply(tool_calls=[("run_tests", {})]), reply("Fixed.")])
    with MCPToolBox(S.build_mcp_server(task)) as tools:
        r = S.run_agent(task, llm, tools=tools)
    assert r["solved"] and r["stop"] == "final_answer" and r["tool_errors"] == 0


def test_mcp_errors_count_as_tool_errors(task):
    llm = ScriptedLLM([reply(tool_calls=[("view_file", {"path": "tests/test_stats.py"})]), reply("x")])
    with MCPToolBox(S.build_mcp_server(task)) as tools:
        r = S.run_agent(task, llm, tools=tools, verify=False)
    assert r["tool_errors"] == 1 and r["messages"][3]["content"].startswith("ERROR")
