# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Model identity records: pin (TOFU) or signed manifest.

Two record types share one body schema:

- **pin** (trust on first use): hash the file when you first download it,
  verify on every later use. Protects against silent corruption and mirror
  drift. Anyone who can rewrite the pin file can re-pin a tampered model,
  so a pin is an integrity record, not a trust anchor.
- **signed manifest**: the same body plus an Ed25519 signature. Consumers
  holding the public key can verify both integrity AND publisher identity
  without sharing any secret.

Verifying means checking, in order: record shape, GGUF magic, filename,
size, content hash, and (signed records only) the signature. Every check
produces an honest line of output; any failure aborts with a specific
reason.
"""
import json
import os
from datetime import datetime, timezone

from . import __version__
from .ed25519 import public_key, sign, verify
from .hashing import NotAGgufFile, sha256_file, validate_gguf

BODY_FIELDS = ("file", "recorded_at_utc", "sha256", "size", "tool")


def canonical_body_bytes(manifest: dict) -> bytes:
    body = {field: manifest[field] for field in sorted(BODY_FIELDS)}
    return json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def build_pin(file_path: str) -> dict:
    """Hash the file and return an unsigned pin record (TOFU)."""
    validate_gguf(file_path)
    digest, size = sha256_file(file_path)
    return {
        "file": os.path.basename(file_path),
        "size": size,
        "sha256": digest,
        "tool": f"gguf-verify {__version__}",
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def build_manifest(key_seed: bytes, file_path: str) -> dict:
    """Hash the file and return a signed manifest."""
    manifest = build_pin(file_path)
    manifest["pubkey"] = public_key(key_seed).hex()
    manifest["sig"] = sign(key_seed, canonical_body_bytes(manifest)).hex()
    return manifest


def _fail(checks: list, ok: bool, message: str) -> bool:
    checks.append({"ok": ok, "message": message})
    return ok


def verify_manifest(file_path: str, manifest: dict) -> tuple[bool, list, dict]:
    """Verify a file against a pin or signed manifest. Returns (ok, checks, details)."""
    checks: list = []
    details: dict = {}

    def require(condition: object, ok_message: str, fail_message: str) -> bool:
        return _fail(checks, bool(condition), ok_message if condition else fail_message)

    if not require(isinstance(manifest, dict),
                   "record is a JSON object",
                   "record is not a JSON object"):
        return False, checks, details
    signed = "pubkey" in manifest or "sig" in manifest
    if signed:
        missing = [field for field in BODY_FIELDS + ("pubkey", "sig") if field not in manifest]
    else:
        missing = [field for field in BODY_FIELDS if field not in manifest]
    if not require(not missing,
                   "all record fields present",
                   "record field missing: " + ", ".join(missing)):
        return False, checks, details
    if not require(isinstance(manifest["file"], str) and isinstance(manifest["sha256"], str),
                   "file/sha256 fields are strings",
                   "record field type invalid: 'file' and 'sha256' must be strings"):
        return False, checks, details
    mode = "signed manifest" if signed else "pin (TOFU)"
    require(True, f"record type: {mode}", "")

    if signed:
        try:
            pubkey = bytes.fromhex(manifest["pubkey"])
            signature = bytes.fromhex(manifest["sig"])
        except ValueError:
            require(False, "", "pubkey/sig are not valid hex")
            return False, checks, details
        if not require(len(pubkey) == 32,
                       "pubkey is 32 bytes",
                       f"pubkey must be 32 bytes, got {len(pubkey)}"):
            return False, checks, details
        if not require(len(signature) == 64,
                       "signature is 64 bytes",
                       f"signature must be 64 bytes, got {len(signature)}"):
            return False, checks, details
    if not require(isinstance(manifest["size"], int) and manifest["size"] >= 0,
                   "size field is a non-negative integer",
                   "size field is not a non-negative integer"):
        return False, checks, details

    if not os.path.exists(file_path):
        require(False, "", f"file not found: {file_path}")
        return False, checks, details
    require(True, f"file exists: {file_path}", "")

    actual_name = os.path.basename(file_path)
    if not require(actual_name == manifest["file"],
                   f"filename matches record: '{actual_name}'",
                   f"filename mismatch: record is for '{manifest['file']}', "
                   f"file is '{actual_name}'"):
        return False, checks, details

    try:
        validate_gguf(file_path)
        require(True, "GGUF magic ok", "")
    except (NotAGgufFile, OSError) as exc:
        require(False, "", str(exc))
        return False, checks, details

    digest, size = sha256_file(file_path)
    details["actual_sha256"] = digest
    details["actual_size"] = size
    if not require(size == manifest["size"],
                   f"size matches record: {size}",
                   f"size mismatch: record says {manifest['size']}, file is {size}"):
        return False, checks, details
    if not require(digest == manifest["sha256"],
                   f"sha256 matches record: {digest}",
                   f"sha256 mismatch: record says {manifest['sha256'][:16]}..., "
                   f"file is {digest[:16]}..."):
        return False, checks, details

    if not signed:
        require(True,
                "pin mode: integrity against corruption/drift verified; a pin is NOT "
                "a trust anchor - anyone who can rewrite this record can re-pin a "
                "tampered file",
                "")
        return True, checks, details

    if not require(verify(pubkey, canonical_body_bytes(manifest), signature),
                   "Ed25519 signature valid",
                   "Ed25519 signature INVALID (record body altered or wrong key)"):
        return False, checks, details
    return True, checks, details
