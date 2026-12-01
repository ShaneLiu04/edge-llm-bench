# edge-llm-bench cross-run comparison

- runs compared: 5 (run-ngl40-01, run-ngl20-01, run-ngl10-01, run-gpu-01, run-cpu-ngl0-01)
- protocols: v3 | all values from per-run `summary.json`

> The run-to-run spread below **is this machine's noise floor**. A cross-model delta smaller than the spread is not a finding — it is noise wearing a finding's clothes.

## wall P50 (ms), per run

| model | run-ngl40-01 | run-ngl20-01 | run-ngl10-01 | run-gpu-01 | run-cpu-ngl0-01 | spread |
|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 3055.0 | 3007.1 | 2093.6 | 3095.5 | 827.0 | 274.3% |
| `qwen2.5-0.5b-instruct-q8_0` | n/a | n/a | n/a | 4021.8 | 971.2 | 314.1% |
| `smollm2-135m-instruct-q8_0` | n/a | n/a | n/a | 1471.6 | 340.3 | 332.4% |

## wall P95 (ms), per run

| model | run-ngl40-01 | run-ngl20-01 | run-ngl10-01 | run-gpu-01 | run-cpu-ngl0-01 | spread |
|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 3291.6 | 3190.7 | 3190.1 | 3162.2 | 852.1 | 286.3% |
| `qwen2.5-0.5b-instruct-q8_0` | n/a | n/a | n/a | 4097.8 | 982.3 | 317.2% |
| `smollm2-135m-instruct-q8_0` | n/a | n/a | n/a | 1525.0 | 346.3 | 340.4% |

## wall P99 (ms), per run

| model | run-ngl40-01 | run-ngl20-01 | run-ngl10-01 | run-gpu-01 | run-cpu-ngl0-01 | spread |
|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 3466.4 | 3470.3 | 3349.4 | 3192.8 | 898.3 | 286.3% |
| `qwen2.5-0.5b-instruct-q8_0` | n/a | n/a | n/a | 4124.2 | 986.9 | 317.9% |
| `smollm2-135m-instruct-q8_0` | n/a | n/a | n/a | 1549.3 | 351.1 | 341.2% |

## ttft P50 (ms), per run

| model | run-ngl40-01 | run-ngl20-01 | run-ngl10-01 | run-gpu-01 | run-cpu-ngl0-01 | spread |
|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 55.5 | 51.6 | 31.6 | 52.3 | 15.4 | 259.3% |
| `qwen2.5-0.5b-instruct-q8_0` | n/a | n/a | n/a | 63.6 | 17.4 | 264.8% |
| `smollm2-135m-instruct-q8_0` | n/a | n/a | n/a | 27.5 | 7.2 | 281.0% |

## tps P50 (tok/s), per run

| model | run-ngl40-01 | run-ngl20-01 | run-ngl10-01 | run-gpu-01 | run-cpu-ngl0-01 | spread |
|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 20.0 | 21.3 | 30.6 | 19.7 | 77.6 | 294.7% |
| `qwen2.5-0.5b-instruct-q8_0` | n/a | n/a | n/a | 15.9 | 66.1 | 315.0% |
| `smollm2-135m-instruct-q8_0` | n/a | n/a | n/a | 43.6 | 189.0 | 333.1% |

## peak RSS (MiB), per run

| model | run-ngl40-01 | run-ngl20-01 | run-ngl10-01 | run-gpu-01 | run-cpu-ngl0-01 | spread |
|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 936.5 | 1018.4 | 1176.5 | 936.5 | 1267.5 | 35.3% |
| `qwen2.5-0.5b-instruct-q8_0` | n/a | n/a | n/a | 1026.8 | 1352.0 | 31.7% |
| `smollm2-135m-instruct-q8_0` | n/a | n/a | n/a | 579.7 | 716.8 | 23.6% |

## peak VRAM delta (MiB), per run

| model | run-ngl40-01 | run-ngl20-01 | run-ngl10-01 | run-gpu-01 | run-cpu-ngl0-01 | spread |
|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 2058.0 | 843.0 | 583.0 | 964.0 | n/a | 253.0% |
| `qwen2.5-0.5b-instruct-q8_0` | n/a | n/a | n/a | 1092.0 | n/a | n/a |
| `smollm2-135m-instruct-q8_0` | n/a | n/a | n/a | 477.0 | n/a | n/a |

## Cross-model deltas vs the noise floor

Delta = pooled median of model B relative to model A. Noise floor = the larger run-to-run spread of the two. A delta resolves only when it exceeds the noise floor. Deltas are computed within an arm only: pooled CPU and GPU numbers would compare devices, not models.

### CPU arm (run-cpu-ngl0-01)

### `qwen2.5-0.5b-instruct-q4_k_m` vs `qwen2.5-0.5b-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | +17.4% | 0.0% | resolves |
| wall P95 | +15.3% | 0.0% | resolves |
| wall P99 | +9.9% | 0.0% | resolves |
| ttft P50 | +12.8% | 0.0% | resolves |
| tps P50 | -14.9% | 0.0% | resolves |
| peak RSS | +6.7% | 0.0% | resolves |

### `qwen2.5-0.5b-instruct-q4_k_m` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -58.9% | 0.0% | resolves |
| wall P95 | -59.4% | 0.0% | resolves |
| wall P99 | -60.9% | 0.0% | resolves |
| ttft P50 | -53.3% | 0.0% | resolves |
| tps P50 | +143.4% | 0.0% | resolves |
| peak RSS | -43.4% | 0.0% | resolves |

### `qwen2.5-0.5b-instruct-q8_0` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -65.0% | 0.0% | resolves |
| wall P95 | -64.7% | 0.0% | resolves |
| wall P99 | -64.4% | 0.0% | resolves |
| ttft P50 | -58.6% | 0.0% | resolves |
| tps P50 | +186.1% | 0.0% | resolves |
| peak RSS | -47.0% | 0.0% | resolves |

### GPU arm (run-ngl40-01, run-ngl20-01, run-ngl10-01, run-gpu-01)

### `qwen2.5-0.5b-instruct-q4_k_m` vs `qwen2.5-0.5b-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | +32.7% | 47.9% | WITHIN NOISE |
| wall P95 | +28.4% | 4.1% | resolves |
| wall P99 | +21.0% | 8.7% | resolves |
| ttft P50 | +22.3% | 75.8% | WITHIN NOISE |
| tps P50 | -22.8% | 55.3% | WITHIN NOISE |
| peak RSS | +5.0% | 25.6% | WITHIN NOISE |
| peak VRAM delta | +20.9% | 253.0% | WITHIN NOISE |

### `qwen2.5-0.5b-instruct-q4_k_m` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -51.4% | 47.9% | resolves |
| wall P95 | -52.2% | 4.1% | resolves |
| wall P99 | -54.5% | 8.7% | resolves |
| ttft P50 | -47.2% | 75.8% | WITHIN NOISE |
| tps P50 | +111.5% | 55.3% | resolves |
| peak RSS | -40.7% | 25.6% | resolves |
| peak VRAM delta | -47.2% | 253.0% | WITHIN NOISE |

### `qwen2.5-0.5b-instruct-q8_0` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -63.4% | 0.0% | resolves |
| wall P95 | -62.8% | 0.0% | resolves |
| wall P99 | -62.4% | 0.0% | resolves |
| ttft P50 | -56.8% | 0.0% | resolves |
| tps P50 | +174.1% | 0.0% | resolves |
| peak RSS | -43.5% | 0.0% | resolves |
| peak VRAM delta | -56.3% | 0.0% | resolves |

## Cross-device comparison (CPU vs GPU)

Arms are paired only within the same engine build and protocol version. Delta = GPU median relative to CPU median; noise floor = the larger within-arm run-to-run spread. VRAM has no CPU analogue and appears as information only.

### `qwen2.5-0.5b-instruct-q4_k_m`

| metric | CPU median | GPU median | GPU vs CPU | CPU spread | GPU spread | noise floor | verdict |
|---|---|---|---|---|---|---|---|
| wall P50 (ms) | 827.0 | 3031.1 | +266.5% | n/a | 47.9% | 47.9% | provisional (single-run arm) |
| wall P95 (ms) | 852.1 | 3190.4 | +274.4% | n/a | 4.1% | 4.1% | provisional (single-run arm) |
| wall P99 (ms) | 898.3 | 3407.9 | +279.4% | n/a | 8.7% | 8.7% | provisional (single-run arm) |
| ttft P50 (ms) | 15.4 | 52.0 | +236.7% | n/a | 75.8% | 75.8% | provisional (single-run arm) |
| tps P50 (tok/s) | 77.6 | 20.6 | -73.4% | n/a | 55.3% | 55.3% | provisional (single-run arm) |
| peak RSS (MiB) | 1267 | 977 | -22.9% | n/a | 25.6% | 25.6% | provisional (single-run arm) |

GPU VRAM delta median: 904 MiB over the pre-engine baseline (device-level canon; no CPU analogue — the CPU-side memory figure is RSS).

### `qwen2.5-0.5b-instruct-q8_0`

| metric | CPU median | GPU median | GPU vs CPU | CPU spread | GPU spread | noise floor | verdict |
|---|---|---|---|---|---|---|---|
| wall P50 (ms) | 971.2 | 4021.8 | +314.1% | n/a | n/a | n/a | provisional (single-run arm) |
| wall P95 (ms) | 982.3 | 4097.8 | +317.2% | n/a | n/a | n/a | provisional (single-run arm) |
| wall P99 (ms) | 986.9 | 4124.2 | +317.9% | n/a | n/a | n/a | provisional (single-run arm) |
| ttft P50 (ms) | 17.4 | 63.6 | +264.8% | n/a | n/a | n/a | provisional (single-run arm) |
| tps P50 (tok/s) | 66.1 | 15.9 | -75.9% | n/a | n/a | n/a | provisional (single-run arm) |
| peak RSS (MiB) | 1352 | 1027 | -24.1% | n/a | n/a | n/a | provisional (single-run arm) |

GPU VRAM delta median: 1092 MiB over the pre-engine baseline (device-level canon; no CPU analogue — the CPU-side memory figure is RSS).

### `smollm2-135m-instruct-q8_0`

| metric | CPU median | GPU median | GPU vs CPU | CPU spread | GPU spread | noise floor | verdict |
|---|---|---|---|---|---|---|---|
| wall P50 (ms) | 340.3 | 1471.6 | +332.4% | n/a | n/a | n/a | provisional (single-run arm) |
| wall P95 (ms) | 346.3 | 1525.0 | +340.4% | n/a | n/a | n/a | provisional (single-run arm) |
| wall P99 (ms) | 351.1 | 1549.3 | +341.2% | n/a | n/a | n/a | provisional (single-run arm) |
| ttft P50 (ms) | 7.2 | 27.5 | +281.0% | n/a | n/a | n/a | provisional (single-run arm) |
| tps P50 (tok/s) | 189.0 | 43.6 | -76.9% | n/a | n/a | n/a | provisional (single-run arm) |
| peak RSS (MiB) | 717 | 580 | -19.1% | n/a | n/a | n/a | provisional (single-run arm) |

GPU VRAM delta median: 477 MiB over the pre-engine baseline (device-level canon; no CPU analogue — the CPU-side memory figure is RSS).

Every value traces to a `summary.json` in the run directories listed above; those trace to complete `samples.jsonl` files. Nothing here is hand-typed.
