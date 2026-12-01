# Contributing

Two ways to contribute. Code makes the instrument better; results make it
useful. Both are adjudicated the same way: against the noise floor, not
against vibes.

## Results submissions (the valuable one)

The project's long-term value is a device × model × quant performance
matrix that nobody has. Your machine is a datapoint no maintainer can
produce.

1. Clone the repo, verify your model file (the in-repo `gguf-verify`
   package, `docs/GGUF-VERIFY.md`; pinned manifests recommended), and run a
   benchmark — REPRODUCE.md has the exact recipe:

   ```
   python -m edge_llm_bench --engine /path/to/llama-server \
       --model /path/to/model.gguf --concurrency-probe --out results/run-yourmachine-01
   ```

2. Export the self-certifying submission (embeds fingerprints, params,
   percentiles, and a SHA-256 anchor of your raw samples):

   ```
   python -m edge_llm_bench --export-submission results/run-yourmachine-01
   ```

3. Open a PR adding `submission.json` plus the raw `samples.jsonl` files
   under `results/submissions/<your-machine-date>/`. Keep the run root's
   directory layout intact. `docs/SUBMISSION.md` is the full field
   reference.

Maintainers adjudicate with `--verify-submission`: every percentile is
re-derived from your raw samples through the same stats code path, the
samples SHA-256 anchors are checked byte-for-byte, and the result is a
machine-usable verdict (exit 0 verified / 1 failed / 2 cannot
adjudicate) — merge, or tell you exactly which check failed. You can
run the exact same command yourself before opening the PR; self-reject
beats review round-trips. Embedding a gguf-verify manifest
(`--submission-manifest MODEL=path`, signed manifests in `manifests/`)
moves you to the front of the queue: model corruption is then ruled out
before adjudication starts. Accepted submissions become columns in the
device × model matrix (`--matrix`, rendered at `results/MATRIX.md`).

## Code contributions

- **TDD**: new behavior arrives with tests that fail without it. The suite
  (`python -m pytest`) must stay green; `ruff check .` and
  `mypy edge_llm_bench` must stay clean.
- **Zero-mock rule for data paths**: test fixtures may construct fake
  *summaries* for unit tests, but no committed number may originate in a
  test or script. Measurement code is tested with injected fakes at the
  boundary (engine server, samplers), never by fabricating run data.
- **Protocol changes are semantic**: if you change what a metric means,
  bump `PROTOCOL_VERSION` per `docs/PROTOCOL.md` §13 and leave old data in
  place.
- **Docs are part of the feature**: new metrics get README + REPRODUCE
  updates in the same commit. A metric that isn't documented doesn't exist.

## What we do not want

- Benchmark results without raw samples or device fingerprints.
- "Optimizations" that make the harness faster but numbers less honest.
- New backends (vulkan, ollama, …) before the data network exists — see
  ROADMAP non-goals.
