# Signed model manifests

Every `.gguf` model file behind this project's published numbers is signed
by the project's Ed25519 key (RFC 8032). A manifest binds the exact bytes
of a model — size and SHA-256 — to the signing key, so a third party can
check two independent things at once:

1. **integrity** — the file they downloaded is byte-for-byte the file we
   benchmarked (SHA-256 in the manifest), and
2. **identity** — it really was released by this project's key
   (Ed25519 signature over the manifest body), not merely recorded by
   whoever handed them the file.

## Publisher public key

```
1306e4649359435844cfc41e2ddb02676e3cddadb2d55f84de538b410885a4d0
```

(hex, 32 bytes). The private key never enters this repository. Trust in
this key is established the usual way: it is committed in the same history
as the benchmark results, and any future key rotation must be a explicit,
documented commit.

## Verifying a model against these manifests

With the in-repo `gguf-verify` package (`docs/GGUF-VERIFY.md`) — either
on your PATH after `pip install -e .`, or as `python -m gguf_verify`
from the repo root:

```bash
python -m gguf_verify verify \
  --file qwen2.5-0.5b-instruct-q4_k_m.gguf \
  --manifest manifests/qwen2.5-0.5b-instruct-q4_k_m.gguf.manifest.json
```

Exit code `0` / `VERIFIED` means: right file name, right size, GGUF magic
intact, SHA-256 matches, and the Ed25519 signature is valid for the key
above. Anything else — do not run the file.

## Relation to results submissions

`--export-submission` embeds these signed manifests into every results
submission under `gguf_verify`, so a submission carries not just *a* hash
but the project's attestation of the model. Maintainer-side intake
(`--verify-submission`) checks the embedded record agrees with the
submission's own model hash; full signature validation remains
gguf-verify's job, and these files are the canonical source.
