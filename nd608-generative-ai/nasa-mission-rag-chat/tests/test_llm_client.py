from types import SimpleNamespace

import llm_client


def test_system_prompt_is_nasa_expert_grounded_and_cites():
    p = llm_client.SYSTEM_PROMPT.lower()
    assert "nasa mission expert" in p
    assert "[source n]" in p
    assert "insufficient" in p and "never guess" in p


def test_messages_history_trimmed_and_context_only_on_current_turn():
    history = []
    for i in range(10):
        history += [{"role": "user", "content": f"q{i}", "extra": "drop me"},
                    {"role": "assistant", "content": f"a{i}"}]
    history.append({"role": "system", "content": "should not be forwarded"})
    msgs = llm_client.build_messages("What failed on Apollo 13?", "CTX-BLOCK", history)
    assert msgs[0]["role"] == "system"
    middle = msgs[1:-1]
    assert len(middle) == llm_client.MAX_HISTORY_MESSAGES
    assert middle[-1]["content"] == "a9"
    assert all(set(m) == {"role", "content"} and m["role"] in ("user", "assistant") for m in middle)
    assert "CTX-BLOCK" in msgs[-1]["content"] and "What failed on Apollo 13?" in msgs[-1]["content"]
    assert sum("CTX-BLOCK" in m["content"] for m in msgs) == 1


def test_empty_context_asks_model_to_say_so():
    msgs = llm_client.build_messages("Q?", "", [])
    assert "no documents were retrieved" in msgs[-1]["content"].lower()


def test_generate_response_sends_messages(monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, api_key, base_url=None):
            captured["key"] = api_key
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="Answer [Source 1]"))])

    monkeypatch.setattr(llm_client, "OpenAI", FakeClient)
    out = llm_client.generate_response("k", "Q?", "ctx", [{"role": "user", "content": "hi"}])
    assert out == "Answer [Source 1]"
    assert captured["model"] == "gpt-4.1-mini" and captured["key"] == "k"
    assert captured["messages"][0]["role"] == "system" and len(captured["messages"]) == 3
