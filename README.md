# gguf-verify

Sign and verify GGUF model files with Ed25519 manifests — **catch silent
corruption before it catches you.**

Model files are downloaded over HTTPS from random mirrors, moved across
disks, and loaded without any integrity story. When they corrupt — and they
do; this tool exists because a llama-server binary in our lab died with
`0xC000001D` on content-corrupted weights that "looked fine" — the failure
surfaces as garbage output or a crash far from the cause. `gguf-verify` makes
the integrity check a one-command habit:

```bash
gguf-verify keygen --out my-key.json
gguf-verify sign --key my-key.json --file model.gguf
gguf-verify verify --file model.gguf --manifest model.gguf.mf.json
echo $?
```

`verify` checks, in order, and says exactly what it found: manifest shape,
GGUF magic, filename, exact size, streaming SHA-256 of the full content, and
the Ed25519 signature over the canonical manifest body. Exit codes are
machine-usable: `0` verified, `1` verification failed, `2` operational error
— wire it into a download script or a pre-launch gate.

```text
[ok ] filename matches manifest: 'smollm2-135m-instruct-q8_0.gguf'
[ok ] size matches manifest: 144811968
[ok ] sha256 matches: 4090835042df84521a...
[ok ] Ed25519 signature valid
VERIFIED
```

One flipped byte anywhere in the file:

```text
[FAIL] sha256 mismatch: manifest says 4090835042df8452..., file is 7f7687c04c0eb614...
FAILED
```

## Why Ed25519 and not a keyed hash

An HMAC proves the file is intact *only to someone who holds the same
secret*. A signature proves it **to anyone** holding the public key: model
publishers can sign once on their machine, and every downstream consumer
verifies without ever trusting the mirror in the middle. Keys are 32-byte
seeds; manifests are small JSON files you commit next to your model (never
the key).

## Implementation and its honest boundaries

- Ed25519 is implemented in pure Python directly from RFC 8032 and validated
  against the RFC's official test vectors (all 5, including the 1023-byte
  message) — see `tests/rfc8032_ed25519.json`, generated from the RFC source
  by `scripts/extract_rfc8032.py` with the source file's SHA-256 recorded
  inside. Non-canonical encodings (`S >= L`, `y >= p`) are rejected, so
  signatures are not malleable.
- Hashing uses stdlib SHA-256/SHA-512 (C-backed), streaming at 1 MiB chunks.
- **Verification input is public data — variable-time code is fine there.**
- **Signing is not hardened against side-channel attacks** (variable-time
  scalar multiplication). Sign on a machine you control; for high-value key
  material on shared hardware, use an audited implementation. This is a
  reference-quality tool, not a HSM.
- Zero third-party dependencies. Python ≥ 3.9.

## Using with edge-llm-bench

[edge-llm-bench](../edge-llm-bench) records each benchmarked model's SHA-256
in its results as provenance. Sign that same file with `gguf-verify` and the
two tools cross-check: the hash in the bench report must equal the hash in
the signed manifest, binding your published numbers to a verified model
identity.

## Development

```bash
pip install -e . pytest
pytest -q
```

34 checks: RFC 8032 vectors (derive/sign/verify plus tamper rejection) and a
manifest tamper matrix — altered content, truncation, renaming, manifest body
edits, signature edits, wrong keys, and missing fields must all be caught.

## License

MIT — see [LICENSE](LICENSE).
