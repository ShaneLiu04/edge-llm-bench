# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Markdown report generation: the results table is the product."""


def _ms(seconds: float | None) -> str:
    if seconds is None:
        return "n/a"
    return f"{seconds * 1000:.1f}"


def _mbi(bytes_value: int | None) -> str:
    if bytes_value is None:
        return "n/a"
    return f"{bytes_value / (1 << 20):.0f}"


def _cell(block: dict | None, key: str) -> str:
    if not block:
        return "n/a"
    value = _ms(block.get(key))
    if key == "p99" and block.get("p99_is_max"):
        return value + "*"
    if key == "p95" and block.get("p95_is_max"):
        return value + "*"
    return value


def render_report(summaries: list[dict], single_machine: bool = True) -> str:
    env = summaries[0]["env"] if summaries else {}
    lines: list[str] = []
    lines.append("# edge-llm-bench results")
    lines.append("")
    lines.append(f"- protocol: `{env.get('protocol_version', 'v2')}`"
                 f"  | prompt set: `{env.get('prompt_set_version', 'v1')}`"
                 f"  | recorded: {env.get('recorded_at_utc', 'n/a')}")
    lines.append(f"- engine: `{summaries[0]['engine_file']}`"
                 f" (sha256 `{summaries[0]['engine_sha256'][:12]}`)"
                 if summaries else "- engine: n/a")
    cpu = env.get("cpu_name") or env.get("cpu") or "n/a"
    lines.append(f"- machine: {cpu}, {env.get('cores_logical', '?')} logical cores,"
                 f" {_mbi(env.get('system_total_bytes'))} MiB RAM, {env.get('os', 'n/a')}")
    devices = [s.get("device") for s in summaries]
    if any(d and d.get("type") == "gpu" for d in devices):
        gpu = env.get("gpu") or {}
        ngl = next((d.get("requested_ngl") for d in devices
                    if d and d.get("type") == "gpu"), "n/a")
        lines.append(f"- device: GPU `{gpu.get('name', 'n/a')}`"
                     f" (driver {gpu.get('driver_version', 'n/a')}),"
                     f" requested -ngl={ngl}")
    elif devices and devices[0]:
        ngl = devices[0].get("requested_ngl")
        lines.append(f"- device: CPU (requested -ngl={ngl if ngl is not None else 'default'})")
    lines.append(f"- prompt: \"{summaries[0]['prompt']}\""
                 f"  | max_tokens={summaries[0]['max_tokens']}  | temperature=0"
                 if summaries else "")
    if single_machine:
        lines.append("")
        lines.append("> **Single-machine reference data.** These numbers describe the machine"
                     " listed above, not your hardware. Re-run the protocol locally before"
                     " citing any figure for a different machine.")
    lines.append("")
    vram_column = any(s.get("vram") is not None for s in summaries)
    header = ("| model | sha256[:12] | size MiB | ttft P50/P95 ms | tps P50 | "
              "wall P50/P95/P99 ms | peak RSS MiB |")
    if vram_column:
        header += " peak VRAM Δ MiB |"
    header += " n ok/req | failures |"
    lines.append(header)
    lines.append("|" + "---|" * (10 if vram_column else 9))
    for s in summaries:
        st = s["summary"]
        ttft = st.get("ttft")
        wall = st.get("wall")
        tps = st.get("tps")
        tps50 = f"{tps['p50']:.1f}" if tps else "n/a"
        rss_peak = s["rss"].get("os_peak_bytes") or s["rss"].get("last_bytes")
        row = ("| `{m}` | `{h}` | {sz} | {a} / {b} | {c} | "
               "{d} / {e} / {f} | {r} |")
        if vram_column:
            vram = s.get("vram") or {}
            delta = vram.get("delta_mib")
            row += " {v} |"
        else:
            delta = None
        row += " {n}/{q} | {fl} |"
        lines.append(row.format(
            m=s["model_file"],
            h=s["model_sha256"][:12],
            sz=_mbi(s["model_bytes"]),
            a=_cell(ttft, "p50"), b=_cell(ttft, "p95"),
            c=tps50,
            d=_cell(wall, "p50"), e=_cell(wall, "p95"), f=_cell(wall, "p99"),
            r=_mbi(rss_peak),
            v=("n/a" if delta is None else f"{delta:.0f}"),
            n=st["warm_ok"], q=st["warm_requested"],
            fl=st["warm_failed"],
        ))
    if vram_column:
        lines.append("")
        lines.append("VRAM Δ (protocol v3) = polled peak device-level `memory.used`"
                     " minus the pre-engine baseline captured before model load."
                     " WDDM exposes no per-process VRAM attribution, so the canon"
                     " is device-level by construction; RSS stays the host-side"
                     " engine process working set.")
    if summaries:
        from .stats import rank_position
        flagged = any(
            block.get(flag)
            for s in summaries
            for block in (s["summary"].get("ttft"), s["summary"].get("wall"))
            if block
            for flag in ("p95_is_max", "p99_is_max")
        )
        by_n: dict = {}
        for s in summaries:
            wall_stats = s["summary"].get("wall")
            if wall_stats:
                by_n.setdefault(wall_stats["n"], []).append(s["model_file"])
        if by_n:
            lines.append("")
            for n, models in sorted(by_n.items()):
                listed = ", ".join(f"`{m}`" for m in models)
                lines.append(
                    f"Nearest-rank statistics on n={n} warm samples ({listed}):"
                    f" P50 = ordered sample #{rank_position(50, n)},"
                    f" P95 = #{rank_position(95, n)},"
                    f" P99 = #{rank_position(99, n)} of {n}."
                )
            if flagged:
                lines.append("")
                lines.append(
                    "\\* at this sample size the nearest-rank index lands on the"
                    " maximum — the value IS the maximum, not a tail quantile."
                    " A labeled P99 needs n≥100, a labeled P95 needs n≥20"
                    " (protocol v2)."
                )
    lines.append("")
    lines.append("Cold-start first inference (wall, excluded from warm statistics):")
    lines.append("")
    lines.append("| model | cold wall ms |")
    lines.append("|---|---|")
    for s in summaries:
        cold = s["summary"].get("cold")
        lines.append(f"| `{s['model_file']}` | {_ms(cold['wall_s']) if cold else 'n/a'} |")
    probes = [s for s in summaries if s.get("concurrency_probe")]
    if probes:
        lines.append("")
        lines.append("Concurrency probe (same prompt, barrier-aligned clients; small-sample"
                     " statistics, so P50 and max only — no pretend percentiles):")
        lines.append("")
        lines.append("| model | clients | wall P50 ms | wall max ms | vs 1-client P50 | ok/total |")
        lines.append("|---|---|---|---|---|---|")
        for s in probes:
            p = s["concurrency_probe"]
            single = s["summary"]["wall"]["p50"] if s["summary"].get("wall") else None
            ratio = f"{p['wall_p50'] / single:.2f}x" if single and p.get("wall_p50") else "n/a"
            total = p["clients"] * p["per_client"]
            lines.append(
                f"| `{s['model_file']}` | {p['clients']} | {_ms(p.get('wall_p50'))}"
                f" | {_ms(p.get('wall_max'))} | {ratio} | {p['ok']}/{total} |"
            )
    lines.append("")
    lines.append("Every row is reproducible from `samples.jsonl` + `summary.json` in the run"
                 " directories; every failed request is recorded, never dropped. See"
                  " `docs/PROTOCOL.md` for the measurement definitions.")
    return "\n".join(lines) + "\n"

