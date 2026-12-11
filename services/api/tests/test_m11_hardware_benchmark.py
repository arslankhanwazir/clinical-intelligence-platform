"""Benchmark helpers: percentiles, not-determined values, and a report written with a mocked model."""

import httpx
import pytest

from scripts.run_m11_hardware_benchmark import (
    SYNTHETIC_PROMPT,
    measure,
    not_determined,
    percentile,
)


def test_percentile_uses_nearest_rank_on_sorted_values() -> None:
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert percentile(values, 50) == 30.0
    assert percentile(values, 100) == 50.0
    assert percentile(values, 0) == 10.0


def test_not_determined_records_reason_instead_of_value() -> None:
    assert not_determined("no reader") == {"status": "not_determined", "reason": "no reader"}


def test_measure_counts_completed_timeouts_and_errors() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        assert request.url.path == "/api/generate"
        assert SYNTHETIC_PROMPT in request.content.decode()
        if calls["n"] == 2:
            raise httpx.ReadTimeout("slow", request=request)
        if calls["n"] == 3:
            return httpx.Response(500, json={"error": "boom"})
        return httpx.Response(200, json={"response": "ok"})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    result = measure(client, "llama3.2:3b", runs=4)
    assert result["runs_requested"] == 4
    assert result["runs_completed"] == 2
    assert result["timeouts"] == 1
    assert result["errors"] == 1
    assert "p95_ms" in result


@pytest.mark.parametrize("pct", [50, 90, 95, 99])
def test_percentiles_are_ordered(pct: int) -> None:
    values = [float(v) for v in range(1, 101)]
    assert percentile(values, pct) <= percentile(values, 100)
