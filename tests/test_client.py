"""Unit tests for the client pieces, with MCP sessions and Claude replaced by fakes."""
import json
from types import SimpleNamespace

import pytest

import starter_client
from starter_client import ChatSession, Configuration, DataExtractor, Server


# --- Configuration -----------------------------------------------------------

def test_load_config_reads_servers(tmp_path):
    path = tmp_path / "server_config.json"
    path.write_text(json.dumps({"mcpServers": {"a": {"command": "uv", "args": []}}}))

    assert Configuration.load_config(path)["mcpServers"]["a"]["command"] == "uv"


def test_load_config_requires_mcp_servers(tmp_path):
    path = tmp_path / "server_config.json"
    path.write_text("{}")

    with pytest.raises(ValueError):
        Configuration.load_config(path)


def test_load_config_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        Configuration.load_config(tmp_path / "nope.json")


def test_repo_config_points_at_starter_server():
    config = Configuration.load_config(starter_client.Path(starter_client.__file__).parent / "server_config.json")

    assert config["mcpServers"]["llm_inference"]["args"] == ["run", "starter_server.py"]


# --- Server ------------------------------------------------------------------

class FakeSession:
    def __init__(self, failures=0):
        self.failures = failures
        self.calls = []

    async def list_tools(self):
        tool = SimpleNamespace(name="scrape_websites", description="Scrape", inputSchema={"type": "object"})
        return SimpleNamespace(tools=[tool])

    async def call_tool(self, name, arguments, read_timeout_seconds=None):
        self.calls.append((name, arguments, read_timeout_seconds))
        if len(self.calls) <= self.failures:
            raise RuntimeError("transient")
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="ok")], isError=False)


async def test_list_tools_needs_session():
    with pytest.raises(RuntimeError):
        await Server("x", {}).list_tools()


async def test_list_tools_formats_definitions():
    server = Server("x", {})
    server.session = FakeSession()

    assert await server.list_tools() == [
        {"name": "scrape_websites", "description": "Scrape", "input_schema": {"type": "object"}}
    ]


async def test_execute_tool_retries_then_succeeds():
    server = Server("x", {})
    server.session = FakeSession(failures=1)

    result = await server.execute_tool("t", {"a": 1}, retries=2, delay=0)

    assert result.content[0].text == "ok"
    assert len(server.session.calls) == 2
    assert server.session.calls[0][2].total_seconds() == 60


async def test_execute_tool_gives_up_after_retries():
    server = Server("x", {})
    server.session = FakeSession(failures=5)

    with pytest.raises(RuntimeError):
        await server.execute_tool("t", {}, retries=2, delay=0)
    assert len(server.session.calls) == 2


# --- DataExtractor -----------------------------------------------------------

class RecordingServer:
    def __init__(self):
        self.queries = []

    async def execute_tool(self, name, arguments):
        self.queries.append((name, arguments["query"]))


async def test_extract_and_store_escapes_quotes():
    sqlite = RecordingServer()
    extractor = DataExtractor(sqlite, anthropic_client=None)

    async def fake_extraction(prompt):
        return json.dumps({
            "company_name": "deepinfra's",
            "plans": [{"plan_name": "DeepSeek-V3", "input_tokens": 0.38, "output_tokens": 0.89,
                       "features": ["fast"], "limitations": "it's rate limited"}],
        })
    extractor._get_structured_extraction = fake_extraction

    await extractor.extract_and_store_data("What's the price?", "answer")

    assert len(sqlite.queries) == 1
    name, query = sqlite.queries[0]
    assert name == "write_query"
    assert "'deepinfra''s'" in query
    assert "'it''s rate limited'" in query
    assert "'0.38'" in query and "'0.89'" in query
    assert """'["fast"]'""" in query


# --- ChatSession.process_query ----------------------------------------------

def text_block(text):
    return SimpleNamespace(type="text", text=text)


def tool_block(tool_id, name, args):
    return SimpleNamespace(type="tool_use", id=tool_id, name=name, input=args)


class FakeMessages:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(json.loads(json.dumps(kwargs, default=lambda o: o.__dict__)))
        return SimpleNamespace(content=self.responses.pop(0))


class ToolServer:
    def __init__(self, name):
        self.name = name
        self.calls = []

    async def execute_tool(self, tool_name, arguments):
        self.calls.append((tool_name, arguments))
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=f"{tool_name} result for https://deepinfra.com/pricing")],
            isError=False,
        )


async def test_process_query_runs_tool_loop(capsys):
    scraper = ToolServer("llm_inference")
    session = ChatSession([scraper], api_key="test")
    session.tool_to_server = {"extract_scraped_info": "llm_inference"}
    fake = FakeMessages([
        [text_block("Let me look."),
         tool_block("t1", "extract_scraped_info", {"identifier": "deepinfra"}),
         tool_block("t2", "extract_scraped_info", {"identifier": "cloudrift"})],
        [text_block("DeepInfra charges $0.38 per million input tokens.")],
    ])
    session.anthropic = SimpleNamespace(messages=fake)
    stored = {}

    class Extractor:
        async def extract_and_store_data(self, query, response, source_url):
            stored.update(query=query, response=response, source_url=source_url)
    session.data_extractor = Extractor()

    await session.process_query("How much does deepinfra charge?")

    assert scraper.calls == [("extract_scraped_info", {"identifier": "deepinfra"}),
                             ("extract_scraped_info", {"identifier": "cloudrift"})]
    assert len(fake.requests) == 2
    second = fake.requests[1]["messages"]
    assert [m["role"] for m in second] == ["user", "assistant", "user"]
    # both results go back in one user message
    assert [r["tool_use_id"] for r in second[2]["content"]] == ["t1", "t2"]
    assert second[2]["content"][0]["content"][0]["type"] == "text"
    assert fake.requests[1]["model"] == starter_client.CHAT_MODEL
    assert "Let me look." in stored["response"] and "$0.38" in stored["response"]
    assert stored["source_url"] == "https://deepinfra.com/pricing"
    assert "$0.38" in capsys.readouterr().out


async def test_process_query_reports_unknown_tool():
    session = ChatSession([], api_key="test")
    fake = FakeMessages([
        [tool_block("t1", "no_such_tool", {})],
        [text_block("Sorry.")],
    ])
    session.anthropic = SimpleNamespace(messages=fake)

    await session.process_query("hi")

    result = fake.requests[1]["messages"][2]["content"][0]
    assert result["is_error"] is True


async def test_process_query_text_only_makes_one_call():
    session = ChatSession([], api_key="test")
    fake = FakeMessages([[text_block("Hello.")]])
    session.anthropic = SimpleNamespace(messages=fake)

    await session.process_query("hi")

    assert len(fake.requests) == 1


async def test_show_stored_data_prints_rows(capsys):
    class Sqlite:
        async def execute_tool(self, name, arguments):
            assert name == "read_query"
            rows = [{"company_name": "DeepInfra", "plan_name": "DeepSeek-V3",
                     "input_tokens": 0.38, "output_tokens": 0.89, "currency": "USD"}]
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=str(rows))])

    session = ChatSession([], api_key="test")
    session.sqlite_server = Sqlite()

    await session.show_stored_data()

    out = capsys.readouterr().out
    assert "Recently Stored Data:" in out
    assert "• DeepInfra: DeepSeek-V3 - Input Token $0.38, Output Tokens $0.89" in out


def test_long_tool_results_are_truncated(monkeypatch):
    monkeypatch.setattr(starter_client, "MAX_TOOL_RESULT_CHARS", 100)
    result = SimpleNamespace(content=[SimpleNamespace(type="text", text="m" * 80 + "h" * 500)])

    [block] = ChatSession._tool_result_content(result)

    assert block["text"].startswith("m" * 80 + "h" * 20)
    assert "[... truncated 480 characters ...]" in block["text"]


def test_short_tool_results_are_unchanged():
    result = SimpleNamespace(content=[SimpleNamespace(type="text", text="short")])

    assert ChatSession._tool_result_content(result) == [{"type": "text", "text": "short"}]


def test_system_prompt_lists_scraped_providers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "scraped_content").mkdir()
    (tmp_path / "scraped_content" / "scraped_metadata.json").write_text(json.dumps({
        "deepinfra": {"url": "https://deepinfra.com/pricing", "scraped_at": "2026-12-10T08:55:15", "success": True},
        "broken": {"url": "https://broken.example", "success": False},
    }))

    prompt = ChatSession._system_prompt()

    assert "- deepinfra: https://deepinfra.com/pricing (scraped 2026-12-10T08:55)" in prompt
    assert "broken" not in prompt


def test_system_prompt_without_scrapes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert "Nothing has been scraped yet." in ChatSession._system_prompt()


async def test_extract_and_store_handles_several_companies():
    sqlite = RecordingServer()
    extractor = DataExtractor(sqlite, anthropic_client=None)

    async def fake_extraction(prompt):
        return "Here you go:\n" + json.dumps([
            {"company_name": "DeepInfra", "plans": [{"plan_name": "DeepSeek-V3", "input_tokens": 0.32, "output_tokens": 0.89}]},
            {"company_name": "CloudRift", "plans": [{"plan_name": "Qwen3.8-27B-FP8", "input_tokens": 0.15, "output_tokens": 1.0}]},
        ]) + "\n{\"trailing\": true}"
    extractor._get_structured_extraction = fake_extraction

    await extractor.extract_and_store_data("Compare", "answer")

    assert len(sqlite.queries) == 2
    assert "'DeepInfra'" in sqlite.queries[0][1] and "'CloudRift'" in sqlite.queries[1][1]


async def test_extract_and_store_survives_garbage():
    sqlite = RecordingServer()
    extractor = DataExtractor(sqlite, anthropic_client=None)

    async def fake_extraction(prompt):
        return "no json here"
    extractor._get_structured_extraction = fake_extraction

    await extractor.extract_and_store_data("q", "a")  # must not raise

    assert sqlite.queries == []


def test_call_with_retry_retries_unreadable_response():
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise json.JSONDecodeError("Extra data", "{} x", 3)
        return "ok"

    assert starter_client.call_with_retry(create, model="m") == "ok"
    assert calls == [{"model": "m"}, {"model": "m"}]


def test_call_with_retry_gives_up():
    def create(**kwargs):
        raise json.JSONDecodeError("Extra data", "{} x", 3)

    with pytest.raises(json.JSONDecodeError):
        starter_client.call_with_retry(create, attempts=2)
