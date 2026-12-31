"""Local OpenAI-compatible relay for the MetaGPT baseline (Experiment 5, plan v1.16).

MetaGPT never sees the API key. It talks to this relay on 127.0.0.1, and the relay
  * forwards each chat-completion call to the registered deployment with the same settings
    as Experiment 3 (model, reasoning effort, max_completion_tokens per call);
  * removes the parameters the deployment rejects (temperature, top_p, penalties, max_tokens);
  * counts the tokens the provider reports and refuses every call once the run's cap is reached;
  * logs every request and reply (JSON lines) so that all prompts and responses can be released.

The key and endpoint come from the environment (GitHub secrets). Nothing is written to disk
except the log and the counter file, and neither contains the key.

Usage:
    python scripts/llm_relay.py --port 8765 --model gpt-6-luna --reasoning-effort low \
        --max-completion-tokens 16000 --cap 600000 --log run/calls.jsonl --state run/relay_state.json
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

try:
    from objectgraph.llm import upstream_model_id, bedrock_base_url
except ImportError:  # relay run from a checkout without the package on the path
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from objectgraph.llm import upstream_model_id, bedrock_base_url, bedrock_base_url
upstream_model = None

DROP = ("temperature", "top_p", "presence_penalty", "frequency_penalty", "max_tokens", "n", "stop",
        "logit_bias", "stream_options")


class State:
    def __init__(self, cap: int, path: Path):
        self.cap, self.path = cap, path
        self.lock = threading.Lock()
        self.calls = self.refused = self.errors = self.rate_limited = 0
        self.input = self.output = self.reasoning = 0
        self.cap_reached = False
        self.save()

    @property
    def total(self) -> int:
        return self.input + self.output

    def save(self) -> None:          # written to a temporary file and renamed, so a reader never sees half a file
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "calls": self.calls, "refused": self.refused, "errors": self.errors, "rate_limited_waits": self.rate_limited,
            "input_tokens": self.input, "output_tokens": self.output, "reasoning_tokens": self.reasoning,
            "total_tokens": self.total, "cap": self.cap, "cap_reached": self.cap_reached}, indent=1))
        os.replace(tmp, self.path)


def make_handler(a, state: State, client: httpx.Client, upstream: str, key: str):
    log = open(a.log, "a", encoding="utf-8")
    log_lock = threading.Lock()

    def write_log(rec: dict) -> None:
        with log_lock:
            log.write(json.dumps(rec, ensure_ascii=False) + "\n")
            log.flush()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):        # keep the console quiet
            return

        def _send(self, code: int, obj: dict) -> None:
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):                    # some clients list models first
            self._send(200, {"object": "list", "data": [{"id": a.model, "object": "model"}]})

        def do_POST(self):
            if not self.path.rstrip("/").endswith("chat/completions"):
                self._send(404, {"error": {"message": f"relay only serves chat/completions, not {self.path}"}})
                return
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            with state.lock:
                if state.total >= state.cap:
                    state.cap_reached = True
                    state.refused += 1
                    state.save()
                    refuse = True
                else:
                    state.calls += 1
                    n = state.calls
                    state.save()
                    refuse = False
            if refuse:
                write_log({"t": time.time(), "refused": "token cap reached", "messages": req.get("messages")})
                self._send(400, {"error": {"message": f"token cap of {state.cap} reached; call refused",
                                           "type": "invalid_request_error", "code": "token_cap"}})
                return
            body = {k: v for k, v in req.items() if k not in DROP}
            body["model"] = upstream_model  # provider ID; logs and replies keep the registered name
            body["max_completion_tokens"] = a.max_completion_tokens
            if a.reasoning_effort:
                body["reasoning_effort"] = a.reasoning_effort
            want_stream = bool(body.pop("stream", False))   # MetaGPT always streams; the provider is called
                                                            # without streaming and the reply is sent back as SSE
            t0 = time.time()
            try:
                # Rate limits (429) and brief provider overload (503) are waited out here, as the one-agent client
                # does (objectgraph/llm.py), so MetaGPT is not stopped by the provider's per-minute token quota.
                # Waiting calls are logged and cost no tokens; Retry-After is honoured.
                for attempt in range(a.max_retries + 1):
                    r = client.post(upstream, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=a.timeout)
                    code, out = r.status_code, r.json()
                    if code not in (429, 503) or attempt == a.max_retries:
                        break
                    ra = r.headers.get("retry-after-ms") or r.headers.get("retry-after")
                    try:
                        wait = float(ra) / (1000 if r.headers.get("retry-after-ms") else 1)
                    except (TypeError, ValueError):
                        wait = min(60.0, 5.0 * 2 ** attempt)
                    wait = min(max(wait, 1.0), 120.0) + random.uniform(0, 2)
                    write_log({"t": time.time(), "call": n, "status": code, "rate_limited": True,
                               "attempt": attempt + 1, "wait_seconds": round(wait, 1)})
                    with state.lock:
                        state.rate_limited += 1
                        state.save()
                    time.sleep(wait)
            except Exception as e:           # network failure: tell the client, do not count tokens
                with state.lock:
                    state.errors += 1
                    state.save()
                write_log({"t": t0, "call": n, "request": body, "error": f"{type(e).__name__}: {e}"})
                self._send(502, {"error": {"message": f"relay could not reach the provider: {type(e).__name__}"}})
                return
            u = out.get("usage") or {}
            with state.lock:
                state.input += int(u.get("prompt_tokens") or 0)
                state.output += int(u.get("completion_tokens") or 0)
                state.reasoning += int((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
                if code >= 400:
                    state.errors += 1
                state.save()
            write_log({"t": t0, "seconds": round(time.time() - t0, 2), "call": n, "status": code,
                       "request": body, "response": out})
            if code >= 400 or not want_stream:
                self._send(code, out)
            else:
                self._send_sse(out)

        def _send_sse(self, out: dict) -> None:
            ch = (out.get("choices") or [{}])[0]
            msg = ch.get("message") or {}
            base = {"id": out.get("id", "relay"), "object": "chat.completion.chunk",
                    "created": out.get("created", 0), "model": out.get("model", a.model)}
            first = {**base, "choices": [{"index": 0, "delta": {"role": "assistant", "content": msg.get("content") or ""},
                                          "finish_reason": None}]}
            last = {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": ch.get("finish_reason") or "stop"}],
                    "usage": out.get("usage")}
            body = "".join(f"data: {json.dumps(x)}\n\n" for x in (first, last)) + "data: [DONE]\n\n"
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return H


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--model", required=True)
    ap.add_argument("--reasoning-effort", default="low")
    ap.add_argument("--max-completion-tokens", type=int, default=16000)
    ap.add_argument("--cap", type=int, required=True, help="token cap for this run (input + output)")
    ap.add_argument("--log", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--max-retries", type=int, default=12, help="waits on 429/503 before the error is passed on")
    ap.add_argument("--provider", choices=["azure", "bedrock"], default="azure",
                    help="azure: $AZURE_OPENAI_ENDPOINT / $AZURE_OPENAI_API_KEY; "
                         "bedrock: $BEDROCK_BASE_URL (default bedrock-mantle us-east-1) / $AWS_BEARER_TOKEN_BEDROCK")
    ap.add_argument("--upstream", default=None, help="dry run: fake chat-completions server")
    a = ap.parse_args()
    if a.upstream:
        endpoint = a.upstream
    elif a.provider == "bedrock":
        endpoint = bedrock_base_url()
    else:
        endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT", "")
    if not endpoint:
        raise SystemExit("no upstream: set AZURE_OPENAI_ENDPOINT, use --provider bedrock, or --upstream")
    upstream = endpoint if endpoint.rstrip("/").endswith("chat/completions") else endpoint.rstrip("/") + "/chat/completions"
    key = os.environ.get("AWS_BEARER_TOKEN_BEDROCK" if a.provider == "bedrock" else "AZURE_OPENAI_API_KEY", "dry-run")
    global upstream_model
    upstream_model = upstream_model_id(a.model, endpoint)
    Path(a.log).parent.mkdir(parents=True, exist_ok=True)
    state = State(a.cap, Path(a.state))
    with httpx.Client() as client:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(a, state, client, upstream, key))
        print(f"relay on 127.0.0.1:{a.port} -> {upstream.split('//')[-1].split('/')[0]} (model {a.model} as {upstream_model}, cap {a.cap})",
              flush=True)
        srv.serve_forever()


if __name__ == "__main__":
    main()
