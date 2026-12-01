# edge-llm-bench results

- protocol: `v3`  | prompt set: `v1`  | recorded: 2026-12-01T01:07:23.052281+00:00
- engine: `llama-server.exe` (sha256 `db69952fae5b`)
- machine: Intel(R) Xeon(R) Gold 6234 CPU @ 3.30GHz, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- device: CPU (requested -ngl=default)
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=64  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P95 ms | tps P50 | wall P50/P95/P99 ms | peak RSS MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 6.8 / 7.7 | 207.1 | 310.9 / 333.7 / 371.0 | 367 | 100/100 | 0 |

Nearest-rank statistics on n=100 warm samples (`smollm2-135m-instruct-q8_0.gguf`): P50 = ordered sample #50, P95 = #95, P99 = #99 of 100.

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `smollm2-135m-instruct-q8_0.gguf` | 375.9 |

Concurrency probe (same prompt, barrier-aligned clients; small-sample statistics, so P50 and max only — no pretend percentiles):

| model | clients | wall P50 ms | wall max ms | vs 1-client P50 | ok/total |
|---|---|---|---|---|---|
| `smollm2-135m-instruct-q8_0.gguf` | 2 | 527.0 | 548.4 | 1.70x | 16/16 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
