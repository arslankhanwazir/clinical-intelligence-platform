"""M11 hardware benchmark: records host inventory and measures local model load.

Writes one JSON report. Values that cannot be read on the host are recorded as
"not_determined", never guessed. Uses only fixed, non-clinical synthetic prompts.

Usage (from services/api):
    python scripts/run_m11_hardware_benchmark.py --model llama3.2:3b --runs 20 --concurrency 2 --output ../../artifacts/m11-hardware-benchmark.json
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

SYNTHETIC_PROMPT = (
    "Synthetic non-clinical test: list three colours of the rainbow in one short sentence."
)
OLLAMA_URL = "http://127.0.0.1:11434"
BENCHMARK_VERSION = "northstar-m11-hardware-benchmark.v2"


def not_determined(reason: str) -> dict[str, str]:
    return {"status": "not_determined", "reason": reason}


def cpu_info() -> dict[str, Any]:
    info: dict[str, Any] = {
        "processor": platform.processor() or not_determined("platform returned no processor name"),
        "logical_cores": os.cpu_count() or not_determined("os.cpu_count unavailable"),
    }
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        text = cpuinfo.read_text(encoding="utf-8", errors="replace")
        flags = next((line for line in text.splitlines() if line.startswith("flags")), "")
        info["avx2"] = " avx2 " in flags
        info["avx512"] = any(" avx512" in f for f in flags.split())
    else:
        info["avx2"] = not_determined("instruction-set flags are read on Linux only in this script")
        info["avx512"] = not_determined(
            "instruction-set flags are read on Linux only in this script"
        )
    return info


def memory_info() -> dict[str, Any]:
    if platform.system() == "Windows":

        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))  # type: ignore[attr-defined]
        return {
            "total_mb": status.ullTotalPhys // (1024 * 1024),
            "available_mb": status.ullAvailPhys // (1024 * 1024),
            "memory_load_percent": status.dwMemoryLoad,
        }
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        values = {}
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(":")
            values[key] = int(rest.strip().split()[0]) // 1024
        total = values.get("MemTotal")
        available = values.get("MemAvailable")
        result: dict[str, Any] = {
            "total_mb": total if total is not None else not_determined("MemTotal unavailable"),
            "available_mb": (
                available if available is not None else not_determined("MemAvailable unavailable")
            ),
        }
        if total and available is not None:
            result["memory_load_percent"] = round((total - available) / total * 100, 1)
        return result
    return {"total_mb": not_determined("memory query not implemented for this platform")}


def _read_cpu_counters() -> tuple[float, float] | None:
    """Return cumulative (total, idle) CPU ticks for Windows or Linux."""
    if platform.system() == "Windows":

        class FileTime(ctypes.Structure):
            _fields_ = [
                ("dwLowDateTime", ctypes.c_ulong),
                ("dwHighDateTime", ctypes.c_ulong),
            ]

        idle = FileTime()
        kernel = FileTime()
        user = FileTime()
        try:
            success = ctypes.windll.kernel32.GetSystemTimes(  # type: ignore[attr-defined]
                ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
            )
        except (AttributeError, OSError):
            return None
        if not success:
            return None

        def filetime_value(value: FileTime) -> int:
            return (value.dwHighDateTime << 32) | value.dwLowDateTime

        idle_ticks = filetime_value(idle)
        total_ticks = filetime_value(kernel) + filetime_value(user)
        return float(total_ticks), float(idle_ticks)

    stat_path = Path("/proc/stat")
    if stat_path.exists():
        try:
            cpu_line = next(
                line
                for line in stat_path.read_text(encoding="utf-8").splitlines()
                if line.startswith("cpu ")
            )
            values = [int(value) for value in cpu_line.split()[1:]]
            if len(values) < 8:
                return None
            # guest and guest_nice are already included in user/nice; exclude them.
            total_ticks = sum(values[:8])
            idle_ticks = values[3] + values[4]
            return float(total_ticks), float(idle_ticks)
        except (OSError, ValueError, IndexError, StopIteration):
            return None
    return None


def _cpu_percent(
    previous: tuple[float, float] | None, current: tuple[float, float] | None
) -> float | None:
    if previous is None or current is None:
        return None
    total_delta = current[0] - previous[0]
    idle_delta = current[1] - previous[1]
    if total_delta <= 0:
        return None
    return max(0.0, min(100.0, (1.0 - idle_delta / total_delta) * 100.0))


class ResourceSampler:
    """Sample host CPU utilisation and available memory while the benchmark runs."""

    def __init__(self, interval_seconds: float) -> None:
        self.interval_seconds = interval_seconds
        self.samples: list[dict[str, float | None]] = []
        self._stop = threading.Event()
        self._previous_cpu = _read_cpu_counters()
        self._thread = threading.Thread(target=self._run, name="northstar-m11-resource-sampler")

    def start(self) -> None:
        self._thread.start()

    def _collect(self) -> None:
        current_cpu = _read_cpu_counters()
        cpu_percent = _cpu_percent(self._previous_cpu, current_cpu)
        if current_cpu is not None:
            self._previous_cpu = current_cpu

        try:
            memory = memory_info()
        except (AttributeError, OSError, ValueError):
            memory = {}
        available = memory.get("available_mb")
        self.samples.append(
            {
                "cpu_percent": cpu_percent,
                "available_memory_mb": (
                    float(available) if isinstance(available, (int, float)) else None
                ),
                "memory_load_percent": (
                    float(memory["memory_load_percent"])
                    if isinstance(memory.get("memory_load_percent"), (int, float))
                    else None
                ),
            }
        )

    def _run(self) -> None:
        while not self._stop.wait(self.interval_seconds):
            self._collect()

    def stop(self) -> dict[str, Any]:
        self._stop.set()
        self._thread.join()
        self._collect()
        cpu_values = [
            item["cpu_percent"] for item in self.samples if item["cpu_percent"] is not None
        ]
        memory_values = [
            item["available_memory_mb"]
            for item in self.samples
            if item["available_memory_mb"] is not None
        ]
        memory_load_values = [
            item["memory_load_percent"]
            for item in self.samples
            if item["memory_load_percent"] is not None
        ]
        return {
            "sample_count": len(self.samples),
            "sampling_interval_ms": round(self.interval_seconds * 1000),
            "cpu_utilization_percent_mean": (
                round(statistics.fmean(cpu_values), 1)
                if cpu_values
                else not_determined("CPU counters unavailable on this host")
            ),
            "cpu_utilization_percent_max": (
                round(max(cpu_values), 1)
                if cpu_values
                else not_determined("CPU counters unavailable on this host")
            ),
            "memory_load_percent_max": (
                round(max(memory_load_values), 1)
                if memory_load_values
                else not_determined("memory load could not be sampled")
            ),
            "available_memory_mb_min": (
                round(min(memory_values), 1)
                if memory_values
                else not_determined("available memory could not be sampled")
            ),
        }


def disk_info(path: str) -> dict[str, Any]:
    usage = shutil.disk_usage(path)
    return {
        "path": path,
        "total_gb": round(usage.total / 1e9, 1),
        "free_gb": round(usage.free / 1e9, 1),
    }


def gpu_info() -> dict[str, Any]:
    if shutil.which("nvidia-smi") is None:
        return {"status": "not_detected", "reason": "nvidia-smi not found on PATH"}
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        ).stdout.strip()
        return {"status": "detected", "devices": out.splitlines()}
    except (subprocess.SubprocessError, OSError) as exc:
        return {"status": "not_determined", "reason": str(exc)[:160]}


def model_info(client: httpx.Client, model: str) -> dict[str, Any]:
    response = client.get("/api/tags")
    response.raise_for_status()
    for item in response.json().get("models", []):
        if item.get("name") == model:
            return {
                "name": model,
                "digest": item.get("digest", not_determined("no digest reported")),
                "size_bytes": item.get("size"),
            }
    return {"name": model, "status": "not_installed"}


def percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round(pct / 100 * (len(ordered) - 1))))
    return ordered[index]


def _generate_once(client: httpx.Client, model: str) -> dict[str, Any]:
    start = time.perf_counter()
    try:
        response = client.post(
            "/api/generate",
            json={
                "model": model,
                "prompt": SYNTHETIC_PROMPT,
                "stream": False,
                "options": {"num_predict": 64},
            },
        )
        response.raise_for_status()
    except httpx.TimeoutException:
        return {"outcome": "timeout", "elapsed_ms": round((time.perf_counter() - start) * 1000, 1)}
    except httpx.HTTPError:
        return {"outcome": "error", "elapsed_ms": round((time.perf_counter() - start) * 1000, 1)}
    return {"outcome": "success", "elapsed_ms": round((time.perf_counter() - start) * 1000, 1)}


def measure(
    client: httpx.Client,
    model: str,
    runs: int,
    concurrency: int = 1,
    sample_interval_seconds: float = 0.25,
) -> dict[str, Any]:
    if runs < 1:
        raise ValueError("runs must be at least 1")
    if concurrency < 1:
        raise ValueError("concurrency must be at least 1")
    if sample_interval_seconds <= 0:
        raise ValueError("sample_interval_seconds must be greater than zero")

    actual_concurrency = min(concurrency, runs)
    sampler = ResourceSampler(sample_interval_seconds)
    sampler.start()

    # The first request may load a model or reuse an already-resident model. Do not label
    # it a cold start because the runtime's prior model residency is not controlled here.
    first_request = _generate_once(client, model)
    workload_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=actual_concurrency) as executor:
        results = list(executor.map(lambda _index: _generate_once(client, model), range(runs)))
    workload_elapsed = time.perf_counter() - workload_start
    resource_utilization = sampler.stop()

    durations = [
        float(result["elapsed_ms"]) for result in results if result["outcome"] == "success"
    ]
    timeouts = sum(result["outcome"] == "timeout" for result in results)
    errors = sum(result["outcome"] == "error" for result in results)
    summary: dict[str, Any] = {
        "runs_requested": runs,
        "runs_completed": len(durations),
        "timeouts": timeouts,
        "errors": errors,
        "concurrency": actual_concurrency,
        "first_request_status": first_request["outcome"],
        "first_request_ms": first_request["elapsed_ms"],
        "first_request_model_load_state": "unknown",
        "first_call_ms": first_request["elapsed_ms"],
        "workload_elapsed_seconds": round(workload_elapsed, 3),
        "successful_requests_per_second": (
            round(len(durations) / workload_elapsed, 2) if workload_elapsed > 0 else None
        ),
        "requests_per_second": (
            round(len(durations) / workload_elapsed, 2) if workload_elapsed > 0 else None
        ),
        "resource_utilization": resource_utilization,
        "latency_scope": "request time includes local queueing and model scheduling",
    }
    if durations:
        summary.update(
            {
                "p50_ms": round(percentile(durations, 50), 1),
                "p90_ms": round(percentile(durations, 90), 1),
                "p95_ms": round(percentile(durations, 95), 1),
                "p99_ms": round(percentile(durations, 99), 1),
                "mean_ms": round(statistics.fmean(durations), 1),
            }
        )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--runs", type=int, default=20)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--sample-interval-ms", type=int, default=250)
    parser.add_argument("--output", required=True)
    parser.add_argument("--ollama-url", default=OLLAMA_URL)
    args = parser.parse_args()

    if args.runs < 1:
        parser.error("--runs must be at least 1")
    if args.concurrency < 1:
        parser.error("--concurrency must be at least 1")
    if not 50 <= args.sample_interval_ms <= 5000:
        parser.error("--sample-interval-ms must be between 50 and 5000")

    report: dict[str, Any] = {
        "milestone": "M11",
        "benchmark_version": BENCHMARK_VERSION,
        "generated_utc": datetime.now(UTC).isoformat(),
        "python": sys.version.split()[0],
        "benchmark_config": {
            "runs": args.runs,
            "concurrency": min(args.concurrency, args.runs),
            "sample_interval_ms": args.sample_interval_ms,
            "prompt_type": "fixed synthetic non-clinical test prompt",
        },
        "host": {
            "os": platform.platform(),
            "cpu": cpu_info(),
            "memory": memory_info(),
            "storage": disk_info(str(Path.cwd().anchor or ".")),
            "gpu": gpu_info(),
        },
        "prompt_type": "fixed synthetic non-clinical test prompt",
    }
    with httpx.Client(base_url=args.ollama_url, timeout=600.0) as client:
        try:
            report["model"] = model_info(client, args.model)
        except httpx.HTTPError as exc:
            report["model"] = {
                "name": args.model,
                "status": "ollama_unreachable",
                "reason": str(exc)[:160],
            }
            report["latency"] = not_determined("model not reachable")
        else:
            if report["model"].get("status") == "not_installed":
                report["latency"] = not_determined("model not installed")
            else:
                report["latency"] = measure(
                    client,
                    args.model,
                    args.runs,
                    concurrency=args.concurrency,
                    sample_interval_seconds=args.sample_interval_ms / 1000,
                )

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report.get("latency", {}), indent=2))
    print(f"Report written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
