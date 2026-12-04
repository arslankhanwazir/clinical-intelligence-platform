from __future__ import annotations

import json
from pathlib import Path
import time
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.routes.health import readiness
from app.core.metrics import (
    generate_prometheus_metrics,
    record_http_request,
    set_audit_chain_validity,
    set_backup_status,
    set_db_reachability,
)
from app.main import app

client = TestClient(app)


def test_liveness_endpoint():
    response = client.get("/health/live")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "alive"


def test_readiness_endpoint_healthy():
    response = client.get("/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["database"] == "reachable"


def test_readiness_endpoint_fails_closed_when_database_unreachable():
    failing_db = MagicMock()
    failing_db.execute.side_effect = ConnectionRefusedError("Simulated DB connection failure")

    try:
        readiness(db=failing_db)
        raise AssertionError("Expected HTTPException 503")
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 503
        assert exc.detail == "Core dependency unavailable"
        # Assert no sensitive connection details leaked
        assert "Simulated" not in exc.detail
        assert "password" not in exc.detail


def test_metrics_endpoint_accessible_via_loopback():
    record_http_request("GET", "/api/v1/encounters/{id}", 200, 0.045)
    set_db_reachability(True)
    set_audit_chain_validity(True)
    set_backup_status("northstar", True)

    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    content = response.text

    assert "northstar_http_requests_total" in content
    assert "northstar_db_connected 1" in content
    assert "northstar_audit_chain_valid 1" in content
    assert "northstar_backup_last_status" in content
    assert "northstar_http_request_duration_seconds_bucket" in content
    assert "northstar_http_request_duration_seconds_sum" in content
    assert "northstar_http_request_duration_seconds_count" in content

    # Assert no sensitive identifiers in metric labels
    assert "SYNTH-" not in content
    assert "alice" not in content.lower()
    assert "mira" not in content.lower()
    assert "mrn" not in content.lower()


def test_latency_histogram_uses_cumulative_monotonic_buckets():
    route = "/__m11_histogram_cumulative_test__"
    record_http_request("GET", route, 200, 0.005)
    record_http_request("GET", route, 200, 0.05)
    record_http_request("GET", route, 200, 20.0)

    first_scrape = generate_prometheus_metrics()
    assert (
        f'northstar_http_request_duration_seconds_bucket{{method="GET",route="{route}",le="0.01"}} 1'
        in first_scrape
    )
    assert (
        f'northstar_http_request_duration_seconds_bucket{{method="GET",route="{route}",le="0.025"}} 1'
        in first_scrape
    )
    assert (
        f'northstar_http_request_duration_seconds_bucket{{method="GET",route="{route}",le="0.05"}} 2'
        in first_scrape
    )
    assert (
        f'northstar_http_request_duration_seconds_bucket{{method="GET",route="{route}",le="+Inf"}} 3'
        in first_scrape
    )

    # Scraping does not consume or reduce cumulative observations.
    second_scrape = generate_prometheus_metrics()
    assert second_scrape == first_scrape

    record_http_request("GET", route, 200, 0.02)
    third_scrape = generate_prometheus_metrics()
    assert (
        f'northstar_http_request_duration_seconds_bucket{{method="GET",route="{route}",le="0.025"}} 2'
        in third_scrape
    )
    assert (
        f'northstar_http_request_duration_seconds_bucket{{method="GET",route="{route}",le="+Inf"}} 4'
        in third_scrape
    )


def test_metrics_endpoint_forbidden_for_external_untrusted_hosts():
    # Test with custom client host that is not loopback and no internal token
    external_client = TestClient(app, client=("198.51.100.55", 43210))
    response = external_client.get("/metrics")
    assert response.status_code == 403
    assert "restricted" in response.json()["detail"].lower()

    # Allowed with internal monitoring header
    response_with_header = external_client.get(
        "/metrics", headers={"X-Internal-Monitoring": "true"}
    )
    assert response_with_header.status_code == 200


def test_metrics_truthful_backup_status_from_json(tmp_path: Path, monkeypatch):
    status_file = tmp_path / "last_backup_status.json"
    monkeypatch.setenv("NORTHSTAR_BACKUP_STATUS", str(status_file))

    # 1. Fresh successful backup
    status_file.write_text(
        json.dumps(
            {
                "status": "success",
                "stanza": "northstar",
                "type": "full",
                "completed_at": time.time() - 3600,
            }
        ),
        encoding="utf-8",
    )
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert 'northstar_backup_last_status{stanza="northstar"} 1' in resp.text

    # 2. Failed backup
    status_file.write_text(
        json.dumps(
            {
                "status": "failed",
                "stanza": "northstar",
                "type": "diff",
                "completed_at": time.time() - 60,
            }
        ),
        encoding="utf-8",
    )
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert 'northstar_backup_last_status{stanza="northstar"} 0' in resp.text

    # 3. Stale backup (> 26 hours)
    status_file.write_text(
        json.dumps(
            {
                "status": "success",
                "stanza": "northstar",
                "type": "full",
                "completed_at": time.time() - (30 * 3600),
            }
        ),
        encoding="utf-8",
    )
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert 'northstar_backup_last_status{stanza="northstar"} 0' in resp.text
