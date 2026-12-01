# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Cross-device (CPU vs GPU) comparison: arm detection and delta adjudication."""
import json
import os

from edge_llm_bench.compare import compare_runs, load_run


def _summary(wall_p50, rss_mib=800, tps=10.0, vram_delta=None):
    return {
        "summary": {
            "wall": {"p50": wall_p50, "p95": wall_p50 * 1.1,
                     "p99": wall_p50 * 1.1, "n": 100},
            "ttft": {"p50": 0.01},
            "tps": {"p50": tps},
        },
        "rss": {"os_peak_bytes": int(rss_mib * (1 << 20))},
        "vram": ({"delta_mib": vram_delta} if vram_delta is not None else None),
    }


def _gpu_summary(wall_p50, engine_sha, vram_delta=350):
    s = _summary(wall_p50, rss_mib=500, tps=90.0, vram_delta=vram_delta)
    s["device"] = {"type": "gpu", "requested_ngl": 99}
    s["protocol_version"] = "v3"
    s["engine_sha256"] = engine_sha
    s["env"] = {"gpu": {"name": "Quadro RTX 5000", "driver_version": "556.18"}}
    return s


def _cpu_summary(wall_p50, engine_sha, protocol="v3"):
    s = _summary(wall_p50, rss_mib=800, tps=10.0)
    s["device"] = {"type": "cpu", "requested_ngl": 0}
    s["protocol_version"] = protocol
    s["engine_sha256"] = engine_sha
    return s


def _make_run(root, models):
    os.makedirs(root, exist_ok=True)
    for tag, summary in models.items():
        model_dir = os.path.join(root, tag)
        os.makedirs(model_dir, exist_ok=True)
        with open(os.path.join(model_dir, "summary.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(summary, fh)
    return root


def test_load_run_extracts_device_and_vram(tmp_path):
    root = _make_run(str(tmp_path / "run"), {
        "g": _gpu_summary(0.3, "a" * 64),
        "c": _cpu_summary(0.8, "a" * 64),
    })
    loaded = load_run(root)
    assert loaded["g"]["vram_delta"] == 350
    assert loaded["g"]["tps_p50"] == 90.0
    assert loaded["c"]["vram_delta"] is None


def test_cross_device_section_pairs_same_engine_and_protocol(tmp_path):
    sha = "a" * 64
    gpu_root = _make_run(str(tmp_path / "run-gpu-01"), {
        "modelA": _gpu_summary(0.30, sha)})
    gpu_root2 = _make_run(str(tmp_path / "run-gpu-02"), {
        "modelA": _gpu_summary(0.31, sha)})
    cpu_root = _make_run(str(tmp_path / "run-cpu-01"), {
        "modelA": _cpu_summary(0.80, sha)})
    cpu_root2 = _make_run(str(tmp_path / "run-cpu-02"), {
        "modelA": _cpu_summary(0.81, sha)})
    text = compare_runs([gpu_root, gpu_root2, cpu_root, cpu_root2])
    assert "Cross-device" in text
    assert "modelA" in text
    # GPU wall 0.30 vs CPU 0.80 -> delta ~ -62%, well beyond either spread
    assert "resolves" in text


def test_cross_device_ignores_v2_cpu_runs_with_other_engine(tmp_path):
    sha = "a" * 64
    gpu_root = _make_run(str(tmp_path / "run-gpu-01"), {
        "modelA": _gpu_summary(0.30, sha)})
    old_cpu_root = _make_run(str(tmp_path / "run-01"), {
        "modelA": _cpu_summary(0.80, "b" * 64, protocol="v2")})
    text = compare_runs([gpu_root, old_cpu_root])
    # No same-binary v3 CPU arm exists: the section must say so, not pair
    # across engine builds / protocol versions silently.
    assert "No comparable CPU control arm" in text


def test_no_cross_device_section_without_gpu_runs(tmp_path):
    r1 = _make_run(str(tmp_path / "run-01"), {"m": _cpu_summary(1.0, "a" * 64)})
    r2 = _make_run(str(tmp_path / "run-02"), {"m": _cpu_summary(1.1, "a" * 64)})
    text = compare_runs([r1, r2])
    assert "Cross-device" not in text


def test_header_lists_protocol_versions(tmp_path):
    sha = "a" * 64
    r1 = _make_run(str(tmp_path / "run-01"), {"m": _cpu_summary(1.0, "b" * 64,
                                                                 protocol="v2")})
    r2 = _make_run(str(tmp_path / "run-02"), {"m": _cpu_summary(1.1, sha)})
    text = compare_runs([r1, r2])
    assert "v2, v3" in text
