# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""VRAM canon (protocol v3): nvidia-smi parsing and the delta-over-baseline poller."""
from edge_llm_bench import vram


def test_parse_query_used_plain_number():
    assert vram.parse_query_used("809") == 809


def test_parse_query_used_with_unit():
    assert vram.parse_query_used("809 MiB") == 809


def test_parse_query_used_garbage_is_none():
    assert vram.parse_query_used("N/A") is None
    assert vram.parse_query_used("") is None
    assert vram.parse_query_used("No devices were found") is None


def test_parse_gpu_query_csv():
    text = (
        "name, driver_version, memory.total [MiB], memory.used [MiB], "
        "utilization.gpu [%]\n"
        "Quadro RTX 5000, 556.18, 16384 MiB, 809 MiB, 22 %"
    )
    env = vram.parse_gpu_query(text)
    assert env["name"] == "Quadro RTX 5000"
    assert env["driver_version"] == "556.18"
    assert env["memory_total_mib"] == 16384
    assert env["memory_used_mib"] == 809
    assert env["utilization_pct"] == 22


def test_parse_gpu_query_empty_is_none():
    assert vram.parse_gpu_query("") is None
    assert vram.parse_gpu_query("nvidia-smi : command not found") is None


def test_poller_tracks_peak_and_delta():
    readings = iter([900, 1150, 1100, None])
    poller = vram.VramPoller(baseline_mib=809, query=lambda: next(readings, None))
    poller._sample()
    poller._sample()
    poller._sample()
    poller._sample()  # None reading must not crash nor count
    result = poller.stop()
    assert result["canon"] == "nvidia-smi memory.used"
    assert result["baseline_mib"] == 809
    assert result["peak_mib"] == 1150
    assert result["delta_mib"] == 1150 - 809
    assert result["last_mib"] == 1100
    assert result["poll_samples"] == 3


def test_poller_never_sampled_reports_none_peak():
    readings = iter([None])
    poller = vram.VramPoller(baseline_mib=None, query=lambda: next(readings, None))
    poller._sample()
    result = poller.stop()
    assert result["peak_mib"] is None
    assert result["delta_mib"] is None
    assert result["poll_samples"] == 0
