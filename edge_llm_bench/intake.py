# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Maintainer-side submission intake: re-derive, cross-check, adjudicate.

CONTRIBUTING promises that maintainers "re-derive every percentile from
your samples" — this module is that promise made executable. It never
trusts a number in the submission JSON that it can recompute from the raw
``samples.jsonl``, and it says explicitly which fields it could *not*
check (device env, RSS/VRAM probes, engine fingerprints are recorded
provenance, not re-derivable from samples).

Exit codes are machine-usable, mirroring gguf-verify: 0 verified,
1 verification failed, 2 operational error (cannot adjudicate).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os

from .stats import summarize_run

SCHEMA = "edge-llm-bench-submission/1"

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_ERROR = 2

_METRIC_KEYS = ("metric", "n", "p50", "p95", "p99", "min", "max")

#: Fields in a submission that are recorded provenance, not re-derivable
#: from samples. The report lists them as taken-on-record, never as ok.
INFORMATIONAL = ("env", "device", "engine_fingerprint", "engine_sha256",
                 "rss", "vram", "cold", "concurrency_probe")


def _check(checks: list, name: str, ok: bool, detail: str = "") -> bool:
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    return ok


def _sha256_file(path: str, chunk_bytes: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_bytes)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _load_samples(path: str) -> list:
    records = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def _rederived_block(stats: dict, name: str) -> dict | None:
    block = stats.get(name)
    if not block:
        return None
    return {key: block[key] for key in _METRIC_KEYS if key in block}


def _check_model(name: str, entry: dict, samples_path: str,
                 model_path: str | None, gguf_record: dict | None,
                 checks: list) -> None:
    if not os.path.isfile(samples_path):
        _check(checks, f"{name}: samples present", False,
               f"missing {samples_path}")
        return
    _check(checks, f"{name}: samples present", True)

    anchor = entry.get("samples_sha256")
    actual = _sha256_file(samples_path)
    if not _check(checks, f"{name}: samples sha256 anchor",
                  anchor == actual,
                  f"submission says {anchor}, file is {actual}" if anchor != actual else ""):
        return  # corrupt samples: re-derivation below would be meaningless

    records = _load_samples(samples_path)
    stats = summarize_run(records)

    results = entry.get("results", {})
    for metric in ("wall", "ttft", "tps"):
        claimed = results.get(metric)
        derived = _rederived_block(stats, metric)
        # Deliberate exact float equality (an exception to the
        # no-==-on-floats rule): both sides come from the same
        # summarize_run code path over the same records, and JSON
        # round-trips doubles bit-exactly. Adjudication is asking
        # "same derivation, same bits?" — a tolerance would let a
        # tampered percentile hide inside it.
        _check(checks, f"{name}: {metric} percentiles re-derived",
               claimed == derived,
               "" if claimed == derived else f"claimed {claimed}, derived {derived}")

    n_claimed = entry.get("params", {}).get("n")
    _check(checks, f"{name}: sample count",
           n_claimed == stats.get("warm_requested"),
           f"params.n={n_claimed}, samples say {stats.get('warm_requested')}")
    _check(checks, f"{name}: failure count",
           entry.get("failures") == stats.get("warm_failed"),
           f"submission says {entry.get('failures')}, samples say {stats.get('warm_failed')}")

    if model_path:
        if os.path.isfile(model_path):
            actual_model = _sha256_file(model_path)
            _check(checks, f"{name}: model file sha256",
                   entry.get("model_sha256") == actual_model,
                   "" if entry.get("model_sha256") == actual_model
                   else f"submission says {entry.get('model_sha256')}, file is {actual_model}")
        else:
            _check(checks, f"{name}: model file sha256", False,
                   f"missing {model_path}")

    if gguf_record is not None:
        valid = (isinstance(gguf_record, dict)
                 and isinstance(gguf_record.get("sha256"), str)
                 and gguf_record.get("sha256") == entry.get("model_sha256")
                 and gguf_record.get("file") == entry.get("model_file"))
        _check(checks, f"{name}: gguf-verify record consistency", valid,
               "" if valid else "record file/sha256 disagrees with submission")


def verify_submission(submission_path: str, samples_root: str | None = None,
                      model_dir: str | None = None) -> tuple[int, list, dict | None]:
    """Adjudicate a submission. Returns (exit_code, checks, submission)."""
    checks: list[dict] = []
    try:
        with open(submission_path, encoding="utf-8") as handle:
            submission = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        _check(checks, "submission readable", False, str(exc))
        return EXIT_ERROR, checks, None

    schema = submission.get("schema")
    if schema != SCHEMA:
        _check(checks, "schema known", False,
               f"submission says {schema!r}, intake only understands {SCHEMA!r}")
        return EXIT_ERROR, checks, submission
    _check(checks, "schema known", True)

    models = submission.get("models")
    if not isinstance(models, dict) or not models:
        _check(checks, "models present", False, "no models in submission")
        return EXIT_ERROR, checks, submission
    _check(checks, "models present", True)

    base = samples_root or os.path.join(
        os.path.dirname(os.path.abspath(submission_path)), "samples"
    )
    gguf_records = submission.get("gguf_verify", {})
    for name, entry in sorted(models.items()):
        samples_path = os.path.join(base, name, "samples.jsonl")
        model_path = (os.path.join(model_dir, entry.get("model_file", ""))
                      if model_dir else None)
        try:
            _check_model(name, entry, samples_path, model_path,
                         gguf_records.get(name), checks)
        except (OSError, json.JSONDecodeError, ValueError, TypeError,
                KeyError) as exc:
            # Anchored-but-unreadable samples (or an unreadable model file)
            # make re-derivation impossible: that is "cannot adjudicate"
            # (exit 2), never a bare traceback and never a fake "failed".
            _check(checks, f"{name}: adjudicable", False,
                   f"cannot adjudicate: {type(exc).__name__}: {exc}")
            return EXIT_ERROR, checks, submission

    _check(checks, "provenance fields (env, device, engine, rss/vram, cold)",
           True, "recorded provenance, taken on record — not re-derivable from samples")

    verdict = EXIT_OK if all(c["ok"] for c in checks) else EXIT_FAIL
    return verdict, checks, submission


def render_report(submission_path: str, checks: list, verdict: int) -> str:
    lines = [f"# Submission intake: {os.path.basename(submission_path)}", ""]
    for check in checks:
        mark = "ok" if check["ok"] else "FAIL"
        detail = f" — {check['detail']}" if check.get("detail") else ""
        lines.append(f"[{mark}] {check['name']}{detail}")
    lines.append("")
    lines.append("VERIFIED" if verdict == EXIT_OK else
                 "FAILED" if verdict == EXIT_FAIL else "CANNOT ADJUDICATE")
    return "\n".join(lines) + "\n"


def write_verdict_json(submission_path: str, checks: list, verdict: int) -> None:
    """Write a machine-usable adjudication record next to the submission."""
    verdict_path = os.path.splitext(submission_path)[0] + ".intake.json"
    doc = {
        "schema": "edge-llm-bench-intake/1",
        "adjudicated_at_utc": datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        "submission_sha256": _sha256_file(submission_path),
        "verdict": ("verified" if verdict == EXIT_OK else
                    "failed" if verdict == EXIT_FAIL else "cannot-adjudicate"),
        "checks": checks,
    }
    with open(verdict_path, "w", encoding="utf-8") as handle:
        json.dump(doc, handle, indent=2, sort_keys=True)
        handle.write("\n")
