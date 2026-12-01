# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Cross-run comparison: spread math and noise-floor adjudication (H2/R2)."""
import json
import os

import pytest

from edge_llm_bench.compare import _delta_and_noise, _spread, compare_runs, load_run


def _summary(wall_p50, wall_p99=1.0, rss_mib=800, ttft=0.01, n=100):
    return {
        "summary": {
            "wall": {"p50": wall_p50, "p95": wall_p50 * 1.1,
                     "p99": wall_p99, "n": n},
            "ttft": {"p50": ttft},
        },
        "rss": {"os_peak_bytes": int(rss_mib * (1 << 20))},
    }


def _make_run(root, models):
    os.makedirs(root, exist_ok=True)
    for tag, summary in models.items():
        model_dir = os.path.join(root, tag)
        os.makedirs(model_dir, exist_ok=True)
        with open(os.path.join(model_dir, "summary.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(summary, fh)
    return root


def test_spread_percent():
    assert _spread([800.0, 900.0]) == pytest.approx(12.5)
    assert _spread([800.0]) is None
    assert _spread([800.0, 800.0]) == 0.0


def test_delta_within_noise_vs_resolves():
    loaded = [
        {"a": {"wall_p50": 800.0}, "b": {"wall_p50": 850.0}},
        {"a": {"wall_p50": 900.0}, "b": {"wall_p50": 860.0}},
    ]
    # a spread: 800->900 = 12.5%; delta b/a = median(855)/median(850) ~ +0.6%
    delta, noise = _delta_and_noise(loaded, "a", "b", "wall_p50")
    assert abs(delta) < noise  # WITHIN NOISE

    loaded_exact = [
        {"a": {"wall_p50": 800.0}, "b": {"wall_p50": 1200.0}},
        {"a": {"wall_p50": 810.0}, "b": {"wall_p50": 1210.0}},
    ]
    # a spread ~1.2%; delta ~+50% -> resolves
    delta, noise = _delta_and_noise(loaded_exact, "a", "b", "wall_p50")
    assert abs(delta) > noise


def test_delta_needs_both_models():
    loaded = [{"a": {"wall_p50": 800.0}}]
    assert _delta_and_noise(loaded, "a", "b", "wall_p50") is None


def test_compare_runs_writes_verdicts(tmp_path):
    r1 = _make_run(str(tmp_path / "run-01"), {
        "modelA": _summary(0.800, rss_mib=800),
        "modelB": _summary(0.850, rss_mib=900),
    })
    r2 = _make_run(str(tmp_path / "run-02"), {
        "modelA": _summary(0.900, rss_mib=801),
        "modelB": _summary(0.860, rss_mib=899),
    })
    text = compare_runs([r1, r2])
    assert "noise floor" in text
    assert "WITHIN NOISE" in text          # wall P50 +0.6% vs 12.5% spread
    assert "resolves" in text              # RSS delta +12% vs ~0.1% spread
    assert "run-01" in text and "run-02" in text


def test_compare_requires_two_roots(tmp_path):
    single = _make_run(str(tmp_path / "only"), {"m": _summary(1.0)})
    with pytest.raises(SystemExit):
        compare_runs([single])


def test_load_run_skips_dirs_without_summary(tmp_path):
    _make_run(str(tmp_path / "run"), {"m": _summary(1.0)})
    os.makedirs(str(tmp_path / "run" / "empty"))
    assert set(load_run(str(tmp_path / "run"))) == {"m"}
