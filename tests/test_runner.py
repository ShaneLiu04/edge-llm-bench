"""Anchor tests for the runner: the constitution ("every request ever issued
is recorded") must survive every failure path (F-1 / M-3 / orphan-process
lock-in)."""
import json
import os

import pytest

from edge_llm_bench import runner

OK_SAMPLE = {"ok": True, "error": None, "wall_s": 0.5, "ttft_s": 0.05,
             "tokens": 8, "tps": 17.0}


class _FakeServer:
    def __init__(self, engine_path, model_path, log_path):
        self.base_url = "http://fake"
        self.launch_cmd = ["fake-engine"]
        self.pid = 4242
        self.stop_calls = 0
        self.raise_on_stop = False

    def start(self):
        pass

    def stop(self):
        self.stop_calls += 1
        if self.raise_on_stop:
            raise RuntimeError("teardown boom")


class _FakePoller:
    def __init__(self, pid, fail_init=False, fail_start=False):
        if fail_init:
            raise RuntimeError("poller init boom")
        self.fail_start = fail_start
        self.stop_calls = 0

    def start(self):
        if self.fail_start:
            raise RuntimeError("poller start boom")

    def stop(self):
        self.stop_calls += 1
        return {"last_bytes": 1, "os_peak_bytes": 2, "system_total_bytes": 3}


@pytest.fixture()
def gguf_pair(tmp_path):
    model = tmp_path / "model.gguf"
    model.write_bytes(b"GGUF" + b"\x00" * 64)
    engine = tmp_path / "engine.bin"
    engine.write_bytes(b"fake-engine-bytes")
    return str(engine), str(model), str(tmp_path / "out")


def _patch(monkeypatch, server, poller_factory):
    monkeypatch.setattr(runner, "LlamaServer", lambda *a: server)
    monkeypatch.setattr(runner, "RssPoller", poller_factory)
    monkeypatch.setattr(
        runner, "chat_stream_once", lambda base_url, prompt, max_tokens: dict(OK_SAMPLE)
    )


def test_samples_survive_teardown_failure(gguf_pair, monkeypatch):
    # F-1 lock-in: if teardown raises, samples.jsonl must already be on disk.
    engine, model, out = gguf_pair
    server = _FakeServer(engine, model, "unused")
    server.raise_on_stop = True
    _patch(monkeypatch, server, lambda pid: _FakePoller(pid))
    with pytest.raises(RuntimeError, match="teardown boom"):
        runner.run_model(engine, model, out, "hi", n_warm=2, n_warmup=0)
    samples_path = os.path.join(out, "samples.jsonl")
    assert os.path.exists(samples_path)
    with open(samples_path, encoding="utf-8") as fh:
        records = [json.loads(line) for line in fh if line.strip()]
    assert [r["phase"] for r in records] == ["cold", "warm", "warm"]
    assert not os.path.exists(os.path.join(out, "summary.json"))


def test_poller_start_failure_stops_server(gguf_pair, monkeypatch):
    # Orphan-process lock-in: a poller that fails to start must not leak the
    # engine process.
    engine, model, out = gguf_pair
    server = _FakeServer(engine, model, "unused")
    _patch(monkeypatch, server, lambda pid: _FakePoller(pid, fail_start=True))
    with pytest.raises(RuntimeError, match="poller start boom"):
        runner.run_model(engine, model, out, "hi", n_warm=2, n_warmup=0)
    assert server.stop_calls == 1


def test_teardown_runs_when_samples_write_fails(gguf_pair, monkeypatch):
    # Nested-finally lock-in: even a failed samples write must not leak the
    # engine process.
    engine, model, out = gguf_pair
    os.makedirs(os.path.join(out, "samples.jsonl"))  # a directory blocks the write
    server = _FakeServer(engine, model, "unused")
    _patch(monkeypatch, server, lambda pid: _FakePoller(pid))
    with pytest.raises(OSError):
        runner.run_model(engine, model, out, "hi", n_warm=2, n_warmup=0)
    assert server.stop_calls == 1


def test_happy_path_writes_summary(gguf_pair, monkeypatch):
    engine, model, out = gguf_pair
    server = _FakeServer(engine, model, "unused")
    _patch(monkeypatch, server, lambda pid: _FakePoller(pid))
    summary = runner.run_model(engine, model, out, "hi", n_warm=3, n_warmup=1)
    assert summary["summary"]["warm_ok"] == 3
    assert summary["summary"]["warm_requested"] == 3
    assert summary["rss"]["os_peak_bytes"] == 2
    assert summary["protocol_version"] == runner.PROTOCOL_VERSION
    with open(os.path.join(out, "samples.jsonl"), encoding="utf-8") as fh:
        phases = [json.loads(line)["phase"] for line in fh if line.strip()]
    assert phases == ["cold", "warmup", "warm", "warm", "warm"]
    assert server.stop_calls == 1


def test_probe_worker_crash_is_recorded(monkeypatch):
    # M-3 lock-in: a probe client that dies records failures instead of
    # silently dropping its requests.
    def boom(base_url, prompt, max_tokens):
        raise RuntimeError("client exploded")

    monkeypatch.setattr(runner, "chat_stream_once", boom)
    summary, records = runner._concurrency_probe("http://fake", "hi", 8, clients=2, per_client=3)
    assert summary["ok"] == 0
    assert summary["failed"] == 6
    assert len(summary["errors"]) == 6
    assert all("client exploded" in e for e in summary["errors"])
    assert all(r["ok"] is False for r in records)


def test_probe_all_ok_counts_every_request(monkeypatch):
    monkeypatch.setattr(
        runner, "chat_stream_once", lambda base_url, prompt, max_tokens: dict(OK_SAMPLE)
    )
    summary, records = runner._concurrency_probe("http://fake", "hi", 8, clients=2, per_client=3)
    assert summary["ok"] == 6
    assert summary["failed"] == 0
    assert summary["wall_p50"] is not None
    assert {r["client"] for r in records} == {0, 1}
