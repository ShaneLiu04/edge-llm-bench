# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Provenance: every result row must carry the full recipe of its numbers."""
import hashlib
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone

from . import PROMPT_SET_VERSION, PROTOCOL_VERSION, __version__
from .rss import system_total_bytes


def sha256_file(path: str, chunk_bytes: int = 1 << 20) -> tuple:
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(chunk_bytes)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return (digest.hexdigest(), size)


def _cpu_name_marketing() -> str:
    """The human-citable CPU name, not the raw family/model stepping string."""
    if platform.system() == "Windows":
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            )
            try:
                name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            finally:
                winreg.CloseKey(key)
            if name:
                return str(name).strip()
        except OSError:
            pass
    else:
        try:
            with open("/proc/cpuinfo", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("model name"):
                        return line.split(":", 1)[1].strip()
        except OSError:
            pass
    return ""


def env_fingerprint(gpu: dict | None = None) -> dict:
    raw = platform.processor() or ""
    env: dict = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu": raw or "unknown",
        "cpu_name": _cpu_name_marketing() or raw or "unknown",
        "cores_logical": os.cpu_count(),
        "system_total_bytes": system_total_bytes(),
        "python": sys.version.replace("\n", " "),
        "tool_version": __version__,
        "protocol_version": PROTOCOL_VERSION,
        "prompt_set_version": PROMPT_SET_VERSION,
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    if gpu is not None:
        env["gpu"] = gpu
    return env


_BUILD_RE = re.compile(r"build\s+(\d+)")
_COMMIT_RE = re.compile(r"commit\s+([0-9a-f]{6,40})")
_PAREN_RE = re.compile(r"\(([0-9a-f]{6,40})\)")
_FIRST_INT_RE = re.compile(r"version:\s*\S*?(\d+)")


def parse_engine_version(text: str) -> dict:
    """Parse `llama-server --version` output into a build fingerprint.

    Tolerates both the tagged format (`build 12864, commit 2924a0e26`) and
    the legacy parenthesised commit on builds that lack a build number.
    """
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    version_line = lines[0] if lines else ""
    build_m = _BUILD_RE.search(version_line)
    build = int(build_m.group(1)) if build_m else None
    if build is None:
        legacy = _FIRST_INT_RE.search(version_line)
        build = int(legacy.group(1)) if legacy else None
    commit_m = _COMMIT_RE.search(version_line) or _PAREN_RE.search(version_line)
    commit = commit_m.group(1) if commit_m else None
    toolchain = ""
    for line in lines[1:]:
        if line.lower().startswith("built with"):
            toolchain = line.split("built with", 1)[1].strip()
            break
    return {
        "version_line": version_line,
        "build": build,
        "commit": commit,
        "toolchain": toolchain,
    }


def engine_fingerprint(engine_path: str) -> dict | None:
    """Run the engine's own --version and return its build fingerprint."""
    try:
        completed = subprocess.run(
            [os.path.abspath(engine_path), "--version"],
            capture_output=True,
            text=True,
            timeout=60.0,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = (completed.stdout or "") + (completed.stderr or "")
    if not output.strip():
        return None
    return parse_engine_version(output)
