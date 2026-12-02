# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Percentile statistics for bench-protocol v2.

Nearest-rank percentiles, never the mean. A percentile is only labeled as
such when the sample size gives it meaning (protocol v2): P99 needs
n >= 100, P95 needs n >= 20. Below the threshold the nearest-rank index
lands on the maximum, so the value IS the maximum — summarize() flags this
(p99_is_max / p95_is_max) and the report must present it as max, not as a
tail quantile (seventh-critique finding G1: at n=30, P99 == max — the same
number under two names).
"""
import math

P99_MIN_N = 100
P95_MIN_N = 20


def percentile_nearest_rank(samples: list[float], p: float) -> float:
    if not samples:
        raise ValueError("samples must be non-empty")
    if not 0.0 < p <= 100.0:
        raise ValueError("p must be in (0, 100]")
    ordered = sorted(samples)
    idx = max(0, math.ceil(p / 100.0 * len(ordered)) - 1)
    return ordered[idx]


def rank_position(p: float, n: int) -> int:
    """1-based rank of the nearest-rank percentile (for report footnotes)."""
    return max(1, math.ceil(p / 100.0 * n))


def summarize(name: str, samples: list[float]) -> dict:
    n = len(samples)
    # percentile_nearest_rank runs first so an empty input raises its clear
    # ValueError instead of max()'s less specific one.
    p50 = percentile_nearest_rank(samples, 50)
    p95 = percentile_nearest_rank(samples, 95)
    p99 = percentile_nearest_rank(samples, 99)
    peak = max(samples)
    # Exact element equality, a documented exception to the no-==-on-floats
    # rule: nearest-rank percentiles and max() are both elements of the same
    # list (no arithmetic between them), so == compares identical objects.
    return {
        "metric": name,
        "n": n,
        "p50": p50,
        "p95": p95,
        "p99": p99,
        "min": min(samples),
        "max": peak,
        "p95_is_max": n < P95_MIN_N or p95 == peak,
        "p99_is_max": n < P99_MIN_N or p99 == peak,
    }


def summarize_run(records: list[dict]) -> dict:
    """Build the summary block from warm-phase sample records.

    Failed requests are counted, never dropped. tps is undefined when a
    response produced fewer than two tokens; such samples are excluded from
    tps statistics and reported via tps_undefined.
    """
    warm = [r for r in records if r["phase"] == "warm"]
    cold = [r for r in records if r["phase"] == "cold"]
    ok = [r for r in warm if r["ok"]]
    failed = [r for r in warm if not r["ok"]]
    walls = [r["wall_s"] for r in ok]
    ttfts = [r["ttft_s"] for r in ok if r["ttft_s"] is not None]
    tps_vals = [r["tps"] for r in ok if r["tps"] is not None]
    summary = {
        "warm_requested": len(warm),
        "warm_ok": len(ok),
        "warm_failed": len(failed),
        "failures": [{"error": r["error"]} for r in failed],
        "wall": summarize("wall_s", walls) if walls else None,
        "ttft": summarize("ttft_s", ttfts) if ttfts else None,
        "tps": summarize("tps", tps_vals) if tps_vals else None,
        "tps_undefined": sum(1 for r in ok if r["tps"] is None),
        "cold": None,
    }
    cold_ok = [r for r in cold if r["ok"]]
    if cold_ok:
        summary["cold"] = {"wall_s": cold_ok[0]["wall_s"]}
    return summary


def pct(values: list[float], p: float) -> float | None:
    if not values:
        return None
    return percentile_nearest_rank(values, p)
