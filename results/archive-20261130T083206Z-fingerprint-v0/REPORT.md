# edge-llm-bench results

- protocol: `v1`  | prompt set: `v1`  | recorded: 2026-11-30T08:32:06.132149+00:00
- engine: `llama-server.exe` (sha256 `db69952fae5b`)
- machine: Intel64 Family 6 Model 85 Stepping 7, GenuineIntel, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=64  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P99 ms | tps P50 | wall P50/P99 ms | peak RSS MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | `74a4da8c9fdb` | 469 | 15.8 / 23.1 | 73.8 | 827.2 / 945.2 | 864 | 30/30 | 0 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | `ca59ca7f13d0` | 644 | 16.2 / 20.4 | 71.5 | 885.5 / 1032.2 | 961 | 30/30 | 0 |
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 7.2 / 9.6 | 200.5 | 321.1 / 376.9 | 366 | 30/30 | 0 |

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 985.1 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 1057.9 |
| `smollm2-135m-instruct-q8_0.gguf` | 411.7 |

Concurrency probe (same prompt, barrier-aligned clients):

| model | clients | wall P50 ms | wall P99 ms | vs 1-client P50 | ok/total |
|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 2 | 1342.7 | 1400.3 | 1.62x | 16/16 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 2 | 1387.7 | 1677.3 | 1.57x | 16/16 |
| `smollm2-135m-instruct-q8_0.gguf` | 2 | 555.7 | 604.7 | 1.73x | 16/16 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
