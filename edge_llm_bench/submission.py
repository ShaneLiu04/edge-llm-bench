# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Self-certifying results submission export.

Turns a run root (one ``<model>/summary.json`` per model, plus the raw
``samples.jsonl``) into a single JSON document a third party can file as a
results submission.  The submission carries the percentile summary, the full
parameter set, the device and engine fingerprints, the model hashes and a
SHA-256 of every ``samples.jsonl`` — so raw data is never embedded, yet its
integrity is anchored: attach the samples file and anyone can re-derive the
digest.

The export is deliberately read-only: it never edits run data, never
recomputes metrics, and refuses (with a clear error) a run root whose
summaries disagree on protocol or prompt-set version, so a submission cannot
silently mix protocols.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os

SCHEMA = "edge-llm-bench-submission/1"

_METRICS = ("wall", "ttft", "tps")


def _sha256_file(path: str, chunk_bytes: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_bytes)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _load_summary(model_dir: str) -> dict:
    path = os.path.join(model_dir, "summary.json")
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _metric_block(summary: dict, name: str) -> dict | None:
    block = summary.get(name)
    if not isinstance(block, dict) or "p50" not in block:
        return None
    keep = ("metric", "n", "p50", "p95", "p99", "min", "max")
    return {key: block[key] for key in keep if key in block}


def _model_entry(model_name: str, summary: dict) -> dict:
    stats = summary.get("summary", {})
    params = {
        "max_tokens": summary.get("max_tokens"),
        "temperature": summary.get("temperature"),
        "n_warmup": summary.get("n_warmup"),
        "n": stats.get("warm_requested"),
        "prompt_set_version": summary.get("prompt_set_version"),
        "prompt_sha256": hashlib.sha256(
            summary.get("prompt", "").encode("utf-8")
        ).hexdigest(),
        "ngl": (summary.get("device") or {}).get("requested_ngl"),
    }
    results: dict = {}
    for metric in _METRICS:
        block = _metric_block(stats, metric)
        if block is not None:
            results[metric] = block
    for key in ("rss", "vram", "cold", "concurrency_probe"):
        if key in summary:
            results[key] = summary[key]
    entry = {
        "model_file": summary.get("model_file"),
        "model_sha256": summary.get("model_sha256"),
        "model_bytes": summary.get("model_bytes"),
        "engine_file": summary.get("engine_file"),
        "engine_sha256": summary.get("engine_sha256"),
        "engine_fingerprint": summary.get("engine_fingerprint"),
        "params": params,
        "failures": stats.get("warm_failed", 0),
        "results": results,
        "device": summary.get("device"),
    }
    samples_path = None
    if summary.get("_model_dir"):
        samples_path = os.path.join(summary["_model_dir"], "samples.jsonl")
    if samples_path and os.path.exists(samples_path):
        entry["samples_sha256"] = _sha256_file(samples_path)
    return entry


def build_submission(run_root: str, manifests: dict | None = None) -> dict:
    """Build the submission document for a run root.

    ``manifests`` maps model name to a gguf-verify manifest path; each
    manifest's records are embedded verbatim under ``gguf_verify``.
    """
    run_root = os.path.abspath(run_root)
    if not os.path.isdir(run_root):
        raise FileNotFoundError(f"run root not found: {run_root}")

    models: dict = {}
    protocol_versions: set = set()
    prompt_set_versions: set = set()
    env: dict | None = None
    for name in sorted(os.listdir(run_root)):
        model_dir = os.path.join(run_root, name)
        summary_path = os.path.join(model_dir, "summary.json")
        if not os.path.isfile(summary_path):
            continue
        summary = _load_summary(model_dir)
        summary["_model_dir"] = model_dir
        models[name] = _model_entry(name, summary)
        protocol_versions.add(summary.get("protocol_version"))
        prompt_set_versions.add(summary.get("prompt_set_version"))
        if env is None:
            env = summary.get("env")

    if not models:
        raise FileNotFoundError(f"no <model>/summary.json under {run_root}")
    if len(protocol_versions) != 1 or None in protocol_versions:
        raise ValueError(
            f"run root mixes protocol versions: {sorted(protocol_versions)}"
        )
    if len(prompt_set_versions) != 1 or None in prompt_set_versions:
        raise ValueError(
            f"run root mixes prompt-set versions: {sorted(prompt_set_versions)}"
        )

    submission: dict = {
        "schema": SCHEMA,
        "protocol_version": protocol_versions.pop(),
        "prompt_set_version": prompt_set_versions.pop(),
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "run_root": os.path.basename(run_root.rstrip("/\\")),
        "env": env,
        "models": models,
    }
    if manifests:
        verified: dict = {}
        for model_name, manifest_path in sorted(manifests.items()):
            with open(manifest_path, encoding="utf-8") as handle:
                verified[model_name] = json.load(handle)
        submission["gguf_verify"] = verified
    return submission


def write_submission(run_root: str, out_path: str, manifests: dict | None = None) -> dict:
    submission = build_submission(run_root, manifests)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(submission, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return submission
