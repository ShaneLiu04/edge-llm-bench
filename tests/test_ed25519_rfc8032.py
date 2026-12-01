# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Every vector from RFC 8032 section 7.1: key derivation, signing, verify."""
import json
import os

import pytest

from gguf_verify.ed25519 import public_key, sign, verify

HERE = os.path.dirname(__file__)
FIXTURE = os.path.join(HERE, "rfc8032_ed25519.json")


def _vectors():
    with open(FIXTURE, encoding="utf-8") as fh:
        fixture = json.load(fh)
    assert fixture["source_sha256"], "fixture must record its source"
    return fixture["vectors"]


@pytest.mark.parametrize("vector", _vectors(), ids=lambda v: v["name"])
def test_public_key_derivation(vector):
    assert public_key(bytes.fromhex(vector["secret"])) == bytes.fromhex(vector["public"])


@pytest.mark.parametrize("vector", _vectors(), ids=lambda v: v["name"])
def test_sign_matches_rfc(vector):
    signature = sign(bytes.fromhex(vector["secret"]), bytes.fromhex(vector["message_hex"]))
    assert signature == bytes.fromhex(vector["signature"])


@pytest.mark.parametrize("vector", _vectors(), ids=lambda v: v["name"])
def test_verify_accepts(vector):
    assert verify(bytes.fromhex(vector["public"]),
                  bytes.fromhex(vector["message_hex"]),
                  bytes.fromhex(vector["signature"]))


@pytest.mark.parametrize("vector", _vectors(), ids=lambda v: v["name"])
def test_verify_rejects_flipped_message_bit(vector):
    msg = bytearray(bytes.fromhex(vector["message_hex"]))
    if not msg:
        msg = bytearray(b"x")
    msg[0] ^= 1
    assert not verify(bytes.fromhex(vector["public"]), bytes(msg),
                      bytes.fromhex(vector["signature"]))


def test_verify_rejects_tampered_signature():
    vector = _vectors()[1]
    sig = bytearray(bytes.fromhex(vector["signature"]))
    sig[0] ^= 1
    assert not verify(bytes.fromhex(vector["public"]),
                      bytes.fromhex(vector["message_hex"]), bytes(sig))


def test_verify_rejects_wrong_key():
    vector = _vectors()[1]
    other = bytes.fromhex(_vectors()[2]["public"])
    assert not verify(other, bytes.fromhex(vector["message_hex"]),
                      bytes.fromhex(vector["signature"]))


def test_verify_rejects_bad_lengths():
    vector = _vectors()[0]
    pub = bytes.fromhex(vector["public"])
    msg = b""
    sig = bytes.fromhex(vector["signature"])
    assert not verify(pub[:-1], msg, sig)
    assert not verify(pub, msg, sig[:-1])
    assert not verify(pub, msg, sig + b"\x00")
