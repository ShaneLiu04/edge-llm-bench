"""Provenance: every result row must carry the full recipe of its numbers."""
import hashlib
import os
import platform
import sys
from datetime import datetime, timezone

from . import PROTOCOL_VERSION, PROMPT_SET_VERSION, __version__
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
            with open("/proc/cpuinfo", "r", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("model name"):
                        return line.split(":", 1)[1].strip()
        except OSError:
            pass
    return ""


def env_fingerprint() -> dict:
    raw = platform.processor() or ""
    return {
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
