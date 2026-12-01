# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT

import os

from edge_llm_bench import PROMPT_SET_VERSION, PROTOCOL_VERSION
from edge_llm_bench.provenance import (
    env_fingerprint,
    parse_engine_version,
    sha256_file,
)


def test_parse_engine_version_build_and_commit():
    text = ("version: 1.1.0-dev (build 12864, commit 2924a0e26)\n"
            "built with Clang 22.1.8 for Windows x86_64")
    fp = parse_engine_version(text)
    assert fp["build"] == 12864
    assert fp["commit"] == "2924a0e26"
    assert fp["toolchain"] == "Clang 22.1.8 for Windows x86_64"
    assert fp["version_line"].startswith("version: 1.1.0-dev")


def test_parse_engine_version_old_style_is_tolerated():
    fp = parse_engine_version("version: 4000 (abcdef0)\nbuilt with cc")
    assert fp["build"] == 4000
    assert fp["commit"] == "abcdef0"


def test_env_fingerprint_gpu_block_when_gpu_present():
    gpu = {"name": "Quadro RTX 5000", "driver_version": "556.18"}
    env = env_fingerprint(gpu=gpu)
    assert env["gpu"]["name"] == "Quadro RTX 5000"
    assert "gpu" not in env_fingerprint()



def test_sha256_file_known_content(tmp_path):
    target = tmp_path / "blob.bin"
    target.write_bytes(b"abc")
    digest, size = sha256_file(str(target))
    assert digest == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert size == 3


def test_sha256_file_large_content(tmp_path):
    target = tmp_path / "big.bin"
    payload = os.urandom(3 * (1 << 20) + 17)
    target.write_bytes(payload)
    import hashlib
    digest, size = sha256_file(str(target))
    assert digest == hashlib.sha256(payload).hexdigest()
    assert size == len(payload)


def test_env_fingerprint_required_fields():
    env = env_fingerprint()
    required = [
        "os", "machine", "cpu", "cpu_name", "cores_logical", "system_total_bytes",
        "python", "tool_version", "protocol_version", "prompt_set_version",
        "recorded_at_utc",
    ]
    for key in required:
        assert env.get(key), f"missing or empty: {key}"
    assert env["protocol_version"] == PROTOCOL_VERSION
    assert env["prompt_set_version"] == PROMPT_SET_VERSION
    assert env["system_total_bytes"] > 0


def test_cpu_name_is_marketing_string():
    env = env_fingerprint()
    assert "Family" not in env["cpu_name"], (
        "cpu_name must be the human-citable marketing name, not the raw "
        "family/model/stepping string (sixth-critique finding F0)"
    )
