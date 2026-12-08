"""M12 E4: the model digest is read from Ollama for the exact tag, and recorded as None when unreadable."""

import asyncio

import httpx

from app.ai_gateway.models import DecisionRun
from app.ai_gateway.providers import OllamaChatProvider


def _provider_with(handler):
    provider = OllamaChatProvider(
        base_url="http://127.0.0.1:11434", model="llama3.2:1b", timeout_seconds=5
    )
    provider._client = lambda: httpx.AsyncClient(
        base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler), trust_env=False
    )
    return provider


def _tags(models):
    return lambda request: httpx.Response(200, json={"models": models})


def test_digest_is_read_for_the_exact_model_tag():
    provider = _provider_with(
        _tags(
            [
                {"name": "llama3.2:3b", "digest": "sha256:bbb"},
                {"name": "llama3.2:1b", "digest": "sha256:aaa"},
            ]
        )
    )
    assert asyncio.run(provider.model_digest("llama3.2:1b")) == "sha256:aaa"


def test_digest_is_none_when_the_tag_is_missing_or_has_no_digest():
    provider = _provider_with(_tags([{"name": "llama3.2:3b"}]))
    assert asyncio.run(provider.model_digest("llama3.2:1b")) is None
    assert asyncio.run(provider.model_digest("llama3.2:3b")) is None


def test_digest_is_none_when_ollama_is_unreachable():
    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    provider = _provider_with(refuse)
    assert asyncio.run(provider.model_digest("llama3.2:1b")) is None


def test_decision_run_has_a_nullable_model_digest_column():
    column = DecisionRun.__table__.c.model_digest
    assert column.nullable is True
