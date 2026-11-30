# bench-protocol v1

The measurement specification behind every number this tool reports.
Any change to this document requires a protocol version bump (v1 → v2);
numbers across protocol versions are not comparable, and old results must be
archived, never edited or deleted.

## 1. Philosophy

Benchmark repositories live or die on trust. This protocol exists to make
cherry-picking structurally impossible:

- every request ever issued is written to `samples.jsonl`, including failures;
- summary statistics are derived from the full sample set, never from a
  hand-picked subset;
- bad results stay in the report. They may be annotated, never removed;
- the recipe of every number (engine binary, model file, prompt, parameters,
  machine, timestamp) is recorded next to the number itself.

## 2. Scope

In scope: latency and memory behavior of a single LLM inference engine
(llama.cpp `llama-server`) serving GGUF models on one machine.

Out of scope: output quality, model rankings, leaderboards, multi-engine
comparisons (v1 fixes the engine), throughput under high fan-in.

## 3. Environment registration

Every run records, per model: OS (`platform.platform()`), CPU string, logical
core count, system RAM total, Python version, tool version, protocol version,
prompt-set version, UTC timestamp. Model and engine binaries are hashed with
streaming SHA-256; the full engine launch command line is stored verbatim.

## 4. Engine management

The tool itself spawns `llama-server -m <model> --host 127.0.0.1 --port <free>`
and waits for HTTP 200 on `/health` (timeout 300 s). Engine default thread
count is used and recorded via the launch command. Engine stdout/stderr is
captured to `engine-<tag>.log` and kept as provenance. The engine is killed
after the last request of a run; every model gets a fresh process, so
cold-start effects are attributable to exactly one model.

## 5. Request specification

One fixed prompt (prompt set v1), sent as a streaming
`POST /v1/chat/completions` with:

- `temperature: 0` (greedy, for run-to-run stability),
- `max_tokens: 64` (v1 default; 32 in smoke mode),
- `stream: true`.

The prompt text is recorded verbatim in every summary. Multiple prompts per
run are deliberately not part of v1.

## 6. Sampling procedure

Per model, in order:

1. **cold** — exactly one request, issued immediately after `/health` turns
   green. Recorded separately; never mixed into warm statistics.
2. **warmup** — 2 unrecorded requests (1 in smoke mode) to settle caches,
   allocator and branch predictors.
3. **warm** — `n` recorded requests (default 30, smoke 3), issued serially,
   one after another.

## 7. Timing definitions

Wall clock (`time.perf_counter`) only. Engine-reported timings are never used.

- `wall_s` — from immediately before the HTTP call to stream end.
- `ttft_s` — to the first SSE event carrying non-empty
  `choices[0].delta.content`.
- **token** — one SSE `data:` event with non-empty `choices[0].delta.content`.
  Comment lines (`: ping`) and non-`data:` lines are ignored;
  `data: [DONE]` terminates the stream.
- `tps` — `(tokens - 1) / (wall_s - ttft_s)`. **Undefined** when a response
  produced fewer than two tokens or the division degenerates; undefined
  samples are excluded from tps statistics and counted in `tps_undefined`.

A response with zero content tokens is a failure, not a fast answer.

## 8. Memory canon

Resident set of the engine process, i.e. the working set:

- Windows: `WorkingSetSize` / `PeakWorkingSetSize` via `GetProcessMemoryInfo`;
- Linux: `VmRSS` / `VmHWM` from `/proc/<pid>/status`.

A poller thread samples at 50 ms; the reported peak is the OS-reported
lifetime peak (`PeakWorkingSetSize` / `VmHWM`), so spikes between polls cannot
be missed. Reported fields: canon name, last sample, OS peak, poll count.

Note the canon is process memory: for instruct models it is routinely much
larger than the weight file (KV cache, compute buffers). That gap is a
finding, not a bug.

## 9. Statistics

Nearest-rank percentiles, computed on sorted samples:
`index = ceil(p/100 * n) - 1`. Reported per metric: P50, P99, min, max, n.
**The arithmetic mean is never reported** — latency distributions are
multimodal and means hide exactly the tails that matter.

## 10. Failure handling

Any non-200 status, transport error, timeout, or zero-token stream is
recorded as a failed request with its error text (first 200 chars). Failed
requests appear in `samples.jsonl` and in the summary failure count. They are
never retried silently and never removed.

## 11. Concurrency probe (optional)

`--concurrency-probe` runs, after the warm samples, a barrier-aligned probe:
`k` threads (default 2) each issue `m` requests (default 8) with the same
prompt. Reported: per-probe wall P50/P99, ok/total, and the ratio of probe
P50 to single-client warm P50. The ratio is the honest cost of concurrency
on this engine and machine.

## 12. Output format

Per model, a run directory contains:

- `samples.jsonl` — one JSON line per request:
  `{"seq", "phase": "cold|warmup|warm|probe", "ok", "wall_s", "ttft_s", "tokens", "tps", "error"}`
  (probe-phase records additionally carry their client index);
- `summary.json` — full provenance block, sampling parameters, RSS block,
  per-metric nearest-rank statistics, failure list, optional probe block;
- `engine-<tag>.log` — engine output for the run.

`REPORT.md` in the output root renders the comparison table from the
summaries. The table is a view; `samples.jsonl` is the truth.

## 13. Anti-cherry-picking rules

1. Publishing a summary without its `samples.jsonl` is a protocol violation.
2. Editing or deleting any recorded sample after the fact is a protocol
   violation. Annotation by appending is the only permitted correction.
3. Results produced under a modified protocol must say so, with the protocol
   version, in the report header.
4. A results table without at least the possibility of bad news in it
   (failures column, undefined-tps counter, cold-start section) is not a
   protocol v1 table.

## 14. Known limitations of v1

Stated here so nobody has to discover them the hard way:

1. **Background system load is not recorded.** Three same-day full runs on
   the development machine produced wall P50 spreads of up to ~20% with no
   protocol change. Cross-model differences smaller than observed run-to-run
   spread are noise. (Load accounting is a v2 candidate.)
2. Single fixed prompt, single engine, greedy decoding — v1 measures the
   serving stack, not application workloads.
3. RSS is the engine process only; the client and OS page cache are out of
   scope.
