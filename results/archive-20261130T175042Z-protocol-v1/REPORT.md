# edge-llm-bench results

- protocol: `v1`  | prompt set: `v1`  | recorded: 2026-11-30T09:13:00.936503+00:00
- engine: `llama-server.exe` (sha256 `db69952fae5b`)
- machine: Intel(R) Xeon(R) Gold 6234 CPU @ 3.30GHz, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=64  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P99 ms | tps P50 | wall P50/P99 ms | peak RSS MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | `74a4da8c9fdb` | 469 | 19.3 / 43.4 | 60.0 | 992.3 / 1709.1 | 864 | 30/30 | 0 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | `ca59ca7f13d0` | 644 | 17.1 / 50.0 | 68.6 | 928.7 / 1303.0 | 961 | 30/30 | 0 |
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 6.8 / 8.5 | 205.7 | 312.5 / 338.3 | 366 | 30/30 | 0 |

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 1587.4 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 1032.4 |
| `smollm2-135m-instruct-q8_0.gguf` | 357.4 |

Concurrency probe (same prompt, barrier-aligned clients):

| model | clients | wall P50 ms | wall P99 ms | vs 1-client P50 | ok/total |
|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 2 | 1307.5 | 1392.9 | 1.32x | 16/16 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 2 | 1439.6 | 1477.0 | 1.55x | 16/16 |
| `smollm2-135m-instruct-q8_0.gguf` | 2 | 527.4 | 538.6 | 1.69x | 16/16 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
