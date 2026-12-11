"""Benchmark helpers: percentiles, load concurrency and synthetic report metrics."""

import threading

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
    result = measure(client, "llama3.2:3b", runs=4, sample_interval_seconds=0.01)
    assert result["runs_requested"] == 4
    assert result["runs_completed"] == 2
    assert result["timeouts"] == 1
    assert result["errors"] == 1
    assert result["first_request_status"] == "success"
    assert result["first_request_model_load_state"] == "unknown"
    assert result["first_request_ms"] is not None
    assert result["first_call_ms"] == result["first_request_ms"]
    assert result["concurrency"] == 1
    assert "p95_ms" in result
    assert "resource_utilization" in result


def test_measure_runs_concurrent_requests_and_reports_throughput() -> None:
    barrier = threading.Barrier(2, timeout=3)
    active = 0
    max_active = 0
    active_lock = threading.Lock()
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal active, max_active, calls
        with active_lock:
            calls += 1
            current_call = calls
        if current_call > 1:
            with active_lock:
                active += 1
                max_active = max(max_active, active)
            try:
                barrier.wait()
            finally:
                with active_lock:
                    active -= 1
        return httpx.Response(200, json={"response": "ok"})

    client = httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))
    result = measure(
        client,
        "llama3.2:3b",
        runs=4,
        concurrency=2,
        sample_interval_seconds=0.01,
    )
    assert result["runs_completed"] == 4
    assert result["concurrency"] == 2
    assert result["requests_per_second"] > 0
    assert result["successful_requests_per_second"] > 0
    assert max_active >= 2
    assert calls == 5  # one cold first-call request plus four measured requests



def test_linux_cpu_counters_exclude_guest_time(monkeypatch, tmp_path) -> None:
    from scripts import run_m11_hardware_benchmark as benchmark

    stat_file = tmp_path / "stat"
    stat_file.write_text(
        "cpu 100 20 30 400 50 10 15 5 999 888\\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(benchmark.platform, "system", lambda: "Linux")
    monkeypatch.setattr(
        benchmark, "Path", lambda value: stat_file if value == "/proc/stat" else tmp_path
    )
    counters = benchmark._read_cpu_counters()
    assert counters == (630.0, 450.0)


@pytest.mark.parametrize("pct", [50, 90, 95, 99])
def test_percentiles_are_ordered(pct: int) -> None:
    values = [float(v) for v in range(1, 101)]
    assert percentile(values, pct) <= percentile(values, 100)
