from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import time
from typing import Any, Literal
from urllib.parse import urlsplit

import httpx

ALLOWED_FHIR_RESOURCES = frozenset(
    {
        "Patient",
        "Encounter",
        "Observation",
        "Medication",
        "AllergyIntolerance",
        "Condition",
        "DocumentReference",
        "DiagnosticReport",
    }
)


@dataclass(frozen=True)
class FhirAdapterConfig:
    base_url_allowlist: tuple[str, ...]
    timeout_seconds: float = 15.0
    max_response_bytes: int = 2 * 1024 * 1024  # 2 MB limit
    max_entries_per_bundle: int = 100
    require_tls: bool = True


@dataclass
class FhirIntegrationMetrics:
    last_attempt_utc: str | None = None
    last_success_utc: str | None = None
    total_pulls: int = 0
    failed_pulls: int = 0
    timeout_failures: int = 0
    validation_failures: int = 0
    resource_counts_by_type: dict[str, int] = field(
        default_factory=lambda: {k: 0 for k in sorted(ALLOWED_FHIR_RESOURCES)}
    )
    last_status: str = "uninitialized"


@dataclass(frozen=True)
class FhirFetchResult:
    status: Literal[
        "success", "timeout", "network_error", "validation_error", "unauthorized", "prohibited_url"
    ]
    endpoint_url: str
    resource_type: str
    entry_count: int
    counts_by_type: dict[str, int]
    elapsed_ms: int
    resources: tuple[dict[str, Any], ...]
    validation_errors: tuple[str, ...]
    source_system: str
    fetched_at_utc: str
    payload_sha256: str = ""
    provenance: dict[str, Any] = field(default_factory=dict)


class FhirReadOnlyAdapter:
    """Hardened, bounded, read-only FHIR R4 adapter.

    Enforces HTTPS, base URL allowlisting, GET-only access, no redirects, bounded timeouts/sizes,
    strict resource-type validation, and content-free observability logging (Zero-PHI).
    """

    def __init__(
        self, config: FhirAdapterConfig, transport: httpx.AsyncBaseTransport | None = None
    ):
        self.config = config
        self._transport = transport
        self.metrics = FhirIntegrationMetrics()

    def _validate_base_url(self, base_url: str) -> None:
        """Validate URL against allowlist and ensure TLS for non-loopback endpoints."""
        normalized = base_url.rstrip("/")
        if normalized not in self.config.base_url_allowlist:
            raise ValueError(
                f"Endpoint '{base_url}' is not in the configured FHIR base URL allow-list"
            )

        parsed = urlsplit(normalized)
        is_loopback = parsed.hostname in ("127.0.0.1", "localhost", "::1")
        if parsed.hostname:
            try:
                is_loopback = is_loopback or ipaddress.ip_address(parsed.hostname).is_loopback
            except ValueError:
                pass

        if self.config.require_tls and not is_loopback:
            if parsed.scheme != "https":
                raise ValueError(
                    "Remote FHIR endpoints must use HTTPS with TLS verification enabled"
                )

    async def fetch_resources(
        self,
        *,
        base_url: str,
        resource_type: str,
        search_params: dict[str, str] | None = None,
        auth_header: str | None = None,
        source_system: str = "external_fhir_r4",
    ) -> FhirFetchResult:
        """Fetch resources from a configured FHIR R4 endpoint using GET only."""
        start_time = time.perf_counter()
        now_utc = datetime.now(timezone.utc).isoformat()
        self.metrics.last_attempt_utc = now_utc
        self.metrics.total_pulls += 1

        # 1. Guard resource type
        if resource_type not in ALLOWED_FHIR_RESOURCES:
            self.metrics.failed_pulls += 1
            self.metrics.validation_failures += 1
            self.metrics.last_status = "unsupported_resource_type"
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return FhirFetchResult(
                status="validation_error",
                endpoint_url=base_url,
                resource_type=resource_type,
                entry_count=0,
                counts_by_type={},
                elapsed_ms=elapsed_ms,
                resources=(),
                validation_errors=(
                    f"Resource type '{resource_type}' is not permitted by FHIR adapter allow-list",
                ),
                source_system=source_system,
                fetched_at_utc=now_utc,
            )

        # 2. Guard base URL
        try:
            self._validate_base_url(base_url)
        except ValueError as exc:
            self.metrics.failed_pulls += 1
            self.metrics.last_status = "prohibited_url"
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return FhirFetchResult(
                status="prohibited_url",
                endpoint_url=base_url,
                resource_type=resource_type,
                entry_count=0,
                counts_by_type={},
                elapsed_ms=elapsed_ms,
                resources=(),
                validation_errors=(str(exc),),
                source_system=source_system,
                fetched_at_utc=now_utc,
            )

        target_url = f"{base_url.rstrip('/')}/{resource_type}"
        headers = {"Accept": "application/fhir+json, application/json"}
        if auth_header:
            headers["Authorization"] = auth_header

        # 3. Execute bounded GET request with streaming byte limit enforcement
        raw_bytes = b""
        payload_sha256 = ""
        try:
            client_kwargs: dict[str, Any] = {
                "timeout": self.config.timeout_seconds,
                "follow_redirects": False,  # Strict: no redirect following
            }
            if self._transport:
                client_kwargs["transport"] = self._transport

            async with httpx.AsyncClient(**client_kwargs) as client:
                async with client.stream(
                    "GET", target_url, params=search_params or {}, headers=headers
                ) as response:
                    if response.status_code in (401, 403):
                        self.metrics.failed_pulls += 1
                        self.metrics.last_status = f"http_{response.status_code}"
                        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
                        return FhirFetchResult(
                            status="unauthorized",
                            endpoint_url=target_url,
                            resource_type=resource_type,
                            entry_count=0,
                            counts_by_type={},
                            elapsed_ms=elapsed_ms,
                            resources=(),
                            validation_errors=(
                                f"FHIR server returned HTTP {response.status_code}",
                            ),
                            source_system=source_system,
                            fetched_at_utc=now_utc,
                        )

                    response.raise_for_status()

                    # Enforce response byte limit during streaming
                    raw_buffer = bytearray()
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        raw_buffer.extend(chunk)
                        if len(raw_buffer) > self.config.max_response_bytes:
                            raise ValueError(
                                f"Response size exceeded max limit {self.config.max_response_bytes} bytes"
                            )

                    raw_bytes = bytes(raw_buffer)
                    payload_sha256 = hashlib.sha256(raw_bytes).hexdigest()
                    try:
                        payload = json.loads(raw_bytes.decode("utf-8"))
                    except Exception as parse_exc:
                        raise ValueError(
                            f"Failed to parse JSON response: {parse_exc}"
                        ) from parse_exc

        except httpx.TimeoutException:
            self.metrics.failed_pulls += 1
            self.metrics.timeout_failures += 1
            self.metrics.last_status = "timeout"
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return FhirFetchResult(
                status="timeout",
                endpoint_url=target_url,
                resource_type=resource_type,
                entry_count=0,
                counts_by_type={},
                elapsed_ms=elapsed_ms,
                resources=(),
                validation_errors=("FHIR endpoint request timed out",),
                source_system=source_system,
                fetched_at_utc=now_utc,
            )
        except ValueError as exc:
            self.metrics.failed_pulls += 1
            self.metrics.last_status = "network_error"
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return FhirFetchResult(
                status="network_error",
                endpoint_url=target_url,
                resource_type=resource_type,
                entry_count=0,
                counts_by_type={},
                elapsed_ms=elapsed_ms,
                resources=(),
                validation_errors=(str(exc),),
                source_system=source_system,
                fetched_at_utc=now_utc,
            )
        except Exception as exc:
            self.metrics.failed_pulls += 1
            self.metrics.last_status = "network_error"
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return FhirFetchResult(
                status="network_error",
                endpoint_url=target_url,
                resource_type=resource_type,
                entry_count=0,
                counts_by_type={},
                elapsed_ms=elapsed_ms,
                resources=(),
                validation_errors=(f"Network or protocol error: {type(exc).__name__}",),
                source_system=source_system,
                fetched_at_utc=now_utc,
            )

        # 4. Parse and validate FHIR R4 Bundle
        validation_errors: list[str] = []
        valid_resources: list[dict[str, Any]] = []
        counts: dict[str, int] = {}

        if not isinstance(payload, dict):
            validation_errors.append("Payload must be a JSON object")
        elif payload.get("resourceType") != "Bundle":
            validation_errors.append(f"Expected FHIR Bundle, got '{payload.get('resourceType')}'")
        else:
            entries = payload.get("entry", [])
            if not isinstance(entries, list):
                validation_errors.append("Bundle 'entry' must be an array")
            elif len(entries) > self.config.max_entries_per_bundle:
                validation_errors.append(
                    f"Entry count {len(entries)} exceeded limit {self.config.max_entries_per_bundle}"
                )
            else:
                for idx, entry in enumerate(entries):
                    if not isinstance(entry, dict) or "resource" not in entry:
                        validation_errors.append(
                            f"Entry [{idx}] is missing a valid 'resource' object"
                        )
                        continue
                    res = entry["resource"]
                    if not isinstance(res, dict):
                        validation_errors.append(f"Entry [{idx}] resource is not an object")
                        continue
                    res_type = res.get("resourceType")
                    res_id = res.get("id")
                    if res_type not in ALLOWED_FHIR_RESOURCES:
                        validation_errors.append(
                            f"Entry [{idx}] has disallowed resourceType '{res_type}'"
                        )
                        continue
                    if not isinstance(res_id, str) or not res_id.strip():
                        validation_errors.append(f"Entry [{idx}] ({res_type}) is missing an 'id'")
                        continue

                    # Attach integration provenance metadata
                    enriched = dict(res)
                    enriched["_provenance"] = {
                        "source_system": source_system,
                        "ingested_at_utc": now_utc,
                        "adapter_version": "m11-read-only-v1",
                        "payload_sha256": payload_sha256,
                    }
                    valid_resources.append(enriched)
                    counts[res_type] = counts.get(res_type, 0) + 1

        elapsed_ms = int((time.perf_counter() - start_time) * 1000)

        provenance_meta = {
            "source_system": source_system,
            "fetched_at_utc": now_utc,
            "payload_sha256": payload_sha256,
            "resource_type": resource_type,
            "endpoint_url": target_url,
        }

        if validation_errors:
            self.metrics.failed_pulls += 1
            self.metrics.validation_failures += 1
            self.metrics.last_status = "validation_error"
            return FhirFetchResult(
                status="validation_error",
                endpoint_url=target_url,
                resource_type=resource_type,
                entry_count=len(valid_resources),
                counts_by_type=counts,
                elapsed_ms=elapsed_ms,
                resources=tuple(valid_resources),
                validation_errors=tuple(validation_errors),
                source_system=source_system,
                fetched_at_utc=now_utc,
                payload_sha256=payload_sha256,
                provenance=provenance_meta,
            )

        # Successful fetch
        self.metrics.last_success_utc = now_utc
        self.metrics.last_status = "healthy"
        for k, v in counts.items():
            self.metrics.resource_counts_by_type[k] = (
                self.metrics.resource_counts_by_type.get(k, 0) + v
            )

        return FhirFetchResult(
            status="success",
            endpoint_url=target_url,
            resource_type=resource_type,
            entry_count=len(valid_resources),
            counts_by_type=counts,
            elapsed_ms=elapsed_ms,
            resources=tuple(valid_resources),
            validation_errors=(),
            source_system=source_system,
            fetched_at_utc=now_utc,
            payload_sha256=payload_sha256,
            provenance=provenance_meta,
        )

    async def create_resource(self, *args: Any, **kwargs: Any) -> Any:
        """Write-back / resource creation is strictly prohibited."""
        raise NotImplementedError("EHR write-back is strictly prohibited in read-only adapter.")

    async def update_resource(self, *args: Any, **kwargs: Any) -> Any:
        """Write-back / resource update is strictly prohibited."""
        raise NotImplementedError("EHR write-back is strictly prohibited in read-only adapter.")

    async def delete_resource(self, *args: Any, **kwargs: Any) -> Any:
        """Write-back / resource deletion is strictly prohibited."""
        raise NotImplementedError("EHR write-back is strictly prohibited in read-only adapter.")

    async def patch_resource(self, *args: Any, **kwargs: Any) -> Any:
        """Write-back / resource patching is strictly prohibited."""
        raise NotImplementedError("EHR write-back is strictly prohibited in read-only adapter.")

    def get_status_report(self) -> dict[str, Any]:
        """Return content-free integration health status report (Zero-PHI standard)."""
        return {
            "adapter": "NORTHSTAR-FHIR-R4-ReadOnly",
            "version": "1.0.0",
            "last_status": self.metrics.last_status,
            "last_attempt_utc": self.metrics.last_attempt_utc,
            "last_success_utc": self.metrics.last_success_utc,
            "total_pulls": self.metrics.total_pulls,
            "failed_pulls": self.metrics.failed_pulls,
            "timeout_failures": self.metrics.timeout_failures,
            "validation_failures": self.metrics.validation_failures,
            "resource_counts_by_type": dict(self.metrics.resource_counts_by_type),
            "allowed_resources": sorted(ALLOWED_FHIR_RESOURCES),
        }
