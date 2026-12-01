# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""VRAM canon for bench-protocol v3.

Canon: device-level used-memory as reported by nvidia-smi, sampled by a
poller thread. Windows WDDM cannot attribute VRAM per process (nvidia-smi
prints N/A in the process table), so the reported number is the whole
device's `memory.used` with an explicit baseline captured before the engine
starts. `delta_mib = peak_mib - baseline_mib` is the engine-attributable
figure; desktop compositor usage is the baseline, and it is recorded so the
subtraction is auditable rather than hidden.

The sampler is injectable so unit tests never need a GPU.
"""
import platform
import subprocess
import threading
from collections.abc import Callable

_CANON = "nvidia-smi memory.used"
_INTERVAL_S = 0.25

_CREATE_NO_WINDOW = 0x08000000 if platform.system() == "Windows" else 0


def _run_nvsmi(args: list[str], timeout_s: float = 10.0) -> str | None:
    try:
        completed = subprocess.run(
            ["nvidia-smi", *args],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            encoding="utf-8",
            errors="replace",
            creationflags=_CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout


def _parse_int(token: str) -> int | None:
    token = token.strip().rstrip("%").strip()
    try:
        return int(float(token))
    except ValueError:
        return None


def parse_query_used(text: str | None) -> int | None:
    """Parse `--query-gpu=memory.used --format=csv,noheader,nounits` output."""
    if not text:
        return None
    line = text.strip().splitlines()[0].strip() if text.strip() else ""
    if not line or "N/A" in line or "not found" in line:
        return None
    return _parse_int(line.split()[0])


def query_used_mib() -> int | None:
    """One-shot device-level used VRAM in MiB; None when unavailable."""
    return parse_query_used(_run_nvsmi(["--query-gpu=memory.used",
                                        "--format=csv,noheader,nounits"]))


def parse_gpu_query(text: str | None) -> dict | None:
    """Parse a one-row nvidia-smi csv query: name, driver, total, used, util."""
    if not text:
        return None
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) < 2:
        return None
    cells = [c.strip() for c in lines[1].split(",")]
    if len(cells) < 5:
        return None
    name, driver, total, used, util = cells[:5]
    total_mib = _parse_int(total.split()[0])
    used_mib = _parse_int(used.split()[0])
    util_pct = _parse_int(util)
    if name.upper() == "N/A" or total_mib is None:
        return None
    return {
        "name": name,
        "driver_version": driver,
        "memory_total_mib": total_mib,
        "memory_used_mib": used_mib,
        "utilization_pct": util_pct,
    }


def gpu_env() -> dict | None:
    """Full device fingerprint, sampled at env-capture time."""
    return parse_gpu_query(_run_nvsmi([
        "--query-gpu=name,driver_version,memory.total,memory.used,"
        "utilization.gpu",
        "--format=csv",
    ]))


class VramPoller:
    """Samples device-level used VRAM until stopped; keeps the peak.

    Unlike RSS, nvidia-smi offers no process-lifetime peak, so the poller's
    own max is the canon. The baseline is captured before the engine loads
    weights, which is what makes the delta attributable.
    """

    def __init__(self, baseline_mib: int | None,
                 interval_s: float = _INTERVAL_S,
                 query: Callable[[], int | None] | None = None) -> None:
        self._baseline = baseline_mib
        self._interval = interval_s
        self._query = query if query is not None else query_used_mib
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.last_mib: int | None = None
        self.peak_mib: int | None = None
        self.samples = 0

    def _sample(self) -> None:
        value = self._query()
        if value is None:
            return
        self.last_mib = value
        self.samples += 1
        if self.peak_mib is None or value > self.peak_mib:
            self.peak_mib = value

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            self._sample()
            self._stop.wait(self._interval)

    def stop(self) -> dict:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        delta = None
        if self.peak_mib is not None and self._baseline is not None:
            delta = self.peak_mib - self._baseline
        return {
            "canon": _CANON,
            "baseline_mib": self._baseline,
            "peak_mib": self.peak_mib,
            "delta_mib": delta,
            "last_mib": self.last_mib,
            "poll_samples": self.samples,
            "poll_interval_s": self._interval,
            "caveat": ("device-level used VRAM, not per-process: WDDM cannot"
                       " attribute GPU memory per process; delta subtracts the"
                       " pre-engine baseline"),
        }
