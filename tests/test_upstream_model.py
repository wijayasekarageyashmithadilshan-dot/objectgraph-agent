from objectgraph.llm import upstream_model_id


def test_azure_keeps_name(monkeypatch):
    monkeypatch.delenv("LLM_UPSTREAM_MODEL_ID", raising=False)
    assert upstream_model_id("gpt-6-luna", "https://x.openai.azure.com/openai/v1/") == "gpt-6-luna"


def test_bedrock_mantle(monkeypatch):
    monkeypatch.delenv("LLM_UPSTREAM_MODEL_ID", raising=False)
    assert upstream_model_id("gpt-6-luna", "https://bedrock-mantle.us-east-1.api.aws/openai/v1") == "openai.gpt-6-luna"


def test_bedrock_runtime(monkeypatch):
    monkeypatch.delenv("LLM_UPSTREAM_MODEL_ID", raising=False)
    assert upstream_model_id("gpt-6-luna", "https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1") == "us.openai.gpt-6-luna"


def test_override(monkeypatch):
    monkeypatch.setenv("LLM_UPSTREAM_MODEL_ID", "global.openai.gpt-6-luna")
    assert upstream_model_id("gpt-6-luna", "https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1") == "global.openai.gpt-6-luna"
