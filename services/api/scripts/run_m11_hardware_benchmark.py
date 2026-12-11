"""M11 hardware benchmark: records the host and measures local model latency.

Writes one JSON report. Values that cannot be read on the host are recorded as
"not_determined", never guessed. Uses only fixed, non-clinical synthetic prompts.

Usage (from services/api):
    python scripts/run_m11_hardware_benchmark.py --model llama3.2:3b --runs 20 --output ../../artifacts/m11-hardware-benchmark.json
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
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

SYNTHETIC_PROMPT = (
    "Synthetic non-clinical test: list three colours of the rainbow in one short sentence."
)
OLLAMA_URL = "http://127.0.0.1:11434"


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
        }
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        values = {}
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(":")
            values[key] = int(rest.strip().split()[0]) // 1024
        return {"total_mb": values.get("MemTotal"), "available_mb": values.get("MemAvailable")}
    return {"total_mb": not_determined("memory query not implemented for this platform")}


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


def measure(client: httpx.Client, model: str, runs: int) -> dict[str, Any]:
    durations: list[float] = []
    timeouts = 0
    errors = 0
    first_call_ms = None
    for i in range(runs):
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
            timeouts += 1
            continue
        except httpx.HTTPError:
            errors += 1
            continue
        elapsed_ms = (time.perf_counter() - start) * 1000
        if i == 0:
            first_call_ms = round(elapsed_ms, 1)
        durations.append(elapsed_ms)
    summary: dict[str, Any] = {
        "runs_requested": runs,
        "runs_completed": len(durations),
        "timeouts": timeouts,
        "errors": errors,
        "first_call_ms": first_call_ms,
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
    parser.add_argument("--output", required=True)
    parser.add_argument("--ollama-url", default=OLLAMA_URL)
    args = parser.parse_args()

    report: dict[str, Any] = {
        "milestone": "M11",
        "generated_utc": datetime.now(UTC).isoformat(),
        "python": sys.version.split()[0],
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
                report["latency"] = measure(client, args.model, args.runs)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report.get("latency", {}), indent=2))
    print(f"Report written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
