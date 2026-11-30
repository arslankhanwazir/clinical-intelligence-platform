from __future__ import annotations

import asyncio
import json
from typing import Any

from app.ai_gateway.providers import OllamaChatProvider
from app.ai_gateway.schemas import ModelDraftOutput
from app.core.config import get_settings


async def run_smoke_test() -> dict[str, Any]:
    settings = get_settings()
    if not settings.ollama_model:
        raise SystemExit("Set OLLAMA_MODEL before running this smoke test.")

    provider = OllamaChatProvider(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout_seconds=settings.ai_gateway_timeout_seconds,
        max_predict_tokens=settings.ai_gateway_max_predict_tokens,
    )
    installed = await provider.list_models()
    if settings.ollama_model not in installed:
        raise SystemExit(
            f"Configured model {settings.ollama_model!r} is not installed. "
            "Run 'ollama pull llama3.2:1b' and check 'ollama list'."
        )

    completion = await provider.generate(
        system_prompt=(
            "This is a local model connectivity test only. Return one valid JSON object "
            "matching the supplied schema. Set decision to abstain, claims to an empty list, "
            "and abstain_reason_code to insufficient_context."
        ),
        user_payload=json.dumps(
            {
                "test": "NORTHSTAR provider connectivity",
                "data_classification": "synthetic_nonclinical_smoke_test",
                "contains_patient_data": False,
            },
            sort_keys=True,
        ),
        output_schema=ModelDraftOutput.model_json_schema(),
    )
    parsed = ModelDraftOutput.model_validate_json(completion.content)
    if parsed.decision != "abstain" or parsed.abstain_reason_code != "insufficient_context":
        raise SystemExit("Local model returned an unexpected smoke-test decision.")

    return {
        "provider": "ollama",
        "model": completion.model,
        "elapsed_ms": completion.elapsed_ms,
        "marker_verified": True,
    }


async def main() -> None:
    result = await run_smoke_test()
    print(f"Provider: {result['provider']}")
    print(f"Installed model: {result['model']}")
    print(f"Elapsed: {result['elapsed_ms']} ms")
    print("Structured JSON: valid")
    print("Decision: abstain (expected for empty synthetic connectivity context)")
    print("No patient data or clinical content was sent.")


if __name__ == "__main__":
    asyncio.run(main())
