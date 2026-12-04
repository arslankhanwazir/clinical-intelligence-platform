from __future__ import annotations

import asyncio
import hashlib
import json

import httpx
import pytest

from app.integrations.fhir import (
    FhirAdapterConfig,
    FhirReadOnlyAdapter,
)

ALLOWLIST = (
    "https://fhir.hospital-partner.org/r4",
    "http://127.0.0.1:8080/r4",
)


def _sample_fhir_bundle() -> dict:
    return {
        "resourceType": "Bundle",
        "type": "searchset",
        "total": 3,
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "SYNTH-P-1042",
                    "gender": "female",
                    "birthDate": "1980-05-12",
                }
            },
            {
                "resource": {
                    "resourceType": "Encounter",
                    "id": "SYNTH-E-104",
                    "status": "finished",
                    "subject": {"reference": "Patient/SYNTH-P-1042"},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "SYNTH-OBS-99",
                    "status": "final",
                    "code": {"coding": [{"system": "http://loinc.org", "code": "85354-9"}]},
                    "subject": {"reference": "Patient/SYNTH-P-1042"},
                }
            },
        ],
    }


def test_fhir_adapter_fetches_valid_bundle_with_synthetic_resources():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/r4/Patient"
        return httpx.Response(200, json=_sample_fhir_bundle())

    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config, transport=httpx.MockTransport(handler))

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://fhir.hospital-partner.org/r4",
            resource_type="Patient",
            source_system="hospital_epic_sandbox",
        )
    )

    assert result.status == "success"
    assert result.entry_count == 3
    assert result.counts_by_type["Patient"] == 1
    assert result.counts_by_type["Encounter"] == 1
    assert result.counts_by_type["Observation"] == 1
    assert len(result.validation_errors) == 0

    # Verify integration provenance was attached
    first_res = result.resources[0]
    assert first_res["_provenance"]["source_system"] == "hospital_epic_sandbox"
    assert first_res["_provenance"]["adapter_version"] == "m11-read-only-v1"


def test_fhir_adapter_enforces_base_url_allowlist():
    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config)

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://rogue-unauthorized-fhir.com/r4",
            resource_type="Patient",
        )
    )

    assert result.status == "prohibited_url"
    assert "not in the configured FHIR base URL allow-list" in result.validation_errors[0]
    assert result.entry_count == 0


def test_fhir_adapter_enforces_https_for_remote_endpoints():
    # Attempt HTTP on non-loopback endpoint in allowlist
    remote_http = "http://remote-insecure-fhir.org/r4"
    config = FhirAdapterConfig(base_url_allowlist=(remote_http,))
    adapter = FhirReadOnlyAdapter(config)

    result = asyncio.run(
        adapter.fetch_resources(
            base_url=remote_http,
            resource_type="Patient",
        )
    )

    assert result.status == "prohibited_url"
    assert "Remote FHIR endpoints must use HTTPS" in result.validation_errors[0]


def test_fhir_adapter_rejects_unsupported_resource_types():
    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config)

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://fhir.hospital-partner.org/r4",
            resource_type="FinancialClaim",  # Unsupported
        )
    )

    assert result.status == "validation_error"
    assert "FinancialClaim" in result.validation_errors[0]


def test_fhir_adapter_rejects_malformed_bundles_and_missing_ids():
    malformed_bundle = {
        "resourceType": "Bundle",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    # Missing 'id'
                    "gender": "male",
                }
            },
            {
                "resource": {
                    "resourceType": "ArbitraryNonClinicalObject",
                    "id": "obj-1",
                }
            },
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=malformed_bundle)

    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config, transport=httpx.MockTransport(handler))

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://fhir.hospital-partner.org/r4",
            resource_type="Patient",
        )
    )

    assert result.status == "validation_error"
    assert any("missing an 'id'" in err for err in result.validation_errors)
    assert any("disallowed resourceType" in err for err in result.validation_errors)


def test_fhir_adapter_handles_timeout_fail_closed():
    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("Connection timed out to upstream FHIR server")

    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config, transport=httpx.MockTransport(failing_handler))

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://fhir.hospital-partner.org/r4",
            resource_type="Observation",
        )
    )

    assert result.status == "timeout"
    assert adapter.metrics.timeout_failures == 1
    assert adapter.metrics.last_status == "timeout"


def test_fhir_adapter_handles_unauthorized_responses():
    def unauth_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"detail": "Expired OAuth2 bearer token"})

    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config, transport=httpx.MockTransport(unauth_handler))

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://fhir.hospital-partner.org/r4",
            resource_type="Medication",
        )
    )

    assert result.status == "unauthorized"
    assert "HTTP 401" in result.validation_errors[0]


def test_fhir_adapter_status_report_is_zero_phi():
    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config)

    report = adapter.get_status_report()
    assert report["adapter"] == "NORTHSTAR-FHIR-R4-ReadOnly"
    assert report["version"] == "1.0.0"
    assert "allowed_resources" in report
    assert "Patient" in report["allowed_resources"]
    assert "resource_counts_by_type" in report

    # Verify no PHI can be present in report
    serialized = json.dumps(report)
    assert "SYNTH-" not in serialized
    assert "mrn" not in serialized.lower()
    assert "name" not in serialized.lower()


def test_fhir_adapter_streaming_size_limit_enforced():
    oversized_data = b" " * (50 * 1024)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=oversized_data)

    config = FhirAdapterConfig(
        base_url_allowlist=ALLOWLIST,
        max_response_bytes=10 * 1024,
    )
    adapter = FhirReadOnlyAdapter(config, transport=httpx.MockTransport(handler))

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://fhir.hospital-partner.org/r4",
            resource_type="Patient",
        )
    )

    assert result.status == "network_error"
    assert any("exceeded max limit" in err for err in result.validation_errors)


def test_fhir_adapter_payload_sha256_provenance_verification():
    raw_bundle = _sample_fhir_bundle()
    raw_json_bytes = json.dumps(raw_bundle).encode("utf-8")
    expected_digest = hashlib.sha256(raw_json_bytes).hexdigest()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=raw_json_bytes)

    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config, transport=httpx.MockTransport(handler))

    result = asyncio.run(
        adapter.fetch_resources(
            base_url="https://fhir.hospital-partner.org/r4",
            resource_type="Patient",
            source_system="hospital_epic_sandbox",
        )
    )

    assert result.status == "success"
    assert result.payload_sha256 == expected_digest
    assert result.provenance["payload_sha256"] == expected_digest
    assert result.provenance["source_system"] == "hospital_epic_sandbox"

    for r in result.resources:
        assert r["_provenance"]["payload_sha256"] == expected_digest


def test_fhir_adapter_rejects_mutation_writeback_methods():
    config = FhirAdapterConfig(base_url_allowlist=ALLOWLIST)
    adapter = FhirReadOnlyAdapter(config)

    with pytest.raises(NotImplementedError, match="write-back is strictly prohibited"):
        asyncio.run(adapter.create_resource({"resourceType": "Patient"}))

    with pytest.raises(NotImplementedError, match="write-back is strictly prohibited"):
        asyncio.run(adapter.update_resource("123", {"resourceType": "Patient"}))

    with pytest.raises(NotImplementedError, match="write-back is strictly prohibited"):
        asyncio.run(adapter.delete_resource("123"))

    with pytest.raises(NotImplementedError, match="write-back is strictly prohibited"):
        asyncio.run(adapter.patch_resource("123", {}))
