from __future__ import annotations

from collections import defaultdict
import json
import os
from pathlib import Path
import threading
import time

_lock = threading.Lock()

_LATENCY_BUCKETS: tuple[float, ...] = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)

# Thread-safe in-memory metrics collectors (low-cardinality technical labels only)
# Strictly forbidden in labels: patient_id, mrn, clinician, prompt, clinical values
_request_counts: dict[tuple[str, str, str], int] = defaultdict(int)
_request_duration_buckets: dict[tuple[str, str], list[int]] = defaultdict(
    lambda: [0] * len(_LATENCY_BUCKETS)
)
_request_duration_sums: dict[tuple[str, str], float] = defaultdict(float)
_request_duration_counts: dict[tuple[str, str], int] = defaultdict(int)
_db_reachability: int = -1  # -1 = unverified, 1 = connected, 0 = unreachable
_backup_status: dict[str, int] = {"northstar": -1}  # -1 = unverified, 1 = success, 0 = failed
_audit_chain_valid: int = -1  # -1 = unverified, 1 = valid, 0 = tampered



def record_http_request(method: str, route: str, status_code: int, duration_seconds: float) -> None:
    """Record an HTTP request metric with low-cardinality route template labels."""
    # Ensure route is a generic template, not containing IDs
    safe_route = route or "unknown"
    safe_status = str(status_code)
    safe_method = method.upper()

    duration = max(0.0, float(duration_seconds))
    route_key = (safe_method, safe_route)

    with _lock:
        _request_counts[(safe_method, safe_route, safe_status)] += 1
        bucket_counts = _request_duration_buckets[route_key]
        for index, bound in enumerate(_LATENCY_BUCKETS):
            if duration <= bound:
                bucket_counts[index] += 1
        _request_duration_sums[route_key] += duration
        _request_duration_counts[route_key] += 1


def set_db_reachability(reachable: bool) -> None:
    global _db_reachability
    with _lock:
        _db_reachability = 1 if reachable else 0


def set_audit_chain_validity(valid: bool) -> None:
    global _audit_chain_valid
    with _lock:
        _audit_chain_valid = 1 if valid else 0


def set_backup_status(stanza: str, success: bool) -> None:
    with _lock:
        _backup_status[stanza] = 1 if success else 0


def generate_prometheus_metrics() -> str:
    """Render metrics in standard Prometheus exposition format (text/plain; version=0.0.4)."""
    # Check physical backup status from filesystem if available
    status_file = Path(
        os.environ.get(
            "NORTHSTAR_BACKUP_STATUS", "/var/lib/northstar/backup/last_backup_status.json"
        )
    )
    if status_file.is_file():
        try:
            with open(status_file, "r", encoding="utf-8") as f:
                st = json.load(f)
            completed_at = st.get("completed_at")
            stanza_status = -1
            if st.get("status") == "failed":
                stanza_status = 0
            elif (
                st.get("status") == "success"
                and st.get("stanza") == "northstar"
                and st.get("type") in ("full", "diff", "incr")
                and isinstance(completed_at, (int, float))
                and not isinstance(completed_at, bool)
            ):
                age_seconds = time.time() - float(completed_at)
                stanza_status = 1 if 0 <= age_seconds <= 26 * 3600 else 0
            with _lock:
                _backup_status["northstar"] = stanza_status
        except Exception:
            with _lock:
                _backup_status["northstar"] = -1

    lines: list[str] = [
        "# HELP northstar_http_requests_total Total number of HTTP requests processed.",
        "# TYPE northstar_http_requests_total counter",
    ]

    with _lock:
        for (method, route, status), count in sorted(_request_counts.items()):
            lines.append(
                f'northstar_http_requests_total{{method="{method}",route="{route}",status="{status}"}} {count}'
            )

        if _request_duration_counts:
            lines.extend(
                [
                    "# HELP northstar_http_request_duration_seconds HTTP request duration in seconds.",
                    "# TYPE northstar_http_request_duration_seconds histogram",
                ]
            )
            for method_route, bucket_counts in sorted(_request_duration_buckets.items()):
                method, route = method_route
                count = _request_duration_counts[method_route]
                total_sum = _request_duration_sums[method_route]

                for bound, bucket_count in zip(_LATENCY_BUCKETS, bucket_counts, strict=True):
                    lines.append(
                        f'northstar_http_request_duration_seconds_bucket{{method="{method}",route="{route}",le="{bound}"}} {bucket_count}'
                    )
                lines.append(
                    f'northstar_http_request_duration_seconds_bucket{{method="{method}",route="{route}",le="+Inf"}} {count}'
                )
                lines.append(
                    f'northstar_http_request_duration_seconds_sum{{method="{method}",route="{route}"}} {total_sum:.6f}'
                )
                lines.append(
                    f'northstar_http_request_duration_seconds_count{{method="{method}",route="{route}"}} {count}'
                )

        lines.extend(
            [
                "# HELP northstar_db_connected Database reachability status (1=connected, 0=unreachable, -1=unverified).",
                "# TYPE northstar_db_connected gauge",
                f"northstar_db_connected {_db_reachability}",
                "# HELP northstar_audit_chain_valid Audit hash-chain continuity status (1=valid, 0=tampered, -1=unverified).",
                "# TYPE northstar_audit_chain_valid gauge",
                f"northstar_audit_chain_valid {_audit_chain_valid}",
                "# HELP northstar_backup_last_status Latest physical backup status (1=success, 0=failed, -1=unverified).",
                "# TYPE northstar_backup_last_status gauge",
            ]
        )

        for stanza, backup_code in sorted(_backup_status.items()):
            lines.append(f'northstar_backup_last_status{{stanza="{stanza}"}} {backup_code}')

    lines.append("")
    return "\n".join(lines)
