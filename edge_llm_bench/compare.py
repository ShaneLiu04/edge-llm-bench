"""Cross-run comparison: the run-to-run spread IS the machine's noise floor.

A single run cannot adjudicate cross-model deltas — same-day runs on one
machine drift more than the deltas people care about (eighth-critique
finding H2). This module aggregates N run directories and, for every model
pair, asks the only honest question: is the cross-model delta larger than
the run-to-run spread of the models being compared?
"""
import glob
import json
import os
import statistics
from typing import Dict, List, Optional, Tuple

METRICS = (
    ("wall_p50", "wall P50", "ms"),
    ("wall_p95", "wall P95", "ms"),
    ("wall_p99", "wall P99", "ms"),
    ("ttft_p50", "ttft P50", "ms"),
    ("rss_peak", "peak RSS", "MiB"),
)


def _extract(summary: dict) -> Optional[dict]:
    """Pull the compare-relevant scalars out of one run's summary.json.

    wall/ttft are stored in seconds; compared in milliseconds."""
    st = summary.get("summary") or {}
    wall = st.get("wall") or {}
    ttft = st.get("ttft") or {}
    rss = summary.get("rss") or {}
    peak = rss.get("os_peak_bytes") or rss.get("last_bytes")
    values = {
        "wall_p50": wall.get("p50", 0) * 1000 if wall.get("p50") else None,
        "wall_p95": wall.get("p95", 0) * 1000 if wall.get("p95") else None,
        "wall_p99": wall.get("p99", 0) * 1000 if wall.get("p99") else None,
        "ttft_p50": ttft.get("p50", 0) * 1000 if ttft.get("p50") else None,
        "rss_peak": (peak / (1 << 20)) if peak else None,
    }
    if all(v is None for v in values.values()):
        return None
    return values


def load_run(root: str) -> Dict[str, dict]:
    """Read every <root>/<model>/summary.json; return {model_tag: values}."""
    runs = {}
    for path in sorted(glob.glob(os.path.join(root, "*", "summary.json"))):
        tag = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8") as fh:
            summary = json.load(fh)
        values = _extract(summary)
        if values is not None:
            runs[tag] = values
    return runs


def _series(loaded: List[dict], tag: str, metric: str) -> List[float]:
    return [run[tag][metric] for run in loaded
            if tag in run and run[tag].get(metric) is not None]


def _spread(series: List[float]) -> Optional[float]:
    """Relative min-max spread in percent. None when fewer than 2 values."""
    if len(series) < 2:
        return None
    low, high = min(series), max(series)
    if low == 0:
        return None
    return (high - low) / low * 100.0


def _delta_and_noise(loaded: List[dict], a: str, b: str,
                     metric: str) -> Optional[Tuple[float, float]]:
    """Delta of b relative to a (pooled medians), and the noise floor
    (the larger run-to-run spread of the two models)."""
    sa, sb = _series(loaded, a, metric), _series(loaded, b, metric)
    if not sa or not sb:
        return None
    delta = (statistics.median(sb) / statistics.median(sa) - 1.0) * 100.0
    spreads = [s for s in (_spread(sa), _spread(sb)) if s is not None]
    noise = max(spreads) if spreads else 0.0
    return delta, noise


def compare_runs(roots: List[str]) -> str:
    loaded = [load_run(root) for root in roots]
    loaded = [run for run in loaded if run]
    if len(loaded) < 2:
        raise SystemExit(
            "compare needs at least 2 run roots with summary.json files"
        )
    all_tags = sorted({tag for run in loaded for tag in run})
    run_names = [os.path.basename(os.path.normpath(root)) for root in roots]
    lines: List[str] = []
    lines.append("# edge-llm-bench cross-run comparison")
    lines.append("")
    lines.append(f"- runs compared: {len(loaded)} ({', '.join(run_names)})")
    lines.append("- protocol: v2 | all values from per-run `summary.json`")
    lines.append("")
    lines.append("> The run-to-run spread below **is this machine's noise"
                 " floor**. A cross-model delta smaller than the spread is"
                 " not a finding — it is noise wearing a finding's clothes.")
    lines.append("")
    for metric, label, unit in METRICS:
        lines.append(f"## {label} ({unit}), per run")
        lines.append("")
        header = "| model | " + " | ".join(run_names) + " | spread |"
        lines.append(header)
        lines.append("|" + "---|" * (len(run_names) + 2))
        for tag in all_tags:
            cells = []
            for run in loaded:
                value = run.get(tag, {}).get(metric)
                cells.append(f"{value:.1f}" if value is not None else "n/a")
            spread = _spread(_series(loaded, tag, metric))
            spread_s = f"{spread:.1f}%" if spread is not None else "n/a"
            lines.append(f"| `{tag}` | " + " | ".join(cells)
                         + f" | {spread_s} |")
        lines.append("")
    lines.append("## Cross-model deltas vs the noise floor")
    lines.append("")
    lines.append("Delta = pooled median of model B relative to model A."
                 " Noise floor = the larger run-to-run spread of the two."
                 " A delta resolves only when it exceeds the noise floor.")
    lines.append("")
    if len(all_tags) < 2:
        lines.append("_Only one model present — nothing to compare._")
        return "\n".join(lines) + "\n"
    for i, a in enumerate(all_tags):
        for b in all_tags[i + 1:]:
            lines.append(f"### `{a}` vs `{b}`")
            lines.append("")
            lines.append("| metric | delta | noise floor | verdict |")
            lines.append("|---|---|---|---|")
            any_resolved = False
            for metric, label, _unit in METRICS:
                result = _delta_and_noise(loaded, a, b, metric)
                if result is None:
                    continue
                delta, noise = result
                resolves = abs(delta) > noise
                any_resolved = any_resolved or resolves
                verdict = ("resolves" if resolves else "WITHIN NOISE")
                lines.append(f"| {label} | {delta:+.1f}% | {noise:.1f}%"
                             f" | {verdict} |")
            if not any_resolved:
                lines.append("")
                lines.append("_No metric on this pair survives the noise"
                             " floor. That is a legitimate result — report"
                             " it as such._")
            lines.append("")
    lines.append("Every value traces to a `summary.json` in the run"
                 " directories listed above; those trace to complete"
                 " `samples.jsonl` files. Nothing here is hand-typed.")
    return "\n".join(lines) + "\n"
