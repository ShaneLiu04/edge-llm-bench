import pytest

from edge_llm_bench.stats import percentile_nearest_rank, summarize_run


def test_percentile_basic_nearest_rank():
    assert percentile_nearest_rank([1, 2, 3, 4], 50) == 2
    assert percentile_nearest_rank([1, 2, 3, 4], 100) == 4
    assert percentile_nearest_rank([1, 2, 3, 4], 1) == 1


def test_percentile_p99_of_100_samples():
    samples = list(range(1, 101))
    assert percentile_nearest_rank(samples, 99) == 99
    assert percentile_nearest_rank(samples, 50) == 50


def test_percentile_order_independent():
    assert percentile_nearest_rank([4, 1, 3, 2], 50) == 2


def test_percentile_rejects_empty_and_bad_p():
    with pytest.raises(ValueError):
        percentile_nearest_rank([], 50)
    with pytest.raises(ValueError):
        percentile_nearest_rank([1.0], 0)
    with pytest.raises(ValueError):
        percentile_nearest_rank([1.0], 101)


def _sample(seq, phase, ok=True, wall=1.0, ttft=0.1, tokens=10, tps=10.0, error=None):
    return {"seq": seq, "phase": phase, "ok": ok, "wall_s": wall, "ttft_s": ttft,
            "tokens": tokens, "tps": tps, "error": error}


def test_summarize_run_counts_failures_never_drops():
    records = (
        [_sample(0, "cold", wall=5.0)]
        + [_sample(i, "warmup") for i in range(1, 3)]
        + [_sample(3, "warm", wall=1.0)]
        + [_sample(4, "warm", ok=False, error="boom", tps=None)]
        + [_sample(5, "warm", wall=2.0)]
    )
    st = summarize_run(records)
    assert st["warm_requested"] == 3
    assert st["warm_ok"] == 2
    assert st["warm_failed"] == 1
    assert st["failures"] == [{"error": "boom"}]
    assert st["wall"]["p50"] == 1.0
    assert st["wall"]["p99"] == 2.0
    assert st["cold"]["wall_s"] == 5.0


def test_summarize_run_excludes_undefined_tps():
    records = (
        [_sample(0, "cold")]
        + [_sample(1, "warm", tps=10.0)]
        + [_sample(2, "warm", tokens=1, tps=None)]
    )
    st = summarize_run(records)
    assert st["tps"]["n"] == 1
    assert st["tps"]["p50"] == 10.0
    assert st["tps_undefined"] == 1


def test_summarize_run_all_failed():
    records = [_sample(0, "cold"), _sample(1, "warm", ok=False, error="x", tps=None)]
    st = summarize_run(records)
    assert st["wall"] is None
    assert st["warm_failed"] == 1
