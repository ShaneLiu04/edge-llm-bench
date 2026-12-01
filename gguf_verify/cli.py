# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Command line: keygen / sign / verify."""
import argparse
import json
import os
import sys

from . import __version__
from .ed25519 import public_key
from .hashing import NotAGgufFile
from .manifest import build_manifest, build_pin, verify_manifest

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ERROR = 2


def _load_key(path: str) -> bytes:
    with open(path, encoding="utf-8") as fh:
        key = json.load(fh)
    seed = bytes.fromhex(key["seed"])
    if len(seed) != 32:
        raise ValueError("key seed must be 32 bytes")
    return seed


def _write_json_private(path: str, payload: dict) -> None:
    """Write JSON with owner-only permissions (0600 on POSIX) — for key files."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")


def cmd_keygen(args: argparse.Namespace) -> int:
    seed = os.urandom(32)
    payload = {
        "seed": seed.hex(),
        "pubkey": public_key(seed).hex(),
        "warning": "private key material - do not commit, do not share",
    }
    _write_json_private(args.out, payload)
    print(f"key written: {args.out}")
    print(f"pubkey: {payload['pubkey']}")
    return EXIT_OK


def cmd_pin(args: argparse.Namespace) -> int:
    try:
        record = build_pin(args.file)
    except NotAGgufFile as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    out_path = args.out or (args.file + ".pin.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    print(f"pinned: {args.file}")
    print(f"  sha256: {record['sha256']}")
    print(f"  record: {out_path}")
    print("  note: a pin is integrity against corruption/drift, NOT a trust anchor;")
    print("        sign the file if consumers must verify publisher identity")
    return EXIT_OK


def cmd_sign(args: argparse.Namespace) -> int:
    try:
        seed = _load_key(args.key)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: cannot load key: {exc}", file=sys.stderr)
        return EXIT_ERROR
    try:
        manifest = build_manifest(seed, args.file)
    except NotAGgufFile as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    out_path = args.out or (args.file + ".mf.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    print(f"signed: {args.file}")
    print(f"  sha256: {manifest['sha256']}")
    print(f"  manifest: {out_path}")
    print(f"  pubkey: {manifest['pubkey']}")
    return EXIT_OK


def cmd_verify(args: argparse.Namespace) -> int:
    try:
        with open(args.manifest, encoding="utf-8") as fh:
            manifest = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot load manifest: {exc}", file=sys.stderr)
        return EXIT_ERROR
    ok, checks, _ = verify_manifest(args.file, manifest)
    for check in checks:
        mark = "ok " if check["ok"] else "FAIL"
        print(f"[{mark}] {check['message']}")
    if ok:
        print("VERIFIED")
        return EXIT_OK
    print("FAILED")
    return EXIT_FAILED


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gguf-verify",
        description="Sign and verify GGUF model files with Ed25519 manifests (RFC 8032).",
    )
    parser.add_argument("--version", action="version", version=f"gguf-verify {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_keygen = sub.add_parser("keygen", help="generate a new key pair")
    p_keygen.add_argument("--out", default="gguf-verify-key.json")
    p_keygen.set_defaults(func=cmd_keygen)

    p_pin = sub.add_parser("pin", help="record a file's hash (TOFU) without a signature")
    p_pin.add_argument("--file", required=True)
    p_pin.add_argument("--out", default=None)
    p_pin.set_defaults(func=cmd_pin)

    p_sign = sub.add_parser("sign", help="hash a GGUF file and write a signed manifest")
    p_sign.add_argument("--key", required=True)
    p_sign.add_argument("--file", required=True)
    p_sign.add_argument("--out", default=None)
    p_sign.set_defaults(func=cmd_sign)

    p_verify = sub.add_parser("verify", help="verify a GGUF file against a manifest")
    p_verify.add_argument("--file", required=True)
    p_verify.add_argument("--manifest", required=True)
    p_verify.set_defaults(func=cmd_verify)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
