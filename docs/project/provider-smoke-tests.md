# NORTHSTAR provider smoke tests

**Status:** Implementation added; live API-key-backed checks have not yet been run from the owner's workstation.  
**Scope:** Non-clinical connectivity verification only.  
**Clinical boundary:** External Gemini and Grok adapters in this document are deliberately not wired to the clinical AI draft endpoint.

## Providers and purpose

| Provider | Check | What a pass proves | What it does not prove |
|---|---|---|---|
| Ollama | Local structured response using the existing M8 output schema | The local runtime can be reached, the configured model is installed, and a real response can be parsed as the expected abstention | Clinical accuracy, approved evidence, target-hardware suitability, or pilot safety |
| Gemini API | Fixed non-clinical marker request through the Gemini Interactions API | API key, endpoint, model ID, quota and basic response parsing work | Permission to use Gemini for clinical decision support or quality on clinical tasks |
| xAI / Grok API | Fixed non-clinical marker request through the Responses API with `store=false` | API key, endpoint, model ID, quota and basic response parsing work | Clinical accuracy, appropriate data processing for PHI, or suitability for production |

The Gemini developer API terms prohibit use in clinical practice, to provide medical advice, or in a manner overseen by or requiring medical-device regulatory clearance. Accordingly, this NORTHSTAR integration test sends only a generic non-clinical marker prompt. The Gemini adapter must not be enabled for clinical workflows under those terms.

xAI documents 30-day default retention for API requests and responses. The smoke test sets `store=false` to disable stored Responses API state; this is not represented as a complete retention, compliance, or PHI safeguard. Use synthetic non-clinical content only.

## Configuration

The repository-root `.env.example` lists the optional settings. Copy the example to a local `.env` file if one does not exist, then provide credentials locally:

```dotenv
OLLAMA_MODEL=llama3.2:1b
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-3.8-flash
XAI_API_KEY=your-xai-key
XAI_MODEL=grok-4.7
```

Never commit `.env`, paste API keys into chat, put keys in frontend variables, or add credentials to GitHub source files. The API key values are read only by the backend smoke-test script.

## Windows CMD execution

Start Ollama (the Windows Ollama app normally runs its local service), then:

```cmd
cd /d F:\clinical-intelligence-platform\services\api
set PYTHONPATH=.
set APP_ENV=test
python scripts\provider_smoke_test.py --provider all
```

The runner tests all three providers in sequence and exits non-zero if any selected provider is not configured, unavailable, rate-limited or returns an unexpected marker.

You can run one provider at a time:

```cmd
python scripts\provider_smoke_test.py --provider ollama
python scripts\provider_smoke_test.py --provider gemini
python scripts\provider_smoke_test.py --provider grok
```

The Ollama smoke test expects the configured model tag to exist locally. For the first workstation check:

```cmd
ollama pull llama3.2:1b
ollama list
```

## Architectural boundary

- The production/development clinical draft service continues to use the existing local Ollama adapter only, behind its existing disabled-by-default development/test gate.
- Gemini and Grok smoke-test clients have no method that accepts an arbitrary prompt, case, patient record, document, or evidence excerpt. Their requests are fixed, non-clinical marker checks.
- Neither external adapter is imported by `app.ai_gateway.service.get_provider` or the `/api/v1/ai/drafts` route.
- A passing external smoke test is connectivity evidence only. Any future provider proposal requires separate terms/privacy/security/legal review, explicit data-classification controls, provider-specific model evaluation, and a reviewed architecture change.
- No credentials or provider outputs are written to the NORTHSTAR audit trail by this smoke-test runner.

## Authoritative provider documentation

- Gemini API terms: https://ai.google.dev/gemini-api/terms
- Gemini Interactions API / structured output: https://ai.google.dev/gemini-api/docs/get-started
- xAI Responses API and `store=false`: https://docs.x.ai/developers/model-capabilities/text/generate-text
- xAI security / default retention: https://docs.x.ai/console/faq/security
- xAI model list: https://docs.x.ai/developers/models

**Do not change this document to say a provider passed until the corresponding real-key smoke test has been run and its exact date, provider model ID and elapsed time have been recorded.**
