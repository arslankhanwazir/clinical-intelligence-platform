from __future__ import annotations

import io
import json
import logging

from fastapi.testclient import TestClient

from app.core.logging import ZeroPHIJsonFormatter
from app.main import app

CANARY_PATIENT_NAME = "CANARY_PATIENT_ALICE_SMITH_999"
CANARY_MRN = "CANARY_MRN_888777666"
CANARY_BEARER_TOKEN = "CANARY_SECRET_JWT_TOKEN_ABC123XYZ"
CANARY_CLINICAL_NOTE = "CANARY_CONFIDENTIAL_CLINICAL_DIAGNOSIS_NOTE"


def test_zero_phi_formatter_omits_sensitive_fields():
    formatter = ZeroPHIJsonFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Clinical service transaction completed",
        args=(),
        exc_info=None,
    )

    # Attach allowlisted and sensitive fields
    record.__dict__["request_id"] = "req-123"
    record.__dict__["route_template"] = "/api/v1/patients/{id}"
    record.__dict__["http_method"] = "GET"
    record.__dict__["status_code"] = 200
    record.__dict__["patient_name"] = CANARY_PATIENT_NAME
    record.__dict__["mrn"] = CANARY_MRN
    record.__dict__["token"] = CANARY_BEARER_TOKEN
    record.__dict__["clinical_note"] = CANARY_CLINICAL_NOTE

    formatted_json = formatter.format(record)
    parsed = json.loads(formatted_json)

    # Verify allowlisted fields exist
    assert parsed["service"] == "northstar-api"
    assert parsed["request_id"] == "req-123"
    assert parsed["route_template"] == "/api/v1/patients/{id}"
    assert parsed["http_method"] == "GET"
    assert parsed["status_code"] == 200

    # Verify sensitive fields are strictly absent
    assert "patient_name" not in parsed
    assert "mrn" not in parsed
    assert "token" not in parsed
    assert "clinical_note" not in parsed

    # Assert canaries do not appear anywhere in serialized log
    assert CANARY_PATIENT_NAME not in formatted_json
    assert CANARY_MRN not in formatted_json
    assert CANARY_BEARER_TOKEN not in formatted_json
    assert CANARY_CLINICAL_NOTE not in formatted_json


def test_request_logging_middleware_does_not_leak_canaries():
    # Capture log output during real test client request
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(ZeroPHIJsonFormatter())

    app_logger = logging.getLogger("app.main")
    app_logger.setLevel(logging.INFO)
    app_logger.addHandler(handler)

    try:
        client = TestClient(app)
        headers = {
            "Authorization": f"Bearer {CANARY_BEARER_TOKEN}",
            "X-Patient-MRN": CANARY_MRN,
            "X-Patient-Name": CANARY_PATIENT_NAME,
        }
        # Send request with sensitive canaries in headers and path
        response = client.get(
            f"/api/v1/patients/SYNTH-P-1042?note={CANARY_CLINICAL_NOTE}",
            headers=headers,
        )
        assert response.status_code in (200, 401, 403, 404)

        log_output = log_stream.getvalue()
        # Verify canaries never enter log output
        assert CANARY_BEARER_TOKEN not in log_output
        assert CANARY_MRN not in log_output
        assert CANARY_PATIENT_NAME not in log_output
        assert CANARY_CLINICAL_NOTE not in log_output

        # Verify output is valid JSON
        lines = [line.strip() for line in log_output.splitlines() if line.strip()]
        for line in lines:
            parsed = json.loads(line)
            assert "timestamp" in parsed
            assert "service" in parsed
    finally:
        app_logger.removeHandler(handler)
