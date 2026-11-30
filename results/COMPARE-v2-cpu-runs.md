# edge-llm-bench cross-run comparison

- runs compared: 3 (run-01, run-02, run-03)
- protocol: v2 | all values from per-run `summary.json`

> The run-to-run spread below **is this machine's noise floor**. A cross-model delta smaller than the spread is not a finding — it is noise wearing a finding's clothes.

## wall P50 (ms), per run

| model | run-01 | run-02 | run-03 | spread |
|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 792.6 | 840.0 | 817.4 | 6.0% |
| `qwen2.5-0.5b-instruct-q8_0` | 849.4 | 868.8 | 864.9 | 2.3% |
| `smollm2-135m-instruct-q8_0` | 344.3 | 400.1 | 316.2 | 26.5% |

## wall P95 (ms), per run

| model | run-01 | run-02 | run-03 | spread |
|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 867.9 | 1417.9 | 842.4 | 68.3% |
| `qwen2.5-0.5b-instruct-q8_0` | 967.5 | 935.4 | 889.1 | 8.8% |
| `smollm2-135m-instruct-q8_0` | 360.2 | 419.0 | 348.1 | 20.4% |

## wall P99 (ms), per run

| model | run-01 | run-02 | run-03 | spread |
|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 886.5 | 1495.7 | 848.0 | 76.4% |
| `qwen2.5-0.5b-instruct-q8_0` | 1101.4 | 945.4 | 948.8 | 16.5% |
| `smollm2-135m-instruct-q8_0` | 374.9 | 432.0 | 354.2 | 22.0% |

## ttft P50 (ms), per run

| model | run-01 | run-02 | run-03 | spread |
|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 15.4 | 16.4 | 15.6 | 6.9% |
| `qwen2.5-0.5b-instruct-q8_0` | 15.9 | 16.2 | 16.0 | 1.6% |
| `smollm2-135m-instruct-q8_0` | 7.5 | 8.2 | 6.9 | 18.7% |

## peak RSS (MiB), per run

| model | run-01 | run-02 | run-03 | spread |
|---|---|---|---|---|
| `qwen2.5-0.5b-instruct-q4_k_m` | 864.4 | 864.9 | 864.2 | 0.1% |
| `qwen2.5-0.5b-instruct-q8_0` | 960.8 | 961.1 | 960.8 | 0.0% |
| `smollm2-135m-instruct-q8_0` | 366.4 | 366.2 | 366.7 | 0.1% |

## Cross-model deltas vs the noise floor

Delta = pooled median of model B relative to model A. Noise floor = the larger run-to-run spread of the two. A delta resolves only when it exceeds the noise floor.

### `qwen2.5-0.5b-instruct-q4_k_m` vs `qwen2.5-0.5b-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | +5.8% | 6.0% | WITHIN NOISE |
| wall P95 | +7.8% | 68.3% | WITHIN NOISE |
| wall P99 | +7.0% | 76.4% | WITHIN NOISE |
| ttft P50 | +2.6% | 6.9% | WITHIN NOISE |
| peak RSS | +11.2% | 0.1% | resolves |

### `qwen2.5-0.5b-instruct-q4_k_m` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -57.9% | 26.5% | resolves |
| wall P95 | -58.5% | 68.3% | WITHIN NOISE |
| wall P99 | -57.7% | 76.4% | WITHIN NOISE |
| ttft P50 | -52.1% | 18.7% | resolves |
| peak RSS | -57.6% | 0.1% | resolves |

### `qwen2.5-0.5b-instruct-q8_0` vs `smollm2-135m-instruct-q8_0`

| metric | delta | noise floor | verdict |
|---|---|---|---|
| wall P50 | -60.2% | 26.5% | resolves |
| wall P95 | -61.5% | 20.4% | resolves |
| wall P99 | -60.5% | 22.0% | resolves |
| ttft P50 | -53.3% | 18.7% | resolves |
| peak RSS | -61.9% | 0.1% | resolves |

Every value traces to a `summary.json` in the run directories listed above; those trace to complete `samples.jsonl` files. Nothing here is hand-typed.
