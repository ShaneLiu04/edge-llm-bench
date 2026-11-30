# edge-llm-bench results

- protocol: `v3`  | prompt set: `v1`  | recorded: 2026-11-30T14:58:10.197611+00:00
- engine: `llama-server.exe` (sha256 `b19e12d27427`)
- machine: Intel(R) Xeon(R) Gold 6234 CPU @ 3.30GHz, 16 logical cores, 130660 MiB RAM, Windows-10-10.0.26200-SP0
- device: GPU `Quadro RTX 5000` (driver 556.18), requested -ngl=99
- prompt: "Explain in one short paragraph why the sky is blue."  | max_tokens=32  | temperature=0

> **Single-machine reference data.** These numbers describe the machine listed above, not your hardware. Re-run the protocol locally before citing any figure for a different machine.

| model | sha256[:12] | size MiB | ttft P50/P95 ms | tps P50 | wall P50/P95/P99 ms | peak RSS MiB | peak VRAM Δ MiB | n ok/req | failures |
|---|---|---|---|---|---|---|---|---|---|
| `smollm2-135m-instruct-q8_0.gguf` | `4090835042df` | 138 | 31.2 / 35.6* | 39.5 | 820.0 / 863.8* / 863.8* | 580 | 477 | 3/3 | 0 |

VRAM Δ (protocol v3) = polled peak device-level `memory.used` minus the pre-engine baseline captured before model load. WDDM exposes no per-process VRAM attribution, so the canon is device-level by construction; RSS stays the host-side engine process working set.

Nearest-rank statistics on n=3 warm samples (`smollm2-135m-instruct-q8_0.gguf`): P50 = ordered sample #2, P95 = #3, P99 = #3 of 3.

\* at this sample size the nearest-rank index lands on the maximum — the value IS the maximum, not a tail quantile. A labeled P99 needs n≥100, a labeled P95 needs n≥20 (protocol v2).

Cold-start first inference (wall, excluded from warm statistics):

| model | cold wall ms |
|---|---|
| `smollm2-135m-instruct-q8_0.gguf` | 912.2 |

Every row is reproducible from `samples.jsonl` + `summary.json` in the run directories; every failed request is recorded, never dropped. See `docs/PROTOCOL.md` for the measurement definitions.
