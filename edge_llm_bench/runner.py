# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""bench-protocol v3 runner: one model, full procedure, all samples recorded."""
import json
import os
import re
import threading
from datetime import datetime, timezone

from . import PROMPT_SET_VERSION, PROTOCOL_VERSION
from .engine import LlamaServer
from .provenance import engine_fingerprint, env_fingerprint, sha256_file
from .request import chat_stream_once
from .rss import RssPoller
from .stats import pct, summarize_run
from .vram import VramPoller, gpu_env, query_used_mib

GGUF_MAGIC = b"GGUF"

# How long a probe client waits for the others to line up before giving up
# (the give-up is recorded as data, not raised).
_BARRIER_TIMEOUT_S = 30.0

_OFFLOAD_RE = re.compile(r"offloaded\s+(\d+)\s*/\s*(\d+)\s+layers", re.IGNORECASE)
_ASSIGNED_CUDA_RE = re.compile(r"layer\s+\d+\s+assigned to device (\S+)")


class NotAGgufFile(Exception):
    pass


def _validate_gguf(model_path: str) -> None:
    with open(model_path, "rb") as fh:
        if fh.read(len(GGUF_MAGIC)) != GGUF_MAGIC:
            raise NotAGgufFile(f"{model_path} does not start with GGUF magic")


def _scan_offload(log_path: str) -> dict | None:
    """Engine self-report of offloaded layers, when the build prints it.

    At default verbosity b12864 prints neither form; the record is then None
    and VRAM delta + the requested -ngl are the evidence (protocol v3 §15).
    """
    try:
        with open(log_path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return None
    match = _OFFLOAD_RE.search(text)
    if match:
        return {"layers_offloaded": int(match.group(1)),
                "layers_total": int(match.group(2)),
                "source": "engine log"}
    assigned = [m.group(1) for m in _ASSIGNED_CUDA_RE.finditer(text)]
    if assigned:
        cuda = sum(1 for device in assigned if device.upper().startswith("CUDA"))
        return {"layers_offloaded": cuda, "layers_total": len(assigned),
                "source": "engine log (per-layer device assignment)"}
    return None


def _record(seq: int, phase: str, sample: dict) -> dict:
    record = {"seq": seq, "phase": phase}
    record.update(sample)
    return record


def _concurrency_probe(
    base_url: str, prompt: str, max_tokens: int, clients: int, per_client: int
) -> tuple[dict, list[dict]]:
    barrier = threading.Barrier(clients)
    results: list = [[] for _ in range(clients)]
    errors: list = [[] for _ in range(clients)]

    def worker(idx: int) -> None:
        try:
            barrier.wait(timeout=_BARRIER_TIMEOUT_S)
        except Exception as exc:
            # Could not even line up with the other clients: that is data.
            errors[idx].append({
                "ok": False, "error": f"barrier: {type(exc).__name__}: {exc}",
                "wall_s": None, "ttft_s": None, "tokens": 0, "tps": None,
            })
            return
        for _ in range(per_client):
            try:
                sample = chat_stream_once(base_url, prompt, max_tokens)
            except Exception as exc:
                # A request that dies is data, not a crash: record the failure
                # and keep probing — one bad request must not cancel the rest.
                sample = {
                    "ok": False, "error": f"unhandled: {type(exc).__name__}: {exc}",
                    "wall_s": None, "ttft_s": None, "tokens": 0, "tps": None,
                }
            (results[idx] if sample["ok"] else errors[idx]).append(sample)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(clients)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    walls = [s["wall_s"] for group in results for s in group]
    summary = {
        "clients": clients,
        "per_client": per_client,
        "ok": sum(len(g) for g in results),
        "failed": sum(len(g) for g in errors),
        "wall_p50": pct(walls, 50),
        "wall_max": max(walls) if walls else None,
        "errors": [s["error"] for group in errors for s in group][:10],
    }
    records: list = []
    for idx, group in enumerate(results + errors):
        for sample in group:
            record = {"client": idx}
            record.update(sample)
            records.append(record)
    return (summary, records)


def run_model(
    engine_path: str,
    model_path: str,
    out_dir: str,
    prompt: str,
    n_warm: int = 100,
    n_warmup: int = 2,
    max_tokens: int = 64,
    concurrency_probe: bool = False,
    probe_clients: int = 2,
    probe_per_client: int = 8,
    ngl: int | None = None,
) -> dict:
    """Run the full protocol for one model and persist every request.

    `ngl` follows llama-server semantics: 0 keeps every layer on CPU, N > 0
    offloads up to N layers to the GPU and turns on the VRAM canon
    (protocol v3 §15). None reproduces the v2 launch command exactly.
    """
    _validate_gguf(model_path)
    os.makedirs(out_dir, exist_ok=True)
    model_sha, model_size = sha256_file(model_path)
    engine_sha, engine_size = sha256_file(engine_path)
    gpu_mode = ngl is not None and ngl > 0
    env = env_fingerprint(gpu=gpu_env() if gpu_mode else None)
    baseline_mib = query_used_mib() if gpu_mode else None

    tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = os.path.join(out_dir, f"engine-{tag}.log")
    extra_args = ["-ngl", str(ngl)] if ngl is not None else None
    server = LlamaServer(engine_path, model_path, log_path, extra_args=extra_args)
    server.start()

    records: list[dict] = []
    seq = 0
    probe: dict | None = None
    rss: dict | None = None
    vram: dict | None = None
    poller: RssPoller | None = None
    vram_poller: VramPoller | None = None
    try:
        poller = RssPoller(server.pid)
        poller.start()
        if gpu_mode:
            try:
                vram_poller = VramPoller(baseline_mib)
                vram_poller.start()
            except Exception as exc:
                # A dead nvidia-smi sampler costs the VRAM block, never the
                # run: latency data stays valid and the failure is recorded.
                vram_poller = None
                vram = {"canon": "nvidia-smi memory.used",
                        "error": f"{type(exc).__name__}: {exc}"}
        cold = chat_stream_once(server.base_url, prompt, max_tokens)
        records.append(_record(seq, "cold", cold))
        seq += 1
        for _ in range(n_warmup):
            sample = chat_stream_once(server.base_url, prompt, max_tokens)
            records.append(_record(seq, "warmup", sample))
            seq += 1
        for _ in range(n_warm):
            sample = chat_stream_once(server.base_url, prompt, max_tokens)
            records.append(_record(seq, "warm", sample))
            seq += 1
        if concurrency_probe:
            probe, probe_records = _concurrency_probe(
                server.base_url, prompt, max_tokens, probe_clients, probe_per_client
            )
            for sample in probe_records:
                records.append(_record(seq, "probe", sample))
                seq += 1
    finally:
        # Persist samples BEFORE teardown: protocol §1 says every request ever
        # issued is recorded, so a teardown failure must never cost us data.
        # Nested finally: even a failed samples write must not leak the engine.
        try:
            samples_path = os.path.join(out_dir, "samples.jsonl")
            with open(samples_path, "w", encoding="utf-8") as fh:
                for record in records:
                    fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        finally:
            try:
                if poller is not None:
                    rss = poller.stop()
                if vram_poller is not None:
                    vram = vram_poller.stop()
            finally:
                server.stop()

    offload = _scan_offload(log_path) if gpu_mode else None
    summary = {
        "model_file": os.path.basename(model_path),
        "model_sha256": model_sha,
        "model_bytes": model_size,
        "engine_file": os.path.basename(engine_path),
        "engine_sha256": engine_sha,
        "engine_bytes": engine_size,
        "engine_fingerprint": engine_fingerprint(engine_path),
        "launch_cmd": server.launch_cmd,
        "device": {"type": "gpu" if gpu_mode else "cpu", "requested_ngl": ngl},
        "prompt": prompt,
        "max_tokens": max_tokens,
        "temperature": 0,
        "n_warm_requested": n_warm,
        "n_warmup": n_warmup,
        "protocol_version": PROTOCOL_VERSION,
        "prompt_set_version": PROMPT_SET_VERSION,
        "env": env,
        "rss": rss,
        "vram": vram,
        "offload": offload,
        "summary": summarize_run(records),
        "concurrency_probe": probe,
    }
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    return summary
