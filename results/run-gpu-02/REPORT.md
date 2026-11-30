# edge-llm-bench results

- protocol: `v3`  | prompt set: `v1`  | recorded: 2026-11-30T15:19:20.562373+00:00
- engine: `llama-server.exe` (sha256 `b19e12d27427`)
- machine: Intel(R) Xeon(R) Gold 6234 CPU @ 3.30GHz, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- device: GPU `Quadro RTX 5000` (driver 556.18), requested -ngl=99
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=64  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P95 ms | tps P50 | wall P50/P95/P99 ms | peak RSS MiB | peak VRAM Δ MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | `74a4da8c9fdb` | 469 | 56.3 / 68.0 | 19.5 | 3127.6 / 3225.7 / 3247.4 | 936 | 965 | 100/100 | 0 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | `ca59ca7f13d0` | 644 | 64.3 / 82.4 | 15.6 | 4094.2 / 4161.5 / 4213.5 | 1028 | 1092 | 100/100 | 0 |
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 28.1 / 35.1 | 43.0 | 1489.7 / 1537.1 / 1543.5 | 579 | 480 | 100/100 | 0 |

VRAM Δ (protocol v3) = polled peak device-level `memory.used` minus the pre-engine baseline captured before model load. WDDM exposes no per-process VRAM attribution, so the canon is device-level by construction; RSS stays the host-side engine process working set.

Nearest-rank statistics on n=100 warm samples (`qwen2.5-0.5b-instruct-q4_k_m.gguf`, `qwen2.5-0.5b-instruct-q8_0.gguf`, `smollm2-135m-instruct-q8_0.gguf`): P50 = ordered sample #50, P95 = #95, P99 = #99 of 100.

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 3407.4 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 4275.1 |
| `smollm2-135m-instruct-q8_0.gguf` | 1568.6 |

Concurrency probe (same prompt, barrier-aligned clients; small-sample statistics, so P50 and max only — no pretend percentiles):

| model | clients | wall P50 ms | wall max ms | vs 1-client P50 | ok/total |
|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 2 | 3498.3 | 3683.4 | 1.12x | 16/16 |
| `qwen2.5-0.5b-instruct-q8_0.gguf` | 2 | 4395.8 | 4524.1 | 1.07x | 16/16 |
| `smollm2-135m-instruct-q8_0.gguf` | 2 | 1685.0 | 1702.6 | 1.13x | 16/16 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
