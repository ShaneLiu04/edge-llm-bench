<p><img src="assets/cover.png" alt="edge-llm-bench — reproducible, honest benchmarks for small LLMs; every number carries its provenance"></p>

# edge-llm-bench

Reproducible, honest benchmarks for small LLMs on real hardware — **every
number carries its provenance.**

Everyone asks "how fast is this 0.5B model on a CPU, really?" The answers
floating around are anecdotal, cherry-picked, and irreproducible: different
prompts, different token counts, engine-reported timings that hide overhead,
means that hide tails. This tool exists to make one honest answer cheap:

- **wall-clock only** — never engine-reported timings;
- **cold and warm strictly separated** — cold start is physics, not a surprise;
- **P50/P95/P99, never the mean** — latency is multimodal; means hide the
  tails that matter. And percentiles come with sample-size honesty: a
  labeled P99 needs n ≥ 100, a labeled P95 needs n ≥ 20 — below that the
  nearest-rank index is the maximum, and the report says so instead of
  dressing a max up as a tail quantile;
- **resident memory canon** — OS-reported process working-set peak, so a
  469 MiB weight file that needs 864 MiB RSS shows up as exactly that;
  GPU runs add a **VRAM canon**: device-level `memory.used` delta over a
  pre-engine baseline, because WDDM cannot attribute VRAM per process;
- **every request recorded** — `samples.jsonl` holds all of them, failures
  included; summaries are derived views, and bad results are never deleted.

The full measurement specification is [`docs/PROTOCOL.md`](docs/PROTOCOL.md).
It is versioned; numbers across protocol versions are not comparable.
The end-to-end recipe for the CPU-vs-GPU data (engine download, CUDA
prerequisites, exact commands, fingerprint template) is
[`REPRODUCE.md`](REPRODUCE.md).

## Quickstart

Requires Python ≥ 3.10 (zero third-party dependencies), a `llama-server`
binary (build it from [llama.cpp](https://github.com/ggml-org/llama.cpp) or
use your distribution's), and any GGUF model.

```bash
pip install -e .
python -m edge_llm_bench \
  --engine /path/to/llama-server \
  --model /path/to/model.gguf \
  --concurrency-probe \
  --out results/run-01
cat results/run-01/REPORT.md
```

Each model gets a fresh engine process: cold start, warmup, then 100 recorded
warm requests, serially. `--smoke` runs a fast sanity pass (3 samples) —
that is what CI uses.

GPU runs take the same shape with `--ngl N` (llama-server layer offload):
`--ngl 99` fully offloads and records the VRAM canon, `--ngl 0` runs the
**same GPU-capable binary CPU-only as the control arm** — the only honest
way to isolate the device as the changed variable (protocol v3 §15).

**Run it at least three times before believing any cross-model delta.**
The run-to-run spread of one machine is the noise floor beneath every
comparison (measured here: P50 spreads 2–27%, tail spreads up to 76%).
Compare runs with:

```bash
python -m edge_llm_bench --compare results/run-01 results/run-02 results/run-03
cat results/COMPARE.md
```

## What a run produces

```text
results/run-01/
├── REPORT.md                                # the table humans read; derived, never hand-edited
├── qwen2.5-0.5b-instruct-q4_k_m/
│   ├── samples.jsonl                        # EVERY request: cold, warmup, warm, probe — failures included
│   ├── summary.json                         # derived stats + the full recipe (hashes, launch cmd, env fingerprint)
│   └── engine-20261130T095150Z.log          # the engine's own stdout for this run, kept as evidence
├── qwen2.5-0.5b-instruct-q8_0/
│   └── ...
└── smollm2-135m-instruct-q8_0/
    └── ...
```

`REPORT.md` and `summary.json` are recomputable from `samples.jsonl`; the
sample file is the ground truth. Nothing is ever deleted or re-run in place —
when measurement semantics change, old runs move to an `archive-*` directory
with a note, and protocol versions are not compared across the boundary.
`summary.json` carries the full recipe per model: hashes, launch command,
engine build fingerprint, environment fingerprint (with a `gpu` block on GPU
runs), device/`-ngl` record, and the `vram` block (protocol v3).

## What the first data drop found (single machine, protocol v2)

Intel Xeon Gold 6234 (16 threads), Windows, llama.cpp `b80ec40`
(sha256 `db69952fae5b`), **three full runs** × 3 models × 100 warm samples,
zero failures. The table below is one run (run-01) copied from
[`results/run-01/REPORT.md`](results/run-01/REPORT.md); the noise floors
and cross-model verdicts come from
[`results/COMPARE.md`](results/COMPARE.md) — the tool output is the source
of truth; if this page and those reports disagree, the reports win.

| model | ttft P50/P95 | tps P50 | wall P50/P95/P99 | peak RSS |
|---|---|---|---|---|
| qwen2.5-0.5b-instruct q4_k_m | 15.4 / 17.3 ms | 77.2 | 793 / 868 / 887 ms | 864 MiB |
| qwen2.5-0.5b-instruct q8_0 | 15.9 / 18.3 ms | 75.5 | 849 / 968 / 1101 ms | 961 MiB |
| smollm2-135m-instruct q8_0 | 7.5 / 8.3 ms | 186.9 | 344 / 360 / 375 ms | 366 MiB |

Findings worth the repo's existence:

1. **The only q4_k_m vs q8_0 difference that survives replication is
   memory: q8_0 costs +11.2% peak RSS** (961 vs 864 MiB, noise floor 0.1%,
   consistent in every run to date). Every latency delta between the two
   quantizations — P50 +5.8%, P95 +7.8%, P99 +7.0%, ttft +2.6% — falls
   **within** the run-to-run noise floor. An earlier revision of this
   section claimed q8_0 was "slower at every quantile (P99 +24%)" from a
   single run; that delta did not replicate (run-01's q8 P99 was the
   outlier of three runs). The honest statement is stronger than the
   inflated one: on this class of CPU the bigger quant is **measurable,
   replicated cost with unresolvable payoff** — and the point estimate of
   the payoff is negative.
2. **Two concurrent clients slow every request by ~1.5–1.6x with no
   throughput gain** — the engine schedules inference nearly serially, so
   admission control, not parallelism, is the right multi-tenant shape on
   CPU.
3. **Single-run benchmarks cannot answer the questions people ask them.**
   Across three same-day runs with no protocol change: P50 spreads of
   2.3–26.5%, and tail spreads up to 76% (one run caught a background-load
   episode that pushed q4_k_m's P95 from ~850 ms to 1418 ms — recorded,
   not discarded; see run-02's samples). This is why `--compare` and the
   noise-floor verdicts exist, and why the protocol does not yet record
   background load (a known limitation). Distrust anyone's single-run
   benchmark that doesn't publish its samples — including your own.

These numbers describe the machine listed above. Re-run the protocol on
yours before citing a number for it.

## What the GPU data drop found (same machine, protocol v3)

Quadro RTX 5000 16 GB (Turing, WDDM desktop duty, driver 556.18), llama.cpp
`b12864` (commit `2924a0e26`, sha256 `b19e12d27427`) CUDA 12.4 build, three
GPU rounds (`-ngl 99`) against three CPU control rounds of the **same
binary** (`-ngl 0`), all zero failures; full tables in
[`results/COMPARE.md`](results/COMPARE.md).

1. **Full GPU offload of these models is 3.6–4.6× slower than CPU, end to
   end.** wall P50 +274% (q4), +363% (q8), +326% (smollm); tps −75% to
   −79%; every delta far beyond both arms' noise floors. For 0.5B/135M
   models, per-token kernels are launch-bound and WDDM adds submission
   latency on a display-driving GPU — the honest conclusion is that on
   this stack the GPU buys you −330 MiB host RSS for +2.3 s of latency.
   "No GPU advantage at this model size" is the finding, published as such.
2. **The GPU arm amplifies what the CPU arm hides.** On CPU, q8_0 vs q4_k_m
   latency stays within noise; on GPU the same pair resolves at +29% wall
   P50 (noise floor 1.8%). A quieter device makes quantization costs
   measurable.
3. **GPU arms are far more stable run-to-run** (spreads 0.8–7.5% vs
   1.3–16.2% on CPU the same evening) — background CPU load, the v2 known
   limitation, largely does not touch the GPU path.
4. **VRAM is a delta, not an absolute**: 965/1092/480 MiB over a ~810 MiB
   desktop baseline, spreads ≤0.6%. WDDM cannot attribute VRAM per process,
   so the canon is device-level minus a recorded pre-engine baseline
   (protocol v3 §8.1) — the subtraction is auditable, never hidden.

Cross-engine-build caution: the v2 CPU baseline above used llama.cpp
`b80ec40`; the v3 CPU control arm used `b12864` and reproduced the v2
numbers within noise (see `results/COMPARE-v2-continuity.md`) — but the
cross-device conclusions rest on the same-binary `-ngl 0` control, not on
that continuity.

## A third machine, same verdicts (2026-12-01)

A fresh checkout driven only by the public docs reproduced every headline
verdict: the q4-vs-q8 wall delta stays within the noise floor, the RSS
delta still resolves, the small-model gap still resolves — conclusions do
not change with a fresh replicator. The same session added two datapoints:
the `-ngl` partial-offload sweep (no sweet spot for 0.5B — every mixed
configuration is 2.5–3.7× slower than pure CPU) and the 1.5B crossover
question, where the predicted GPU crossover does not appear (GPU is 4.8×
slower, provisional single-round). Full story, caveats and the friction
log: `results/THIRD-MACHINE-20261201.md`.

Results submissions are the point of all this:
`--export-submission` emits a self-certifying JSON (fingerprints, params,
percentiles, a SHA-256 anchor of the raw samples) that anyone can file as
a contribution — see `CONTRIBUTING.md`. The first one, produced by that
third-machine session, lives in `results/submissions/`.

## vs llama-bench

llama.cpp ships its own official benchmark tool, and it is the right tool
for tuning engine build flags. The differences (verified against the
llama-bench source at commit `b80ec40`):

| | llama-bench | edge-llm-bench |
|---|---|---|
| what is timed | library calls (direct API) | end-to-end HTTP (serving stack included) |
| statistics | mean + stdev | nearest-rank P50/P95/P99 with sample-size validity flags |
| memory | not measured | process working-set peak (OS canon) + device VRAM delta (GPU canon) |
| concurrency | no parallel mode at the audited commit | barrier-aligned 2-client probe |
| provenance | run configuration | model + engine SHA-256, launch command, env fingerprint |
| output | csv/json/jsonl/md/sql | markdown report + complete `samples.jsonl` |

Use llama-bench to tune the engine; use edge-llm-bench when you need to
know what a serving deployment actually delivers — tails, memory, and a
recipe attached to every number you might want to cite.

## Using with gguf-verify

This repository ships its own trust layer: the `gguf-verify` package
(`docs/GGUF-VERIFY.md`) pins or signs the model files this tool
benchmarks. Every result here already carries the model's SHA-256 as
provenance; pin the same file and the two halves cross-check — the hash in
the bench report must equal the hash in the verification record, binding
published numbers to a verified model identity. Every model behind this
project's published numbers additionally carries an Ed25519 signed
manifest in `manifests/` (public key and recipe in `manifests/README.md`):
integrity *and* publisher identity, not just a hash.

## Submitting results, adjudicating results

The long-term artifact is a device × model × quant matrix nobody has.
Your machine is a datapoint no maintainer can produce:

```bash
python -m edge_llm_bench --engine ... --model ... --out results/run-yourmachine-01
python -m edge_llm_bench --export-submission results/run-yourmachine-01
```

File `submission.json` plus the raw `samples.jsonl` as a PR
(`docs/SUBMISSION.md` is the field reference). Maintainers — or you,
before filing — adjudicate with:

```bash
python -m edge_llm_bench --verify-submission results/submissions/<name>/submission.json
```

which re-derives every percentile from the raw samples through the same
stats code path, checks the samples SHA-256 anchors byte-for-byte, and
exits 0 verified / 1 failed / 2 cannot adjudicate. Accepted submissions
render into `results/MATRIX.md` via `--matrix`. One machine's numbers are
an anecdote; three machines agreeing is a measurement.

## What this is not

- Not a model quality ranking. Speed only, quality explicitly out of scope.
- Not a leaderboard or a website. The artifact is your local `REPORT.md`.
- Not an engine. It benchmarks llama.cpp; it does not compete with it.
- Not a benchmark of *your* workload. One fixed prompt, greedy decoding,
  64-token budget — v2 measures the engine, not your application.

## Development

```bash
pip install -e . pytest ruff mypy
ruff check . && mypy && pytest -q
```

Contributing (code **and results**): `CONTRIBUTING.md`. Where this is
going: `ROADMAP.md`. Why the numbers are shaped the way they are:
`docs/PHILOSOPHY.md`.

(`pytest`/`ruff`/`mypy` are dev-only tools — the runtime package stays
zero-dependency.)

The cover art is generated, not hand-drawn: `python scripts/make_cover.py`
(Pillow, dev-only) renders `assets/cover.png` + `assets/cover.svg` from a
single draw list.

67 tests: the statistics math (nearest-rank, validity flags), noise-floor
comparison and adjudication, cross-device pairing, report rendering, SSE
parsing, provenance, the VRAM canon — and lifecycle anchors for the
constitution: samples must survive a crashing teardown, a failed poller
must not leak the engine process, and every request failure mode must land
in the sample file instead of killing the run.

CI runs ruff, mypy, and the unit suite on every push, and a full smoke
benchmark (builds llama.cpp, fetches SmolLM2-135M, runs `--smoke`) via
workflow dispatch.

## License

MIT — see [LICENSE](LICENSE).
