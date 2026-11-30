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
- **every request recorded** — `samples.jsonl` holds all of them, failures
  included; summaries are derived views, and bad results are never deleted.

The full measurement specification is [`docs/PROTOCOL.md`](docs/PROTOCOL.md).
It is versioned; numbers across protocol versions are not comparable.

## Quickstart

Requires Python ≥ 3.9 (zero third-party dependencies), a `llama-server`
binary (build it from [llama.cpp](https://github.com/ggml-org/llama.cpp) or
use your distribution's), and any GGUF model.

```bash
pip install -e .
python -m edge_llm_bench \
  --engine /path/to/llama-server \
  --model /path/to/model.gguf \
  --concurrency-probe \
  --out results
cat results/REPORT.md
```

Each model gets a fresh engine process: cold start, warmup, then 100 recorded
warm requests, serially. `--smoke` runs a fast sanity pass (3 samples) —
that is what CI uses.

## What the first data drop found (single machine, protocol v2)

Intel Xeon Gold 6234 (16 threads), Windows, llama.cpp `b80ec40`, 100 warm
samples per row, zero failures. The table below is copied from
[`results/REPORT.md`](results/REPORT.md) — the tool output is the source of
truth; if this page and the report disagree, the report wins.

| model | ttft P50/P95 | tps P50 | wall P50/P95/P99 | peak RSS |
|---|---|---|---|---|
| qwen2.5-0.5b-instruct q4_k_m | 15.4 / 17.3 ms | 77.2 | 793 / 868 / 887 ms | 864 MiB |
| qwen2.5-0.5b-instruct q8_0 | 15.9 / 18.3 ms | 75.5 | 849 / 968 / 1101 ms | 961 MiB |
| smollm2-135m-instruct q8_0 | 7.5 / 8.3 ms | 186.9 | 344 / 360 / 375 ms | 366 MiB |

Findings worth the repo's existence:

1. **q8_0 is slower than q4_k_m at every quantile here, and costs ~11% more
   memory.** At n=100 the P99s are real quantiles, and the gap *widens*
   into the tail: P50 +7%, P95 +12%, P99 +24% for q8_0, on top of
   961 vs 864 MiB resident in every run to date. On this class of CPU the
   bigger quant is consistent cost with no measured payoff — a
   decision-relevant, non-obvious trade for edge deployments.
2. **Two concurrent clients slow every request by ~1.5–1.6x with no
   throughput gain** — the engine schedules inference nearly serially, so
   admission control, not parallelism, is the right multi-tenant shape on
   CPU.
3. **Single-machine benchmarks drift more than people admit.** Same-day
   full runs on this machine differ by up to ~20% in wall P50 with no
   protocol change. The protocol does not yet record background system
   load (see Known limitations) — treat any cross-model delta smaller than
   observed run-to-run spread as noise, and distrust anyone's single-run
   benchmark that doesn't publish its samples.

These numbers describe the machine listed above. Re-run the protocol on
yours before citing a number for it.

## vs llama-bench

llama.cpp ships its own official benchmark tool, and it is the right tool
for tuning engine build flags. The differences (verified against the
llama-bench source at commit `b80ec40`):

| | llama-bench | edge-llm-bench |
|---|---|---|
| what is timed | library calls (direct API) | end-to-end HTTP (serving stack included) |
| statistics | mean + stdev | nearest-rank P50/P95/P99 with sample-size validity flags |
| memory | not measured | process working-set peak (OS canon) |
| concurrency | no parallel mode at the audited commit | barrier-aligned 2-client probe |
| provenance | run configuration | model + engine SHA-256, launch command, env fingerprint |
| output | csv/json/jsonl/md/sql | markdown report + complete `samples.jsonl` |

Use llama-bench to tune the engine; use edge-llm-bench when you need to
know what a serving deployment actually delivers — tails, memory, and a
recipe attached to every number you might want to cite.

## What this is not

- Not a model quality ranking. Speed only, quality explicitly out of scope.
- Not a leaderboard or a website. The artifact is your local `REPORT.md`.
- Not an engine. It benchmarks llama.cpp; it does not compete with it.
- Not a benchmark of *your* workload. One fixed prompt, greedy decoding,
  64-token budget — v2 measures the engine, not your application.

## Development

```bash
pip install -e . pytest
pytest -q
```

CI runs the unit suite on every push and a full smoke benchmark (builds
llama.cpp, fetches SmolLM2-135M, runs `--smoke`) via workflow dispatch.

## License

MIT — see [LICENSE](LICENSE).
