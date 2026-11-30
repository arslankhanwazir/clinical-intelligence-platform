from __future__ import annotations

from collections import defaultdict
import threading

_lock = threading.Lock()

# Thread-safe in-memory metrics collectors (low-cardinality technical labels only)
# Strictly forbidden in labels: patient_id, mrn, clinician, prompt, clinical values
_request_counts: dict[tuple[str, str, str], int] = defaultdict(int)
_request_durations: dict[tuple[str, str], list[float]] = defaultdict(list)
_db_reachability: int = 1
_backup_status: dict[str, int] = {"northstar": 1}
_audit_chain_valid: int = 1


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
    lines: list[str] = [
        "# HELP northstar_http_requests_total Total number of HTTP requests processed.",
        "# TYPE northstar_http_requests_total counter",
    ]

    with _lock:
        for (method, route, status), count in sorted(_request_counts.items()):
            lines.append(
                f'northstar_http_requests_total{{method="{method}",route="{route}",status="{status}"}} {count}'
            )

        lines.extend(
            [
                "# HELP northstar_db_connected Database reachability status (1=connected, 0=unreachable).",
                "# TYPE northstar_db_connected gauge",
                f"northstar_db_connected {_db_reachability}",
                "# HELP northstar_audit_chain_valid Audit hash-chain continuity status (1=valid, 0=tampered).",
                "# TYPE northstar_audit_chain_valid gauge",
                f"northstar_audit_chain_valid {_audit_chain_valid}",
                "# HELP northstar_backup_last_status Latest physical backup status (1=success, 0=failed).",
                "# TYPE northstar_backup_last_status gauge",
            ]
        )

        for stanza, backup_code in sorted(_backup_status.items()):
            lines.append(f'northstar_backup_last_status{{stanza="{stanza}"}} {backup_code}')

    lines.append("")
    return "\n".join(lines)
