# edge-llm-bench cross-run comparison

- runs compared: 2 (run-1p5b-gpu-01, run-1p5b-cpu-01)
- protocols: v3 | all values from per-run `summary.json`

> The run-to-run spread below **is this machine's noise floor**. A cross-model delta smaller than the spread is not a finding — it is noise wearing a finding's clothes.

## wall P50 (ms), per run

| model | run-1p5b-gpu-01 | run-1p5b-cpu-01 | spread |
|---|---|---|---|
| `qwen2.5-1.5b-instruct-q4_k_m` | 16250.6 | 3405.2 | 377.2% |

## wall P95 (ms), per run

| model | run-1p5b-gpu-01 | run-1p5b-cpu-01 | spread |
|---|---|---|---|
| `qwen2.5-1.5b-instruct-q4_k_m` | 18626.2 | 3966.0 | 369.6% |

## wall P99 (ms), per run

| model | run-1p5b-gpu-01 | run-1p5b-cpu-01 | spread |
|---|---|---|---|
| `qwen2.5-1.5b-instruct-q4_k_m` | 19340.5 | 4400.4 | 339.5% |

## ttft P50 (ms), per run

| model | run-1p5b-gpu-01 | run-1p5b-cpu-01 | spread |
|---|---|---|---|
| `qwen2.5-1.5b-instruct-q4_k_m` | 217.8 | 53.3 | 308.7% |

## tps P50 (tok/s), per run

| model | run-1p5b-gpu-01 | run-1p5b-cpu-01 | spread |
|---|---|---|---|
| `qwen2.5-1.5b-instruct-q4_k_m` | 3.9 | 18.7 | 377.6% |

## peak RSS (MiB), per run

| model | run-1p5b-gpu-01 | run-1p5b-cpu-01 | spread |
|---|---|---|---|
| `qwen2.5-1.5b-instruct-q4_k_m` | 1873.4 | 2325.4 | 24.1% |

## peak VRAM delta (MiB), per run

| model | run-1p5b-gpu-01 | run-1p5b-cpu-01 | spread |
|---|---|---|---|
| `qwen2.5-1.5b-instruct-q4_k_m` | 2118.0 | n/a | n/a |

## Cross-model deltas vs the noise floor

Delta = pooled median of model B relative to model A. Noise floor = the larger run-to-run spread of the two. A delta resolves only when it exceeds the noise floor. Deltas are computed within an arm only: pooled CPU and GPU numbers would compare devices, not models.

## Cross-device comparison (CPU vs GPU)

Arms are paired only within the same engine build and protocol version. Delta = GPU median relative to CPU median; noise floor = the larger within-arm run-to-run spread. VRAM has no CPU analogue and appears as information only.

### `qwen2.5-1.5b-instruct-q4_k_m`

| metric | CPU median | GPU median | GPU vs CPU | CPU spread | GPU spread | noise floor | verdict |
|---|---|---|---|---|---|---|---|
| wall P50 (ms) | 3405.2 | 16250.6 | +377.2% | n/a | n/a | n/a | provisional (single-run arm) |
| wall P95 (ms) | 3966.0 | 18626.2 | +369.6% | n/a | n/a | n/a | provisional (single-run arm) |
| wall P99 (ms) | 4400.4 | 19340.5 | +339.5% | n/a | n/a | n/a | provisional (single-run arm) |
| ttft P50 (ms) | 53.3 | 217.8 | +308.7% | n/a | n/a | n/a | provisional (single-run arm) |
| tps P50 (tok/s) | 18.7 | 3.9 | -79.1% | n/a | n/a | n/a | provisional (single-run arm) |
| peak RSS (MiB) | 2325 | 1873 | -19.4% | n/a | n/a | n/a | provisional (single-run arm) |

GPU VRAM delta median: 2118 MiB over the pre-engine baseline (device-level canon; no CPU analogue — the CPU-side memory figure is RSS).

Every value traces to a `summary.json` in the run directories listed above; those trace to complete `samples.jsonl` files. Nothing here is hand-typed.
