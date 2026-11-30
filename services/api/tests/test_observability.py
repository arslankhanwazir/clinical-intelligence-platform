from __future__ import annotations

from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.routes.health import readiness
from app.core.metrics import (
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

    # Assert no sensitive identifiers in metric labels
    assert "SYNTH-" not in content
    assert "alice" not in content.lower()
    assert "mira" not in content.lower()
    assert "mrn" not in content.lower()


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
