"""Live check against a public FHIR R4 test server (fake data only).

Skipped unless NORTHSTAR_FHIR_TEST_BASE_URL is set, so CI and offline runs are unaffected.
Example (Windows cmd):
    set NORTHSTAR_FHIR_TEST_BASE_URL=https://hapi.fhir.org/baseR4
    pytest tests/test_fhir_public_server.py -q
The adapter is read-only, so this test only issues GET requests.
"""

import asyncio
import os

import pytest

from app.integrations.fhir.adapter import FhirAdapterConfig, FhirReadOnlyAdapter

BASE_URL = os.environ.get("NORTHSTAR_FHIR_TEST_BASE_URL", "").strip().rstrip("/")

pytestmark = pytest.mark.skipif(not BASE_URL, reason="set NORTHSTAR_FHIR_TEST_BASE_URL to run")


def _adapter() -> FhirReadOnlyAdapter:
    return FhirReadOnlyAdapter(
        FhirAdapterConfig(base_url_allowlist=(BASE_URL,), timeout_seconds=20.0)
    )


def test_public_server_returns_patient_resources_read_only() -> None:
    result = asyncio.run(
        _adapter().fetch_resources(
            base_url=BASE_URL, resource_type="Patient", search_params={"_count": "5"}
        )
    )
    assert result.status == "success", result.validation_errors
    assert result.resource_type == "Patient"
    assert result.entry_count >= 1
    assert all(r.get("resourceType") == "Patient" for r in result.resources)
    assert result.payload_sha256, "response must be hashed for provenance"


def test_public_server_rejects_unlisted_base_url() -> None:
    other = "https://example.invalid/baseR4"
    result = asyncio.run(_adapter().fetch_resources(base_url=other, resource_type="Patient"))
    assert result.status == "prohibited_url"
