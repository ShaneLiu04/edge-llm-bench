# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Server-sent-events stream parser for OpenAI-style chat completions.

Token definition (unchanged since protocol v1): one token = one SSE ``data:``
event whose ``choices[0].delta.content`` is a non-empty string. Comment lines
(leading ``:``) and non-``data:`` lines are ignored. The stream ends at
``[DONE]``.
"""
import json
from collections.abc import Iterable, Iterator


def parse_sse(lines: Iterable[bytes]) -> Iterator[tuple[str, object]]:
    for raw in lines:
        line = raw.decode("utf-8", errors="replace").strip()
        if not line.startswith("data:"):
            continue
        payload = line[len("data:"):].strip()
        if payload == "[DONE]":
            yield ("done", None)
            return
        try:
            obj = json.loads(payload)
        except json.JSONDecodeError:
            yield ("malformed", payload)
            continue
        if not isinstance(obj, dict):
            # Valid JSON, wrong shape (e.g. `data: 42`): an anomaly to
            # record, never a crash — a bad event must not kill the run.
            yield ("malformed", payload)
            continue
        choices = obj.get("choices")
        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
            delta = choices[0].get("delta")
            content = delta.get("content") if isinstance(delta, dict) else None
            if content:
                yield ("token", content)
                continue
        yield ("meta", obj)
