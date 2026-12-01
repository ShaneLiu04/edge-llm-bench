# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Pure-Python Ed25519 (RFC 8032), validated against the RFC's official
test vectors (see tests/rfc8032_ed25519.json and tests/test_ed25519_rfc8032.py).

Security boundary, stated honestly:
- Hashing uses stdlib SHA-512 (C-backed).
- Scalar multiplication is variable-time. Verification input is public data,
  which is the normal setting for variable-time code.
- Signing is NOT hardened against side-channel attacks: do not use this
  implementation to protect high-value key material on shared hardware; use
  an audited implementation for that. It is well-suited for signing model
  manifests on a machine you control.
- Signature malleability is rejected: non-canonical S (S >= L) and
  non-canonical point encodings (y >= p) fail verification.
"""
import hashlib

#: A point in extended twisted Edwards coordinates (X, Y, Z, T).
Point = tuple[int, int, int, int]

P = 2**255 - 19
L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, P - 2, P)) % P
_BX = 15112221349535400772501151409588531511454012693041857206046113283949847762202
_BY = 46316835694926478169428394003475163141307993866256225615783033603165251855960
B = (_BX, _BY, 1, (_BX * _BY) % P)
_IDENTITY = (0, 1, 1, 0)


def _add(p: Point, q: Point) -> Point:
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = ((y1 - x1) * (y2 - x2)) % P
    b = ((y1 + x1) * (y2 + x2)) % P
    c = (2 * t1 * t2 * _D) % P
    d = (2 * z1 * z2) % P
    e = b - a
    f = d - c
    g = d + c
    h = b + a
    return ((e * f) % P, (g * h) % P, (f * g) % P, (e * h) % P)


def _scalarmult(s: int, point: Point) -> Point:
    result = _IDENTITY
    while s > 0:
        if s & 1:
            result = _add(result, point)
        point = _add(point, point)
        s >>= 1
    return result


def _compress(point: Point) -> bytes:
    x, y, z, _ = point
    zinv = pow(z, P - 2, P)
    x = (x * zinv) % P
    y = (y * zinv) % P
    return int(y | ((x & 1) << 255)).to_bytes(32, "little")


def _decompress(data: bytes) -> Point | None:
    if len(data) != 32:
        return None
    value = int.from_bytes(data, "little")
    y = value & ((1 << 255) - 1)
    if y >= P:
        return None
    sign = value >> 255
    u = (y * y - 1) % P
    v = (_D * y * y + 1) % P
    x = (u * pow(v, 3, P) * pow(u * pow(v, 7, P), (P - 5) // 8, P)) % P
    if (v * x * x - u) % P == 0:
        pass
    elif (v * x * x + u) % P == 0:
        x = (x * pow(2, (P - 1) // 4, P)) % P
    else:
        return None
    if x == 0 and sign == 1:
        return None
    if (x & 1) != sign:
        x = P - x
    return (x, y, 1, (x * y) % P)


def _expanded_secret(seed: bytes) -> tuple[int, bytes]:
    if len(seed) != 32:
        raise ValueError("seed must be exactly 32 bytes")
    digest = hashlib.sha512(seed).digest()
    a = bytearray(digest[:32])
    a[0] &= 248
    a[31] &= 127
    a[31] |= 64
    return int.from_bytes(a, "little"), digest[32:]


def public_key(seed: bytes) -> bytes:
    scalar, _ = _expanded_secret(seed)
    return _compress(_scalarmult(scalar, B))


def sign(seed: bytes, message: bytes) -> bytes:
    scalar, prefix = _expanded_secret(seed)
    enc_a = _compress(_scalarmult(scalar, B))
    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % L
    enc_r = _compress(_scalarmult(r, B))
    k = int.from_bytes(hashlib.sha512(enc_r + enc_a + message).digest(), "little") % L
    s = (r + k * scalar) % L
    return enc_r + s.to_bytes(32, "little")


def verify(public: bytes, message: bytes, signature: bytes) -> bool:
    if len(public) != 32 or len(signature) != 64:
        return False
    r_point = _decompress(signature[:32])
    a_point = _decompress(public)
    if r_point is None or a_point is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= L:
        return False
    k = int.from_bytes(
        hashlib.sha512(signature[:32] + public + message).digest(), "little"
    ) % L
    left = _scalarmult(s, B)
    right = _add(_scalarmult(k, a_point), r_point)
    return (
        (left[0] * right[2] - right[0] * left[2]) % P == 0
        and (left[1] * right[2] - right[1] * left[2]) % P == 0
    )
