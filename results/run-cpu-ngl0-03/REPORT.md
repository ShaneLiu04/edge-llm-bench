# edge-llm-bench results

- protocol: `v3`  | prompt set: `v1`  | recorded: 2026-11-30T16:01:31.760388+00:00
- engine: `llama-server.exe` (sha256 `b19e12d27427`)
- machine: Intel(R) Xeon(R) Gold 6234 CPU @ 3.30GHz, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- device: CPU (requested -ngl=0)
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=64  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P95 ms | tps P50 | wall P50/P95/P99 ms | peak RSS MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | `74a4da8c9fdb` | 469 | 15.4 / 16.6 | 76.2 | 842.6 / 866.3 / 869.0 | 1268 | 100/100 | 0 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | `ca59ca7f13d0` | 644 | 15.9 / 17.4 | 73.8 | 870.1 / 917.6 / 968.9 | 1354 | 100/100 | 0 |
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 7.4 / 8.5 | 185.3 | 347.3 / 359.0 / 365.3 | 712 | 100/100 | 0 |

Nearest-rank statistics on n=100 warm samples (`qwen2.5-0.5b-instruct-q4_k_m.gguf`, `qwen2.5-0.5b-instruct-q8_0.gguf`, `smollm2-135m-instruct-q8_0.gguf`): P50 = ordered sample #50, P95 = #95, P99 = #99 of 100.

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 1307.2 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 1277.7 |
| `smollm2-135m-instruct-q8_0.gguf` | 640.7 |

Concurrency probe (same prompt, barrier-aligned clients; small-sample statistics, so P50 and max only — no pretend percentiles):

| model | clients | wall P50 ms | wall max ms | vs 1-client P50 | ok/total |
|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 2 | 1269.1 | 1283.3 | 1.51x | 16/16 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 2 | 1285.7 | 1293.9 | 1.48x | 16/16 |
| `smollm2-135m-instruct-q8_0.gguf` | 2 | 521.4 | 539.6 | 1.50x | 16/16 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
