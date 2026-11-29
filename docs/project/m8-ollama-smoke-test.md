# M8 local Ollama smoke test

This is a workstation-only runtime check. It sends a small fixed connectivity payload, not a patient record, to the Ollama service bound to the local machine.

## Exact test model

Use **`llama3.2:1b`** for the first Windows smoke test. The M8 API does not silently pick a model: set `OLLAMA_MODEL` explicitly and keep the gateway disabled except during the test.

## Windows CMD

From the project root:

```cmd
ollama pull llama3.2:1b
ollama list

cd /d F:\clinical-intelligence-platform\services\api
set PYTHONPATH=.
set APP_ENV=test
set AI_GATEWAY_ENABLED=true
set OLLAMA_BASE_URL=http://127.0.0.1:11434
set OLLAMA_MODEL=llama3.2:1b

python scripts\m8_ollama_smoke_test.py
```

Expected result: the configured model appears in `ollama list`, the script receives a structured JSON response, and the model returns the expected `abstain` result. The script exits with an error if the model is missing, the Ollama service is unavailable, or the response does not match the schema.

## Safety boundary

- Only `127.0.0.1:11434` is allowed; the provider disables environment proxies and redirects.
- The test payload contains no patient facts, source text or clinical content.
- It verifies connectivity and schema parsing only. It does not prove model quality, clinical safety, latency suitability or adversarial robustness.
- After the test, set `AI_GATEWAY_ENABLED=false` or close the CMD session. The default setting remains disabled.

Record the exact model tag, Ollama version, date, elapsed time and pass/fail result in the project record after the workstation test is actually performed.
