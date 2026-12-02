# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Resident-memory sampling for bench-protocol.

Canon: process working set. Windows reports WorkingSetSize and its lifetime
peak via GetProcessMemoryInfo; Linux reports VmRSS and VmHWM from
/proc/<pid>/status. The poller samples at a fixed interval and always returns
both the last sample and the OS-reported peak, so a short spike between polls
cannot be silently missed.
"""
import sys
import threading

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _PMC(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    _PSAPI = ctypes.WinDLL("psapi")
    _KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _PROCESS_QUERY_INFORMATION = 0x0400
    _PROCESS_VM_READ = 0x0010

    # Explicit FFI signatures: without argtypes/restype, ctypes marshals
    # Python ints as 32-bit C ints. Windows guarantees handles are 32-bit
    # significant even on 64-bit, so the calls worked — but the declared
    # signatures make the contract explicit instead of incidental.
    _KERNEL32.OpenProcess.argtypes = [
        wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _KERNEL32.OpenProcess.restype = wintypes.HANDLE
    _KERNEL32.CloseHandle.argtypes = [wintypes.HANDLE]
    _KERNEL32.CloseHandle.restype = wintypes.BOOL
    _PSAPI.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    _PSAPI.GetProcessMemoryInfo.restype = wintypes.BOOL

    def _query(pid: int) -> tuple | None:
        handle = _KERNEL32.OpenProcess(
            _PROCESS_QUERY_INFORMATION | _PROCESS_VM_READ, False, pid
        )
        if not handle:
            return None
        try:
            pmc = _PMC()
            pmc.cb = ctypes.sizeof(_PMC)
            if not _PSAPI.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
                return None
            return (pmc.WorkingSetSize, pmc.PeakWorkingSetSize)
        finally:
            _KERNEL32.CloseHandle(handle)

    def system_total_bytes() -> int:
        class _MS(ctypes.Structure):
            _fields_ = [
                ("dwLength", wintypes.DWORD),
                ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        ms = _MS()
        ms.dwLength = ctypes.sizeof(_MS)
        if not _KERNEL32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return 0
        return int(ms.ullTotalPhys)

else:

    def _query(pid: int) -> tuple | None:
        try:
            rss = hwm = None
            with open(f"/proc/{pid}/status", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("VmRSS:"):
                        rss = int(line.split()[1]) * 1024
                    elif line.startswith("VmHWM:"):
                        hwm = int(line.split()[1]) * 1024
            if rss is None or hwm is None:
                return None
            return (rss, hwm)
        except OSError:
            return None

    def system_total_bytes() -> int:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) * 1024
        return 0


RSS_CANON = "working_set" if sys.platform == "win32" else "vm_rss"


class RssPoller:
    """Samples the target process resident memory until stopped."""

    def __init__(self, pid: int, interval_s: float = 0.05):
        self._pid = pid
        self._interval = interval_s
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.last_bytes: int | None = None
        self.samples = 0

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            result = _query(self._pid)
            if result is not None:
                self.last_bytes = result[0]
                self.samples += 1
            self._stop.wait(self._interval)

    def stop(self) -> dict:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        peak = None
        result = _query(self._pid)
        if result is not None:
            self.last_bytes = result[0]
            peak = result[1]
        return {
            "canon": RSS_CANON,
            "last_bytes": self.last_bytes,
            "os_peak_bytes": peak,
            "poll_samples": self.samples,
            "poll_interval_s": self._interval,
        }
