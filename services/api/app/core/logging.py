"""Zero-PHI structured logging formatter and configuration for NORTHSTAR.

Enforces strict source data minimization. Arbitrary caller-controlled messages,
interpolated argument strings, exception tracebacks, and sensitive fields are
structurally omitted from log serialization. Only allowlisted technical
metadata and safe fixed event identifiers are serialized.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import sys
from typing import Any

# Allowed technical metadata fields in structured JSON logs
_ALLOWED_LOG_FIELDS = frozenset(
    {
        "timestamp",
        "level",
        "service",
        "version",
        "event",
        "message",
        "request_id",
        "correlation_id",
        "route_template",
        "http_method",
        "status_code",
        "status_code_class",
        "duration_ms",
        "error_code",
        "error_type",
    }
)

# Explicitly prohibited sensitive field names (never serialize)
_PROHIBITED_SENSITIVE_KEYS = frozenset(
    {
        "patient_id",
        "patient_name",
        "mrn",
        "date_of_birth",
        "dob",
        "ssn",
        "address",
        "phone",
        "clinical_note",
        "observation_value",
        "medication_name",
        "allergy",
        "prompt",
        "system_prompt",
        "raw_response",
        "snippet",
        "exact_quote",
        "authorization",
        "bearer",
        "token",
        "jwt",
        "password",
        "secret",
        "private_key",
        "database_url",
        "query_string",
        "body",
        "payload",
    }
)

# Closed allowlist of safe, fixed event identifiers
SAFE_EVENT_IDENTIFIERS = frozenset(
    {
        "request_processed",
        "request_started",
        "service_starting",
        "service_started",
        "service_stopped",
        "database_connected",
        "database_unreachable",
        "health_check_performed",
        "audit_event_recorded",
        "audit_verification_performed",
        "backup_verification_performed",
        "fhir_ingestion_completed",
        "fhir_ingestion_failed",
        "rate_limit_exceeded",
        "authentication_failed",
        "authorization_failed",
        "validation_error",
        "internal_error",
        "release_deployed",
        "release_rolled_back",
        "clinical_service_transaction_completed",
        "unspecified_technical_event",
    }
)

# Normalization mapping for standard messages to fixed event identifiers
_MESSAGE_TO_EVENT_MAP = {
    "request processed": "request_processed",
    "request started": "request_started",
    "service starting": "service_starting",
    "service started": "service_started",
    "service stopped": "service_stopped",
    "database connected": "database_connected",
    "database unreachable": "database_unreachable",
    "health check performed": "health_check_performed",
    "audit event recorded": "audit_event_recorded",
    "audit verification performed": "audit_verification_performed",
    "backup verification performed": "backup_verification_performed",
    "fhir ingestion completed": "fhir_ingestion_completed",
    "fhir ingestion failed": "fhir_ingestion_failed",
    "rate limit exceeded": "rate_limit_exceeded",
    "authentication failed": "authentication_failed",
    "authorization failed": "authorization_failed",
    "validation error": "validation_error",
    "internal error": "internal_error",
    "clinical service transaction completed": "clinical_service_transaction_completed",
}


def resolve_safe_event_identifier(raw_msg: Any) -> str:
    """Map a log message or event string to a verified safe event identifier.

    Arbitrary caller-controlled strings that do not match the allowlist are
    discarded and replaced with 'unspecified_technical_event'.
    """
    if not isinstance(raw_msg, str):
        return "unspecified_technical_event"

    normalized = raw_msg.strip().lower()
    # Check direct match in mapping
    if normalized in _MESSAGE_TO_EVENT_MAP:
        return _MESSAGE_TO_EVENT_MAP[normalized]

    # Check underscore-normalized form
    identifier = normalized.replace(" ", "_").replace("-", "_")
    if identifier in SAFE_EVENT_IDENTIFIERS:
        return identifier

    # Discard arbitrary or unknown message content
    return "unspecified_technical_event"


class ZeroPHIJsonFormatter(logging.Formatter):
    """Zero-PHI JSON log formatter.

    Only serializes explicit allowlisted technical metadata. Sensitive patient data,
    clinical values, raw queries, tokens, prompts, interpolated arguments, and exception
    messages/tracebacks are strictly omitted.
    """

    def format(self, record: logging.LogRecord) -> str:
        record_dict = record.__dict__

        # Build clean timestamp
        if record.created:
            dt = datetime.fromtimestamp(record.created, tz=timezone.utc)
        else:
            dt = datetime.now(timezone.utc)
        timestamp_str = dt.isoformat()

        # Resolve safe event identifier (never interpolate record.args or use record.getMessage())
        event_name = resolve_safe_event_identifier(record_dict.get("event") or record.msg)

        output: dict[str, Any] = {
            "timestamp": timestamp_str,
            "level": record.levelname,
            "service": "northstar-api",
            "version": "1.0.0",
            "event": event_name,
            "message": event_name,
        }

        # Include allowlisted technical attributes from extra
        for key in _ALLOWED_LOG_FIELDS:
            if key in record_dict and key not in output:
                val = record_dict[key]
                if val is not None:
                    # Sanitize technical values
                    if key == "request_id":
                        val_str = str(val)
                        if (
                            len(val_str) <= 80
                            and val_str.replace("-", "").replace("_", "").isalnum()
                        ):
                            output[key] = val_str
                    elif key == "status_code" and isinstance(val, int) and 100 <= val <= 599:
                        output[key] = val
                    elif key == "duration_ms" and isinstance(val, (int, float)) and val >= 0:
                        output[key] = round(float(val), 2)
                    elif key in (
                        "http_method",
                        "route_template",
                        "status_code_class",
                        "error_code",
                        "error_type",
                        "correlation_id",
                    ):
                        output[key] = val

        # Handle exception info safely: record ONLY the exception class name, never message or traceback
        if record.exc_info and record.exc_info[0]:
            exc_class = record.exc_info[0]
            output["error_type"] = getattr(exc_class, "__name__", "Exception")

        # Double-check: ensure no prohibited keys slipped in
        for prohibited in _PROHIBITED_SENSITIVE_KEYS:
            output.pop(prohibited, None)

        return json.dumps(output, ensure_ascii=False)


def setup_zero_phi_logging(level: int = logging.INFO) -> None:
    """Configure root logger and standard loggers to use Zero-PHI JSON formatting."""
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers from root
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(ZeroPHIJsonFormatter())
    root_logger.addHandler(handler)

    # Also configure uvicorn loggers if loaded
    for uvicorn_logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        u_logger = logging.getLogger(uvicorn_logger_name)
        for h in list(u_logger.handlers):
            u_logger.removeHandler(h)
        u_logger.addHandler(handler)
        u_logger.propagate = False
