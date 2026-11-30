# bench-protocol v3

The measurement specification behind every number this tool reports.
Any change to this document requires a protocol version bump (v2 → v3);
numbers across protocol versions are not comparable, and old results must be
archived, never edited or deleted.

## Changelog

- **v3 (2026-11-30)** — GPU extension (AR-20261130). Purely additive to the
  v2 measurement semantics: wall/ttft/tps percentiles and the RSS canon keep
  identical definitions, so v2 rows remain valid v2 numbers. Adds: (a) the
  **VRAM canon** — device-level `memory.used` sampled by nvidia-smi, reported
  as a delta over a pre-engine baseline, because WDDM cannot attribute VRAM
  per process (§8.1); (b) the engine launch records `-ngl` and the run record
  carries an `offload` block when the engine self-reports layer placement
  (§4.1); (c) the environment fingerprint gains a `gpu` block and the engine
  build fingerprint (§3.1); (d) `--compare` gains a cross-device section that
  pairs CPU and GPU arms only within the same engine build and protocol
  version (§15). Existing v2 run directories (`results/run-01..03`) are kept
  in place, unedited and still labeled v2; v3 results carry
  `protocol_version: v3`. Mixing arms in one table is permitted only with the
  arm labeled on every run.
- **v2 (2026-11-30)** — statistics honesty (seventh-critique finding G1):
  warm samples default 30 → **100**; P95 added to all reports; percentile
  validity thresholds introduced (a labeled P99 needs n ≥ 100, a labeled
  P95 needs n ≥ 20 — below the threshold the nearest-rank index lands on
  the maximum, and the report must mark the value as max, not present it as
  a tail quantile; at v1's n=30 the reported "P99" was in fact the maximum
  — the same number under two names); the concurrency probe now reports
  P50 and max only (16 samples cannot support a percentile). **v1 and v2
  numbers are not comparable.**
- **v1 (2026-11-30)** — initial protocol.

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

### 3.1 GPU runs (v3)

When `-ngl N` is given, the environment fingerprint additionally carries a
`gpu` block sampled at run start: device name, driver version, total/used
VRAM, utilization. Total VRAM may change between sessions as desktop
processes come and go, so it is sampled and recorded, not assumed. The
engine's own `--version` output is parsed into an `engine_fingerprint`
(build number, commit, toolchain) recorded next to the binary hash — a
location-path-free build identity.

## 4. Engine management

The tool itself spawns `llama-server -m <model> --host 127.0.0.1 --port <free>`
and waits for HTTP 200 on `/health` (timeout 300 s). Engine default thread
count is used and recorded via the launch command. Engine stdout/stderr is
captured to `engine-<tag>.log` and kept as provenance. The engine is killed
after the last request of a run; every model gets a fresh process, so
cold-start effects are attributable to exactly one model.

### 4.1 Offload record (v3)

`-ngl N` is appended verbatim to the launch command and the summary carries
`device: {type: "gpu"|"cpu", requested_ngl: N}` (`N = 0` is a CPU control
arm on a GPU-capable binary; omitted means the v2 launch command exactly).
After the engine is stopped the log is scanned for an engine self-report of
layer placement (`offloaded X/Y layers`, or per-layer `assigned to device`
lines); when present it is recorded as `offload {layers_offloaded,
layers_total, source}`. Default-verbosity b12864 prints neither, so the
`offload` block is then `null` and the evidence for real offload is the
requested `-ngl` plus the VRAM delta of §8.1 — never an inference from the
request alone.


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
3. **warm** — `n` recorded requests (default **100**, smoke 3), issued
   serially, one after another. The default exists so that a labeled P99
   has meaning (see §9).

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

### 8.1 VRAM canon (v3, GPU runs only)

Device-level used VRAM as reported by `nvidia-smi --query-gpu=memory.used`,
sampled by a poller thread at 250 ms. nvidia-smi offers no process-lifetime
peak, so the poller's own maximum is the canon. A **baseline** is sampled
immediately before the engine process is spawned; the reported figure is
`delta_mib = peak_mib - baseline_mib`, the engine-attributable VRAM.

This is deliberately device-level: on Windows WDDM, nvidia-smi prints `N/A`
for per-process GPU memory, so per-process attribution is not available.
The baseline absorbs the desktop compositor and any other GPU clients —
`baseline_mib` is recorded so the subtraction is auditable rather than
hidden. The block also carries `last_mib`, `poll_samples`,
`poll_interval_s`, and a `caveat` string. A failed sampler is recorded as
`{"canon": ..., "error": ...}` and does not invalidate the latency data.

RSS (§8) and VRAM (§8.1) are different canons on different memory pools;
they are reported side by side, never summed or compared as if one.


## 9. Statistics

Nearest-rank percentiles, computed on sorted samples:
`index = ceil(p/100 * n) - 1`. Reported per metric: P50, P95, P99, min, max,
n. **The arithmetic mean is never reported** — latency distributions are
multimodal and means hide exactly the tails that matter.

**Percentile validity (v2):** a percentile is only labeled as such when the
sample size gives the rank meaning. A labeled **P99 needs n ≥ 100**; a
labeled **P95 needs n ≥ 20**. Below the threshold the nearest-rank index
lands on the maximum — the value IS the maximum, and the report must mark it
with an asterisk and a footnote, never present it as a tail quantile. At
v1's default n=30, the reported "P99" was in fact the maximum; this defect
is why v2 exists. Reports state the exact rank position of every percentile
they print (e.g. "P99 = ordered sample #99 of 100").

## 10. Failure handling

Any non-200 status, transport error, timeout, or zero-token stream is
recorded as a failed request with its error text (first 200 chars). Failed
requests appear in `samples.jsonl` and in the summary failure count. They are
never retried silently and never removed.

## 11. Concurrency probe (optional)

`--concurrency-probe` runs, after the warm samples, a barrier-aligned probe:
`k` threads (default 2) each issue `m` requests (default 8) with the same
prompt — 16 samples, which cannot support a percentile. Reported: probe
wall P50, probe wall max, ok/total, and the ratio of probe P50 to
single-client warm P50. The ratio is the honest cost of concurrency on
this engine and machine.

## 12. Output format

Per model, a run directory contains:

- `samples.jsonl` — one JSON line per request:
  `{"seq", "phase": "cold|warmup|warm|probe", "ok", "wall_s", "ttft_s", "tokens", "tps", "error"}`
  (probe-phase records additionally carry their client index);
- `summary.json` — full provenance block, sampling parameters, RSS block,
  per-metric nearest-rank statistics (`p50`, `p95`, `p99`, `min`, `max`, `n`,
  plus `p95_is_max` / `p99_is_max` validity flags per §9), failure list,
  optional probe block (probe statistics: P50 and max only); v3 adds
  `device`, `vram`, `offload`, and `engine_fingerprint` (§3.1/§4.1/§8.1);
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
   protocol v2 table.

## 14. Known limitations of v2

Stated here so nobody has to discover them the hard way:

1. **Background system load is not recorded.** Three same-day full runs on
   the development machine produced wall P50 spreads of up to ~20% with no
   protocol change. Cross-model differences smaller than observed run-to-run
   spread are noise. (Load accounting remains a future candidate; it did
   not make the v2 cut because v2 spent its change budget on statistical
   honesty.)
2. Single fixed prompt, single engine, greedy decoding — v2 measures the
   serving stack, not application workloads.
3. RSS is the engine process only; the client and OS page cache are out of
   scope.
4. Even at n = 100, a P99 rests on a single sample (ordered sample #99 of
   100). It is a legitimate nearest-rank quantile, but it is one
   observation; treat cross-model P99 differences below ~25% as
   unresolvable without more samples.

## 15. Cross-device comparison (v3)

`--compare` accepts roots from different arms (CPU vs GPU). Rules:

1. **Arms are paired only within the same engine build and protocol
   version.** The engine binary is the compiler of every kernel it runs; a
   CPU-vs-GPU delta that also changes the engine build confounds device with
   compiler. The correct CPU control for a GPU arm is the *same GPU-capable
   binary* run with `-ngl 0`. Roots that fail this test are listed but never
   pooled into a delta; the report says "no comparable CPU control arm"
   instead.
2. **Metrics compared across devices:** wall P50/P95/P99, ttft P50, tps P50
   (the three axes: latency, throughput, memory), and peak RSS. Each is
   adjudicated against the larger within-arm run-to-run spread — the same
   noise-floor discipline as §9's cross-model rule.
3. **Memory has two canons, not one comparison.** CPU memory is process RSS
   (§8); GPU memory is device VRAM delta (§8.1). VRAM is reported as
   information for GPU runs and explicitly has no CPU analogue; it is never
   placed in a "who wins" delta against RSS.
4. **A single run per arm cannot support a cross-device verdict.** When
   either arm has fewer than two runs, the verdict is labeled *provisional*
   — never *resolves*.
5. A cross-device result whose delta sits inside the noise floor must be
   reported as "no difference resolvable on this machine", not as a win.
   On a 0.5B model, "GPU is not faster here" is a legitimate, publishable
   conclusion when the data says so.

