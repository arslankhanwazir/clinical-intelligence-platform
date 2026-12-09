from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx


class ModelProviderError(RuntimeError):
    """Safe, content-free provider failure."""


class ModelUnavailableError(ModelProviderError):
    """The configured local model is not reachable or is not installed."""


@dataclass(frozen=True)
class ProviderCompletion:
    content: str
    model: str
    elapsed_ms: int


class ModelProvider(Protocol):
    provider_name: str

    async def list_models(self) -> tuple[str, ...]: ...

    async def generate(
        self,
        *,
        system_prompt: str,
        user_payload: str,
        output_schema: dict[str, Any],
    ) -> ProviderCompletion: ...


def _is_loopback_url(value: str) -> bool:
    parsed = urlsplit(value)
    host = parsed.hostname
    if parsed.scheme != "http" or host is None:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        return False
    if host == "localhost":
        return True
    try:
        import ipaddress

        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class OllamaChatProvider:
    """Local-only Ollama adapter; never enables tools, streaming or remote hosts."""

    provider_name = "ollama"
    max_response_chars = 24_000

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_seconds: int,
        max_predict_tokens: int = 512,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not _is_loopback_url(base_url):
            raise ValueError("Ollama provider accepts loopback URLs only")
        if not model or len(model) > 120:
            raise ValueError("A configured local Ollama model is required")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_predict_tokens = max_predict_tokens
        self.transport = transport

    def _client(self) -> httpx.AsyncClient:
        timeout = httpx.Timeout(
            self.timeout_seconds,
            connect=min(5, self.timeout_seconds),
        )
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            trust_env=False,
            follow_redirects=False,
            transport=self.transport,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )

    async def list_models(self) -> tuple[str, ...]:
        try:
            async with self._client() as client:
                response = await client.get("/api/tags")
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ModelUnavailableError("Local Ollama service is unavailable") from exc
        models = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            raise ModelProviderError("Local Ollama returned an invalid model list")
        names = []
        for item in models:
            if isinstance(item, dict):
                name = item.get("name") or item.get("model")
                if isinstance(name, str) and name:
                    names.append(name)
        return tuple(sorted(set(names)))

    async def model_digest(self, model: str) -> str | None:
        """Return the digest Ollama reports for this exact model tag, or None if it cannot be read."""
        try:
            async with self._client() as client:
                response = await client.get("/api/tags")
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError):
            return None
        models = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            return None
        for item in models:
            if isinstance(item, dict) and item.get("name") == model:
                digest = item.get("digest")
                if isinstance(digest, str) and digest:
                    return digest
        return None

    async def generate(
        self,
        *,
        system_prompt: str,
        user_payload: str,
        output_schema: dict[str, Any],
    ) -> ProviderCompletion:
        import time

        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_payload},
            ],
            "stream": False,
            "format": output_schema,
            "options": {
                "temperature": 0,
                "num_predict": self.max_predict_tokens,
            },
            "keep_alive": "5m",
        }
        started = time.monotonic()
        try:
            async with self._client() as client:
                response = await client.post("/api/chat", json=body)
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in {404, 503}:
                raise ModelUnavailableError("Configured local Ollama model is unavailable") from exc
            raise ModelProviderError("Local Ollama request failed") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise ModelUnavailableError("Local Ollama service is unavailable") from exc

        message = payload.get("message") if isinstance(payload, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        actual_model = payload.get("model") if isinstance(payload, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ModelProviderError("Local Ollama returned an empty model response")
        if len(content) > self.max_response_chars:
            raise ModelProviderError("Local Ollama response exceeded the configured safety limit")
        if actual_model is not None and actual_model != self.model:
            raise ModelProviderError("Local Ollama returned an unexpected model identifier")
        return ProviderCompletion(
            content=content,
            model=self.model,
            elapsed_ms=max(0, int((time.monotonic() - started) * 1000)),
        )
