from dataclasses import dataclass
import json
from typing import Protocol

import httpx

from app.core.config import Settings


class ModelProviderError(RuntimeError):
    """A safe, non-sensitive model gateway error."""


@dataclass(frozen=True)
class ModelResponse:
    model_name: str
    content: str


class ModelProvider(Protocol):
    async def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: dict,
    ) -> ModelResponse: ...


class OllamaChatProvider:
    """Local-only Ollama chat adapter; deliberately exposes no tool/function-call interface."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._model = settings.ollama_model
        self._timeout = settings.model_gateway_timeout_seconds
        self._max_predict = settings.model_gateway_max_predict
        self._transport = transport

    async def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: dict,
    ) -> ModelResponse:
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "format": output_schema,
            "stream": False,
            "options": {
                "temperature": 0,
                "num_predict": self._max_predict,
            },
        }
        try:
            async with httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout),
                follow_redirects=False,
                trust_env=False,
                transport=self._transport,
            ) as client:
                async with client.stream("POST", "/api/chat", json=payload) as response:
                    response.raise_for_status()
                    chunks: list[bytes] = []
                    received = 0
                    async for chunk in response.aiter_bytes():
                        received += len(chunk)
                        if received > 131_072:
                            raise ModelProviderError(
                                "Local model provider response exceeded the size limit"
                            )
                        chunks.append(chunk)
                body = json.loads(b"".join(chunks).decode("utf-8"))
        except (
            httpx.TimeoutException,
            httpx.RequestError,
            httpx.HTTPStatusError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValueError,
        ) as exc:
            raise ModelProviderError(
                "Local model provider is unavailable or returned an invalid response"
            ) from exc

        message = body.get("message") if isinstance(body, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ModelProviderError("Local model provider returned an empty response")
        if len(content.encode("utf-8")) > 65_536:
            raise ModelProviderError("Local model provider response exceeded the content limit")
        return ModelResponse(model_name=self._model, content=content)
