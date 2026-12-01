# gguf-verify

Pin and verify GGUF model files — **catch silent corruption before it
catches you.**

> This is the model-identity half of edge-llm-bench, living in the same
> repository (package `gguf_verify/`). It was born as a separate project;
> it merged in so that instrument and trust layer share one history, one
> test suite, and one story. Its zero-dependency, small-audit-surface
> properties are unchanged by the merge.

Model files are downloaded over HTTPS from random mirrors, moved across
disks, and loaded without any integrity story. When they corrupt — and they
do; this tool exists because a llama-server in our lab died with
`0xC000001D` on content-corrupted weights that "looked fine" — the failure
surfaces as garbage output or a crash far from the cause.

Two record types, one body schema, one `verify` command:

Installed via `pip` the command is `gguf-verify`; without installing, the
same CLI runs as `python -m gguf_verify` (run it from the repo root).

## 1. Pin (trust on first use) — for your own model hoard

The 90% case. Record the hash when you first download a file; verify on
every later use. Catches disk corruption, bad copies, and mirror drift —
no keys, no ceremony:

```bash
gguf-verify pin --file model.gguf
gguf-verify verify --file model.gguf --manifest model.gguf.pin.json
echo $?
```

A pin is **integrity, not a trust anchor**: anyone who can rewrite the pin
file can re-pin a tampered model. `verify` says so in its own output — the
tool refuses to oversell what it checked.

## 2. Sign — for distributing models to others

An HMAC only proves integrity to someone holding the same secret. An
Ed25519 signature proves integrity **and publisher identity to anyone**
holding the public key — consumers never trust the mirror in the middle:

```bash
gguf-verify keygen --out my-key.json
gguf-verify sign --key my-key.json --file model.gguf
gguf-verify verify --file model.gguf --manifest model.gguf.mf.json
```

The key file is written with owner-only permissions (`0600` on POSIX) and
carries a do-not-commit warning inside — it is private key material.

## 3. Verify a HuggingFace download — download and verify are one step

Large-model downloads fail in ways that look like success: proxies
truncate a transfer at a round number of megabytes, a mirror silently
serves a different quant, a resume stitches two different file versions
together. This is not a theoretical risk — the benchmark data in the
sibling project exists because a resumed download once produced a
byte-truncated file that still opened fine. Treat "it downloaded" and
"it is the right file" as two different claims:

```bash
# 1. download (any way you like — curl, hf CLI, browser)
curl -L -o model.gguf \
  https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf

# 2. pin the file the moment it lands (trust on first use)
gguf-verify pin --file model.gguf

# 3. gate every later use on the pin — exit code does the deciding
gguf-verify verify --file model.gguf --manifest model.gguf.pin.json \
  || { echo "model failed verification - not the file you pinned"; exit 1; }
```

Step 3 is the whole point: pin once at download time, then let the exit
code stop a launch script, a cron job, or a benchmark run before a
corrupted model produces numbers you will later have to retract.

If the publisher signs their models (as `edge-llm-bench` does for every
model behind its published numbers), you get the stronger property for
free — you do not have to trust your own first download either:

```bash
git clone https://github.com/ShaneLiu04/edge-llm-bench
gguf-verify verify --file model.gguf \
  --manifest edge-llm-bench/manifests/model.gguf.manifest.json
```

`VERIFIED` now means: right bytes, and the project's Ed25519 key says
these are the bytes it benchmarked. A tampered mirror, a corrupted
cache, or a swapped file all fail here — before they can poison
anything downstream.

## What verify actually checks

In order, each with an honest `ok`/`FAIL` line: record shape and field
types (a malformed record FAILs cleanly instead of crashing), record type
(pin vs signed), GGUF magic, filename, exact size, streaming SHA-256 of the
full content, and for signed records the Ed25519 signature over the
canonical record body. Exit codes are machine-usable: `0` verified, `1`
verification failed, `2` operational error — wire it into a download script
or a pre-launch gate.

One flipped byte anywhere in a 138 MB file:

```text
[FAIL] sha256 mismatch: record says 4090835042df8452..., file is 7f7687c04c0eb614...
FAILED
```

## Why not just X

- **HuggingFace already publishes file SHA-256s.** True — and they cover the
  download moment from HF's own servers. They do not follow the file
  afterwards: mirrors (`hf-mirror`, USB sticks, rsync chains), local copies,
  and months of disk time have no story. Pin when you download, verify
  forever after.
- **cosign / sigstore.** The industry standard for general artifact
  signing, and a fine choice for pipeline-grade infra. `gguf-verify` is the
  zero-dependency, offline, GGUF-aware option: it also checks the GGUF
  magic and exact size, explains every check in plain text, and installs
  with `pip` and nothing else. Use cosign when you have a registry; use
  this when you have a folder of models.

## Implementation and its honest boundaries

- Ed25519 is implemented in pure Python directly from RFC 8032 and validated
  against the RFC's official test vectors (all 5, including the 1023-byte
  message) — see `tests/rfc8032_ed25519.json`, generated from the RFC source
  by `scripts/extract_rfc8032.py` with the source file's SHA-256 recorded
  inside. During development the vectors caught a real sign-recovery bug
  that produced "3 of 5 vectors passing" — exactly the failure mode
  self-chosen test data cannot catch. Non-canonical encodings (`S >= L`,
  `y >= p`) are rejected, so signatures are not malleable.
- Hashing uses stdlib SHA-256/SHA-512 (C-backed), streaming at 1 MiB chunks.
- **Verification input is public data — variable-time code is fine there.**
- **Signing is not hardened against side-channel attacks** (variable-time
  scalar multiplication). Sign on a machine you control; for high-value key
  material on shared hardware, use an audited implementation. This is a
  reference-quality tool, not a HSM.
- Pin records protect against corruption and drift by construction; against
  a targeted attacker with write access to the record file they protect
  against nothing, and the tool says so.
- Zero third-party dependencies. Python ≥ 3.10.

## Using with edge-llm-bench

The bench half of this repository records each benchmarked model's
SHA-256 in its results as provenance. Pin or sign that same file with
`gguf-verify` and the two halves cross-check: the hash in the bench
report must equal the hash in the record, binding your published
numbers to a verified model identity. The project's own models carry
signed manifests in `manifests/` (see `manifests/README.md`).

## Development

```bash
pip install -e . pytest ruff mypy
ruff check . && mypy && pytest -q
```

(`pytest`/`ruff`/`mypy` are dev-only tools — the runtime package stays
zero-dependency.)

The gguf-verify suite: RFC 8032 vectors (derive/sign/verify plus tamper
rejection) and the record tamper matrix — altered content, truncation,
renaming, record body edits, signature edits, wrong keys, missing
fields, malformed field types, and pin-mode roundtrips must all behave
exactly as claimed.

## License

MIT — see [LICENSE](../LICENSE).
