from __future__ import annotations

from collections import defaultdict
import json
import os
from pathlib import Path
import threading
import time

_lock = threading.Lock()

# Thread-safe in-memory metrics collectors (low-cardinality technical labels only)
# Strictly forbidden in labels: patient_id, mrn, clinician, prompt, clinical values
_request_counts: dict[tuple[str, str, str], int] = defaultdict(int)
_request_durations: dict[tuple[str, str], list[float]] = defaultdict(list)
_db_reachability: int = -1  # -1 = unverified, 1 = connected, 0 = unreachable
_backup_status: dict[str, int] = {"northstar": -1}  # -1 = unverified, 1 = success, 0 = failed
_audit_chain_valid: int = -1  # -1 = unverified, 1 = valid, 0 = tampered

_LATENCY_BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)


def record_http_request(method: str, route: str, status_code: int, duration_seconds: float) -> None:
    """Record an HTTP request metric with low-cardinality route template labels."""
    # Ensure route is a generic template, not containing IDs
    safe_route = route or "unknown"
    safe_status = str(status_code)
    safe_method = method.upper()

    with _lock:
        _request_counts[(safe_method, safe_route, safe_status)] += 1
        durations = _request_durations[(safe_method, safe_route)]
        durations.append(duration_seconds)
        # Keep last 500 samples for basic stats
        if len(durations) > 500:
            del durations[0:100]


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

        if _request_durations:
            lines.extend(
                [
                    "# HELP northstar_http_request_duration_seconds HTTP request duration in seconds.",
                    "# TYPE northstar_http_request_duration_seconds histogram",
                ]
            )
            for (method, route), durations in sorted(_request_durations.items()):
                if not durations:
                    continue
                sorted_d = sorted(durations)
                count = len(sorted_d)
                total_sum = sum(sorted_d)

                for bound in _LATENCY_BUCKETS:
                    b_count = sum(1 for d in sorted_d if d <= bound)
                    lines.append(
                        f'northstar_http_request_duration_seconds_bucket{{method="{method}",route="{route}",le="{bound}"}} {b_count}'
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
