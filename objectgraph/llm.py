"""One door for every model call, with record-and-replay caching.

    llm = LLM(provider="anthropic", model="claude-sonnet-5-5", cache_dir="cache")
    text = llm.call(system, user, tag="agent_1", run_id=0)

* The cache key is sha256(provider, model, params, system, user, run_id).
* A hit returns the stored reply. A miss calls the provider and appends one
  JSON line (request, reply, usage, returned model id, timestamp).
* offline=True raises CacheMiss instead of calling the API. Examiners use
  this mode to rebuild every table without a key.
* Providers: "anthropic" (ANTHROPIC_API_KEY), "openrouter" (OPENROUTER_API_KEY;
  reaches Claude, Qwen, GPT and others through one key), "openai"
  (OPENAI_API_KEY, optional OPENAI_BASE_URL for any OpenAI-compatible server),
  "vercel" (Vercel AI Gateway, AI_GATEWAY_API_KEY), "deepseek" (DEEPSEEK_API_KEY), "gemini" (GEMINI_API_KEY),
  "ollama" (local server, no key) and "fake" (tests).
* API keys are read from environment variables only and are never written to
  the cache.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path


# provider -> (default base URL, environment variable holding the key)
OPENAI_COMPATIBLE = {
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "openai": (None, "OPENAI_API_KEY"),
    "vercel": ("https://ai-gateway.vercel.sh/v1", "AI_GATEWAY_API_KEY"),
    "deepseek": ("https://api.deepseek.com", "DEEPSEEK_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY"),   # NVIDIA API catalog (build.nvidia.com)
    "tokenrouter": ("https://api.tokenrouter.com/v1", "TOKENROUTER_API_KEY"),   # tokenrouter.com gateway
    "ollama": ("http://localhost:11434/v1", None),
    # Azure OpenAI v1 endpoint, e.g. https://<resource>.openai.azure.com/openai/v1/ (secret AZURE_OPENAI_ENDPOINT)
    "azure": (None, "AZURE_OPENAI_API_KEY"),
    # Amazon Bedrock, OpenAI-compatible endpoint; key = Bedrock API key in AWS_BEARER_TOKEN_BEDROCK,
    # base URL in BEDROCK_BASE_URL (default: bedrock-mantle, us-east-1)
    "bedrock": ("https://bedrock-mantle.us-east-1.api.aws/openai/v1", "AWS_BEARER_TOKEN_BEDROCK"),
}

BEDROCK_DEFAULT_URL = "https://bedrock-mantle.us-east-1.api.aws/openai/v1"


def bedrock_base_url() -> str:
    return (os.environ.get("BEDROCK_BASE_URL") or "").strip() or BEDROCK_DEFAULT_URL


def upstream_model_id(model: str, endpoint: str = "") -> str:
    """Model ID sent to the provider; records keep the registered name (e.g. gpt-6-luna).
    Amazon Bedrock names OpenAI models with a prefix: openai.<name> on the bedrock-mantle endpoint and the
    global inference profile global.openai.<name> on bedrock-runtime. LLM_UPSTREAM_MODEL_ID overrides both."""
    override = (os.environ.get("LLM_UPSTREAM_MODEL_ID") or "").strip()
    if override:
        return override
    ep = (endpoint or "").lower()
    if "openai." in model:
        return model
    if "bedrock-mantle" in ep:
        return "openai." + model
    if "bedrock-runtime" in ep:   # in-Region calls are not offered; the global profile works from every source Region
        return "global.openai." + model
    return model


class CacheMiss(RuntimeError):
    pass


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0
    cached_calls: int = 0
    fresh_input_tokens: int = 0       # tokens actually sent to the provider (cache hits excluded)
    fresh_output_tokens: int = 0
    by_tag: dict = field(default_factory=dict)

    @property
    def fresh_total(self) -> int:
        return self.fresh_input_tokens + self.fresh_output_tokens

    @property
    def total(self) -> int:
        return self.input_tokens + self.output_tokens

    def add(self, tag: str, inp: int, out: int, cached: bool) -> None:
        self.input_tokens += inp
        self.output_tokens += out
        self.calls += 1
        self.cached_calls += int(cached)
        if not cached:
            self.fresh_input_tokens += inp
            self.fresh_output_tokens += out
        t = self.by_tag.setdefault(tag, {"input_tokens": 0, "output_tokens": 0, "calls": 0})
        t["input_tokens"] += inp
        t["output_tokens"] += out
        t["calls"] += 1


class LLM:
    def __init__(self, provider: str = "anthropic", model: str = "claude-sonnet-5-5",
                 cache_dir: str | Path = "cache", offline: bool = False,
                 temperature: float = 0.0, max_tokens: int = 8000,
                 token_budget: int | None = None, fake_fn=None, reasoning_effort: str | None = None,
                 reasoning_enabled: bool | None = None):
        self.provider, self.model = provider, model
        self.params = {"temperature": temperature, "max_tokens": max_tokens}
        if reasoning_effort:            # only added when set, so existing cache keys are unchanged
            self.params["reasoning_effort"] = reasoning_effort
        if reasoning_enabled is not None:   # OpenRouter: switch hidden reasoning on or off
            self.params["reasoning_enabled"] = bool(reasoning_enabled)
        self.offline = offline
        self.token_budget = token_budget
        self.usage = Usage()               # per-run usage (the pipeline replaces it for every run)
        self.job_fresh_input = 0           # tokens actually sent to the provider over the whole job;
        self.job_fresh_output = 0          # never reset, used for the task token ceiling
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.cache_dir / f"{provider}__{model.replace('/', '--').replace(':', '-')}.jsonl"
        self._cache = {}
        if self.cache_file.exists():
            for line in self.cache_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rec = json.loads(line)
                    self._cache[rec["key"]] = rec
        self._fake_fn = fake_fn
        self._client = None

    def key(self, system: str, user: str, run_id: int) -> str:
        blob = json.dumps([self.provider, self.model, self.params, system, user, run_id],
                          ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def _check_budget(self) -> None:
        if self.token_budget is not None and self.usage.total >= self.token_budget:
            raise BudgetExceeded(f"token budget {self.token_budget} reached ({self.usage.total})")

    def call(self, system: str, user: str, tag: str = "", run_id: int = 0) -> str:
        self._check_budget()
        k = self.key(system, user, run_id)
        if k in self._cache:
            rec = self._cache[k]
            self.usage.add(tag, rec["usage"]["input_tokens"], rec["usage"]["output_tokens"], cached=True)
            return rec["response"]
        if self.offline:
            raise CacheMiss(f"no cached reply for tag={tag!r} key={k[:12]} (offline mode)")
        text, inp, out, model_id = self._call_provider(system, user)
        rec = {"key": k, "tag": tag, "run_id": run_id, "provider": self.provider,
               "model_requested": self.model, "model_returned": model_id, "params": self.params,
               "system": system, "user": user, "response": text,
               "usage": {"input_tokens": inp, "output_tokens": out},
               "temperature_omitted": bool(self.provider == "azure" and LLM._azure_no_temperature),
               "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with self.cache_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._cache[k] = rec
        self.usage.add(tag, inp, out, cached=False)
        self.job_fresh_input += inp
        self.job_fresh_output += out
        return text

    def _call_provider(self, system: str, user: str) -> tuple[str, int, int, str]:
        if self.provider == "fake":
            text = self._fake_fn(system, user) if self._fake_fn else "OK"
            return text, len(system + user) // 4, len(text) // 4, "fake"
        if self.provider == "anthropic":
            if self._client is None:
                import anthropic
                if not os.environ.get("ANTHROPIC_API_KEY"):
                    raise RuntimeError("Set ANTHROPIC_API_KEY in your environment (never in code).")
                self._client = anthropic.Anthropic(max_retries=5)
            resp = self._client.messages.create(
                model=self.model, system=system,
                messages=[{"role": "user", "content": user}], **self.params)
            text = "".join(getattr(b, "text", "") for b in resp.content)
            return text, resp.usage.input_tokens, resp.usage.output_tokens, resp.model
        if self.provider in OPENAI_COMPATIBLE:
            base_default, key_var = OPENAI_COMPATIBLE[self.provider]
            if self._client is None:
                from openai import OpenAI
                key = os.environ.get(key_var) if key_var else "ollama"
                if not key:
                    raise RuntimeError(f"Set {key_var} in your environment (never in code).")
                base = (os.environ.get("OPENAI_BASE_URL") if self.provider == "openai"
                        else os.environ.get("AZURE_OPENAI_ENDPOINT") if self.provider == "azure"
                        else bedrock_base_url() if self.provider == "bedrock" else None)
                self._base = base or base_default or ""
                if self.provider == "azure" and not base:
                    raise RuntimeError("Set AZURE_OPENAI_ENDPOINT (https://<resource>.openai.azure.com/openai/v1/).")
                # free models count every attempt against a daily quota, so no silent SDK retries
                self._client = OpenAI(api_key=key, base_url=base or base_default,
                                      max_retries=0 if self.model.endswith((":free", "-free")) else 5)
            import time
            import openai as _oa
            last = None
            # TokenRouter's free tier answers bursts with 429 and long replies with 524 (gateway timeout):
            # longer waits there (plan v1.21, deviation 2027-01-01); other providers unchanged
            waits = (0, 30, 60, 120, 240, 480, 600, 600) if self.provider == "tokenrouter" else (0, 20, 45, 90, 180)
            for wait in waits:
                if wait:
                    print(f"   provider error ({type(last).__name__}: {str(last)[:160]}); retrying in {wait}s")
                    time.sleep(wait)
                try:
                    resp = self._create(system, user)
                    break
                except _oa.APIStatusError as e:
                    last = e
                    if e.status_code in (401, 402, 403, 404):   # key, credit, access or model problem: stop
                        raise RuntimeError(f"{self.provider} refused the call ({e.status_code}): {str(e)[:300]}") from e
                    msg = str(e).lower()
                    if e.status_code == 429 and ("per-day" in msg or "per day" in msg or "daily" in msg):
                        raise RuntimeError(f"{self.provider} refused the call (429, daily free limit reached; "
                                           f"run again tomorrow): {str(e)[:200]}") from e
                except (_oa.APIConnectionError, _oa.APITimeoutError) as e:
                    last = e
            else:
                raise RuntimeError(f"{self.provider} kept failing after {len(waits)} tries: {str(last)[:300]}")
            text = resp.choices[0].message.content or ""
            u = resp.usage
            inp = getattr(u, "prompt_tokens", 0) or 0 if u else 0
            out = getattr(u, "completion_tokens", 0) or 0 if u else 0
            return text, inp, out, getattr(resp, "model", self.model) or self.model
        raise ValueError(f"unknown provider {self.provider}")

    def _create(self, system: str, user: str):
        if self.provider in ("azure", "bedrock"):   # GPT-6 family: same parameters on both providers
            return self._create_azure(system, user)
        if self.provider == "tokenrouter":          # streamed, so long replies do not hit the gateway timeout (524)
            return self._create_streamed(system, user)
        return self._client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": user}],
                temperature=self.params["temperature"], max_tokens=self.params["max_tokens"],
                **({"reasoning_effort": self.params["reasoning_effort"]} if "reasoning_effort" in self.params else {}),
                **({"extra_body": {"reasoning": {"enabled": self.params["reasoning_enabled"]}}}
                   if "reasoning_enabled" in self.params else {}))

    def _create_streamed(self, system: str, user: str):
        """Same request as _create, received as a stream and put back together; the reply text is identical."""
        from types import SimpleNamespace
        stream = self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=self.params["temperature"], max_tokens=self.params["max_tokens"],
            stream=True, stream_options={"include_usage": True})
        parts, usage, model = [], None, self.model
        for ch in stream:
            model = getattr(ch, "model", None) or model
            if getattr(ch, "usage", None):
                usage = ch.usage
            for c in (ch.choices or []):
                if c.delta and c.delta.content:
                    parts.append(c.delta.content)
        msg = SimpleNamespace(content="".join(parts))
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=usage, model=model)

    _azure_no_temperature = False

    def _create_azure(self, system: str, user: str):
        """GPT-6/GPT-5 family on Azure OpenAI or Amazon Bedrock: max_completion_tokens (includes any reasoning tokens) and
        reasoning_effort. Temperature 0 is sent; if the deployment rejects a temperature, the call is
        repeated once without it and every later call omits it (recorded as the model default)."""
        import openai as _oa
        kw = dict(model=upstream_model_id(self.model, getattr(self, "_base", "")), messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                  max_completion_tokens=self.params["max_tokens"])
        if "reasoning_effort" in self.params:
            kw["reasoning_effort"] = self.params["reasoning_effort"]
        if not LLM._azure_no_temperature:
            try:
                return self._client.chat.completions.create(temperature=self.params["temperature"], **kw)
            except _oa.BadRequestError as e:
                if "temperature" not in str(e).lower():
                    raise
                LLM._azure_no_temperature = True
                print("   note: this deployment does not accept a temperature; using the model default from now on")
        return self._client.chat.completions.create(**kw)
