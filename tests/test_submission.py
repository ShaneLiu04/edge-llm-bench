# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT

import hashlib
import json

import pytest

from edge_llm_bench.submission import build_submission, write_submission


def _write_run(root, model, protocol="v3", ngl=None, samples=b'{"i": 1}\n'):
    model_dir = root / model
    model_dir.mkdir(parents=True)
    summary = {
        "model_file": f"{model}.gguf",
        "model_sha256": "a" * 64,
        "model_bytes": 123,
        "engine_file": "llama-server.exe",
        "engine_sha256": "b" * 64,
        "engine_fingerprint": {"build": 12864, "commit": "2924a0e26"},
        "prompt": "Explain in one short paragraph why the sky is blue.",
        "max_tokens": 64,
        "temperature": 0,
        "n_warmup": 2,
        "protocol_version": protocol,
        "prompt_set_version": "v1",
        "env": {"cpu_name": "Test CPU", "tool_version": "0.3.0"},
        # Real runner shape: ngl lives under device.requested_ngl; there is
        # no top-level "ngl" key in a runner-produced summary.json.
        "device": {"type": "gpu" if ngl else "cpu", "requested_ngl": ngl},
        "summary": {
            "warm_requested": 4,
            "warm_ok": 4,
            "warm_failed": 0,
            "wall": {"metric": "wall_s", "n": 4, "p50": 1.0, "p95": 1.5,
                     "p99": 1.6, "min": 0.9, "max": 1.7},
            "ttft": {"metric": "ttft_s", "n": 4, "p50": 0.01, "p95": 0.02,
                     "p99": 0.02, "min": 0.01, "max": 0.03},
        },
        "rss": {"canon": "working_set", "last_bytes": 100},
    }
    (model_dir / "summary.json").write_text(
        json.dumps(summary), encoding="utf-8"
    )
    (model_dir / "samples.jsonl").write_bytes(samples)


def test_build_submission_carries_fingerprints_and_samples_anchor(tmp_path):
    run = tmp_path / "run-x"
    _write_run(run, "model-a", ngl=99)
    submission = build_submission(str(run))

    assert submission["schema"] == "edge-llm-bench-submission/1"
    assert submission["protocol_version"] == "v3"
    assert submission["prompt_set_version"] == "v1"
    entry = submission["models"]["model-a"]
    assert entry["model_sha256"] == "a" * 64
    assert entry["engine_fingerprint"]["build"] == 12864
    assert entry["params"]["ngl"] == 99
    assert entry["params"]["n"] == 4
    assert entry["results"]["wall"]["p50"] == 1.0
    assert entry["failures"] == 0
    expected = hashlib.sha256(b'{"i": 1}\n').hexdigest()
    assert entry["samples_sha256"] == expected


def test_prompt_is_hashed_not_embedded(tmp_path):
    run = tmp_path / "run-x"
    _write_run(run, "model-a")
    submission = build_submission(str(run))
    entry = submission["models"]["model-a"]
    assert "Explain in one short paragraph" not in json.dumps(entry)
    assert entry["params"]["prompt_sha256"] == hashlib.sha256(
        b"Explain in one short paragraph why the sky is blue."
    ).hexdigest()


def test_mixed_protocol_versions_are_rejected(tmp_path):
    run = tmp_path / "run-x"
    _write_run(run, "model-a", protocol="v2")
    _write_run(run, "model-b", protocol="v3")
    with pytest.raises(ValueError, match="protocol versions"):
        build_submission(str(run))


def test_empty_run_root_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_submission(str(tmp_path))


def test_gguf_verify_manifests_are_embedded(tmp_path):
    run = tmp_path / "run-x"
    _write_run(run, "model-a")
    manifest = tmp_path / "model-a.mf.json"
    manifest.write_text(
        json.dumps({"file": "model-a.gguf", "sha256": "a" * 64,
                    "size": 123, "tool": "gguf-verify 0.1.0"}),
        encoding="utf-8",
    )
    submission = build_submission(str(run), manifests={"model-a": str(manifest)})
    assert submission["gguf_verify"]["model-a"]["sha256"] == "a" * 64


def test_write_submission_is_sorted_and_stable(tmp_path):
    run = tmp_path / "run-x"
    _write_run(run, "model-a")
    _write_run(run, "model-b")
    out1 = tmp_path / "sub1.json"
    out2 = tmp_path / "sub2.json"
    first = write_submission(str(run), str(out1))
    second = write_submission(str(run), str(out2))
    assert first["models"] == second["models"]
    text = out1.read_text(encoding="utf-8")
    doc1 = json.loads(text)
    doc2 = json.loads(out2.read_text(encoding="utf-8"))
    doc1.pop("generated_at_utc")
    doc2.pop("generated_at_utc")
    assert doc1 == doc2
    assert doc1["schema"] == "edge-llm-bench-submission/1"
