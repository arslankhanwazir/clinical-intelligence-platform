import asyncio
import json

from app.core.config import get_settings
from app.synthesis.provider import ModelProviderError, OllamaChatProvider

_SCHEMA = {
    "type": "object",
    "properties": {"connected": {"type": "boolean"}},
    "required": ["connected"],
    "additionalProperties": False,
}

async def main() -> None:
    settings = get_settings()
    provider = OllamaChatProvider(settings)
    response = await provider.generate(
        system_prompt=(
            "This is a local connectivity test. Return only JSON matching the schema "
            "with connected set to true. Do not return any other text."
        ),
        user_prompt="Confirm the local model gateway is responding.",
        output_schema=_SCHEMA,
    )
    result = json.loads(response.content)
    if result != {"connected": True}:
        raise ModelProviderError("Local model did not return the required test response")
    print(f"OK: local Ollama gateway connected; configured model={settings.ollama_model}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ModelProviderError, json.JSONDecodeError) as exc:
        raise SystemExit(f"FAILED: local Ollama smoke test: {exc}") from exc