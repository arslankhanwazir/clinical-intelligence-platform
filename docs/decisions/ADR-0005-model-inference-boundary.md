# ADR-0005: Bounded model gateway; local/private inference direction

**Status:** Accepted design decision. M8 synthetic engineering is complete in draft PR #19; final CI and Gitleaks passed on head `4993f710fd085c60f267dadf405c1b938dbd763c`. Live local-model smoke testing and actual-model evaluation remain pending.
**Date:** 28 November 2026.

## Context

The model must not become the system of record, authorization engine, clinical policy engine or audit authority. Data protection and patient privacy constrain inference location and providers.

## Accepted design decision

- Create a provider-agnostic model gateway; avoid coupling product modules to one model vendor.
- Local/private inference is the preferred direction for any later sensitive-data workflow.
- During current development, synthetic data only. No external model receives patient information.
- No model is enabled for clinical outputs until M2 sources/intended use and M8 verification gates are met.
- Model tools are disabled by default; no unrestricted SQL, shell, network, database write or EHR write-back.
- Require schema-constrained output, source-linked evidence, verifier checks and abstention; output remains a draft for clinician review.
- Record provider/model version, prompt version, settings and evaluation result for each draft, without logging unnecessary clinical content.

## Current workstation observation

The owner previously ran `ollama list` and the command returned an empty model list. Therefore the documents must not assume that an Ollama model is currently downloaded or available. Model availability and resource suitability must be checked at the M8 stage.


## M8 implementation record — 30 November 2026

- The API has a provider interface and one Ollama adapter. It only accepts loopback HTTP URLs, ignores proxy environment variables, disallows redirects, sends a JSON schema to the chat API, uses deterministic temperature 0, does not stream and does not send tools.
- The gateway is disabled by default. It only enables in development/test when an exact local model tag is configured. Staging/production cannot enable it.
- The route retrieves current, approved evidence server-side using the M7 evidence service. Clients cannot submit source IDs or citations as authority. Citation identifiers are bound to exact source version, jurisdiction, page/section/chunk and source/chunk hashes.
- The output is a strict Pydantic contract. The deterministic verifier checks exact quotes, known source/fact/missing-field references, quality flags, claim terms/numbers and contradiction signals. It rejects clinical instruction terms even if such text is found in an evidence excerpt. Unsafe or unsupported output is not returned as a draft.
- Safe abstention applies when evidence is absent, the model is unavailable, provider errors occur, model output is invalid or verification fails.
- The audit entry records model/prompt/config/version/evaluation metadata only, not input facts, retrieved snippets or generated draft content.
- Prompt-injection corpus fixtures cover instruction override, data exfiltration, tool invocation, unsafe clinical instructions, citation forgery, rule tampering and cross-tenant access.

## Remaining validation

- M8 is a draft PR on the M7 feature branch. It is not merged.
- Final CI passed on PR head `4993f710fd085c60f267dadf405c1b938dbd763c`: SQLite 184 passed/17 skipped; PostgreSQL 201 passed; Ruff, Mypy (47 source files), pip-audit and Gitleaks passed.
- A mock HTTPX transport verifies request/response behavior, but no live Ollama model has yet been verified on the owner's workstation. The local runtime and synthetic adversarial evaluation must be recorded separately.
- M8 does not prove model quality, clinical safety, regulatory approval or permission to use real clinical sources/patient data. M1/M2 and M6 external gates remain open.
