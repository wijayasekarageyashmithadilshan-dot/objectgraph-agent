from objectgraph.llm import upstream_model_id


def test_azure_keeps_name(monkeypatch):
    monkeypatch.delenv("LLM_UPSTREAM_MODEL_ID", raising=False)
    assert upstream_model_id("gpt-6-luna", "https://x.openai.azure.com/openai/v1/") == "gpt-6-luna"


def test_bedrock_mantle(monkeypatch):
    monkeypatch.delenv("LLM_UPSTREAM_MODEL_ID", raising=False)
    assert upstream_model_id("gpt-6-luna", "https://bedrock-mantle.us-east-1.api.aws/openai/v1") == "openai.gpt-6-luna"


def test_bedrock_runtime(monkeypatch):
    monkeypatch.delenv("LLM_UPSTREAM_MODEL_ID", raising=False)
    assert upstream_model_id("gpt-6-luna", "https://bedrock-runtime.eu-north-1.amazonaws.com/openai/v1") == "global.openai.gpt-6-luna"


def test_override(monkeypatch):
    monkeypatch.setenv("LLM_UPSTREAM_MODEL_ID", "global.openai.gpt-6-luna")
    assert upstream_model_id("gpt-6-luna", "https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1") == "global.openai.gpt-6-luna"


def test_bedrock_default_url(monkeypatch):
    from objectgraph.llm import bedrock_base_url
    monkeypatch.delenv("BEDROCK_BASE_URL", raising=False)
    assert bedrock_base_url() == "https://bedrock-mantle.us-east-1.api.aws/openai/v1"
    monkeypatch.setenv("BEDROCK_BASE_URL", "")
    assert bedrock_base_url().startswith("https://bedrock-mantle")


def test_bedrock_llm_sends_prefixed_id(monkeypatch):
    from objectgraph.llm import LLM
    sent = {}

    class FakeCompletions:
        def create(self, **kw):
            sent.update(kw)
            class R:  # minimal response
                class U: prompt_tokens = 3; completion_tokens = 2
                usage = U()
                model = kw["model"]
                choices = [type("C", (), {"message": type("M", (), {"content": "OK"})()})()]
            return R()

    monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "test-key")
    monkeypatch.delenv("BEDROCK_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_UPSTREAM_MODEL_ID", raising=False)
    import openai
    class FakeClient:
        def __init__(self, **kw):
            sent["base_url"] = kw.get("base_url")
            self.chat = type("Ch", (), {"completions": FakeCompletions()})()
    monkeypatch.setattr(openai, "OpenAI", FakeClient)
    llm = LLM("bedrock", "gpt-6-luna", cache_dir="/tmp/og_test_cache_bedrock", max_tokens=100, reasoning_effort="low")
    llm.call("sys", "hi")
    assert sent["model"] == "openai.gpt-6-luna"
    assert sent["base_url"] == "https://bedrock-mantle.us-east-1.api.aws/openai/v1"
    assert sent["max_completion_tokens"] == 100 and sent["reasoning_effort"] == "low"
