# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Report rendering: footnotes appear exactly when the data needs them (R6)."""
from edge_llm_bench.report import render_report


def _summary(model, p50, p99, n=100, rss=800, flag95=False, flag99=False):
    return {
        "env": {"protocol_version": "v2", "prompt_set_version": "v1",
                "recorded_at_utc": "2026-11-30T00:00:00Z",
                "cpu_name": "test cpu", "cores_logical": 8,
                "system_total_bytes": 1 << 30, "os": "test"},
        "engine_file": "llama-server", "engine_sha256": "0" * 64,
        "model_file": model, "model_sha256": "0" * 64, "model_bytes": 1 << 20,
        "prompt": "hi", "max_tokens": 64,
        "rss": {"os_peak_bytes": rss * (1 << 20)},
        "summary": {
            "warm_ok": n, "warm_requested": n, "warm_failed": 0,
            "ttft": {"p50": 0.01, "p95": 0.02, "p99": 0.03, "n": n,
                     "p95_is_max": flag95, "p99_is_max": flag99},
            "wall": {"p50": p50, "p95": p50 * 1.1, "p99": p99, "n": n,
                     "p95_is_max": flag95, "p99_is_max": flag99},
            "tps": {"p50": 10.0, "n": n},
            "cold": {"wall_s": p50 * 2},
        },
    }


def test_no_asterisk_footnote_when_nothing_is_flagged():
    text = render_report([_summary("m.gguf", 0.8, 0.9, n=100)])
    assert "the value IS the maximum" not in text
    assert "Nearest-rank statistics" in text  # rank footnote still present


def test_asterisk_footnote_when_flagged():
    text = render_report([_summary("m.gguf", 0.8, 0.9, n=30,
                                   flag95=False, flag99=True)])
    assert "the value IS the maximum" in text


def test_rank_footnote_groups_by_n():
    text = render_report([
        _summary("big.gguf", 0.8, 0.9, n=100),
        _summary("small.gguf", 0.3, 0.4, n=30, flag99=True),
    ])
    assert "n=100" in text and "n=30" in text
    assert "`big.gguf`" in text and "`small.gguf`" in text


def test_gpu_summaries_add_vram_column_and_device_line():
    gpu = _summary("m.gguf", 0.3, 0.4)
    gpu["device"] = {"type": "gpu", "requested_ngl": 99}
    gpu["vram"] = {"canon": "nvidia-smi memory.used", "baseline_mib": 809,
                   "peak_mib": 1150, "delta_mib": 341, "poll_samples": 10}
    gpu["env"]["gpu"] = {"name": "Quadro RTX 5000", "driver_version": "556.18"}
    text = render_report([gpu])
    assert "VRAM" in text
    assert "341" in text
    assert "Quadro RTX 5000" in text
    assert "ngl=99" in text


def test_cpu_only_report_has_no_vram_column():
    cpu = _summary("m.gguf", 0.8, 0.9)
    cpu["device"] = {"type": "cpu", "requested_ngl": 0}
    text = render_report([cpu])
    assert "VRAM" not in text

