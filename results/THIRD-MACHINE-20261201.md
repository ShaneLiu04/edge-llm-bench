# Third-machine walkthrough — 2026-12-01

A fresh checkout (cloned fresh), driven only by the public
docs (README + REPRODUCE.md), no maintainer knowledge. Purpose: prove the
replication story end to end and extend the matrix with new experiments.

**Honest caveat**: same physical hardware as the development machine — this
validates the pipeline and the reproducibility of verdicts, *not* cross-
device diversity. The device matrix still needs a genuinely different
machine (see ROADMAP).

## 1. Replication of the published verdicts

Same engine binary, same protocol semantics, same parameters
(n=100, warmup 2, max_tokens 64, temp 0, prompt v1, concurrency probe 2×8),
fresh process tree. All 300 requests ok, 0 failures.

| model | wall P50 (this run) | published run-01..03 | verdicts |
|---|---|---|---|
| qwen2.5-0.5b q4_k_m | 832.4 ms | 792.6 / 867.9 / 886.5 ms | inside the floor's envelope |
| qwen2.5-0.5b q8_0 | 832.0 ms | 849.4 / 967.5 / 1101.4 ms | inside (matches the fast tail) |
| smollm2-135m q8_0 | 310.9 ms | ~340–359 ms (control arms) | inside |

The `--compare` adjudication with the published runs pooled in reproduces
every headline verdict: q4-vs-q8 wall delta stays WITHIN NOISE, the RSS
delta resolves (+11.2%), the small-model wall delta resolves (−60%).
**The conclusions do not change with a fresh replicator.**

## 2. Partial-offload sweep (q4, protocol v3, one round per point)

| -ngl | wall P50 | VRAM Δ |
|---|---|---|
| 99 (published) | 3095–3127 ms | 965 MiB |
| 40 | 3055.0 ms | 2058 MiB |
| 20 | 3007.1 ms | 843 MiB |
| 10 | 2093.6 ms | 583 MiB |
| 0 (CPU control) | 827–843 ms | n/a |

No partial-offload sweet spot exists for 0.5B on this stack: every mixed
configuration is 2.5–3.7× slower than pure CPU, monotonically improving as
layers come back to the CPU. Consistent with the launch-bound
interpretation of the GPU penalty. Observation (labeled as such): the
`-ngl 40` VRAM delta (2058 MiB) exceeds the full-offload delta (965 MiB);
one round per point, unexplained — needs replication before interpretation.

## 3. The 1.5B crossover question (single round per arm — provisional)

| arm | wall P50 | tps P50 | host RSS |
|---|---|---|---|
| GPU `-ngl 99` | 16250.6 ms | 3.9 tok/s | 1873 MiB |
| CPU `-ngl 0` (same binary) | 3405.2 ms | 18.7 tok/s | 2325 MiB |

GPU-vs-CPU spread 377% — resolves far beyond any noise floor, but
**provisional** (one round per arm). The crossover the folklore predicts
does not appear at 1.5B on this stack; the GPU penalty *grows* with model
size (0.135B: ~3.3×, 0.5B: 3.6–4.6×, 1.5B: ~4.8×). Data does not
extrapolate beyond this stack (WDDM desktop, Turing, serial 64-token
serving load).

## 4. First results submission

`results/submissions/third-machine-20261201/` — schema
`edge-llm-bench-submission/1`, produced by `--export-submission`, with
embedded gguf-verify pins for all three models and per-model
`samples.jsonl` anchored by SHA-256. The CONTRIBUTING.md flow, executed
by its first user.

## 5. Outsider friction log (all addressed)

- `python -m gguf_verify` failed (`No module named gguf_verify.__main__`)
  → fixed (`gguf_verify/__main__.py`).
- `pin`'s default manifest path (`<file>.pin.json`) is correct but was
  initially misread by this user as `<file>.mf.json`; README now states the
  pip-less invocation explicitly.
- The compare tool has no first-class `-ngl` sweep mode — this sweep used
  the runner once per point. Filed in ROADMAP (`--sweep` mode).
