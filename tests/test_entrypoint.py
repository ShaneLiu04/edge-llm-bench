# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""The pip-less invocation ``python -m gguf_verify`` must work.

An outsider without ``pip install`` tries ``python -m gguf_verify`` first;
before ``__main__.py`` existed it failed with "No module named
gguf_verify.__main__". Found by a third-machine walkthrough.
"""
import os
import subprocess
import sys

import pytest

from gguf_verify.cli import main


@pytest.fixture()
def model_file(tmp_path):
    path = tmp_path / "tiny.gguf"
    path.write_bytes(b"GGUF" + os.urandom(2048))
    return str(path)


def test_main_module_pin_defaults_to_pin_json(model_file, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rc = main(["pin", "--file", model_file])
    assert rc == 0
    assert os.path.exists(model_file + ".pin.json")


def test_python_dash_m_invocation_prints_usage():
    proc = subprocess.run(
        [sys.executable, "-m", "gguf_verify", "--version"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0
    assert "gguf-verify" in proc.stdout
