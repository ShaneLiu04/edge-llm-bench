# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Aggregate every results submission into one device-x-model matrix.

The data network's value only compounds if it is *visible*: this renders
every ``results/submissions/*/submission.json`` into a single markdown
table — rows are models, columns are devices, cells are wall P50 in
milliseconds with the run root as provenance.

Device taxonomy is deliberately naive for now (CPU name, plus GPU ngl
when the arm used one); refining it is roadmap work and must not change
what older submissions report.
"""
from __future__ import annotations

import json
import os

METRIC_WALL_S = "wall"


def load_submissions(root: str) -> list:
    """Return [(doc, path)] for every submission JSON directly under root."""
    if not os.path.isdir(root):
        raise FileNotFoundError(f"submissions root not found: {root}")
    found = []
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name, "submission.json")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
        if doc.get("schema") != "edge-llm-bench-submission/1":
            continue
        found.append((doc, path))
    return found


def device_label(doc: dict) -> str:
    env = doc.get("env", {})
    label = env.get("cpu_name") or env.get("cpu") or "unknown device"
    first = next(iter(doc.get("models", {}).values()), None)
    if first:
        device = first.get("device") or {}
        if device.get("type") == "gpu":
            label += f" + GPU ngl={device.get('requested_ngl')}"
    return label


def _cells(submissions: list) -> tuple:
    """Latest wall P50 per (model, device). Returns (rows, columns, cells)."""
    latest: dict = {}
    for doc, _path in submissions:
        when = doc.get("generated_at_utc", "")
        label = device_label(doc)
        for model, entry in doc.get("models", {}).items():
            block = entry.get("results", {}).get(METRIC_WALL_S) or {}
            p50 = block.get("p50")
            if p50 is None:
                continue
            key = (model, label)
            if key not in latest or when >= latest[key][0]:
                latest[key] = (when, p50, doc.get("run_root", "?"))
    models = sorted({model for model, _ in latest})
    columns = sorted({label for _, label in latest})
    return models, columns, latest


def render_matrix(submissions: list) -> str:
    models, columns, latest = _cells(submissions)
    lines = [
        "# Results matrix",
        "",
        "Wall-time P50 in milliseconds, one cell per (model, device),",
        "taken from the latest submission for that pair. Every cell cites",
        "its run root; re-derive any number with `--verify-submission`.",
        "",
    ]
    if not models:
        lines.append("_No submissions found._")
        return "\n".join(lines) + "\n"
    header = ["model"] + columns
    lines.append("| " + " | ".join(header) + " |")
    lines.append("|" + "---|" * len(header))
    for model in models:
        row = [model]
        for label in columns:
            hit = latest.get((model, label))
            row.append("—" if hit is None
                       else f"{hit[1] * 1000:.0f} ms ({hit[2]})")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    lines.append(f"Submissions aggregated: {len(submissions)}.")
    return "\n".join(lines) + "\n"


def write_matrix(submissions_root: str, out_path: str) -> str:
    submissions = load_submissions(submissions_root)
    text = render_matrix(submissions)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return text
