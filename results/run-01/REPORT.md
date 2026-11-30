# edge-llm-bench results

- protocol: `v2`  | prompt set: `v1`  | recorded: 2026-11-30T09:51:50.461150+00:00
- engine: `llama-server.exe` (sha256 `db69952fae5b`)
- machine: Intel(R) Xeon(R) Gold 6234 CPU @ 3.30GHz, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=64  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P95 ms | tps P50 | wall P50/P95/P99 ms | peak RSS MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | `74a4da8c9fdb` | 469 | 15.4 / 17.3 | 77.2 | 792.6 / 867.9 / 886.5 | 864 | 100/100 | 0 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | `ca59ca7f13d0` | 644 | 15.9 / 18.3 | 75.5 | 849.4 / 967.5 / 1101.4 | 961 | 100/100 | 0 |
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 7.5 / 8.3 | 186.9 | 344.3 / 360.2 / 374.9 | 366 | 100/100 | 0 |

Nearest-rank statistics on n=100 warm samples: P50 = ordered sample #50, P95 = #95, P99 = #99 of 100.

\* at this sample size the nearest-rank index lands on the maximum — the value IS the maximum, not a tail quantile. A labeled P99 needs n≥100, a labeled P95 needs n≥20 (protocol v2).

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 962.6 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 973.9 |
| `smollm2-135m-instruct-q8_0.gguf` | 400.7 |

Concurrency probe (same prompt, barrier-aligned clients; small-sample statistics, so P50 and max only — no pretend percentiles):

| model | clients | wall P50 ms | wall max ms | vs 1-client P50 | ok/total |
|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 2 | 1262.0 | 1363.9 | 1.59x | 16/16 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 2 | 1333.9 | 1343.0 | 1.57x | 16/16 |
| `smollm2-135m-instruct-q8_0.gguf` | 2 | 506.8 | 523.5 | 1.47x | 16/16 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
