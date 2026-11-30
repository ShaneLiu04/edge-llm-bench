# Reproducing the CPU-vs-GPU results end to end

This document is the recipe for every number in `results/run-gpu-01..03` and
`results/run-cpu-ngl0-01..03` (protocol v3). Everything below was actually
executed on the development machine unless explicitly marked
**[not verified on this machine]**.

## 1. Hardware / software prerequisites

| item | value used here | notes |
|---|---|---|
| GPU | NVIDIA Quadro RTX 5000 (Turing, sm_75), 16 GiB | any CUDA-capable GPU works; numbers will differ |
| driver | 556.18 (reports CUDA 12.5) | must be ≥ the CUDA runtime's minimum (see below) |
| CUDA runtime | 12.4 (bundled by the engine zip) | driver 556.18 ≥ 550.54 minimum for 12.4, so it loads |
| GPU mode | WDDM (desktop GPU, also drives the display) | per-process VRAM attribution unavailable — see §5 |
| OS | Windows 10/11 x64 | |
| Python | ≥ 3.10, zero third-party runtime deps | |

Full fingerprint of the session that produced the committed data:
`results/gpu-env-snapshot-20261130.json` (raw `nvidia-smi`, `--list-devices`
and `--version` output, captured programmatically). Every run additionally
carries its own `env` (with `gpu` block), `engine_fingerprint`, `device` and
`launch_cmd` in its `summary.json`.

## 2. Getting the engine (no local nvcc needed)

The tool benchmarks `llama-server`; it does not build it. Prebuilt binaries
come from <https://github.com/ggml-org/llama.cpp/releases>. The version used
here:

- release **b12864** (commit `2924a0e26`)
- `llama-b12864-bin-win-cuda-12.4-x64.zip` (354.5 MiB) — engine binaries
- `cudart-llama-bin-win-cuda-12.4-x64.zip` (373.3 MiB) — CUDA runtime DLLs;
  without them `--list-devices` prints `(none)` and the CUDA backend silently
  does not exist. **Both zips are required.**
- fallback chain if CUDA fails: `*-bin-win-vulkan-x64.zip`, then the plain
  CPU build. Do not fabricate GPU numbers if the device never appears.

Extraction (both zips into the same directory):

```powershell
Expand-Archive llama-b12864-bin-win-cuda-12.4-x64.zip  -DestinationPath D:\emb\.tools\llamacpp-cuda-build
Expand-Archive cudart-llama-bin-win-cuda-12.4-x64.zip  -DestinationPath D:\emb\.tools\llamacpp-cuda-build
```

Verification, in order — a GPU run started before step 3 passes is not a GPU
run:

```powershell
D:\emb\.tools\llamacpp-cuda-build\llama-server.exe --version        # build 12864, commit 2924a0e26
D:\emb\.tools\llamacpp-cuda-build\llama-server.exe --list-devices   # must list CUDA0
```

Expected: `CUDA0: Quadro RTX 5000 (16383 MiB, 15265 MiB free)`.

Downloads through a corporate proxy may truncate; verify the zip opens
before extracting, and re-download on failure (curl `-C -` resumes).

## 3. Offload evidence (before believing any `-ngl 99` number)

The engine at default verbosity does not print how many layers it actually
offloaded (verified: b12864 logs neither `offloaded X/Y layers` nor per-layer
assignment at `-lv 3`). One-time capability probe per model, with debug
logging, in a throwaway process that is **not** part of any measured run
(debug logging perturbs timing):

```powershell
llama-server.exe -m <model.gguf> --host 127.0.0.1 --port 18801 -ngl 99 -lv 5
# then grep the log for 'assigned to device'
```

Evidence captured this way (kept in `results/offload-evidence/`):
qwen2.5-0.5b q4_k_m and q8_0 — 50 layer-tensor groups assigned to `CUDA0`,
0 to CPU; smollm2-135m q8_0 — 62 to `CUDA0`, 0 to CPU. Full offload
confirmed. In the measured runs themselves, the evidence for offload is the
requested `-ngl 99` plus the nvidia-smi VRAM delta (protocol v3 §4.1/§8.1).

## 4. The measured runs (exact commands)

GPU arm (3 rounds):

```powershell
python -m edge_llm_bench `
  --engine D:\emb\.tools\llamacpp-cuda-build\llama-server.exe `
  --model D:\emb\.tools\models\qwen2.5-0.5b-instruct-q4_k_m.gguf `
  --model D:\emb\.tools\models\qwen2.5-0.5b-instruct-q8_0.gguf `
  --model D:\emb\.tools\models\smollm2-135m-instruct-q8_0.gguf `
  --ngl 99 --concurrency-probe --out results\run-gpu-0N
```

CPU control arm — **the same GPU-capable binary with `-ngl 0`**, not a
separate CPU build: this is what isolates the device as the only changed
variable (protocol v3 §15.1):

```powershell
python -m edge_llm_bench `
  --engine D:\emb\.tools\llamacpp-cuda-build\llama-server.exe `
  --model <same three models> `
  --ngl 0 --concurrency-probe --out results\run-cpu-ngl0-0N
```

Shared parameters (identical to the v2 CPU baseline recipe): prompt
"Explain in one short paragraph why the sky is blue.", temperature 0,
max_tokens 64, warmup 2, warm n=100, concurrency probe 2×8.

Comparison:

```powershell
python -m edge_llm_bench --compare `
  results\run-gpu-01 results\run-gpu-02 results\run-gpu-03 `
  results\run-cpu-ngl0-01 results\run-cpu-ngl0-02 results\run-cpu-ngl0-03
```

First-time CUDA startup costs to expect (measured here): `/health` can take
up to ~60 s on a cold engine (CUDA context + weight upload), and the very
first request triggers CUDA-graph build (~26 s once, absorbed by the cold
and warmup requests, never by warm samples).

## 5. Reading the memory numbers

- **RSS** = host working set of the engine process (protocol §8). On GPU
  runs it drops (weights live in VRAM) but does not disappear (serving
  stack, context objects).
- **VRAM delta** (§8.1) = polled peak device-level `memory.used` minus a
  baseline sampled before the engine spawns. On WDDM, nvidia-smi cannot
  attribute VRAM per process (it prints `N/A` in the process table), so
  device-level minus baseline is the honest canon. The baseline (desktop
  compositor etc., ~810 MiB here) is recorded in every `vram` block.
- VRAM and RSS are different pools; the compare output never places them in
  one delta.

## 6. The finding, and its boundary

On this machine (Windows WDDM desktop, Quadro RTX 5000), full GPU offload
of 0.5B/135M models is **3.6–4.6× slower end to end** than the same binary
on CPU (wall P50 +274% to +363%, tps −75% to −79%, every delta far beyond
the noise floor — see `results/COMPARE.md`). GPU runs also have a much
tighter noise floor (0.8–7.5%) than CPU runs (1.3–16.2%), and they amplify
the q8_0-vs-q4_k_m latency cost from "within noise" (CPU) to +29%
resolving (GPU).

Interpretation (labeled as interpretation, not measurement): with models
this small, per-token kernels are launch-bound, and WDDM adds
kernel-submission latency on a GPU that is simultaneously driving the
display. What this data does **not** say: anything about Linux/TCC mode,
batched serving, models large enough to saturate the GPU, or newer
architectures.

## 7. Server-grade GPU configuration suggestions

**[not verified on this machine]** — none of the following was measured
here; treat as hypotheses to test with the same protocol, not as results.

1. **Prefer Linux (or Windows TCC) over WDDM for serving.** WDDM's
   submission path and the shared desktop workload are prime suspects for
   the per-token overhead above. On Linux, verify with the identical
   `-ngl 99` vs `-ngl 0` design before trusting any cross-OS claim.
2. **Size the GPU to the model, not the other way round.** A 0.5B q4 model
   occupies ~1 GiB VRAM including context; a 16 GiB card is idle capacity
   at this scale. GPUs start paying off when the model no longer fits
   comfortably in host memory bandwidth regimes — measure the crossover
   with this tool rather than assuming it.
3. **Pin and isolate**: dedicated GPU (no display attached), pinned
   clocks (`nvidia-smi -lgc`), ECC trade-offs recorded in the env
   fingerprint, background GPU load sampled before and during the run.
4. **Batch before you offload.** The concurrency probe shows the engine
   serializing requests; admission control + batching on the serving side
   matters more than device choice at this model size.
5. Record driver, CUDA runtime, GPU model, and WDDM/TCC mode in every
   published table — this session shows two runs of "the same model on a
   GPU" can differ by 4× purely from stack context.

## 8. Environment fingerprint template

Copy this block into any externally published result and fill every line
(see `results/gpu-env-snapshot-20261130.json` for a worked example):

```text
GPU:            <name, e.g. Quadro RTX 5000 16 GiB>
driver:         <nvidia-smi driver_version>
CUDA runtime:   <engine build's cudart version, e.g. 12.4>
GPU mode:       <WDDM / TCC / Linux>
display load:   <is the GPU driving a display? baseline memory.used>
engine:         <llama.cpp build + commit + sha256[:12]>
offload:        <-ngl value + evidence (log lines or VRAM delta)>
protocol:       <bench-protocol version>
```
