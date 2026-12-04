# M8 synthetic AI gateway — runbook

**Purpose:** Exercise the M8 local model adapter and evidence-linked verifier using synthetic development data only.

## Safety defaults

- Gateway default: AI_GATEWAY_ENABLED=false.
- Default provider URL: http://127.0.0.1:11434; only loopback HTTP is accepted.
- No cloud inference. No PHI, real patient data, external clinical guidelines or third-party evidence.
- The model has no tools, shell, SQL, network, database or EHR write access.
- Model output is a draft. Invalid/unsupported output is rejected or abstained.
- M8 does not consume M6 rule outcomes; response says rule results are not provided.

## Check local Ollama

Run these from a Windows CMD window on the owner's workstation:

~~~cmd
ollama list
ollama --version
~~~

Do not assume a model exists. Select only a locally installed model that the workstation can run. Record the exact model tag returned by ollama list. Do not paste API keys or patient information; this local adapter does not need an external provider key.

## Configure a synthetic-only local test

Copy the API's .env.example to services/api/.env and set the exact installed model tag:

~~~ini
AI_GATEWAY_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=<exact-local-model-tag>
AI_GATEWAY_TIMEOUT_SECONDS=120
AI_GATEWAY_MAX_PREDICT_TOKENS=512
~~~

This setting is accepted only for development/test. The application rejects enabling the gateway in staging/production and rejects any non-loopback endpoint.

Start Ollama locally, then start the API using the existing project instructions. Check:

~~~text
GET /api/v1/ai/status
~~~

Expected status when the configured model exists locally: enabled=true, available=true, provider=ollama. If it is missing or the service is not running, status reports unavailable; do not use a remote provider as a workaround.

## Draft endpoint

POST /api/v1/ai/drafts accepts only synthetic case IDs, jurisdiction ZZ, synthetic source references, facts and missing-field IDs. It does not accept client-supplied citations. The API performs approved M7 evidence retrieval itself and ties each citation ID to the exact source version, location and hashes.

When approved synthetic evidence is unavailable, the API returns status=abstained without calling the model. When the model returns invalid JSON, an unknown source reference, unsupported quote/term/number, conflicting context or unsafe result, the verifier rejects it and the endpoint abstains.

## Evaluation record

For each real Ollama smoke test, record:
- Date/time and workstation specification
- Exact model tag and Ollama version
- Prompt version and temperature/token settings
- Synthetic corpus case ID and evidence source/version/hash
- Model output schema validity
- Verifier checks and reason codes
- Whether the result was a draft or abstention
- Runtime/latency and any resource errors

Do not claim the local model has passed until this report is completed with actual workstation results. Mock-provider tests do not replace this step.
