from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Awaitable, Callable
from typing import Any

from app.ai_gateway.provider_smoke_tests import (
    GeminiSmokeTestProvider,
    GrokSmokeTestProvider,
    ProviderSmokeTestError,
)
from app.core.config import get_settings
from m8_ollama_smoke_test import run_smoke_test as run_ollama_smoke_test


SmokeRunner = Callable[[], Awaitable[dict[str, Any] | Any]]


async def run_all(provider_filter: str) -> int:
    settings = get_settings()
    selected = (
        ("ollama", "gemini", "grok")
        if provider_filter == "all"
        else (provider_filter,)
    )
    failures = 0

    for name in selected:
        try:
            if name == "ollama":
                result = await run_ollama_smoke_test()
                provider = result["provider"]
                model = result["model"]
                elapsed_ms = result["elapsed_ms"]
                verified = bool(result["marker_verified"])
            elif name == "gemini":
                secret = settings.gemini_api_key
                if secret is None or not secret.get_secret_value().strip():
                    raise ProviderSmokeTestError("GEMINI_API_KEY is not configured")
                result = await GeminiSmokeTestProvider(
                    api_key=secret.get_secret_value(),
                    model=settings.gemini_model,
                    timeout_seconds=settings.ai_gateway_timeout_seconds,
                ).run_smoke_test()
                provider = result.provider
                model = result.model
                elapsed_ms = result.elapsed_ms
                verified = result.marker_verified
            else:
                secret = settings.xai_api_key
                if secret is None or not secret.get_secret_value().strip():
                    raise ProviderSmokeTestError("XAI_API_KEY is not configured")
                result = await GrokSmokeTestProvider(
                    api_key=secret.get_secret_value(),
                    model=settings.xai_model,
                    timeout_seconds=settings.ai_gateway_timeout_seconds,
                ).run_smoke_test()
                provider = result.provider
                model = result.model
                elapsed_ms = result.elapsed_ms
                verified = result.marker_verified

            if not verified:
                raise ProviderSmokeTestError("Provider response marker was not verified")
            print(f"PASS  {provider:<7} model={model} elapsed_ms={elapsed_ms}")
        except (Exception, SystemExit) as exc:
            failures += 1
            detail = str(exc) or "smoke test failed"
            print(f"FAIL  {name:<7} {detail}", file=sys.stderr)

    if failures:
        print(f"Provider smoke tests failed: {failures}/{len(selected)}", file=sys.stderr)
        return 1

    print(f"Provider smoke tests passed: {len(selected)}/{len(selected)}")
    print("External smoke tests used fixed non-clinical prompts only.")
    print("No patient data, health data, or clinical prompts were sent.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run NORTHSTAR provider connectivity checks. Gemini and Grok checks are "
            "fixed non-clinical API pings and are not clinical inference."
        )
    )
    parser.add_argument(
        "--provider",
        choices=("all", "ollama", "gemini", "grok"),
        default="all",
        help="Provider to test (default: all three)",
    )
    args = parser.parse_args()
    raise SystemExit(asyncio.run(run_all(args.provider)))


if __name__ == "__main__":
    main()
