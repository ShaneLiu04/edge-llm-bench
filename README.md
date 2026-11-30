# edge-llm-bench

Reproducible, honest benchmarks for small LLMs on real hardware — **every
number carries its provenance.**

Everyone asks "how fast is this 0.5B model on a CPU, really?" The answers
floating around are anecdotal, cherry-picked, and irreproducible: different
prompts, different token counts, engine-reported timings that hide overhead,
means that hide tails. This tool exists to make one honest answer cheap:

- **wall-clock only** — never engine-reported timings;
- **cold and warm strictly separated** — cold start is physics, not a surprise;
- **P50/P99, never the mean** — latency is multimodal; means hide the tails
  that matter;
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

Each model gets a fresh engine process: cold start, warmup, then 30 recorded
warm requests, serially. `--smoke` runs a fast sanity pass (3 samples) —
that is what CI uses.

## What the first run found (single machine, protocol v1)

Intel Xeon W-1250 (16 threads), Windows, llama.cpp `b80ec40`, 30 warm samples
per row, zero failures. Full provenance: [`results/REPORT.md`](results/REPORT.md).

| model | ttft P50 | tps P50 | wall P50 | peak RSS |
|---|---|---|---|---|
| qwen2.5-0.5b-instruct q4_k_m | 16 ms | 73.8 | 827 ms | 864 MiB |
| qwen2.5-0.5b-instruct q8_0 | 16 ms | 71.5 | 886 ms | 961 MiB |
| smollm2-135m-instruct q8_0 | 7 ms | 200.5 | 321 ms | 366 MiB |

Two findings worth the repo's existence:

1. **q8_0 shows no speed benefit over q4_k_m here** (within run-to-run
   variance across two full runs, ±3%) while needing **~11% more resident
   memory** — on this class of CPU, the bigger quant is pure cost. A
   decision-relevant, non-obvious trade for edge deployments.
2. **Two concurrent clients slow every request by ~1.6x with no throughput
   gain** — the engine schedules inference nearly serially, so admission
   control, not parallelism, is the right multi-tenant shape on CPU.

These describe the machine listed above. Re-run the protocol on yours before
citing a number for it.

## What this is not

- Not a model quality ranking. Speed only, quality explicitly out of scope.
- Not a leaderboard or a website. The artifact is your local `REPORT.md`.
- Not an engine. It benchmarks llama.cpp; it does not compete with it.
- Not a benchmark of *your* workload. One fixed prompt, greedy decoding,
  64-token budget — v1 measures the engine, not your application.

## Development

```bash
pip install -e . pytest
pytest -q
```

CI runs the unit suite on every push and a full smoke benchmark (builds
llama.cpp, fetches SmolLM2-135M, runs `--smoke`) via workflow dispatch.

## License

MIT — see [LICENSE](LICENSE).
