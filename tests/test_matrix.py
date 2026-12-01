# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT

import json

import pytest

from edge_llm_bench.cli import main
from edge_llm_bench.matrix import device_label, load_submissions, render_matrix


def _submission(root, name, model, p50, device="cpu", cpu="Test CPU",
                when="2026-12-01T00:00:00+00:00", run_root="run-x"):
    path = root / name
    path.mkdir(parents=True)
    doc = {
        "schema": "edge-llm-bench-submission/1",
        "generated_at_utc": when,
        "run_root": run_root,
        "env": {"cpu_name": cpu},
        "models": {
            model: {
                "device": ({"type": "gpu", "requested_ngl": 40}
                           if device == "gpu" else {"type": "cpu"}),
                "results": {"wall": {"p50": p50}},
            }
        },
    }
    (path / "submission.json").write_text(json.dumps(doc), encoding="utf-8")
    return doc


def test_load_finds_only_valid_submissions(tmp_path):
    _submission(tmp_path, "sub-a", "model-a", 0.5)
    (tmp_path / "sub-b").mkdir()
    (tmp_path / "not-a-sub").mkdir()
    (tmp_path / "not-a-sub" / "submission.json").write_text(
        json.dumps({"schema": "something-else/9"}), encoding="utf-8")
    found = load_submissions(str(tmp_path))
    assert len(found) == 1
    assert found[0][0]["run_root"] == "run-x"


def test_load_missing_root_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_submissions(str(tmp_path / "nope"))


def test_device_labels_cpu_and_gpu(tmp_path):
    cpu_doc = _submission(tmp_path, "sub-a", "model-a", 0.5)
    gpu_doc = _submission(tmp_path, "sub-b", "model-a", 0.4, device="gpu")
    assert device_label(cpu_doc) == "Test CPU"
    assert device_label(gpu_doc) == "Test CPU + GPU ngl=40"


def test_matrix_renders_model_by_device(tmp_path):
    _submission(tmp_path, "sub-a", "model-a", 0.5, cpu="CPU One")
    _submission(tmp_path, "sub-b", "model-a", 0.4, cpu="CPU Two",
                device="gpu", run_root="run-y")
    _submission(tmp_path, "sub-c", "model-b", 1.2, cpu="CPU One")
    text = render_matrix(load_submissions(str(tmp_path)))
    assert "| model | CPU One | CPU Two + GPU ngl=40 |" in text
    assert "| model-a | 500 ms (run-x) | 400 ms (run-y) |" in text
    assert "| model-b | 1200 ms (run-x) | — |" in text


def test_matrix_latest_submission_wins(tmp_path):
    _submission(tmp_path, "sub-old", "model-a", 0.9, cpu="CPU One",
                when="2026-11-01T00:00:00+00:00", run_root="run-old")
    _submission(tmp_path, "sub-new", "model-a", 0.5, cpu="CPU One",
                when="2026-12-01T00:00:00+00:00", run_root="run-new")
    text = render_matrix(load_submissions(str(tmp_path)))
    assert "500 ms (run-new)" in text
    assert "run-old" not in text


def test_matrix_empty_renders_placeholder(tmp_path):
    text = render_matrix([])
    assert "No submissions found" in text


def test_matrix_skips_entries_without_wall(tmp_path):
    path = tmp_path / "sub-a"
    path.mkdir()
    (path / "submission.json").write_text(json.dumps({
        "schema": "edge-llm-bench-submission/1",
        "generated_at_utc": "2026-12-01T00:00:00+00:00",
        "run_root": "run-x",
        "env": {"cpu_name": "Test CPU"},
        "models": {"model-a": {"device": {"type": "cpu"}, "results": {}}},
    }), encoding="utf-8")
    text = render_matrix(load_submissions(str(tmp_path)))
    assert "No submissions found" in text


def test_cli_matrix_writes_file(tmp_path, capsys):
    _submission(tmp_path, "sub-a", "model-a", 0.5)
    out_root = tmp_path / "out"
    rc = main(["--matrix", str(tmp_path), "--out", str(out_root)])
    assert rc == 0
    assert "matrix written" in capsys.readouterr().out
    written = (out_root / "MATRIX.md").read_text(encoding="utf-8")
    assert "500 ms (run-x)" in written
