"""Local OpenAI-compatible endpoint that answers through the Codex CLI.

The Udacity starters call the OpenAI API (through Vocareum). This proxy lets them run on a
ChatGPT subscription instead: every chat completion is sent to ``codex exec`` (logged in with
ChatGPT, no API key), and the reply is returned in the OpenAI response format. Embeddings are
computed locally with sentence-transformers.

Start it, then point the OpenAI client at it:

    python codex_proxy.py --port 8787
    export OPENAI_BASE_URL=http://127.0.0.1:8787/v1
    export OPENAI_API_KEY=codex-local      # placeholder, never checked

Supported: POST /v1/chat/completions (messages, tools/tool_choice, response_format,
n=1, stream as a single chunk), POST /v1/embeddings, GET /v1/models.
Not supported: logprobs, images, audio, n>1. ``temperature`` and similar sampling
parameters are accepted and ignored (Codex does not expose them).

Every request and response is appended to ``logs/codex_proxy.jsonl`` for traceability.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CODEX_BIN = os.environ.get("CODEX_BIN", "codex")
CODEX_MODEL = os.environ.get("CODEX_MODEL", "")          # empty = Codex default model
CODEX_EFFORT = os.environ.get("CODEX_EFFORT", "low")     # reasoning effort per call
CODEX_TIMEOUT = int(os.environ.get("CODEX_TIMEOUT", "300"))
EMBED_MODEL = os.environ.get("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
MAX_PARALLEL = int(os.environ.get("CODEX_MAX_PARALLEL", "4"))
LOG_PATH = Path(os.environ.get("CODEX_PROXY_LOG", "logs/codex_proxy.jsonl"))

_slots = threading.Semaphore(MAX_PARALLEL)
_log_lock = threading.Lock()
_embedder = None
_embed_lock = threading.Lock()

PREAMBLE = """You are serving as a plain chat-completion model behind an OpenAI-compatible API.
Rules for this turn:
- Do NOT run shell commands, do NOT read or write files, do NOT browse. Use only the conversation below.
- Act exactly as the assistant described by the system/developer messages of the conversation.
- Write the next assistant message of the conversation and nothing else (no preface, no commentary about these rules).
"""

TOOL_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["content", "tool_calls"],
    "properties": {
        "content": {"type": ["string", "null"]},
        "tool_calls": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "arguments"],
                "properties": {
                    "name": {"type": "string"},
                    "arguments": {"type": "string", "description": "the arguments as a JSON object encoded in a string"},
                },
            },
        },
    },
}


# --------------------------------------------------------------------------- helpers
def _text_of(content) -> str:
    """Flatten OpenAI message content (string or list of parts) to text."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    parts = []
    for part in content:
        if isinstance(part, dict):
            if part.get("type") in ("text", "input_text", "output_text"):
                parts.append(part.get("text", ""))
            else:
                parts.append(f"[{part.get('type', 'part')} omitted]")
        else:
            parts.append(str(part))
    return "\n".join(parts)


def render_conversation(messages: list[dict]) -> str:
    out = []
    for m in messages:
        role = m.get("role", "user")
        if role == "tool":
            out.append(f"<message role=\"tool\" tool_call_id=\"{m.get('tool_call_id', '')}\" name=\"{m.get('name', '')}\">\n"
                       f"{_text_of(m.get('content'))}\n</message>")
            continue
        body = _text_of(m.get("content"))
        calls = m.get("tool_calls") or []
        if calls:
            rendered = [{"id": c.get("id"), "name": c.get("function", {}).get("name"),
                         "arguments": c.get("function", {}).get("arguments")} for c in calls]
            body = (body + "\n" if body else "") + "TOOL CALLS: " + json.dumps(rendered, ensure_ascii=False)
        name = f" name=\"{m['name']}\"" if m.get("name") else ""
        out.append(f"<message role=\"{role}\"{name}>\n{body}\n</message>")
    return "\n\n".join(out)


def strictify(schema):
    """Make a JSON schema acceptable for strict structured output (all keys required, no extras)."""
    schema = copy.deepcopy(schema)

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object" or "properties" in node:
                props = node.get("properties", {})
                node["additionalProperties"] = False
                node["required"] = list(props.keys())
            for key in ("default", "title", "examples"):
                if key in node and not isinstance(node.get(key), dict):
                    node.pop(key, None)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(schema)
    return schema


def build_prompt(req: dict) -> tuple[str, dict | None, str]:
    """Return (prompt, output_schema or None, mode) for a chat request."""
    messages = req.get("messages") or []
    tools = req.get("tools") or []
    functions = req.get("functions") or []  # legacy
    if functions and not tools:
        tools = [{"type": "function", "function": f} for f in functions]
    tool_choice = req.get("tool_choice", "auto")
    response_format = req.get("response_format") or {}

    parts = [PREAMBLE]
    schema = None
    mode = "text"
    if tools and tool_choice != "none":
        mode = "tools"
        schema = TOOL_SCHEMA
        parts.append("TOOLS you may call (OpenAI function-calling format):\n" + json.dumps(tools, ensure_ascii=False))
        rule = ("Reply as a JSON object with keys 'content' and 'tool_calls'. To call one or more tools, list them in "
                "'tool_calls' (name + arguments as a JSON string that matches the tool's parameters) and set 'content' "
                "to null or a short note. To answer the user directly, put the answer in 'content' and use an empty "
                "'tool_calls' list. Tool results appear as <message role=\"tool\"> blocks.")
        if tool_choice == "required":
            rule += " You MUST call at least one tool in this turn."
        elif isinstance(tool_choice, dict):
            rule += f" You MUST call the tool '{tool_choice.get('function', {}).get('name')}' in this turn."
        parts.append(rule)
    elif response_format.get("type") == "json_schema":
        mode = "json"
        js = response_format.get("json_schema", {})
        schema = strictify(js.get("schema", {}))
        parts.append("Reply with a JSON object that matches this schema:\n" + json.dumps(js.get("schema", {}), ensure_ascii=False))
    elif response_format.get("type") == "json_object":
        mode = "json_object"
        parts.append("Reply with a single valid JSON object and nothing else.")

    parts.append("CONVERSATION:\n" + render_conversation(messages))
    parts.append("Now write the next assistant message.")
    return "\n\n".join(parts), schema, mode


class QuotaExceeded(RuntimeError):
    """Codex reported an exhausted plan/workspace quota or a usage limit."""


QUOTA_MARKERS = ("out of credits", "usage limit", "rate limit", "quota", "too many requests")


def run_codex(prompt: str, schema: dict | None) -> tuple[str, int]:
    """Run one codex exec call; return (last message, tokens used)."""
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith("CLAUDE") or k.startswith("ANTHROPIC") or k == "OPENAI_API_KEY"
                   or k == "OPENAI_BASE_URL")}
    with tempfile.TemporaryDirectory(prefix="codex_proxy_") as work:
        out_file = os.path.join(work, "last.txt")
        cmd = [CODEX_BIN, "exec", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config",
               "-s", "read-only", "--color", "never", "-C", work, "-o", out_file,
               "-c", f"model_reasoning_effort={CODEX_EFFORT}"]
        if CODEX_MODEL:
            cmd += ["-m", CODEX_MODEL]
        if schema is not None:
            schema_file = os.path.join(work, "schema.json")
            with open(schema_file, "w") as fh:
                json.dump(schema, fh)
            cmd += ["--output-schema", schema_file]
        cmd.append("-")
        with _slots:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                                  timeout=CODEX_TIMEOUT, env=env, cwd=work)
        if proc.returncode != 0 or not os.path.exists(out_file):
            # Only the tail of the output holds Codex's own messages (the head echoes the prompt).
            tail = (proc.stderr[-400:] + proc.stdout[-400:]).lower()
            if any(marker in tail for marker in QUOTA_MARKERS):
                raise QuotaExceeded("codex quota exhausted: " + (proc.stderr or proc.stdout).strip().splitlines()[-1][:300])
            raise RuntimeError(f"codex exec failed (rc={proc.returncode}): {proc.stderr[-2000:] or proc.stdout[-2000:]}")
        text = open(out_file).read()
    tokens = 0
    match = re.search(r"tokens used\s*\n?\s*([\d.,]+)", proc.stdout + proc.stderr)
    if match:
        tokens = int(re.sub(r"[.,]", "", match.group(1)))
    return text.strip(), tokens


def _approx_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _extract_json(text: str) -> str:
    text = text.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.S)
    if fence:
        text = fence.group(1)
    try:
        json.loads(text)
        return text
    except ValueError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return text[start:end + 1]
        return text


def chat_completion(req: dict) -> dict:
    prompt, schema, mode = build_prompt(req)
    started = time.time()
    try:
        raw, codex_tokens = run_codex(prompt, schema)
    except QuotaExceeded:
        raise
    except RuntimeError:
        if schema is None:
            raise
        # a schema Codex refuses: retry with the instruction only
        raw, codex_tokens = run_codex(prompt, None)
    message = {"role": "assistant", "content": raw, "refusal": None}
    finish = "stop"
    if mode == "tools":
        try:
            data = json.loads(_extract_json(raw))
        except ValueError:
            data = {"content": raw, "tool_calls": []}
        calls = data.get("tool_calls") or []
        message["content"] = data.get("content")
        if calls:
            message["tool_calls"] = [{
                "id": "call_" + uuid.uuid4().hex[:24],
                "type": "function",
                "function": {"name": c.get("name"),
                             "arguments": c.get("arguments") if isinstance(c.get("arguments"), str)
                             else json.dumps(c.get("arguments") or {})},
            } for c in calls]
            finish = "tool_calls"
    elif mode in ("json", "json_object"):
        message["content"] = _extract_json(raw)

    prompt_tokens = _approx_tokens(prompt)
    completion_tokens = _approx_tokens(raw)
    response = {
        "id": "chatcmpl-" + uuid.uuid4().hex[:24],
        "object": "chat.completion",
        "created": int(time.time()),
        "model": req.get("model") or "codex",
        "choices": [{"index": 0, "message": message, "finish_reason": finish, "logprobs": None}],
        # prompt/completion counts are estimates (chars/4); codex_total_tokens is what Codex reported
        "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                  "total_tokens": prompt_tokens + completion_tokens, "codex_total_tokens": codex_tokens},
        "system_fingerprint": "codex-proxy",
    }
    _log({"t": started, "secs": round(time.time() - started, 2), "kind": "chat", "mode": mode,
          "model_requested": req.get("model"), "request": req.get("messages"), "tools": bool(req.get("tools")),
          "response": message, "codex_tokens": codex_tokens})
    return response


def embeddings(req: dict) -> dict:
    global _embedder
    inputs = req.get("input")
    if isinstance(inputs, str):
        inputs = [inputs]
    with _embed_lock:
        if _embedder is None:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer(EMBED_MODEL)
        vectors = _embedder.encode(inputs, normalize_embeddings=True).tolist()
    _log({"t": time.time(), "kind": "embeddings", "n": len(inputs), "model_requested": req.get("model"),
          "model_used": EMBED_MODEL})
    return {"object": "list", "model": req.get("model") or EMBED_MODEL,
            "data": [{"object": "embedding", "index": i, "embedding": v} for i, v in enumerate(vectors)],
            "usage": {"prompt_tokens": sum(_approx_tokens(t) for t in inputs),
                      "total_tokens": sum(_approx_tokens(t) for t in inputs)}}


def _log(entry: dict) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _log_lock, open(LOG_PATH, "a") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


# --------------------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # quieter console
        pass

    def _send(self, status: int, payload: dict | None = None, raw: bytes | None = None,
              content_type: str = "application/json"):
        body = raw if raw is not None else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self._send(200, {"object": "list", "data": [{"id": "codex", "object": "model", "owned_by": "local"}]})
        else:
            self._send(404, {"error": {"message": "not found"}})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            req = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._send(400, {"error": {"message": "invalid JSON"}})
        try:
            if self.path.rstrip("/").endswith("/chat/completions"):
                resp = chat_completion(req)
                if req.get("stream"):
                    return self._send(200, raw=_as_stream(resp), content_type="text/event-stream")
                return self._send(200, resp)
            if self.path.rstrip("/").endswith("/embeddings"):
                return self._send(200, embeddings(req))
            return self._send(404, {"error": {"message": f"unsupported endpoint {self.path}"}})
        except QuotaExceeded as exc:
            # OpenAI's shape for quota errors, so clients back off instead of retrying blindly.
            _log({"t": time.time(), "kind": "error", "path": self.path, "error": repr(exc)})
            return self._send(429, {"error": {"message": str(exc), "type": "insufficient_quota",
                                              "code": "insufficient_quota"}})
        except Exception as exc:  # noqa: BLE001 - report every failure as an API error
            _log({"t": time.time(), "kind": "error", "path": self.path, "error": repr(exc)})
            return self._send(500, {"error": {"message": str(exc), "type": "codex_proxy_error"}})


def _as_stream(resp: dict) -> bytes:
    msg = resp["choices"][0]["message"]
    delta = {"role": "assistant", "content": msg.get("content")}
    if msg.get("tool_calls"):
        delta["tool_calls"] = [dict(c, index=i) for i, c in enumerate(msg["tool_calls"])]
    chunk = {k: resp[k] for k in ("id", "created", "model")}
    chunk["object"] = "chat.completion.chunk"
    first = dict(chunk, choices=[{"index": 0, "delta": delta, "finish_reason": None}])
    last = dict(chunk, choices=[{"index": 0, "delta": {}, "finish_reason": resp["choices"][0]["finish_reason"]}],
                usage=resp["usage"])
    return ("data: " + json.dumps(first) + "\n\n" + "data: " + json.dumps(last) + "\n\ndata: [DONE]\n\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("CODEX_PROXY_PORT", 8787)))
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"codex proxy on http://{args.host}:{args.port}/v1  (model={CODEX_MODEL or 'codex default'}, "
          f"effort={CODEX_EFFORT}, log={LOG_PATH})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
