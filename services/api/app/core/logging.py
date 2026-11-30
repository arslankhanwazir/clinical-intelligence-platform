from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import sys
from typing import Any

# Allowed fields in structured logs (strict allowlist - Zero-PHI standard)
_ALLOWED_LOG_FIELDS = frozenset(
    {
        "timestamp",
        "level",
        "service",
        "version",
        "request_id",
        "correlation_id",
        "route_template",
        "http_method",
        "status_code",
        "status_code_class",
        "duration_ms",
        "error_code",
        "message",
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


class ZeroPHIJsonFormatter(logging.Formatter):
    """Zero-PHI JSON log formatter.

    Only serializes explicit allowlisted technical metadata. Sensitive patient data,
    clinical values, raw queries, tokens, and exception bodies are strictly omitted.
    """

    def format(self, record: logging.LogRecord) -> str:
        record_dict = record.__dict__

        # Build clean timestamp
        if record.created:
            dt = datetime.fromtimestamp(record.created, tz=timezone.utc)
        else:
            dt = datetime.now(timezone.utc)
        timestamp_str = dt.isoformat()

        output: dict[str, Any] = {
            "timestamp": timestamp_str,
            "level": record.levelname,
            "service": "northstar-api",
            "version": "1.0.0",
            "message": record.getMessage(),
        }

        # Include allowlisted technical attributes from extra
        for key in _ALLOWED_LOG_FIELDS:
            if key in record_dict and key not in output:
                val = record_dict[key]
                if val is not None:
                    output[key] = val

        # Ensure no prohibited keys slipped in
        for prohibited in _PROHIBITED_SENSITIVE_KEYS:
            output.pop(prohibited, None)

        return json.dumps(output, ensure_ascii=False)


def setup_zero_phi_logging(level: int = logging.INFO) -> None:
    """Configure root logger to use Zero-PHI JSON formatting."""
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(ZeroPHIJsonFormatter())
    root_logger.addHandler(handler)
