# edge-llm-bench cross-run comparison

- runs compared: 6 (run-01, run-02, run-03, run-cpu-ngl0-01, run-cpu-ngl0-02, run-cpu-ngl0-03)
- protocols: v2, v3 | all values from per-run `summary.json`
- **runs span multiple protocol versions**: existing v2 metrics kept identical semantics in v3, but engine-build differences must be stated before citing any cross-run delta.

> The run-to-run spread below **is this machine's noise floor**. A cross-model delta smaller than the spread is not a finding — it is noise wearing a finding's clothes.

## wall P50 (ms), per run

| model | run-01 | run-02 | run-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 792.6 | 840.0 | 817.4 | 827.0 | 835.5 | 842.6 | 6.3% |
| `qwen2.5-0.5b-instruct-q8_0` | 849.4 | 868.8 | 864.9 | 971.2 | 835.6 | 870.1 | 16.2% |
| `smollm2-135m-instruct-q8_0` | 344.3 | 400.1 | 316.2 | 340.3 | 359.4 | 347.3 | 26.5% |

## wall P95 (ms), per run

| model | run-01 | run-02 | run-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 867.9 | 1417.9 | 842.4 | 852.1 | 880.8 | 866.3 | 68.3% |
| `qwen2.5-0.5b-instruct-q8_0` | 967.5 | 935.4 | 889.1 | 982.3 | 888.2 | 917.6 | 10.6% |
| `smollm2-135m-instruct-q8_0` | 360.2 | 419.0 | 348.1 | 346.3 | 367.9 | 359.0 | 21.0% |

## wall P99 (ms), per run

| model | run-01 | run-02 | run-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 886.5 | 1495.7 | 848.0 | 898.3 | 891.9 | 869.0 | 76.4% |
| `qwen2.5-0.5b-instruct-q8_0` | 1101.4 | 945.4 | 948.8 | 986.9 | 900.9 | 968.9 | 22.3% |
| `smollm2-135m-instruct-q8_0` | 374.9 | 432.0 | 354.2 | 351.1 | 374.2 | 365.3 | 23.0% |

## ttft P50 (ms), per run

| model | run-01 | run-02 | run-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 15.4 | 16.4 | 15.6 | 15.4 | 15.3 | 15.4 | 7.6% |
| `qwen2.5-0.5b-instruct-q8_0` | 15.9 | 16.2 | 16.0 | 17.4 | 15.5 | 15.9 | 12.3% |
| `smollm2-135m-instruct-q8_0` | 7.5 | 8.2 | 6.9 | 7.2 | 7.6 | 7.4 | 18.7% |

## tps P50 (tok/s), per run

| model | run-01 | run-02 | run-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 77.2 | 72.8 | 74.8 | 77.6 | 76.8 | 76.2 | 6.6% |
| `qwen2.5-0.5b-instruct-q8_0` | 75.5 | 73.8 | 74.2 | 66.1 | 76.8 | 73.8 | 16.2% |
| `smollm2-135m-instruct-q8_0` | 186.9 | 160.6 | 203.3 | 189.0 | 179.1 | 185.3 | 26.6% |

## peak RSS (MiB), per run

| model | run-01 | run-02 | run-03 | run-cpu-ngl0-01 | run-cpu-ngl0-02 | run-cpu-ngl0-03 | spread |
|---|---|---|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 864.4 | 864.9 | 864.2 | 1267.5 | 1267.2 | 1267.8 | 46.7% |
| `qwen2.5-0.5b-instruct-q8_0` | 960.8 | 961.1 | 960.8 | 1352.0 | 1353.2 | 1353.5 | 40.9% |
| `smollm2-135m-instruct-q8_0` | 366.4 | 366.2 | 366.7 | 716.8 | 711.8 | 711.8 | 95.7% |

## Cross-model deltas vs the noise floor

Delta = pooled median of model B relative to model A. Noise floor = the larger run-to-run spread of the two. A delta resolves only when it exceeds the noise floor. Deltas are computed within an arm only: pooled CPU and GPU numbers would compare devices, not models.

### `qwen2.5-0.5b-instruct-q4_k_m` vs `qwen2.5-0.5b-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | +4.3% | 16.2% | WITHIN NOISE |
| wall P95 | +6.8% | 68.3% | WITHIN NOISE |
| wall P99 | +7.8% | 76.4% | WITHIN NOISE |
| ttft P50 | +3.4% | 12.3% | WITHIN NOISE |
| tps P50 | -3.2% | 16.2% | WITHIN NOISE |
| peak RSS | +8.5% | 46.7% | WITHIN NOISE |

_No metric on this pair survives the noise floor. That is a legitimate result — report it as such._

### `qwen2.5-0.5b-instruct-q4_k_m` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -58.4% | 26.5% | resolves |
| wall P95 | -58.5% | 68.3% | WITHIN NOISE |
| wall P99 | -58.4% | 76.4% | WITHIN NOISE |
| ttft P50 | -52.0% | 18.7% | resolves |
| tps P50 | +143.3% | 26.6% | resolves |
| peak RSS | -49.4% | 95.7% | WITHIN NOISE |

### `qwen2.5-0.5b-instruct-q8_0` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -60.1% | 26.5% | resolves |
| wall P95 | -61.2% | 21.0% | resolves |
| wall P99 | -61.4% | 23.0% | resolves |
| ttft P50 | -53.5% | 18.7% | resolves |
| tps P50 | +151.4% | 26.6% | resolves |
| peak RSS | -53.4% | 95.7% | WITHIN NOISE |

Every value traces to a `summary.json` in the run directories listed above; those trace to complete `samples.jsonl` files. Nothing here is hand-typed.
