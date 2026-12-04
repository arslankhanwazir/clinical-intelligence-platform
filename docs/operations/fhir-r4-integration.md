# NORTHSTAR FHIR R4 Read-Only Adapter & Interoperability Runbook

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Specification:** HL7 FHIR Release 4 (R4) read-only profile  
**Safety Model:** Strictly read-only ingestion; Zero EHR write-back  
**Security Boundary:** Endpoint allowlisting, HTTPS enforcement, payload size limits, provenance tracking

---

## 1. Architectural Scope & Principles

NORTHSTAR is a specialized Clinical Decision Support (CDSS) and clinical intelligence intelligence layer. It is **not** an Electronic Health Record (EHR) or Hospital Management Information System (HMIS). 

To ensure clinical safety and data integrity:
1. **Strictly Read-Only:** NORTHSTAR ingests clinical context using FHIR R4 `GET` queries. It provides **zero** EHR write-back. No automated orders, chart sign-offs, or record updates are ever sent back to external EHR systems.
2. **Deterministic Schemas:** Ingested FHIR resources are validated against strict JSON schemas before being mapped to internal clinical context models.
3. **Quarantine Isolation:** Malformed resources, cross-tenant records, or unsupported profiles are routed to a quarantine queue for reconciliation rather than polluting canonical timelines.

---

## 2. Ingestion Adapter Capabilities

The adapter is implemented in `services/api/app/integrations/fhir/adapter.py` (`FhirReadOnlyAdapter`).

### A. Supported FHIR R4 Resource Types
The adapter supports read ingestion for eight core clinical resources:
- `Patient`: Demographics, identifiers, birth date, gender.
- `Encounter`: Clinical visit type, encounter dates, participant practitioner.
- `Observation`: Vital signs (BP, pulse, BMI) and laboratory results (LOINC codes).
- `Medication`: Therapeutic agents, RxNorm codes, dosage forms.
- `AllergyIntolerance`: Documented allergies, substance codes, clinical verification status.
- `Condition`: Diagnoses, problem list entries (ICD-10, SNOMED-CT).
- `DocumentReference`: Clinical notes, narrative consultation reports, discharge summaries.
- `DiagnosticReport`: Diagnostic imaging and pathology summaries.

### B. Ingestion Security Controls
- **Endpoint Allowlisting:** Outbound queries are restricted strictly to base URLs explicitly listed in `FHIR_ALLOWED_BASE_URLS`. Requests to unlisted hosts fail closed.
- **HTTPS Enforcement:** Outbound connections to remote hosts require TLS/HTTPS (`https://`). Cleartext `http://` is rejected (loopback `http://127.0.0.1` permitted in test environments).
- **Strict Network Bounds:** Every HTTP request enforces a strict 15-second timeout and a maximum response size limit of 2 MB (`max_response_bytes = 2_097_152`). Responses are read using chunked streaming (`aiter_bytes`) to abort connections immediately if payload size exceeds the limit before full buffer allocation.
- **Cryptographic Provenance:** Every successfully ingested resource and fetch result is tagged with:
  - `source_system`: Base URL identifier of the originating EHR/LIS.
  - `fetched_at_utc` / `ingested_at_utc`: UTC timestamp of the ingestion transaction.
  - `payload_sha256`: Cryptographic SHA-256 digest of the raw response payload for tamper detection and audit provenance.
- **Write-Back Prohibition:** All state-modifying methods (`create_resource`, `update_resource`, `delete_resource`, `patch_resource`) fail closed and raise `NotImplementedError`.

---

## 3. Configuration & Usage

### A. Environment Configuration (`/etc/northstar/api.env`)
```ini
FHIR_ADAPTER_ENABLED=true
FHIR_ALLOWED_BASE_URLS=["https://ehr-gateway.internal.hospital.org/fhir/r4"]
FHIR_REQUEST_TIMEOUT_SECONDS=15
FHIR_MAX_PAYLOAD_BYTES=2097152
```

### B. Programmatic Usage Example
```python
from app.integrations.fhir import FhirReadOnlyAdapter

adapter = FhirReadOnlyAdapter(
    allowed_base_urls=["https://ehr-gateway.internal.hospital.org/fhir/r4"],
    timeout_seconds=15,
)

# Read patient observations bundle
bundle = adapter.fetch_patient_resources(
    base_url="https://ehr-gateway.internal.hospital.org/fhir/r4",
    patient_id="SYNTH-P-1042",
    resource_type="Observation",
)
```

---

## 4. Status Reporting & Zero-PHI Metrics

Adapter health and ingestion throughput can be inspected programmatically or via Prometheus:
- **Status Report:** `adapter.get_status_report()` returns connection status, supported resources, and error counters without revealing patient IDs or clinical values.
- **Prometheus Metrics:**
  - `northstar_fhir_requests_total{resource="Observation", status="success"}`
  - `northstar_fhir_requests_total{resource="Patient", status="timeout"}`
  - `northstar_fhir_request_duration_seconds{resource="Observation"}`

> [!NOTE]
> In demonstration and staging environments, external production EHR feeds are simulated using deterministic synthetic bundles (`SYNTH-P-*`) to prevent unauthorized network access.
