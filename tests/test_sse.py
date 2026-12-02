# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT

from edge_llm_bench.sse import parse_sse


def _lines(*events):
    return [e.encode("utf-8") for e in events]


def test_tokens_counted_from_content_deltas():
    stream = _lines(
        'data: {"choices":[{"delta":{"role":"assistant"}}]}',
        'data: {"choices":[{"delta":{"content":"Hel"}}]}',
        'data: {"choices":[{"delta":{"content":"lo"}}]}',
        "data: [DONE]",
    )
    events = list(parse_sse(stream))
    tokens = [e for e in events if e[0] == "token"]
    assert len(tokens) == 2
    assert tokens[0] == ("token", "Hel")
    assert events[-1] == ("done", None)


def test_comments_and_non_data_lines_ignored():
    stream = _lines(
        ": ping",
        "",
        "event: message",
        'data: {"choices":[{"delta":{"content":"x"}}]}',
        "data: [DONE]",
    )
    events = list(parse_sse(stream))
    assert [e[0] for e in events] == ["token", "done"]


def test_malformed_json_reported_stream_continues():
    stream = _lines(
        "data: {broken",
        'data: {"choices":[{"delta":{"content":"ok"}}]}',
        "data: [DONE]",
    )
    events = list(parse_sse(stream))
    kinds = [e[0] for e in events]
    assert kinds == ["malformed", "token", "done"]


def test_non_object_json_payload_is_malformed_not_crash():
    # `data: 42` is valid JSON with the wrong shape: an anomaly to record,
    # never an AttributeError that kills the run.
    stream = _lines(
        "data: 42",
        'data: {"choices":[{"delta":{"content":"ok"}}]}',
        "data: [DONE]",
    )
    events = list(parse_sse(stream))
    assert [e[0] for e in events] == ["malformed", "token", "done"]


def test_wrong_shape_choice_and_delta_are_meta_not_crash():
    stream = _lines(
        'data: {"choices": ["oops"]}',
        'data: {"choices":[{"delta": "not-a-dict"}]}',
        'data: {"choices":[{"delta":{"content":"ok"}}]}',
        "data: [DONE]",
    )
    events = list(parse_sse(stream))
    assert [e[0] for e in events] == ["meta", "meta", "token", "done"]


def test_done_terminates_parse():
    stream = _lines(
        "data: [DONE]",
        'data: {"choices":[{"delta":{"content":"after"}}]}',
    )
    events = list(parse_sse(stream))
    assert events == [("done", None)]
