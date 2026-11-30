"""Sign/verify roundtrip and the tamper matrix: every lie must be caught."""
import json
import os

import pytest

from gguf_verify.ed25519 import public_key
from gguf_verify.hashing import sha256_file
from gguf_verify.manifest import build_manifest, verify_manifest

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
        fh.truncate(len(open(model_file, "rb").read()) - 10)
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
    del manifest["signed_at_utc"]
    ok, checks, _ = verify_manifest(model_file, manifest)
    assert not ok
    assert any("missing: signed_at_utc" in c["message"] for c in checks)


def test_non_gguf_rejected(tmp_path):
    path = tmp_path / "fake.gguf"
    path.write_bytes(b"JUNK" + os.urandom(128))
    with pytest.raises(Exception):
        build_manifest(SEED, str(path))
