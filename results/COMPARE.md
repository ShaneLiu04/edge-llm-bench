# edge-llm-bench cross-run comparison

- runs compared: 6 (run-gpu-01, run-gpu-02, run-gpu-03, run-cpu-ngl0-01, run-cpu-ngl0-02, run-cpu-ngl0-03)
- protocols: v3 | all values from per-run `summary.json`

> The run-to-run spread below **is this machine's noise floor**. A cross-model delta smaller than the spread is not a finding — it is noise wearing a finding's clothes.

## wall P50 (ms), per run

| model | run-gpu-01 | run-gpu-02 | run-gpu-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 3095.5 | 3127.6 | 3127.4 | 827.0 | 835.5 | 842.6 | 278.2% |
| `qwen2.5-0.5b-instruct-q8_0` | 4021.8 | 4094.2 | 4032.4 | 971.2 | 835.6 | 870.1 | 390.0% |
| `smollm2-135m-instruct-q8_0` | 1471.6 | 1489.7 | 1478.8 | 340.3 | 359.4 | 347.3 | 337.7% |

## wall P95 (ms), per run

| model | run-gpu-01 | run-gpu-02 | run-gpu-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 3162.2 | 3225.7 | 3192.3 | 852.1 | 880.8 | 866.3 | 278.6% |
| `qwen2.5-0.5b-instruct-q8_0` | 4097.8 | 4161.5 | 4099.9 | 982.3 | 888.2 | 917.6 | 368.5% |
| `smollm2-135m-instruct-q8_0` | 1525.0 | 1537.1 | 1535.1 | 346.3 | 367.9 | 359.0 | 343.9% |

## wall P99 (ms), per run

| model | run-gpu-01 | run-gpu-02 | run-gpu-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 3192.8 | 3247.4 | 3250.3 | 898.3 | 891.9 | 869.0 | 274.0% |
| `qwen2.5-0.5b-instruct-q8_0` | 4124.2 | 4213.5 | 4134.4 | 986.9 | 900.9 | 968.9 | 367.7% |
| `smollm2-135m-instruct-q8_0` | 1549.3 | 1543.5 | 1553.8 | 351.1 | 374.2 | 365.3 | 342.5% |

## ttft P50 (ms), per run

| model | run-gpu-01 | run-gpu-02 | run-gpu-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 52.3 | 56.3 | 54.9 | 15.4 | 15.3 | 15.4 | 268.8% |
| `qwen2.5-0.5b-instruct-q8_0` | 63.6 | 64.3 | 63.1 | 17.4 | 15.5 | 15.9 | 314.8% |
| `smollm2-135m-instruct-q8_0` | 27.5 | 28.1 | 27.9 | 7.2 | 7.6 | 7.4 | 289.4% |

## tps P50 (tok/s), per run

| model | run-gpu-01 | run-gpu-02 | run-gpu-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 19.7 | 19.5 | 19.5 | 77.6 | 76.8 | 76.2 | 297.7% |
| `qwen2.5-0.5b-instruct-q8_0` | 15.9 | 15.6 | 15.9 | 66.1 | 76.8 | 73.8 | 390.8% |
| `smollm2-135m-instruct-q8_0` | 43.6 | 43.0 | 43.2 | 189.0 | 179.1 | 185.3 | 339.6% |

## peak RSS (MiB), per run

| model | run-gpu-01 | run-gpu-02 | run-gpu-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 936.5 | 936.3 | 936.9 | 1267.5 | 1267.2 | 1267.8 | 35.4% |
| `qwen2.5-0.5b-instruct-q8_0` | 1026.8 | 1027.5 | 1027.8 | 1352.0 | 1353.2 | 1353.5 | 31.8% |
| `smollm2-135m-instruct-q8_0` | 579.7 | 579.5 | 579.5 | 716.8 | 711.8 | 711.8 | 23.7% |

## peak VRAM delta (MiB), per run

| model | run-gpu-01 | run-gpu-02 | run-gpu-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 964.0 | 965.0 | 965.0 | n/a | n/a | n/a | 0.1% |
| `qwen2.5-0.5b-instruct-q8_0` | 1092.0 | 1092.0 | 1092.0 | n/a | n/a | n/a | 0.0% |
| `smollm2-135m-instruct-q8_0` | 477.0 | 480.0 | 480.0 | n/a | n/a | n/a | 0.6% |

## Cross-model deltas vs the noise floor

Delta = pooled median of model B relative to model A. Noise floor = the larger run-to-run spread of the two. A delta resolves only when it exceeds the noise floor. Deltas are computed within an arm only: pooled CPU and GPU numbers would compare devices, not models.

### CPU arm (run-cpu-ngl0-01, run-cpu-ngl0-02, run-cpu-ngl0-03)

### `qwen2.5-0.5b-instruct-q4_k_m` vs `qwen2.5-0.5b-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | +4.1% | 16.2% | WITHIN NOISE |
| wall P95 | +5.9% | 10.6% | WITHIN NOISE |
| wall P99 | +8.6% | 9.5% | WITHIN NOISE |
| ttft P50 | +3.1% | 12.3% | WITHIN NOISE |
| tps P50 | -3.9% | 16.2% | WITHIN NOISE |
| peak RSS | +6.8% | 0.1% | resolves |

### `qwen2.5-0.5b-instruct-q4_k_m` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -58.4% | 5.6% | resolves |
| wall P95 | -58.6% | 6.2% | resolves |
| wall P99 | -59.0% | 6.6% | resolves |
| ttft P50 | -52.2% | 5.2% | resolves |
| tps P50 | +141.3% | 5.5% | resolves |
| peak RSS | -43.8% | 0.7% | resolves |

### `qwen2.5-0.5b-instruct-q8_0` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -60.1% | 16.2% | resolves |
| wall P95 | -60.9% | 10.6% | resolves |
| wall P99 | -62.3% | 9.5% | resolves |
| ttft P50 | -53.7% | 12.3% | resolves |
| tps P50 | +151.2% | 16.2% | resolves |
| peak RSS | -47.4% | 0.7% | resolves |

### GPU arm (run-gpu-01, run-gpu-02, run-gpu-03)

### `qwen2.5-0.5b-instruct-q4_k_m` vs `qwen2.5-0.5b-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | +28.9% | 1.8% | resolves |
| wall P95 | +28.4% | 2.0% | resolves |
| wall P99 | +27.3% | 2.2% | resolves |
| ttft P50 | +15.8% | 7.5% | resolves |
| tps P50 | -18.8% | 1.7% | resolves |
| peak RSS | +9.7% | 0.1% | resolves |
| peak VRAM delta | +13.2% | 0.1% | resolves |

### `qwen2.5-0.5b-instruct-q4_k_m` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -52.7% | 1.2% | resolves |
| wall P95 | -51.9% | 2.0% | resolves |
| wall P99 | -52.3% | 1.8% | resolves |
| ttft P50 | -49.1% | 7.5% | resolves |
| tps P50 | +121.3% | 1.5% | resolves |
| peak RSS | -38.1% | 0.1% | resolves |
| peak VRAM delta | -50.3% | 0.6% | resolves |

### `qwen2.5-0.5b-instruct-q8_0` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -63.3% | 1.8% | resolves |
| wall P95 | -62.6% | 1.6% | resolves |
| wall P99 | -62.5% | 2.2% | resolves |
| ttft P50 | -56.1% | 2.2% | resolves |
| tps P50 | +172.5% | 1.7% | resolves |
| peak RSS | -43.6% | 0.1% | resolves |
| peak VRAM delta | -56.0% | 0.6% | resolves |

## Cross-device comparison (CPU vs GPU)

Arms are paired only within the same engine build and protocol version. Delta = GPU median relative to CPU median; noise floor = the larger within-arm run-to-run spread. VRAM has no CPU analogue and appears as information only.

### `qwen2.5-0.5b-instruct-q4_k_m`

| metric | CPU median | GPU median | GPU vs CPU | CPU spread | GPU spread | noise floor | verdict |
|---|---|---|---|---|---|---|---|
| wall P50 (ms) | 835.5 | 3127.4 | +274.3% | 1.9% | 1.0% | 1.9% | resolves |
| wall P95 (ms) | 866.3 | 3192.3 | +268.5% | 3.4% | 2.0% | 3.4% | resolves |
| wall P99 (ms) | 891.9 | 3247.4 | +264.1% | 3.4% | 1.8% | 3.4% | resolves |
| ttft P50 (ms) | 15.4 | 54.9 | +255.4% | 1.3% | 7.5% | 7.5% | resolves |
| tps P50 (tok/s) | 76.8 | 19.5 | -74.6% | 1.9% | 0.8% | 1.9% | resolves |
| peak RSS (MiB) | 1267 | 936 | -26.1% | 0.0% | 0.1% | 0.1% | resolves |

GPU VRAM delta median: 965 MiB over the pre-engine baseline (device-level canon; no CPU analogue — the CPU-side memory figure is RSS).

### `qwen2.5-0.5b-instruct-q8_0`

| metric | CPU median | GPU median | GPU vs CPU | CPU spread | GPU spread | noise floor | verdict |
|---|---|---|---|---|---|---|---|
| wall P50 (ms) | 870.1 | 4032.4 | +363.4% | 16.2% | 1.8% | 16.2% | resolves |
| wall P95 (ms) | 917.6 | 4099.9 | +346.8% | 10.6% | 1.6% | 10.6% | resolves |
| wall P99 (ms) | 968.9 | 4134.4 | +326.7% | 9.5% | 2.2% | 9.5% | resolves |
| ttft P50 (ms) | 15.9 | 63.6 | +299.1% | 12.3% | 2.0% | 12.3% | resolves |
| tps P50 (tok/s) | 73.8 | 15.9 | -78.5% | 16.2% | 1.7% | 16.2% | resolves |
| peak RSS (MiB) | 1353 | 1028 | -24.1% | 0.1% | 0.1% | 0.1% | resolves |

GPU VRAM delta median: 1092 MiB over the pre-engine baseline (device-level canon; no CPU analogue — the CPU-side memory figure is RSS).

### `smollm2-135m-instruct-q8_0`

| metric | CPU median | GPU median | GPU vs CPU | CPU spread | GPU spread | noise floor | verdict |
|---|---|---|---|---|---|---|---|
| wall P50 (ms) | 347.3 | 1478.8 | +325.8% | 5.6% | 1.2% | 5.6% | resolves |
| wall P95 (ms) | 359.0 | 1535.1 | +327.6% | 6.2% | 0.8% | 6.2% | resolves |
| wall P99 (ms) | 365.3 | 1549.3 | +324.1% | 6.6% | 0.7% | 6.6% | resolves |
| ttft P50 (ms) | 7.4 | 27.9 | +278.5% | 5.2% | 2.2% | 5.2% | resolves |
| tps P50 (tok/s) | 185.3 | 43.2 | -76.7% | 5.5% | 1.5% | 5.5% | resolves |
| peak RSS (MiB) | 712 | 580 | -18.6% | 0.7% | 0.0% | 0.7% | resolves |

GPU VRAM delta median: 480 MiB over the pre-engine baseline (device-level canon; no CPU analogue — the CPU-side memory figure is RSS).

Every value traces to a `summary.json` in the run directories listed above; those trace to complete `samples.jsonl` files. Nothing here is hand-typed.
