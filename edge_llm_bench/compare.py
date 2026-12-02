# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""(v3) Cross-run comparison: the run-to-run spread IS the machine's noise floor.

A single run cannot adjudicate cross-model deltas — same-day runs on one
machine drift more than the deltas people care about (eighth-critique
finding H2). This module aggregates N run directories and, for every model
pair, asks the only honest question: is the cross-model delta larger than
the run-to-run spread of the models being compared?

Protocol v3 adds a cross-device section: CPU and GPU arms are paired only
when they share the same engine build and protocol version — comparing
across a rebuild would confound the device with the compiler. Cross-device
deltas are adjudicated against the larger within-arm spread.
"""
import glob
import json
import os
import statistics

METRICS = (
    ("wall_p50", "wall P50", "ms"),
    ("wall_p95", "wall P95", "ms"),
    ("wall_p99", "wall P99", "ms"),
    ("ttft_p50", "ttft P50", "ms"),
    ("tps_p50", "tps P50", "tok/s"),
    ("rss_peak", "peak RSS", "MiB"),
    ("vram_delta", "peak VRAM delta", "MiB"),
)


def _extract(summary: dict) -> dict | None:
    """Pull the compare-relevant scalars out of one run's summary.json.

    wall/ttft are stored in seconds; compared in milliseconds. tps is stored
    in tokens/second and kept as-is. vram_delta is MiB straight from the
    poller; None for CPU runs by construction."""
    st = summary.get("summary") or {}
    wall = st.get("wall") or {}
    ttft = st.get("ttft") or {}
    tps = st.get("tps") or {}
    rss = summary.get("rss") or {}
    vram = summary.get("vram") or {}
    peak = rss.get("os_peak_bytes") or rss.get("last_bytes")
    def _ms_or_none(seconds: float | None) -> float | None:
        return seconds * 1000 if seconds is not None else None

    values = {
        "wall_p50": _ms_or_none(wall.get("p50")),
        "wall_p95": _ms_or_none(wall.get("p95")),
        "wall_p99": _ms_or_none(wall.get("p99")),
        "ttft_p50": _ms_or_none(ttft.get("p50")),
        "tps_p50": tps.get("p50"),
        "rss_peak": (peak / (1 << 20)) if peak else None,
        "vram_delta": vram.get("delta_mib"),
    }
    if all(v is None for v in values.values()):
        return None
    return values


def load_run(root: str) -> dict[str, dict]:
    """Read every <root>/<model>/summary.json; return {model_tag: values}.

    Each value dict also carries provenance keys (leading underscore) used by
    the cross-device section: device type, requested ngl, protocol version,
    engine sha prefix."""
    runs = {}
    for path in sorted(glob.glob(os.path.join(root, "*", "summary.json"))):
        tag = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8") as fh:
            summary = json.load(fh)
        values = _extract(summary)
        if values is None:
            continue
        device = summary.get("device") or {}
        values["_device"] = device.get("type") or "cpu"
        values["_ngl"] = device.get("requested_ngl")
        values["_protocol"] = summary.get("protocol_version") or "v2"
        values["_engine_sha"] = (summary.get("engine_sha256") or "")[:12]
        runs[tag] = values
    return runs


def _series(loaded: list[dict], tag: str, metric: str) -> list[float]:
    return [run[tag][metric] for run in loaded
            if tag in run and run[tag].get(metric) is not None]


def _spread(series: list[float]) -> float | None:
    """Relative min-max spread in percent. None when fewer than 2 values."""
    if len(series) < 2:
        return None
    low, high = min(series), max(series)
    if low == 0:
        return None
    return (high - low) / low * 100.0


def _delta_and_noise(loaded: list[dict], a: str, b: str,
                     metric: str) -> tuple[float, float] | None:
    """Delta of b relative to a (pooled medians), and the noise floor
    (the larger run-to-run spread of the two models)."""
    sa, sb = _series(loaded, a, metric), _series(loaded, b, metric)
    if not sa or not sb:
        return None
    delta = (statistics.median(sb) / statistics.median(sa) - 1.0) * 100.0
    spreads = [s for s in (_spread(sa), _spread(sb)) if s is not None]
    noise = max(spreads) if spreads else 0.0
    return delta, noise


def _arm_of(run: dict) -> str:
    return "gpu" if any(v["_device"] == "gpu" for v in run.values()) else "cpu"


def _meta_of(run: dict) -> set:
    return {(v["_engine_sha"], v["_protocol"]) for v in run.values()}


def _cross_device_section(loaded_named: list[tuple[str, dict]],
                          lines: list[str]) -> None:
    gpu_entries = [(name, run) for name, run in loaded_named
                   if _arm_of(run) == "gpu"]
    if not gpu_entries:
        return
    lines.append("## Cross-device comparison (CPU vs GPU)")
    lines.append("")
    gpu_meta = set().union(*(_meta_of(run) for _, run in gpu_entries))
    control_entries = [
        (name, run) for name, run in loaded_named
        if _arm_of(run) == "cpu" and _meta_of(run) & gpu_meta
    ]
    if not control_entries:
        lines.append("_No comparable CPU control arm (same engine build + same"
                     " protocol) among the roots given; cross-device deltas are"
                     " deliberately not computed across engine builds or"
                     " protocol versions. Run the same binary with `-ngl 0` as"
                     " the control arm._")
        lines.append("")
        return
    lines.append("Arms are paired only within the same engine build and"
                 " protocol version. Delta = GPU median relative to CPU median;"
                 " noise floor = the larger within-arm run-to-run spread."
                 " VRAM has no CPU analogue and appears as information only.")
    lines.append("")
    models = sorted({tag for _, run in gpu_entries for tag, v in run.items()
                     if v["_device"] == "gpu"})
    for model in models:
        gpu_roots = [run for _, run in gpu_entries
                     if model in run and run[model]["_device"] == "gpu"]
        ctrl_roots = [run for _, run in control_entries
                      if model in run and run[model]["_device"] == "cpu"
                      and (run[model]["_engine_sha"],
                           run[model]["_protocol"]) in gpu_meta]
        lines.append(f"### `{model}`")
        lines.append("")
        if not ctrl_roots:
            lines.append("_No CPU control run for this model — nothing to"
                         " pair against._")
            lines.append("")
            continue
        lines.append("| metric | CPU median | GPU median | GPU vs CPU | CPU"
                     " spread | GPU spread | noise floor | verdict |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for metric, label, unit in METRICS:
            cpu_s = [run[model][metric] for run in ctrl_roots
                     if run[model].get(metric) is not None]
            gpu_s = [run[model][metric] for run in gpu_roots
                     if run[model].get(metric) is not None]
            if not cpu_s or not gpu_s:
                continue
            cpu_med = statistics.median(cpu_s)
            gpu_med = statistics.median(gpu_s)
            if cpu_med == 0:
                continue
            delta = (gpu_med / cpu_med - 1.0) * 100.0
            cpu_sp, gpu_sp = _spread(cpu_s), _spread(gpu_s)
            spreads = [s for s in (cpu_sp, gpu_sp) if s is not None]
            noise = max(spreads) if spreads else None
            single = len(cpu_s) < 2 or len(gpu_s) < 2
            if noise is None or single:
                verdict = "provisional (single-run arm)"
            elif abs(delta) > noise:
                verdict = "resolves"
            else:
                verdict = "WITHIN NOISE"
            noise_s = f"{noise:.1f}%" if noise is not None else "n/a"
            cpu_sp_s = f"{cpu_sp:.1f}%" if cpu_sp is not None else "n/a"
            gpu_sp_s = f"{gpu_sp:.1f}%" if gpu_sp is not None else "n/a"
            if unit == "ms":
                cpu_cell, gpu_cell = f"{cpu_med:.1f}", f"{gpu_med:.1f}"
            elif unit == "MiB":
                cpu_cell, gpu_cell = f"{cpu_med:.0f}", f"{gpu_med:.0f}"
            else:
                cpu_cell, gpu_cell = f"{cpu_med:.1f}", f"{gpu_med:.1f}"
            lines.append(f"| {label} ({unit}) | {cpu_cell} | {gpu_cell}"
                         f" | {delta:+.1f}% | {cpu_sp_s} | {gpu_sp_s}"
                         f" | {noise_s} | {verdict} |")
        vram_vals = [run[model]["vram_delta"] for run in gpu_roots
                     if run[model].get("vram_delta") is not None]
        if vram_vals:
            lines.append("")
            lines.append(f"GPU VRAM delta median: {statistics.median(vram_vals):.0f} MiB"
                         " over the pre-engine baseline (device-level canon;"
                         " no CPU analogue — the CPU-side memory figure is RSS).")
        lines.append("")


def compare_runs(roots: list[str]) -> str:
    loaded_all = [load_run(root) for root in roots]
    run_names = [os.path.basename(os.path.normpath(root)) for root in roots]
    loaded_named = [(name, run) for name, run
                    in zip(run_names, loaded_all, strict=False) if run]
    loaded = [run for _, run in loaded_named]
    if len(loaded) < 2:
        raise SystemExit(
            "compare needs at least 2 run roots with summary.json files"
        )
    names = [name for name, _ in loaded_named]
    protocols = sorted({v["_protocol"] for run in loaded for v in run.values()})
    lines: list[str] = []
    lines.append("# edge-llm-bench cross-run comparison")
    lines.append("")
    lines.append(f"- runs compared: {len(loaded)} ({', '.join(names)})")
    lines.append(f"- protocols: {', '.join(protocols)}"
                 " | all values from per-run `summary.json`")
    if len(protocols) > 1:
        lines.append("- **runs span multiple protocol versions**: existing v2"
                     " metrics kept identical semantics in v3, but engine-build"
                     " differences must be stated before citing any cross-run"
                     " delta.")
    lines.append("")
    lines.append("> The run-to-run spread below **is this machine's noise"
                 " floor**. A cross-model delta smaller than the spread is"
                 " not a finding — it is noise wearing a finding's clothes.")
    lines.append("")
    for metric, label, unit in METRICS:
        if metric == "vram_delta" and all(
                all(v.get(metric) is None for v in run.values()) for run in loaded):
            continue
        lines.append(f"## {label} ({unit}), per run")
        lines.append("")
        header = "| model | " + " | ".join(names) + " | spread |"
        lines.append(header)
        lines.append("|" + "---|" * (len(names) + 2))
        all_tags = sorted({tag for run in loaded for tag in run})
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
    arms = sorted({_arm_of(run) for run in loaded})
    lines.append("## Cross-model deltas vs the noise floor")
    lines.append("")
    lines.append("Delta = pooled median of model B relative to model A."
                 " Noise floor = the larger run-to-run spread of the two."
                 " A delta resolves only when it exceeds the noise floor."
                 " Deltas are computed within an arm only: pooled CPU and GPU"
                 " numbers would compare devices, not models.")
    lines.append("")
    for arm in arms:
        arm_named = [(name, run) for name, run in loaded_named if _arm_of(run) == arm]
        arm_loaded = [run for _, run in arm_named]
        arm_tags = sorted({tag for run in arm_loaded for tag in run})
        if len(arm_tags) < 2:
            continue
        if len(arms) > 1:
            lines.append(f"### {arm.upper()} arm ({', '.join(n for n, _ in arm_named)})")
            lines.append("")
        for i, a in enumerate(arm_tags):
            for b in arm_tags[i + 1:]:
                lines.append(f"### `{a}` vs `{b}`")
                lines.append("")
                lines.append("| metric | delta | noise floor | verdict |")
                lines.append("|---|---|---|---|")
                any_resolved = False
                for metric, label, _unit in METRICS:
                    result = _delta_and_noise(arm_loaded, a, b, metric)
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
    _cross_device_section(loaded_named, lines)
    lines.append("Every value traces to a `summary.json` in the run"
                 " directories listed above; those trace to complete"
                 " `samples.jsonl` files. Nothing here is hand-typed.")
    return "\n".join(lines) + "\n"
