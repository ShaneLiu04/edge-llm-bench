# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Percentile statistics for bench-protocol v2: nearest-rank, never the mean."""
import pytest

from edge_llm_bench.stats import (
    P95_MIN_N,
    P99_MIN_N,
    percentile_nearest_rank,
    rank_position,
    summarize,
    summarize_run,
)


def test_percentile_basic_nearest_rank():
    assert percentile_nearest_rank([1, 2, 3, 4], 50) == 2
    assert percentile_nearest_rank([1, 2, 3, 4], 100) == 4
    assert percentile_nearest_rank([1, 2, 3, 4], 1) == 1


def test_percentile_p99_of_100_samples():
    samples = list(range(1, 101))
    assert percentile_nearest_rank(samples, 99) == 99
    assert percentile_nearest_rank(samples, 95) == 95
    assert percentile_nearest_rank(samples, 50) == 50


def test_percentile_order_independent():
    assert percentile_nearest_rank([4, 1, 3, 2], 50) == 2


def test_percentile_rejects_empty_and_bad_p():
    with pytest.raises(ValueError):
        percentile_nearest_rank([], 50)
    with pytest.raises(ValueError):
        percentile_nearest_rank([1.0], 0)
    with pytest.raises(ValueError):
        percentile_nearest_rank([1.0], 101)


def test_g1_p99_is_max_at_small_n():
    """Seventh-critique finding G1, locked as a regression test:
    at n=30 the nearest-rank P99 IS the maximum — the flag must say so."""
    samples = [float(i) for i in range(1, 31)]
    block = summarize("wall_s", samples)
    assert block["p99"] == block["max"] == 30.0
    assert block["p99_is_max"] is True
    assert block["p95_is_max"] is False
    assert block["p95"] == 29.0


def test_p99_not_max_at_protocol_default_n():
    samples = [float(i) for i in range(1, 101)]
    block = summarize("wall_s", samples)
    assert block["p99"] == 99.0
    assert block["max"] == 100.0
    assert block["p99_is_max"] is False
    assert block["p95_is_max"] is False


def test_p95_is_max_below_threshold():
    samples = [float(i) for i in range(1, 17)]
    block = summarize("probe_wall_s", samples)
    assert len(samples) < P95_MIN_N
    assert block["p95_is_max"] is True
    assert block["p99_is_max"] is True


def test_thresholds_are_the_protocol_values():
    assert P99_MIN_N == 100
    assert P95_MIN_N == 20


def test_rank_position_footnote_math():
    assert rank_position(50, 100) == 50
    assert rank_position(95, 100) == 95
    assert rank_position(99, 100) == 99
    assert rank_position(99, 30) == 30


def test_summarize_exposes_p95():
    block = summarize("t", [1.0, 2.0, 3.0])
    assert block["p95"] == 3.0
    assert block["p95_is_max"] is True
    assert block["n"] == 3


def _sample(seq, phase, ok=True, wall=1.0, ttft=0.1, tokens=10, tps=10.0, error=None):
    return {"seq": seq, "phase": phase, "ok": ok, "wall_s": wall, "ttft_s": ttft,
            "tokens": tokens, "tps": tps, "error": error}


def test_summarize_run_counts_failures_never_drops():
    records = (
        [_sample(0, "cold", wall=5.0)]
        + [_sample(i, "warmup") for i in range(1, 3)]
        + [_sample(3, "warm", wall=1.0)]
        + [_sample(4, "warm", ok=False, error="boom", tps=None)]
        + [_sample(5, "warm", wall=2.0)]
    )
    st = summarize_run(records)
    assert st["warm_requested"] == 3
    assert st["warm_ok"] == 2
    assert st["warm_failed"] == 1
    assert st["failures"] == [{"error": "boom"}]
    assert st["wall"]["p50"] == 1.0
    assert st["wall"]["p99"] == 2.0
    assert st["cold"]["wall_s"] == 5.0


def test_summarize_run_excludes_undefined_tps():
    records = (
        [_sample(0, "cold")]
        + [_sample(1, "warm", tps=10.0)]
        + [_sample(2, "warm", tokens=1, tps=None)]
    )
    st = summarize_run(records)
    assert st["tps"]["n"] == 1
    assert st["tps"]["p50"] == 10.0
    assert st["tps_undefined"] == 1


def test_summarize_run_all_failed():
    records = [_sample(0, "cold"), _sample(1, "warm", ok=False, error="x", tps=None)]
    st = summarize_run(records)
    assert st["wall"] is None
    assert st["warm_failed"] == 1
