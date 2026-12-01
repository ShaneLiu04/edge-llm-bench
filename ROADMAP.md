# Roadmap

Priorities, honestly labeled. Nothing here is a promise; everything here is
falsifiable — each item names what would count as done.

## Now — measurement instrument (protocol v3, shipped)

- [x] CPU benchmark with noise-floor adjudication (v2, three-run floor)
- [x] GPU arm with VRAM canon and offload evidence (v3)
- [x] Same-binary CPU control arms for cross-device claims (v3 §15)
- [x] Self-certifying results submission export (`--export-submission`)
- [x] Submission intake: maintainer-side adjudication (`--verify-submission`)
      re-derives every percentile from raw samples and checks the sha256
      anchors — the CONTRIBUTING promise, made executable
- [x] Signed model manifests (Ed25519, `manifests/`) for every model behind
      published numbers — pin was integrity, sign adds publisher identity
- [x] Device × model matrix view (`--matrix` → `results/MATRIX.md`)
- [x] Third-machine replication of published conclusions (fresh clone, same
      verdicts: q4-vs-q4-quant wall delta within noise, RSS delta resolves)

## Next — the data network

The instrument exists so that many machines can contribute comparable
numbers. The missing piece is the crowd, not the code.

- [ ] **Results submissions**: third parties run a benchmark, export
      `submission.json` (schema `edge-llm-bench-submission/1`), and file it
      as a PR with the raw `samples.jsonl` attached. Maintainers adjudicate
      with `--verify-submission` and merge into `results/submissions/`.
      Done = at least three distinct physical devices in the matrix.
- [ ] **Model coverage 1B–3B**: the actual edge sweet spot
      (Llama-3.2-1B, Qwen2.5-1.5B, Phi-3-mini) at q4_k_m/q5_k_m/q8_0.
      Done = at least three model families in the published matrix.
      First datapoint (this machine, Qwen2.5-1.5B q4_k_m): CPU wall P50
      3405 ms vs GPU 16251 ms — the GPU crossover does not appear at 1.5B
      on a WDDM desktop stack; it remains absent through 1.5B.
- [ ] **Device fingerprint taxonomy**: normalize the env block into
      comparable device classes (CPU family, cores, RAM, GPU arch/driver).
      Done = submissions from different devices can be grouped in COMPARE.

## Later — protocol v4 candidates

- **Energy canon** (J/token): the true edge constraint; needs a sampling
  strategy that does not perturb timing.
- **Cold-start canon** (load → first token): first-class metric, currently
  one cold sample per run.
- **Background-load recording** (v2 §14.1 open issue): sample CPU load
  during runs so contamination is visible instead of suspected.
- **`--sweep` mode**: the `-ngl` sweep done today (40/20/10 on 0.5B q4:
  3055/3007/2094 ms, all worse than CPU's 832 ms) used the runner N times;
  a first-class sweep mode would produce the Pareto table directly.
- **Linux / TCC replication**: the WDDM attribution for the GPU penalty is
  an interpretation until a Linux box reproduces (or breaks) it.

## Non-goals

- Being a model leaderboard. Numbers without device context are marketing.
- Supporting engines other than `llama-server` before the data network
  exists. One engine, one protocol, comparable numbers.
