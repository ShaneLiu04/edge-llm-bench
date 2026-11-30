"""Markdown report generation: the results table is the product."""
from typing import List, Optional


def _ms(seconds: Optional[float]) -> str:
    if seconds is None:
        return "n/a"
    return f"{seconds * 1000:.1f}"


def _mbi(bytes_value: Optional[int]) -> str:
    if bytes_value is None:
        return "n/a"
    return f"{bytes_value / (1 << 20):.0f}"


def _cell(block: Optional[dict], key: str) -> str:
    if not block:
        return "n/a"
    return _ms(block.get(key))


def render_report(summaries: List[dict], single_machine: bool = True) -> str:
    env = summaries[0]["env"] if summaries else {}
    lines: List[str] = []
    lines.append("# edge-llm-bench results")
    lines.append("")
    lines.append(f"- protocol: `{env.get('protocol_version', 'v1')}`"
                 f"  | prompt set: `{env.get('prompt_set_version', 'v1')}`"
                 f"  | recorded: {env.get('recorded_at_utc', 'n/a')}")
    lines.append(f"- engine: `{summaries[0]['engine_file']}`"
                 f" (sha256 `{summaries[0]['engine_sha256'][:12]}`)"
                 if summaries else "- engine: n/a")
    cpu = env.get("cpu_name") or env.get("cpu") or "n/a"
    lines.append(f"- machine: {cpu}, {env.get('cores_logical', '?')} logical cores,"
                 f" {_mbi(env.get('system_total_bytes'))} MiB RAM, {env.get('os', 'n/a')}")
    lines.append(f"- prompt: \"{summaries[0]['prompt']}\""
                 f"  | max_tokens={summaries[0]['max_tokens']}  | temperature=0"
                 if summaries else "")
    if single_machine:
        lines.append("")
        lines.append("> **Single-machine reference data.** These numbers describe the machine"
                     " listed above, not your hardware. Re-run the protocol locally before"
                     " citing any figure for a different machine.")
    lines.append("")
    lines.append("| model | sha256[:12] | size MiB | ttft P50/P99 ms | tps P50 | wall P50/P99 ms | peak RSS MiB | n ok/req | failures |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for s in summaries:
        st = s["summary"]
        ttft = st.get("ttft")
        wall = st.get("wall")
        tps = st.get("tps")
        tps50 = f"{tps['p50']:.1f}" if tps else "n/a"
        rss_peak = s["rss"].get("os_peak_bytes") or s["rss"].get("last_bytes")
        lines.append(
            "| `{m}` | `{h}` | {sz} | {a} / {b} | {c} | {d} / {e} | {r} | {n}/{q} | {f} |".format(
                m=s["model_file"],
                h=s["model_sha256"][:12],
                sz=_mbi(s["model_bytes"]),
                a=_cell(ttft, "p50"), b=_cell(ttft, "p99"),
                c=tps50,
                d=_cell(wall, "p50"), e=_cell(wall, "p99"),
                r=_mbi(rss_peak),
                n=st["warm_ok"], q=st["warm_requested"],
                f=st["warm_failed"],
            )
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
        lines.append("Concurrency probe (same prompt, barrier-aligned clients):")
        lines.append("")
        lines.append("| model | clients | wall P50 ms | wall P99 ms | vs 1-client P50 | ok/total |")
        lines.append("|---|---|---|---|---|---|")
        for s in probes:
            p = s["concurrency_probe"]
            single = s["summary"]["wall"]["p50"] if s["summary"].get("wall") else None
            ratio = f"{p['wall_p50'] / single:.2f}x" if single and p.get("wall_p50") else "n/a"
            total = p["clients"] * p["per_client"]
            lines.append(
                f"| `{s['model_file']}` | {p['clients']} | {_ms(p.get('wall_p50'))}"
                f" | {_ms(p.get('wall_p99'))} | {ratio} | {p['ok']}/{total} |"
            )
    lines.append("")
    lines.append("Every row is reproducible from `samples.jsonl` + `summary.json` in the run"
                 " directories; every failed request is recorded, never dropped. See"
                 " `docs/PROTOCOL.md` for the measurement definitions.")
    return "\n".join(lines) + "\n"
