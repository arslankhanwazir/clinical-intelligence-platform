from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from app.ai_gateway.provider_smoke_tests import (
    SMOKE_TEST_MARKER,
    GeminiSmokeTestProvider,
    GrokSmokeTestProvider,
    ProviderSmokeTestError,
)


def test_gemini_smoke_test_uses_fixed_nonclinical_prompt_and_structured_output():
    captured: dict[str, object] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["api_key"] = request.headers.get("x-goog-api-key")
        body = json.loads(request.content)
        captured["body"] = body
        return httpx.Response(
            200,
            json={
                "steps": [
                    {
                        "type": "model_output",
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(
                                    {"status": "ok", "marker": SMOKE_TEST_MARKER}
                                ),
                            }
                        ],
                    }
                ]
            },
        )

    async def scenario():
        provider = GeminiSmokeTestProvider(
            api_key="gemini-test-key",
            transport=httpx.MockTransport(handler),
        )
        return await provider.run_smoke_test()

    result = asyncio.run(scenario())

    assert result.provider == "gemini"
    assert result.model == "gemini-3.8-flash"
    assert result.marker_verified is True
    assert captured["url"] == (
        "https://generativelanguage.googleapis.com/v1beta/interactions"
    )
    assert captured["api_key"] == "gemini-test-key"
    body = captured["body"]
    assert isinstance(body, dict)
    assert body["model"] == "gemini-3.8-flash"
    assert body["response_format"]["mime_type"] == "application/json"
    assert "no patient, health, or clinical information" in body["input"]


def test_gemini_rejects_unverified_marker_without_exposing_response_body():
    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "steps": [
                    {
                        "type": "model_output",
                        "content": [
                            {"type": "text", "text": '{"status":"ok","marker":"wrong"}'}
                        ],
                    }
                ]
            },
        )

    async def scenario():
        provider = GeminiSmokeTestProvider(
            api_key="gemini-test-key",
            transport=httpx.MockTransport(handler),
        )
        await provider.run_smoke_test()

    with pytest.raises(ProviderSmokeTestError, match="marker was not verified"):
        asyncio.run(scenario())


def test_grok_smoke_test_uses_responses_api_and_disables_response_storage():
    captured: dict[str, object] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": SMOKE_TEST_MARKER}],
                    }
                ]
            },
        )

    async def scenario():
        provider = GrokSmokeTestProvider(
            api_key="xai-test-key",
            transport=httpx.MockTransport(handler),
        )
        return await provider.run_smoke_test()

    result = asyncio.run(scenario())

    assert result.provider == "grok"
    assert result.model == "grok-4.7"
    assert result.marker_verified is True
    assert captured["url"] == "https://api.x.ai/v1/responses"
    assert captured["authorization"] == "Bearer xai-test-key"
    body = captured["body"]
    assert isinstance(body, dict)
    assert body["model"] == "grok-4.7"
    assert body["store"] is False
    assert "no patient, health, or clinical information" in body["input"]


@pytest.mark.parametrize(
    ("provider", "message"),
    [
        (GeminiSmokeTestProvider, "GEMINI_API_KEY"),
        (GrokSmokeTestProvider, "XAI_API_KEY"),
    ],
)
def test_external_provider_requires_api_key(provider, message):
    with pytest.raises(ProviderSmokeTestError, match=message):
        provider(api_key=" ")
