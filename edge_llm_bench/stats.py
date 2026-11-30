"""Percentile statistics for bench-protocol v1: nearest-rank, never the mean."""
import math
from typing import List, Optional


def percentile_nearest_rank(samples: List[float], p: float) -> float:
    if not samples:
        raise ValueError("samples must be non-empty")
    if not 0.0 < p <= 100.0:
        raise ValueError("p must be in (0, 100]")
    ordered = sorted(samples)
    idx = max(0, math.ceil(p / 100.0 * len(ordered)) - 1)
    return ordered[idx]


def summarize(name: str, samples: List[float]) -> dict:
    return {
        "metric": name,
        "n": len(samples),
        "p50": percentile_nearest_rank(samples, 50),
        "p99": percentile_nearest_rank(samples, 99),
        "min": min(samples),
        "max": max(samples),
    }


def summarize_run(records: List[dict]) -> dict:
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


def pct(values: List[float], p: float) -> Optional[float]:
    if not values:
        return None
    return percentile_nearest_rank(values, p)
