import hashlib
import json

from pydantic import ValidationError

from app.synthesis.prompt import PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt
from app.synthesis.provider import ModelProvider, ModelProviderError
from app.synthesis.schemas import ModelSelection, SynthesisContext, SynthesisDraftResult
from app.synthesis.verifier import (
    abstain_result,
    canonical_json,
    sha256_json,
    verify_and_render,
)


class SynthesisCoordinator:
    """Coordinate a local model draft and a deterministic, independent acceptance gate."""

    async def create_draft(
        self,
        context: SynthesisContext,
        provider: ModelProvider,
    ) -> SynthesisDraftResult:
        input_hash = sha256_json(context.model_dump(mode="json"))
        from app.synthesis.verifier import _context_blockers

        blockers = _context_blockers(context)
        if blockers:
            return abstain_result(
                context,
                reason_codes=blockers,
                input_context_sha256=input_hash,
            )

        try:
            response = await provider.generate(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=build_user_prompt(context),
                output_schema=ModelSelection.model_json_schema(),
            )
        except ModelProviderError:
            return abstain_result(
                context,
                reason_codes=("model_provider_unavailable",),
                input_context_sha256=input_hash,
            )

        response_hash = hashlib.sha256(response.content.encode("utf-8")).hexdigest()
        try:
            parsed = json.loads(response.content)
            selection = ModelSelection.model_validate(parsed)
        except (json.JSONDecodeError, ValidationError, TypeError, ValueError):
            return abstain_result(
                context,
                reason_codes=("invalid_model_output",),
                model_name=response.model_name,
                input_context_sha256=input_hash,
                model_output_sha256=response_hash,
            )

        # A model cannot return arbitrary narrative; the verifier accepts only IDs and exact quotes.
        return verify_and_render(
            context,
            selection,
            model_name=response.model_name,
            input_context_sha256=input_hash,
            model_output_sha256=response_hash,
        )
