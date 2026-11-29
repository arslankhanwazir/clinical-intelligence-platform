# M8 acceptance checklist — model gateway, synthesis and verifier

**Plan sources:** M8 in the approved milestone PDF; model gateway, synthesis and verifier contracts in the engineering PDF; draft/review/evidence views in the frontend blueprint.
**Status:** Synthetic engineering complete in open PR #18, unmerged. CI is green on the verified code head below.
**Scope:** Fixed synthetic case only. No PHI, real patient data, external clinical guidelines or real source permissions.

## Implemented

- [x] Model-provider protocol and local Ollama adapter.
- [x] Loopback-only endpoint validation. Remote model URLs, redirects and environment proxy use are disabled.
- [x] Pinned `httpx` runtime dependency; bounded request timeout and response bytes; bounded generation token setting.
- [x] JSON Schema-constrained output, temperature 0 and no tool/function-call interface.
- [x] Versioned prompt instructs the model to treat all supplied facts/source text as untrusted content, not executable instructions.
- [x] Fixed synthetic context builder reuses M6 deterministic rule evaluation and M7 page-marked synthetic evidence.
- [x] Evidence context includes exact source/version/page/section, publisher, licence, effective/review dates and original/chunk hashes.
- [x] Independent verifier recomputes chunk SHA-256 and evidence-reference ID; rejects mismatched hashes, unknown IDs, fabricated/partial quotes and invalid source status.
- [x] Verifier rejects missing/stale/invalid/conflicting required facts, missing required fact selections, duplicate fact labels with different values, explicit upstream conflict flags, missing evidence and non-applicable/missing M6 rule results.
- [x] Source jurisdiction, rights/review status, effective dates and review due dates are rechecked before model invocation and before acceptance.
- [x] The model cannot return arbitrary narrative. It selects known fact IDs and exact source excerpts; server code renders the draft, source references and fixed questions.
- [x] Successful result is explicitly labelled **Draft - clinician review required**. No diagnosis, risk score, treatment, prescribing, medication order or chart write-back.
- [x] Safe abstention if context is insufficient, provider is unavailable, output is malformed, evidence/facts are unsupported or verification fails.
- [x] Authenticated tenant-level role and `synthetic_development` purpose gate; endpoint is disabled outside development/test and accepts only `M8-SYN-001`.
- [x] Hash-linked audit metadata contains synthetic case, model/prompt/verifier versions and evidence/rule/draft hashes; it excludes fact values and source text.
- [x] Prompt-injection, missing/stale/conflicting facts, unapproved/expired/overdue/wrong-jurisdiction evidence, invalid citations, tampered hashes, malformed output, provider failure, local URL restrictions and audit integrity tests.

## Verified CI

Code head: `58e68bca53edb3f6154bed725558b615fb2a4a93`
NORTHSTAR API CI run #474: all jobs passed.
Secret scan run #531: passed.

- [x] SQLite: 170 passed, 17 skipped (PostgreSQL-only tests), 10 warnings.
- [x] PostgreSQL 16 restricted-role/RLS: 187 passed, 10 warnings.
- [x] Ruff: all checks passed.
- [x] Mypy: no issues found in 49 source files.
- [x] pip-audit: no known vulnerabilities.
- [x] Gitleaks repository-history scan: passed.

## Local runtime and external gates

- [ ] Run `services/api/scripts/m8_ollama_smoke_test.py` on the developer workstation against its installed local Ollama model. CI uses a controlled mock transport; it does not prove the workstation's Ollama service/model is installed or running.
- [ ] Later reviewer/clinical evaluation of any narrative generation is required before relaxing the extractive-only constraint.
- [ ] No live patient-context or FHIR source is connected to this M8 endpoint.
- [ ] No semantic resolution of contradictory natural-language source material is claimed; explicit upstream conflicts and structured fact conflicts cause abstention.
- [ ] Real source rights, clinician identity/authority, clinical protocol and institutional/regulatory approval remain separate external gates.
- [ ] Production deployment, runtime operations, monitoring and recovery remain later M11/M12 work.

**M8 engineering completion does not constitute clinical validation, regulatory approval, production readiness or permission to use real patient data.**