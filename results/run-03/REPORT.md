# edge-llm-bench results

- protocol: `v2`  | prompt set: `v1`  | recorded: 2026-11-30T10:55:53.958180+00:00
- engine: `llama-server.exe` (sha256 `db69952fae5b`)
- machine: Intel(R) Xeon(R) Gold 6234 CPU @ 3.30GHz, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=64  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P95 ms | tps P50 | wall P50/P95/P99 ms | peak RSS MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | `74a4da8c9fdb` | 469 | 15.6 / 17.0 | 74.8 | 817.4 / 842.4 / 848.0 | 864 | 100/100 | 0 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | `ca59ca7f13d0` | 644 | 16.0 / 17.4 | 74.2 | 864.9 / 889.1 / 948.8 | 961 | 100/100 | 0 |
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 6.9 / 8.1 | 203.3 | 316.2 / 348.1 / 354.2 | 367 | 100/100 | 0 |

Nearest-rank statistics on n=100 warm samples (`qwen2.5-0.5b-instruct-q4_k_m.gguf`, `qwen2.5-0.5b-instruct-q8_0.gguf`, `smollm2-135m-instruct-q8_0.gguf`): P50 = ordered sample #50, P95 = #95, P99 = #99 of 100.

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 1006.7 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 984.1 |
| `smollm2-135m-instruct-q8_0.gguf` | 364.0 |

Concurrency probe (same prompt, barrier-aligned clients; small-sample statistics, so P50 and max only — no pretend percentiles):

| model | clients | wall P50 ms | wall max ms | vs 1-client P50 | ok/total |
|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 2 | 1279.3 | 1297.5 | 1.57x | 16/16 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 2 | 1345.7 | 1381.1 | 1.56x | 16/16 |
| `smollm2-135m-instruct-q8_0.gguf` | 2 | 507.3 | 530.5 | 1.60x | 16/16 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
