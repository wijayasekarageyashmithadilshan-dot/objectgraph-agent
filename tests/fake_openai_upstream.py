"""Fake chat-completions server for a free dry run of the MetaGPT baseline (no model, no key).

It answers MetaGPT's structured prompts with their own "format example" and code prompts with a
tiny code block, so MetaGPT's whole flow (PRD, design, tasks, code, review) can run end to end.
The output is meaningless; the dry run checks plumbing only (relay, config, workspace, mapping, scoring).
"""
from __future__ import annotations

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def reply_for(messages: list[dict]) -> str:
    text = "\n".join(str(m.get("content", "")) for m in messages if m.get("role") != "system")
    m = re.search(r"## format example\n(.*?)\n\n## nodes", text, re.S)
    if m:
        return m.group(1).strip()
    if "LGTM" in text or "Code Review" in text:
        return "## Code Review\n1. No.\n\n## Actions\npass\n\n## Code Review Result\nLGTM"
    f = re.search(r"## Code: ([\w./-]+)", text)
    name = f.group(1) if f else "main.py"
    return f"## Code: {name}\n```python\n# dry-run placeholder for {name}\n```"


class H(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        content = reply_for(req.get("messages", []))
        n_in = sum(len(str(m.get("content", ""))) for m in req.get("messages", [])) // 4
        out = {"id": "fake", "object": "chat.completion", "created": 0, "model": req.get("model"),
               "choices": [{"index": 0, "finish_reason": "stop",
                            "message": {"role": "assistant", "content": content}}],
               "usage": {"prompt_tokens": n_in, "completion_tokens": len(content) // 4,
                         "total_tokens": n_in + len(content) // 4}}
        body = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8799
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
