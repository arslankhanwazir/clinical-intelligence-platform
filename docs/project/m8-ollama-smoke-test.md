# M8 local Ollama gateway smoke test

Run this after syncing the M8 feature branch locally. It sends a short synthetic connectivity prompt to the local Ollama service; no patient or clinical information is used.

## 1. Confirm Ollama and model

In Windows CMD:

```cmd
ollama list
```

Use an installed model name. The API default is `llama3.2:1b`; override it with `OLLAMA_MODEL` if your local model has another name.

## 2. Run the gateway smoke test

From the API directory:

```cmd
cd /d F:\clinical-intelligence-platform\services\api
set PYTHONPATH=.
set OLLAMA_MODEL=llama3.2:1b
python scripts\m8_ollama_smoke_test.py
```

Expected result:

```text
OK: local Ollama gateway connected; configured model=llama3.2:1b
```

The script uses the same loopback-only Ollama adapter, timeout, structured JSON schema and bounded response path as the API. It does not test clinical quality or approve any source.

## 3. M8 API boundary

The preview endpoint is `POST /api/v1/synthesis/synthetic-draft`. It accepts only the fixed case ID `M8-SYN-001`, requires a tenant-level permitted role and `synthetic_development` purpose, and is disabled outside `development` and `test`.

The model returns only fact IDs, evidence IDs, exact excerpt selections and fixed question codes. The API server renders the draft and exact citations. No free-form clinical prose is accepted from the model.

## 4. Important limits

GitHub CI tests the adapter with a mocked local transport. A live Ollama smoke test has **not** been run on the developer workstation from this PR. The application still requires external review of real sources, clinician approval and regulatory/institutional clearance before real evidence or clinical use.