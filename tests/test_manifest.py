# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Sign/verify roundtrip and the tamper matrix: every lie must be caught."""
import os

import pytest

from gguf_verify.ed25519 import public_key
from gguf_verify.hashing import NotAGgufFile, sha256_file
from gguf_verify.manifest import build_manifest, build_pin, verify_manifest

SEED = bytes(range(32))
OTHER_SEED = bytes(range(32, 64))


@pytest.fixture()
def model_file(tmp_path):
    path = tmp_path / "tiny.gguf"
    path.write_bytes(b"GGUF" + os.urandom(4096))
    return str(path)


def test_roundtrip(model_file):
    manifest = build_manifest(SEED, model_file)
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert ok, checks
    assert all(c["ok"] for c in checks)


def test_manifest_binds_hash(model_file):
    manifest = build_manifest(SEED, model_file)
    digest, size = sha256_file(model_file)
    assert manifest["sha256"] == digest
    assert manifest["size"] == size
    assert manifest["file"] == os.path.basename(model_file)


def test_public_key_consistency(model_file):
    manifest = build_manifest(SEED, model_file)
    assert manifest["pubkey"] == public_key(SEED).hex()


def test_tampered_content_detected(model_file):
    manifest = build_manifest(SEED, model_file)
    with open(model_file, "r+b") as fh:
        fh.seek(100)
        original = fh.read(1)
        fh.seek(100)
        fh.write(bytes([original[0] ^ 0xFF]))
    ok, checks, details = verify_manifest(model_file, manifest)
    assert not ok
    assert any("sha256 mismatch" in c["message"] for c in checks)
    assert details["actual_sha256"] != manifest["sha256"]


def test_truncated_file_detected(model_file):
    manifest = build_manifest(SEED, model_file)
    with open(model_file, "r+b") as fh:
        fh.truncate(os.path.getsize(model_file) - 10)
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert not ok
    assert any("size mismatch" in c["message"] for c in checks)


def test_renamed_file_detected(model_file):
    manifest = build_manifest(SEED, model_file)
    renamed = model_file + ".renamed"
    os.replace(model_file, renamed)
    ok, checks, _ = verify_manifest(renamed, manifest)
    assert not ok
    assert any("filename mismatch" in c["message"] for c in checks)


def test_manifest_body_tamper_detected(model_file):
    manifest = build_manifest(SEED, model_file)
    manifest["size"] = manifest["size"] + 1
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert not ok


def test_signature_tamper_detected(model_file):
    manifest = build_manifest(SEED, model_file)
    sig = bytearray(bytes.fromhex(manifest["sig"]))
    sig[0] ^= 1
    manifest["sig"] = bytes(sig).hex()
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert not ok
    assert any("signature INVALID" in c["message"] for c in checks)


def test_wrong_key_detected(model_file):
    manifest = build_manifest(SEED, model_file)
    manifest["pubkey"] = public_key(OTHER_SEED).hex()
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert not ok
    assert any("signature INVALID" in c["message"] for c in checks)


def test_missing_field_detected(model_file):
    manifest = build_manifest(SEED, model_file)
    del manifest["recorded_at_utc"]
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert not ok
    assert any("missing: recorded_at_utc" in c["message"] for c in checks)


def test_non_gguf_rejected(tmp_path):
    path = tmp_path / "fake.gguf"
    path.write_bytes(b"JUNK" + os.urandom(128))
    with pytest.raises(NotAGgufFile):
        build_manifest(SEED, str(path))


def test_pin_roundtrip(model_file):
    record = build_pin(model_file)
    assert "pubkey" not in record and "sig" not in record
    ok, checks, _ = verify_manifest(model_file, record)
    assert ok
    messages = " | ".join(c["message"] for c in checks)
    assert "pin (TOFU)" in messages
    assert "NOT a trust anchor" in messages


def test_pin_catches_corruption(model_file):
    record = build_pin(model_file)
    with open(model_file, "r+b") as fh:
        fh.seek(50)
        original = fh.read(1)
        fh.seek(50)
        fh.write(bytes([original[0] ^ 0x55]))
    ok, checks, _ = verify_manifest(model_file, record)
    assert not ok
    assert any("sha256 mismatch" in c["message"] for c in checks)


def test_pin_records_carry_hash_of_content(model_file):
    record = build_pin(model_file)
    digest, size = sha256_file(model_file)
    assert record["sha256"] == digest
    assert record["size"] == size
    assert record["recorded_at_utc"]


def test_partial_signature_fields_rejected(model_file):
    manifest = build_manifest(SEED, model_file)
    del manifest["sig"]
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert not ok
    assert any("missing: sig" in c["message"] for c in checks)


def test_signed_and_pin_records_same_body_hash(model_file):
    signed = build_manifest(SEED, model_file)
    pin = build_pin(model_file)
    assert signed["sha256"] == pin["sha256"]
    assert signed["size"] == pin["size"]


def test_non_string_sha256_field_fails_cleanly(model_file):
    """A malformed record must FAIL with a check line, never crash (M-4)."""
    record = build_pin(model_file)
    record["sha256"] = 12345
    ok, checks, _ = verify_manifest(model_file, record)
    assert not ok
    assert any("must be strings" in c["message"] for c in checks)


def test_non_string_file_field_fails_cleanly(model_file):
    record = build_pin(model_file)
    record["file"] = {"name": "tiny.gguf"}
    ok, checks, _ = verify_manifest(model_file, record)
    assert not ok
    assert any("must be strings" in c["message"] for c in checks)
