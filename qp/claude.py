"""Runs Claude headless through the Claude Code CLI, with nothing of the machine's own setup in the way.

One conversation can have several turns. The first turn carries the whole tender package, and the
later ones only an instruction, so the package is paid for once and read from the prompt cache after that.
"""

from __future__ import annotations

import base64
import json
import math
import os
import struct
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path


class ClaudeError(RuntimeError):
    pass


@dataclass
class Turn:
    text: str
    structured: object | None
    cost_usd: float
    seconds: float
    usage: dict = field(default_factory=dict)


def text(value: str) -> dict:
    return {"type": "text", "text": value}


def picture(path: Path) -> dict:
    kind = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp"}[path.suffix.lower()]
    data = base64.b64encode(path.read_bytes()).decode()
    return {"type": "image", "source": {"type": "base64", "media_type": kind, "data": data}}


def weight(content: list[dict]) -> int:
    """The fewest tokens a message can cost. A picture costs one for every 28 by 28 pixels."""
    tokens = 0
    for part in content:
        if part["type"] == "image":
            raw = base64.b64decode(part["source"]["data"][:64])
            if part["source"]["media_type"] != "image/png":
                continue
            width, height = struct.unpack(">II", raw[16:24])
            tokens += min(4784, math.ceil(width / 28) * math.ceil(height / 28))
        else:
            tokens += len(part["text"]) // 8
    return tokens


def arrived(sent: list[dict], usage: dict) -> None:
    """Refuses an answer when the bill is too small for everything that was sent."""
    billed = sum(
        usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )
    least = weight(sent)
    if billed < least:
        raise ClaudeError(
            f"only {billed} tokens were billed and at least {least} were sent, so pictures are missing"
        )


def ask(
    turns: list[list[dict]],
    *,
    model: str,
    system: str,
    schema: dict | None = None,
    effort: str | None = None,
    timeout: float = 1500,
) -> list[Turn]:
    """Sends the turns one after the other in one conversation and returns the answers."""
    args = [
        "claude", "-p",
        "--model", model,
        "--system-prompt", system,
        "--input-format", "stream-json",
        "--output-format", "stream-json", "--verbose",
        "--tools", "",
        "--strict-mcp-config",
        "--setting-sources", "",
        "--no-session-persistence",
        "--permission-mode", "dontAsk",
    ]  # fmt: skip
    if schema:
        args += ["--json-schema", json.dumps(schema)]
    if effort:
        args += ["--effort", effort]
    env = {**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "ENABLE_TOOL_SEARCH": "false"}
    env.pop("CLAUDECODE", None)
    # With this one set, the CLI leaves pictures out of a large request and does not say so.
    env.pop("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", None)
    done: list[Turn] = []
    sent: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="qp-") as cwd, tempfile.TemporaryFile("w+") as err:
        child = subprocess.Popen(
            args, cwd=cwd, env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err
        )
        clock = threading.Timer(timeout, child.kill)
        clock.start()
        try:
            for content in turns:
                started = time.monotonic()
                message = {"type": "user", "message": {"role": "user", "content": content}}
                child.stdin.write(json.dumps(message) + "\n")
                child.stdin.flush()
                done.append(_result(child, err, started, sum(t.cost_usd for t in done)))
                sent += content
                arrived(sent, done[-1].usage)
            child.stdin.close()
            child.wait(timeout=30)
        finally:
            clock.cancel()
            if child.poll() is None:
                child.kill()
    return done


def _result(child: subprocess.Popen, err, started: float, spent: float) -> Turn:
    for line in child.stdout:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") != "result":
            continue
        if event.get("is_error") or event.get("subtype") != "success":
            raise ClaudeError(f"{event.get('subtype')} {str(event.get('result') or '')[:300]}")
        return Turn(
            text=event.get("result") or "",
            structured=event.get("structured_output"),
            # The CLI reports the cost of the conversation so far.
            cost_usd=max(0.0, (event.get("total_cost_usd") or 0) - spent),
            seconds=time.monotonic() - started,
            usage=event.get("usage") or {},
        )
    err.seek(0)
    raise ClaudeError(f"claude ended without a result: {err.read()[-400:]}")
