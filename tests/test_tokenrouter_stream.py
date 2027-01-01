"""The streamed TokenRouter call must give back the same text and token counts as a plain reply."""
from types import SimpleNamespace as NS

from objectgraph.llm import LLM


class FakeCompletions:
    def create(self, **kw):
        assert kw["stream"] is True and kw["stream_options"] == {"include_usage": True}
        def delta(t):
            return NS(model="deepseek-v4.1-flash-1214", usage=None, choices=[NS(delta=NS(content=t))])
        yield from [delta("def add(a, b):"), delta("\n    return a + b\n"),
                    NS(model="deepseek-v4.1-flash-1214", choices=[], usage=NS(prompt_tokens=12, completion_tokens=9))]


def test_streamed_reply_is_reassembled(tmp_path, monkeypatch):
    monkeypatch.setenv("TOKENROUTER_API_KEY", "dummy")
    llm = LLM("tokenrouter", "deepseek/deepseek-v4.1-flash-1214-free", str(tmp_path), temperature=0.0, max_tokens=100)
    llm._client = NS(chat=NS(completions=FakeCompletions()))
    r = llm._create("sys", "user")
    assert r.choices[0].message.content == "def add(a, b):\n    return a + b\n"
    assert r.usage.prompt_tokens == 12 and r.usage.completion_tokens == 9 and r.model == "deepseek-v4.1-flash-1214"
