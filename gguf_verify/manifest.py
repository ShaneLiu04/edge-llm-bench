"""Signed model manifests: bind a model file's identity to a key pair.

A manifest is a JSON document. The body fields (file, size, sha256, tool,
signed_at_utc) are canonicalized (sorted keys, compact separators, UTF-8)
and signed with Ed25519; the signature and public key are attached. Verifying
means checking, in order: manifest shape, GGUF magic, filename, size, content
hash, signature. Every check produces an honest line of output; any failure
aborts with a specific reason.
"""
import json
import os
from datetime import datetime, timezone

from . import __version__
from .ed25519 import public_key, sign, verify
from .hashing import sha256_file, validate_gguf

BODY_FIELDS = ("file", "sha256", "signed_at_utc", "size", "tool")


def canonical_body_bytes(manifest):
    body = {field: manifest[field] for field in sorted(BODY_FIELDS)}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def build_manifest(key_seed, file_path):
    """Hash the file and return a signed manifest dict."""
    validate_gguf(file_path)
    digest, size = sha256_file(file_path)
    manifest = {
        "file": os.path.basename(file_path),
        "size": size,
        "sha256": digest,
        "tool": f"gguf-verify {__version__}",
        "signed_at_utc": datetime.now(timezone.utc).isoformat(),
        "pubkey": public_key(key_seed).hex(),
        "sig": None,
    }
    manifest["sig"] = sign(key_seed, canonical_body_bytes(manifest)).hex()
    return manifest


def _fail(checks, ok, message):
    checks.append({"ok": ok, "message": message})
    return ok


def verify_manifest(file_path, manifest):
    """Verify a file against a manifest. Returns (ok, checks, details)."""
    checks = []
    details = {}

    def require(condition, ok_message, fail_message):
        return _fail(checks, bool(condition), ok_message if condition else fail_message)

    if not require(isinstance(manifest, dict),
                   "manifest is a JSON object",
                   "manifest is not a JSON object"):
        return False, checks, details
    missing = [field for field in BODY_FIELDS + ("pubkey", "sig") if field not in manifest]
    if not require(not missing,
                   "all manifest fields present",
                   "manifest field missing: " + ", ".join(missing)):
        return False, checks, details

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
                   f"filename matches manifest: '{actual_name}'",
                   f"filename mismatch: manifest is for '{manifest['file']}', file is '{actual_name}'"):
        return False, checks, details

    try:
        validate_gguf(file_path)
        require(True, "GGUF magic ok", "")
    except Exception as exc:
        require(False, "", str(exc))
        return False, checks, details

    digest, size = sha256_file(file_path)
    details["actual_sha256"] = digest
    details["actual_size"] = size
    if not require(size == manifest["size"],
                   f"size matches manifest: {size}",
                   f"size mismatch: manifest says {manifest['size']}, file is {size}"):
        return False, checks, details
    if not require(digest == manifest["sha256"],
                   f"sha256 matches: {digest}",
                   f"sha256 mismatch: manifest says {manifest['sha256'][:16]}..., file is {digest[:16]}..."):
        return False, checks, details

    if not require(verify(pubkey, canonical_body_bytes(manifest), signature),
                   "Ed25519 signature valid",
                   "Ed25519 signature INVALID (manifest body altered or wrong key)"):
        return False, checks, details
    return True, checks, details
