# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""One streamed chat request, timed by wall clock only (protocol v2)."""
import json
import time
import urllib.error
import urllib.request

from .sse import parse_sse


class RequestFailure(Exception):
    pass


def chat_stream_once(base_url: str, prompt: str, max_tokens: int, timeout_s: float = 300.0) -> dict:
    """Issue one streaming chat completion and return the timed sample.

    Wall clock starts immediately before the HTTP call. ttft_s is the time to
    the first content-bearing SSE event; total time is taken after the stream
    ends. tps = (tokens - 1) / (wall - ttft) and is None when fewer than two
    tokens were produced or when the division is degenerate.
    """
    body = {
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": max_tokens,
        "stream": True,
    }
    req = urllib.request.Request(
        base_url + "/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    ttft = None
    tokens = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            if resp.status != 200:
                raise RequestFailure(f"http status {resp.status}")
            for event, _payload in parse_sse(resp):
                if event == "token":
                    if ttft is None:
                        ttft = time.perf_counter() - start
                    tokens += 1
                elif event == "done":
                    break
    except (urllib.error.URLError, OSError, TimeoutError, RequestFailure) as exc:
        wall = time.perf_counter() - start
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "wall_s": wall,
                "ttft_s": ttft, "tokens": tokens, "tps": None}
    wall = time.perf_counter() - start
    if tokens == 0:
        return {"ok": False, "error": "zero content tokens in stream", "wall_s": wall,
                "ttft_s": ttft, "tokens": tokens, "tps": None}
    tps = None
    if tokens >= 2 and ttft is not None and wall > ttft:
        tps = (tokens - 1) / (wall - ttft)
    return {"ok": True, "error": None, "wall_s": wall, "ttft_s": ttft,
            "tokens": tokens, "tps": tps}
