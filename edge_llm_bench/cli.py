# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Command line entry point."""
import argparse
import os
import sys

from . import PROTOCOL_VERSION
from .compare import compare_runs
from .prompts import PROMPT_V1
from .report import render_report
from .runner import run_model


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="edge-llm-bench",
        description="Reproducible, honest benchmarks for small LLMs - "
                    "every number carries its provenance.",
    )
    parser.add_argument("--engine", help="path to llama-server binary")
    parser.add_argument("--model", action="append",
                        help="path to a .gguf model file (repeatable)")
    parser.add_argument("--compare", nargs="+", metavar="RUN_ROOT",
                        help="compare N existing run roots instead of benchmarking:"
                             " prints per-run values, run-to-run spread (the noise"
                             " floor), and cross-model deltas vs that floor;"
                             " writes COMPARE.md into the first root")
    parser.add_argument("--out", default="results", help="output root directory")
    parser.add_argument(
        "--n", type=int, default=100,
        help="warm samples per model (protocol v2 default 100: a labeled P99 needs n>=100)",
    )
    parser.add_argument("--warmup", type=int, default=2, help="unrecorded warmup requests")
    parser.add_argument("--max-tokens", type=int, default=64)
    parser.add_argument("--smoke", action="store_true",
                        help="fast sanity run: n=3, warmup=1, max_tokens=32")
    parser.add_argument("--concurrency-probe", action="store_true",
                        help="additionally run a 2-client barrier-aligned probe on every model")
    parser.add_argument("--probe-clients", type=int, default=2)
    parser.add_argument("--probe-per-client", type=int, default=8)
    parser.add_argument("--ngl", type=int, default=None,
                        help="GPU layers to offload (llama-server -ngl). 0 runs"
                             " the same binary CPU-only as a control arm; N > 0"
                             " offloads up to N layers and records the protocol"
                             " v3 VRAM canon. Omit to keep the v2 launch command.")
    parser.add_argument("--export-submission", metavar="RUN_ROOT",
                        help="instead of benchmarking, export a run root as a"
                             " self-certifying results submission JSON (schema"
                             " edge-llm-bench-submission/1): percentiles, params,"
                             " device/engine fingerprints, model hashes and a"
                             " SHA-256 anchor of every samples.jsonl")
    parser.add_argument("--submission-manifest", action="append", default=[],
                        metavar="MODEL=PATH",
                        help="gguf-verify manifest to embed for MODEL"
                             " (repeatable, used with --export-submission)")
    parser.add_argument("--submission-out", default=None,
                        help="submission output path (default: RUN_ROOT/submission.json)")
    parser.add_argument("--verify-submission", metavar="SUBMISSION.json",
                        help="instead of benchmarking, adjudicate a submission:"
                             " re-derives every percentile from the raw samples"
                             " (same stats code path), checks the samples sha256"
                             " anchors, sample/failure counts and gguf-verify"
                             " record consistency. Exit 0 verified / 1 failed /"
                             " 2 cannot adjudicate")
    parser.add_argument("--samples-root", default=None,
                        help="where to find <MODEL>/samples.jsonl for"
                             " --verify-submission (default: next to the"
                             " submission JSON, under samples/)")
    parser.add_argument("--model-dir", default=None,
                        help="optional directory of model .gguf files:"
                             " intake additionally re-hashes each model file"
                             " against the submission")
    parser.add_argument("--matrix", nargs="?", const="results/submissions",
                        metavar="SUBMISSIONS_DIR",
                        help="instead of benchmarking, aggregate every"
                             " submission under DIR (default"
                             " results/submissions) into a device-x-model"
                             " wall-P50 matrix; writes results/MATRIX.md")
    args = parser.parse_args(argv)

    if args.matrix:
        from .matrix import write_matrix

        out = os.path.join(args.out, "MATRIX.md")
        text = write_matrix(args.matrix, out)
        sys.stdout.write(text)
        print(f"[bench] matrix written: {out}", flush=True)
        return 0

    if args.verify_submission:
        from .intake import render_report as render_intake_report
        from .intake import verify_submission, write_verdict_json

        verdict, checks, _ = verify_submission(
            args.verify_submission, args.samples_root, args.model_dir)
        sys.stdout.write(render_intake_report(
            args.verify_submission, checks, verdict))
        write_verdict_json(args.verify_submission, checks, verdict)
        return verdict

    if args.export_submission:
        from .submission import write_submission

        manifests = {}
        for item in args.submission_manifest:
            if "=" not in item:
                parser.error(f"--submission-manifest expects MODEL=PATH, got {item!r}")
            model, path = item.split("=", 1)
            manifests[model] = path
        run_root = os.path.normpath(args.export_submission)
        out_path = args.submission_out or os.path.join(run_root, "submission.json")
        write_submission(run_root, out_path, manifests or None)
        print(f"[bench] submission written: {out_path}", flush=True)
        return 0

    if args.compare:
        report = compare_runs(args.compare)
        first = os.path.normpath(args.compare[0])
        parent = os.path.dirname(first) or first
        out_path = os.path.join(parent, "COMPARE.md")
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(report)
        print(f"[bench] comparison written: {out_path}", flush=True)
        return 0

    if not args.engine or not args.model:
        parser.error("--engine and --model are required unless --compare is used")

    n_warm, n_warmup, max_tokens = args.n, args.warmup, args.max_tokens
    if args.smoke:
        n_warm, n_warmup, max_tokens = 3, 1, 32

    summaries = []
    device_label = (f"GPU ngl={args.ngl}" if args.ngl else (
        f"CPU ngl={args.ngl}" if args.ngl == 0 else "CPU (engine default)"))
    for model_path in args.model:
        model_tag = os.path.splitext(os.path.basename(model_path))[0]
        out_dir = os.path.join(args.out, model_tag)
        print(f"[bench] {model_tag}: {device_label}, engine up, running protocol"
              f" {PROTOCOL_VERSION} (cold 1 + warmup {n_warmup} + warm {n_warm})",
              flush=True)
        summary = run_model(
            engine_path=args.engine,
            model_path=model_path,
            out_dir=out_dir,
            prompt=PROMPT_V1,
            n_warm=n_warm,
            n_warmup=n_warmup,
            max_tokens=max_tokens,
            concurrency_probe=args.concurrency_probe,
            probe_clients=args.probe_clients,
            probe_per_client=args.probe_per_client,
            ngl=args.ngl,
        )
        st = summary["summary"]
        wall = st.get("wall")
        ttft = st.get("ttft")
        vram = summary.get("vram")
        vram_s = (f", vram delta {vram['delta_mib']} MiB"
                  if vram and vram.get("delta_mib") is not None else "")
        print(f"[bench] {model_tag}: ok {st['warm_ok']}/{st['warm_requested']}, "
              f"wall P50 {_ms(wall['p50']) if wall else 'n/a'}, "
              f"ttft P50 {_ms(ttft['p50']) if ttft else 'n/a'}{vram_s}", flush=True)
        summaries.append(summary)

    report = render_report(summaries)
    report_path = os.path.join(args.out, "REPORT.md")
    os.makedirs(args.out, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(report)
    print(f"[bench] report written: {report_path}", flush=True)
    return 0


def _ms(seconds: float | None) -> str:
    return f"{seconds * 1000:.1f}" if seconds is not None else "n/a"


if __name__ == "__main__":
    sys.exit(main())
