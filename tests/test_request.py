# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Anchor tests for the request layer: every failure mode becomes a recorded
sample, never an exception that kills the run (review M-2 lock-in)."""
import io
import urllib.error
import urllib.request

from edge_llm_bench.request import chat_stream_once

TOKEN_EVENT = b'data: {"choices": [{"delta": {"content": "hello"}}]}\n'
DONE_EVENT = b"data: [DONE]\n"


class _FakeResponse:
    def __init__(self, status, body=b""):
        self.status = status
        self._body = io.BytesIO(body)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __iter__(self):
        return iter(self._body)


def test_happy_path_counts_tokens(monkeypatch):
    body = TOKEN_EVENT * 3 + DONE_EVENT
    monkeypatch.setattr(
        urllib.request, "urlopen", lambda req, timeout=None: _FakeResponse(200, body)
    )
    sample = chat_stream_once("http://fake", "hi", 8)
    assert sample["ok"] is True
    assert sample["tokens"] == 3
    assert sample["ttft_s"] is not None
    assert sample["wall_s"] >= sample["ttft_s"]
    assert sample["tps"] is not None and sample["tps"] > 0


def test_non_200_status_recorded_not_raised(monkeypatch):
    # A 2xx-but-not-200 status must land in the sample, not crash the run.
    monkeypatch.setattr(
        urllib.request, "urlopen", lambda req, timeout=None: _FakeResponse(204)
    )
    sample = chat_stream_once("http://fake", "hi", 8)
    assert sample["ok"] is False
    assert "RequestFailure" in sample["error"]
    assert sample["wall_s"] >= 0.0


def test_zero_content_tokens_recorded(monkeypatch):
    monkeypatch.setattr(
        urllib.request, "urlopen", lambda req, timeout=None: _FakeResponse(200, DONE_EVENT)
    )
    sample = chat_stream_once("http://fake", "hi", 8)
    assert sample["ok"] is False
    assert "zero content tokens" in sample["error"]


def test_url_error_recorded(monkeypatch):
    def boom(req, timeout=None):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    sample = chat_stream_once("http://fake", "hi", 8)
    assert sample["ok"] is False
    assert "URLError" in sample["error"]
