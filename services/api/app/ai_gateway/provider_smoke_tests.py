from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

import httpx


SMOKE_TEST_MARKER = "NORTHSTAR_PROVIDER_SMOKE_OK"
_GEMINI_URL = "https://generativelanguage.googleapis.com"
_XAI_URL = "https://api.x.ai"


class ProviderSmokeTestError(RuntimeError):
    """Sanitized external-provider smoke-test failure."""


@dataclass(frozen=True)
class ProviderSmokeTestResult:
    provider: str
    model: str
    elapsed_ms: int
    marker_verified: bool


def _timeout(seconds: int) -> httpx.Timeout:
    return httpx.Timeout(seconds, connect=min(10, seconds))


def _gemini_output_text(payload: dict[str, Any]) -> str:
    direct = payload.get("output_text")
    if isinstance(direct, str):
        return direct.strip()

    parts: list[str] = []
    steps = payload.get("steps")
    if isinstance(steps, list):
        for step in steps:
            if not isinstance(step, dict) or step.get("type") != "model_output":
                continue
            content = step.get("content")
            if not isinstance(content, list):
                continue
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    value = part.get("text")
                    if isinstance(value, str):
                        parts.append(value)
    return "\n".join(parts).strip()


def _grok_output_text(payload: dict[str, Any]) -> str:
    direct = payload.get("output_text")
    if isinstance(direct, str):
        return direct.strip()

    parts: list[str] = []
    output = payload.get("output")
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            content = item.get("content")
            if not isinstance(content, list):
                continue
            for part in content:
                if isinstance(part, dict) and part.get("type") in {"output_text", "text"}:
                    value = part.get("text")
                    if isinstance(value, str):
                        parts.append(value)
    return "\n".join(parts).strip()


class GeminiSmokeTestProvider:
    """Non-clinical Gemini API connectivity check; not a clinical model adapter.

    The prompt is fixed in code and contains no patient, health, or clinical content.
    The Gemini API's published terms prohibit clinical-practice use.
    """

    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-3.8-flash",
        timeout_seconds: int = 120,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key.strip():
            raise ProviderSmokeTestError("GEMINI_API_KEY is required for the Gemini smoke test")
        if not model.strip() or len(model) > 120:
            raise ProviderSmokeTestError("A valid Gemini model identifier is required")
        self._api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def run_smoke_test(self) -> ProviderSmokeTestResult:
        schema = {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["ok"]},
                "marker": {"type": "string", "enum": [SMOKE_TEST_MARKER]},
            },
            "required": ["status", "marker"],
            "additionalProperties": False,
        }
        payload = {
            "model": self.model,
            "input": (
                "NORTHSTAR non-clinical provider connectivity test. "
                "This request contains no patient, health, or clinical information. "
                "Return only the JSON object required by the response schema."
            ),
            "response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        }
        started = time.monotonic()
        try:
            async with httpx.AsyncClient(
                base_url=_GEMINI_URL,
                headers={
                    "x-goog-api-key": self._api_key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=_timeout(self.timeout_seconds),
                follow_redirects=False,
                trust_env=False,
                transport=self.transport,
            ) as client:
                response = await client.post("/v1beta/interactions", json=payload)
                response.raise_for_status()
                result = response.json()
        except httpx.HTTPError as exc:
            raise ProviderSmokeTestError(
                "Gemini API request failed; check key, quota, and connectivity"
            ) from exc
        except ValueError as exc:
            raise ProviderSmokeTestError("Gemini API returned invalid JSON") from exc

        if not isinstance(result, dict):
            raise ProviderSmokeTestError("Gemini API returned an unexpected response shape")
        output = _gemini_output_text(result)
        try:
            decoded = json.loads(output)
        except (TypeError, ValueError) as exc:
            raise ProviderSmokeTestError(
                "Gemini did not return the required smoke-test JSON"
            ) from exc
        if (
            not isinstance(decoded, dict)
            or decoded.get("status") != "ok"
            or decoded.get("marker") != SMOKE_TEST_MARKER
        ):
            raise ProviderSmokeTestError("Gemini smoke-test marker was not verified")

        return ProviderSmokeTestResult(
            provider=self.provider_name,
            model=self.model,
            elapsed_ms=max(0, int((time.monotonic() - started) * 1000)),
            marker_verified=True,
        )


class GrokSmokeTestProvider:
    """Non-clinical xAI Responses API connectivity check.

    Uses store=false and a fixed, non-clinical marker prompt. It is not wired to
    NORTHSTAR's clinical AI draft endpoint.
    """

    provider_name = "grok"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "grok-4.7",
        timeout_seconds: int = 120,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key.strip():
            raise ProviderSmokeTestError("XAI_API_KEY is required for the Grok smoke test")
        if not model.strip() or len(model) > 120:
            raise ProviderSmokeTestError("A valid Grok model identifier is required")
        self._api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def run_smoke_test(self) -> ProviderSmokeTestResult:
        payload = {
            "model": self.model,
            "input": (
                "NORTHSTAR non-clinical provider connectivity test. "
                "This request contains no patient, health, or clinical information. "
                f"Reply with exactly this marker and nothing else: {SMOKE_TEST_MARKER}"
            ),
            "store": False,
        }
        started = time.monotonic()
        try:
            async with httpx.AsyncClient(
                base_url=_XAI_URL,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=_timeout(self.timeout_seconds),
                follow_redirects=False,
                trust_env=False,
                transport=self.transport,
            ) as client:
                response = await client.post("/v1/responses", json=payload)
                response.raise_for_status()
                result = response.json()
        except httpx.HTTPError as exc:
            raise ProviderSmokeTestError(
                "xAI API request failed; check key, quota, and connectivity"
            ) from exc
        except ValueError as exc:
            raise ProviderSmokeTestError("xAI API returned invalid JSON") from exc

        if not isinstance(result, dict):
            raise ProviderSmokeTestError("xAI API returned an unexpected response shape")
        output = _grok_output_text(result)
        if output != SMOKE_TEST_MARKER:
            raise ProviderSmokeTestError("Grok smoke-test marker was not verified")

        return ProviderSmokeTestResult(
            provider=self.provider_name,
            model=self.model,
            elapsed_ms=max(0, int((time.monotonic() - started) * 1000)),
            marker_verified=True,
        )
