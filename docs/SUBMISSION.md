# The results submission format (schema `edge-llm-bench-submission/1`)

This is the field reference for the JSON a contributor files and a
maintainer adjudicates. You should not need to read the source code to
submit correctly; if you do, that is a documentation bug.

A submission is **self-certifying**: every number that can be re-derived
from raw samples carries the SHA-256 anchor of those samples, so
maintainer-side intake (`--verify-submission`) recomputes rather than
trusts. Fields intake cannot re-derive are labeled provenance below —
they are recorded, never adjudicated.

## Top level

| field | meaning | how intake treats it |
|---|---|---|
| `schema` | `"edge-llm-bench-submission/1"` | must match exactly; unknown schema → cannot adjudicate |
| `protocol_version` | measurement protocol (see docs/PROTOCOL.md) | must be single-valued across the run; informational |
| `prompt_set_version` | prompt set identity | informational |
| `generated_at_utc` | export timestamp | informational |
| `run_root` | directory name the export came from | cited in the results matrix |
| `env` | device fingerprint (CPU, cores, OS, Python, tool version) | provenance, taken on record |
| `models` | map of model directory name → entry | adjudicated per model |
| `gguf_verify` | optional: model name → embedded gguf-verify manifest | record consistency check only |

## Per-model entry (`models.<name>`)

| field | meaning | how intake treats it |
|---|---|---|
| `model_file` / `model_sha256` / `model_bytes` | exact model identity | sha256 re-checked when `--model-dir` is given |
| `engine_file` / `engine_sha256` / `engine_fingerprint` | engine identity | provenance |
| `params.max_tokens` / `temperature` / `n_warmup` / `ngl` | launch parameters | provenance |
| `params.n` | warm samples requested | re-derived: must equal the warm record count in samples.jsonl |
| `params.prompt_sha256` | SHA-256 of the exact prompt | provenance (prompt text is hashed, never embedded) |
| `failures` | warm-phase failures | re-derived: must equal the failed count in samples.jsonl |
| `results.wall` / `ttft` / `tps` | percentile blocks: `metric`, `n`, `p50`, `p95`, `p99`, `min`, `max` | **re-derived from raw samples with the same stats code path; any drift fails adjudication** |
| `results.rss` / `vram` / `cold` / `concurrency_probe` | memory / cold-start / concurrency observations | provenance |
| `device` | `{"type": "cpu"|"gpu", "requested_ngl": ...}` | provenance; drives the matrix column label |
| `samples_sha256` | SHA-256 of the raw `samples.jsonl` | **checked byte-for-byte before anything else** |

## The samples anchor contract

Raw samples are never embedded in the submission — they are attached
alongside it (`<submission-dir>/samples/<model>/samples.jsonl`) and
anchored by `samples_sha256`. Intake order is deliberate: if the anchor
check fails, percentile re-derivation is skipped, because re-deriving
from possibly-swapped samples would produce a misleading "ok".

## Embedded gguf-verify records

With `--submission-manifest MODEL=PATH`, the manifest is embedded
verbatim under `gguf_verify.<MODEL>`. Both record kinds are accepted:
a pin (TOFU integrity) or a signed manifest (integrity + publisher
identity; see `manifests/README.md` for the project key). Intake checks
the record's `file` and `sha256` agree with the submission entry; full
signature validation is gguf-verify's job.

## Schema evolution rule

The schema string is `edge-llm-bench-submission/<major>`. Receivers
accept a known major exactly and reject anything else with exit code 2
(cannot adjudicate) — never guess at a newer format. Any incompatible
field change bumps the major and ships with a converter for old
submissions; old data is never rewritten in place (same rule as
PROTOCOL.md §13).
