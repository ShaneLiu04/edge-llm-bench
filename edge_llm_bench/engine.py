# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""llama-server sidecar lifecycle: spawn, readiness, teardown, log capture."""
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class LlamaServer:
    """Manages one llama-server process serving exactly one model file."""

    def __init__(
        self,
        engine_path: str,
        model_path: str,
        log_path: str,
        port: int | None = None,
        extra_args: list[str] | None = None,
    ):
        self.engine_path = os.path.abspath(engine_path)
        self.model_path = os.path.abspath(model_path)
        self.log_path = os.path.abspath(log_path)
        self.port = port if port is not None else free_port()
        self.extra_args = list(extra_args or [])
        self.proc: subprocess.Popen | None = None
        self.launch_cmd: list[str] = []

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    @property
    def pid(self) -> int:
        if self.proc is None:
            raise RuntimeError("engine not started")
        return self.proc.pid

    def start(self, timeout_s: float = 300.0) -> None:
        self.launch_cmd = [
            self.engine_path,
            "-m", self.model_path,
            "--host", "127.0.0.1",
            "--port", str(self.port),
        ] + self.extra_args
        # The handle is intentionally not a with-block: it is handed to Popen
        # and closed by the parent immediately after (child keeps its copy).
        log_fh = open(self.log_path, "wb")  # noqa: SIM115
        try:
            self.proc = subprocess.Popen(
                self.launch_cmd,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
            )
        finally:
            # The child keeps its inherited handle; the parent copy must not leak.
            log_fh.close()
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(
                    f"engine exited rc={self.proc.returncode} during startup; see {self.log_path}"
                )
            try:
                with urllib.request.urlopen(self.base_url + "/health", timeout=2.0) as resp:
                    if resp.status == 200:
                        return
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(0.2)
        self.stop()
        raise TimeoutError(f"engine not healthy after {timeout_s}s; see {self.log_path}")

    def stop(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=10.0)
        self.proc = None

    def __enter__(self) -> "LlamaServer":
        self.start()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.stop()
