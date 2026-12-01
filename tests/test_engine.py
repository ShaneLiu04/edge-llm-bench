# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Anchor tests for the engine lifecycle: the parent must never leak handles
or processes, on any exit path (review M-1 lock-in)."""
import subprocess
import urllib.error
import urllib.request

import pytest

from edge_llm_bench.engine import LlamaServer


class _FakeProc:
    def __init__(self, exit_code=None):
        self._exit_code = exit_code
        self.returncode = exit_code
        self.killed = False
        self.waited = False

    def poll(self):
        return self._exit_code

    def kill(self):
        self.killed = True
        self._exit_code = -9
        self.returncode = -9

    def wait(self, timeout=None):
        self.waited = True
        return self.returncode


class _FakeResponse:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture()
def server(tmp_path):
    return LlamaServer("fake-engine", "fake-model.gguf", str(tmp_path / "engine.log"))


def test_start_success_closes_parent_log_handle(server, monkeypatch, tmp_path):
    proc = _FakeProc(exit_code=None)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: proc)
    monkeypatch.setattr(
        urllib.request, "urlopen", lambda url, timeout=None: _FakeResponse(200)
    )
    server.start()
    # On Windows an open handle would make this removal fail: this asserts
    # the parent's copy of the log handle was closed after Popen.
    log_path = tmp_path / "engine.log"
    assert log_path.exists()
    log_path.unlink()
    assert not log_path.exists()


def test_start_timeout_kills_process(server, monkeypatch):
    proc = _FakeProc(exit_code=None)

    def no_health(url, timeout=None):
        raise urllib.error.URLError("down")

    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: proc)
    monkeypatch.setattr(urllib.request, "urlopen", no_health)
    with pytest.raises(TimeoutError):
        server.start(timeout_s=0.3)
    # The timeout path must not leave an orphan engine process behind.
    assert proc.killed
    assert proc.waited
    assert server.proc is None


def test_engine_exit_raises_runtime_error(server, monkeypatch):
    proc = _FakeProc(exit_code=1)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: proc)
    with pytest.raises(RuntimeError, match="rc=1"):
        server.start(timeout_s=1.0)


def test_pid_before_start_raises(server):
    with pytest.raises(RuntimeError, match="not started"):
        _ = server.pid


def test_stop_is_idempotent(server, monkeypatch):
    proc = _FakeProc(exit_code=None)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: proc)
    monkeypatch.setattr(
        urllib.request, "urlopen", lambda url, timeout=None: _FakeResponse(200)
    )
    server.start()
    server.stop()
    server.stop()  # second call must be a no-op, not an error
