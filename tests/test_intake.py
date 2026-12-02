# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT

import hashlib
import json

from edge_llm_bench.cli import main
from edge_llm_bench.intake import (
    EXIT_ERROR,
    EXIT_FAIL,
    EXIT_OK,
    render_report,
    verify_submission,
    write_verdict_json,
)
from edge_llm_bench.stats import summarize_run
from edge_llm_bench.submission import write_submission

_MODEL = "model-a"


def _samples_jsonl(walls):
    lines = []
    seq = 0
    for phase, values in (("cold", walls[:1]), ("warmup", walls[1:2]), ("warm", walls[2:])):
        for wall in values:
            lines.append(json.dumps({
                "seq": seq, "phase": phase, "ok": True, "error": None,
                "wall_s": wall, "ttft_s": wall / 10, "tokens": 32,
                "tps": 32 / wall,
            }))
            seq += 1
    return ("\n".join(lines) + "\n").encode("utf-8")


def _write_real_run(root, walls=(1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6)):
    """Build a run the way the real pipeline does: real samples, stats
    derived by summarize_run, summary written from those stats."""
    model_dir = root / _MODEL
    model_dir.mkdir(parents=True)
    raw = _samples_jsonl(list(walls))
    (model_dir / "samples.jsonl").write_bytes(raw)
    records = [json.loads(line) for line in raw.decode().splitlines()]
    stats = summarize_run(records)
    summary = {
        "model_file": f"{_MODEL}.gguf",
        "model_sha256": "a" * 64,
        "model_bytes": 123,
        "engine_file": "llama-server.exe",
        "engine_sha256": "b" * 64,
        "engine_fingerprint": {"build": 12864},
        "prompt": "Why is the sky blue?",
        "max_tokens": 64,
        "temperature": 0,
        "n_warmup": 2,
        "protocol_version": "v3",
        "prompt_set_version": "v1",
        "env": {"cpu_name": "Test CPU", "tool_version": "0.3.0"},
        # Real runner shape: ngl lives under device.requested_ngl; there is
        # no top-level "ngl" key in a runner-produced summary.json.
        "device": {"type": "cpu", "requested_ngl": None},
        "summary": stats,
    }
    (model_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return stats


def _submission_file(tmp_path, walls=(1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6)):
    run = tmp_path / "run"
    _write_real_run(run, walls)
    out = tmp_path / "submission.json"
    write_submission(str(run), str(out))
    return run, out


def _names(checks):
    return [c["name"] for c in checks]


def test_happy_path_verifies(tmp_path):
    run, out = _submission_file(tmp_path)
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_OK
    assert all(c["ok"] for c in checks)
    assert f"{_MODEL}: wall percentiles re-derived" in _names(checks)
    assert f"{_MODEL}: samples sha256 anchor" in _names(checks)


def test_report_names_what_was_not_rederived(tmp_path):
    run, out = _submission_file(tmp_path)
    verdict, checks, _ = verify_submission(str(out), samples_root=str(run))
    report = render_report(str(out), checks, verdict)
    assert "VERIFIED" in report
    assert "not re-derivable" in report


def test_tampered_samples_fail_anchor(tmp_path):
    run, out = _submission_file(tmp_path)
    samples = run / _MODEL / "samples.jsonl"
    samples.write_bytes(samples.read_bytes().replace(b"1.2", b"9.9"))
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_FAIL
    failed = [c["name"] for c in checks if not c["ok"]]
    assert failed == [f"{_MODEL}: samples sha256 anchor"]


def test_anchored_but_malformed_samples_is_operational_error(tmp_path):
    # An honest-but-broken submitter anchors garbage: the anchor matches
    # (so tampering is not the finding) yet re-derivation is impossible.
    # The contract says exit 2 (cannot adjudicate), never a traceback and
    # never a fake "failed".
    run, out = _submission_file(tmp_path)
    samples = run / _MODEL / "samples.jsonl"
    garbage = samples.read_bytes() + b"not-json\n"
    samples.write_bytes(garbage)
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["models"][_MODEL]["samples_sha256"] = hashlib.sha256(garbage).hexdigest()
    out.write_text(json.dumps(doc), encoding="utf-8")
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_ERROR
    assert any(c["name"] == f"{_MODEL}: adjudicable" and not c["ok"]
               for c in checks)


def test_tampered_percentile_fails_rederivation(tmp_path):
    run, out = _submission_file(tmp_path)
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["models"][_MODEL]["results"]["wall"]["p50"] = 0.001
    out.write_text(json.dumps(doc), encoding="utf-8")
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_FAIL
    assert f"{_MODEL}: wall percentiles re-derived" in [
        c["name"] for c in checks if not c["ok"]]


def test_tampered_failure_count_fails(tmp_path):
    run, out = _submission_file(tmp_path)
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["models"][_MODEL]["failures"] = 3
    out.write_text(json.dumps(doc), encoding="utf-8")
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_FAIL
    assert f"{_MODEL}: failure count" in [c["name"] for c in checks if not c["ok"]]


def test_tampered_sample_count_fails(tmp_path):
    run, out = _submission_file(tmp_path)
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["models"][_MODEL]["params"]["n"] = 999
    out.write_text(json.dumps(doc), encoding="utf-8")
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_FAIL
    assert f"{_MODEL}: sample count" in [c["name"] for c in checks if not c["ok"]]


def test_unknown_schema_cannot_adjudicate(tmp_path):
    run, out = _submission_file(tmp_path)
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["schema"] = "edge-llm-bench-submission/99"
    out.write_text(json.dumps(doc), encoding="utf-8")
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_ERROR
    assert "schema known" in [c["name"] for c in checks if not c["ok"]]


def test_missing_submission_file_is_operational_error(tmp_path):
    verdict, checks, _ = verify_submission(str(tmp_path / "nope.json"))
    assert verdict == EXIT_ERROR
    assert "submission readable" in [c["name"] for c in checks if not c["ok"]]


def test_missing_samples_directory_fails(tmp_path):
    run, out = _submission_file(tmp_path)
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(tmp_path / "elsewhere"))
    assert verdict == EXIT_FAIL
    assert f"{_MODEL}: samples present" in [
        c["name"] for c in checks if not c["ok"]]


def test_model_dir_rehash(tmp_path):
    run, out = _submission_file(tmp_path)
    model_file = tmp_path / "model-a.gguf"
    model_file.write_bytes(b"model bytes")
    import hashlib
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["models"][_MODEL]["model_sha256"] = hashlib.sha256(b"model bytes").hexdigest()
    out.write_text(json.dumps(doc), encoding="utf-8")

    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run), model_dir=str(tmp_path))
    assert verdict == EXIT_OK
    assert f"{_MODEL}: model file sha256" in _names(checks)

    model_file.write_bytes(b"tampered bytes")
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run), model_dir=str(tmp_path))
    assert verdict == EXIT_FAIL
    assert f"{_MODEL}: model file sha256" in [
        c["name"] for c in checks if not c["ok"]]


def test_gguf_verify_record_consistency(tmp_path):
    run, out = _submission_file(tmp_path)
    manifest = tmp_path / "model-a.mf.json"
    manifest.write_text(json.dumps(
        {"file": f"{_MODEL}.gguf", "sha256": "a" * 64, "size": 123,
         "tool": "gguf-verify 0.1.0"}), encoding="utf-8")
    write_submission(str(run), str(out), manifests={_MODEL: str(manifest)})

    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_OK
    assert f"{_MODEL}: gguf-verify record consistency" in _names(checks)

    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["gguf_verify"][_MODEL]["sha256"] = "c" * 64
    out.write_text(json.dumps(doc), encoding="utf-8")
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    assert verdict == EXIT_FAIL
    assert f"{_MODEL}: gguf-verify record consistency" in [
        c["name"] for c in checks if not c["ok"]]


def test_verdict_json_written_next_to_submission(tmp_path):
    run, out = _submission_file(tmp_path)
    verdict, checks, _ = verify_submission(
        str(out), samples_root=str(run))
    write_verdict_json(str(out), checks, verdict)
    doc = json.loads((tmp_path / "submission.intake.json").read_text(encoding="utf-8"))
    assert doc["schema"] == "edge-llm-bench-intake/1"
    assert doc["verdict"] == "verified"
    assert len(doc["submission_sha256"]) == 64


def test_cli_end_to_end(tmp_path, capsys):
    run, out = _submission_file(tmp_path)
    rc = main(["--verify-submission", str(out), "--samples-root", str(run)])
    assert rc == 0
    assert "VERIFIED" in capsys.readouterr().out

    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["models"][_MODEL]["results"]["wall"]["p50"] = 42.0
    out.write_text(json.dumps(doc), encoding="utf-8")
    rc = main(["--verify-submission", str(out), "--samples-root", str(run)])
    assert rc == 1
