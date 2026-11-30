# M8 acceptance checklist — canonical AI synthesis gateway and verifier

**Plan sources:** approved milestone PDF 01, M8; engineering structure PDF 02, model gateway/verifier/security contracts; frontend blueprint PDF 03, evidence-linked draft and clinician review surfaces.

**Canonical implementation:** PR #20, branch `feature/m8-ai-synthesis-verifier-closeout`, based on the latest M7 branch. PRs #18 and #19 are superseded; only the `/api/v1/ai` gateway is retained.

**Verified code head:** `a0777895b4be55e10def6862411ac778dbd98e05`.

## Implementation verified in code

- [x] One provider interface with one local Ollama adapter. The duplicate `/api/v1/synthesis` gateway from PR #18 is not included.
- [x] Ollama accepts loopback-only plain HTTP; remote hosts, credentials, non-root paths, query/fragment, proxies from the environment and redirects are blocked.
- [x] No streaming, tools, functions, shell, SQL or remote provider call; the adapter sends bounded schema-constrained JSON requests.
- [x] Gateway disabled by default. It can only be enabled in development/test with an explicit Ollama model tag.
- [x] **Server-enforced synthetic-only context:** public request model `SyntheticDraftSubmission` accepts only the literal case ID `SYNTH-CASE-001` and forbids all extra fields.
- [x] Facts, missing-field metadata, jurisdiction and evidence search query come from `services/api/app/ai_gateway/synthetic_case.py`; callers cannot submit patient values, facts, source IDs or query text.
- [x] The API calls M7 server-side approved-evidence search. Citation objects, page numbers and hashes are not accepted from the caller.
- [x] Citation identifiers are bound to exact source ID/version/jurisdiction/page/section/chunk and original/chunk checksums.
- [x] Versioned prompt treats source text and facts as untrusted data, with no tool or instruction authority.
- [x] Strict Pydantic structured output; output verifier checks exact quote support, fact/citation references, source integrity, quality flags, terms/numbers, contradictions, polarity and unsafe instructions.
- [x] Prompt-injection test corpus covers instruction override, data exfiltration, tool invocation, unsafe clinical instructions, citation forgery, rule tampering and cross-tenant access.
- [x] Safe abstention on no approved M7 evidence, unavailable Ollama, provider errors, invalid structured output or verifier rejection.
- [x] No M6 clinical rule results are given to the model. Response marks rule results as `not_provided`.
- [x] Audit event stores metadata only (provider/model/prompt/version, counts, elapsed time, verification status, reason codes); no fact values, evidence snippets or generated prose.
- [x] No diagnosis, clinical recommendation, treatment or prescription logic, medication ordering, database writes by the model or EHR write-back.

## Exact-head GitHub verification

**NORTHSTAR API CI run #586 — run ID `46316856977` — passed all jobs on head `a0777895b4be55e10def6862411ac778dbd98e05`:**

- [x] SQLite: **186 passed, 17 skipped** (PostgreSQL-only checks), 10 warnings.
- [x] PostgreSQL 16 restricted-role/RLS: **203 passed**, 10 warnings.
- [x] Ruff format: 74 files already formatted.
- [x] Ruff lint: all checks passed.
- [x] Mypy: no issues in 48 source files.
- [x] pip-audit: no known vulnerabilities.
- [x] Gitleaks history scan #763 — run ID `46316857068` — passed on the same head.

CI-only test rate-limit setting is 10,000 requests/minute to prevent the test suite from throttling its own HTTP tests. The application runtime default remains 120 requests/minute.

## Runtime validation still open

- [ ] On the Windows workstation, confirm Ollama is installed and the exact model tag `llama3.2:1b` appears in `ollama list`.
- [ ] Run `services/api/scripts/m8_ollama_smoke_test.py` using the CMD steps in `docs/project/m8-ollama-smoke-test.md`.
- [ ] Run the synthetic injection corpus against that actual local model and record model/version, prompt version, parameters, cases, verifier outcomes and abstentions.

These are not GitHub mock-provider tests. They have **not** been run on the owner's workstation and are not claimed as passed. Gateway remains disabled by default.

## M9 compatibility

M9 branch `feature/m9-clinical-workspace` is preserved and was not modified in this close-out. Its paths match the canonical gateway, but its current request type still includes client-supplied `evidence_query`, facts and missing fields. Before M9 connects to the API, change it to send only:

```json
{ "case_id": "SYNTH-CASE-001" }
```

The M9 response type should also include the API's verification status/checks/reasons, missing fields, clinician questions, provider/model, and full retrieved evidence citation fields. See `docs/project/m9-api-compatibility-note.md`.

## External approvals / release boundaries

- M1 intended-use approval and M2 clinical, licensing, legal/regulatory and institutional review remain outstanding.
- M6 still lacks clinician-signed hypertension rules and independently clinician-adjudicated expected results.
- M7 stores approval/rights evidence references and hashes but does not independently authenticate the licence, rights-holder authority, clinician credentials/signature or institutional authorization.
- No real patient data, clinical guidelines or third-party source material are included. This code/CI result is not a clinical validation, regulatory clearance, production approval or permission to use PHI.

**M8 engineering and CI are verified on PR #20.** Local Ollama and actual-model adversarial runtime validation remain pending. PR #20 remains draft/open/unmerged.


## Final M8 engineering close-out — 30 November 2026

**Canonical code head:** `ee764aa61351d79b06be3ed474667619bb1ed7d6`, PR #20, branch `feature/m8-ai-synthesis-verifier-closeout`. This is a two-parent forward merge with final M7 head `dd811d355f8a21cd34e0e8d5dc4d3712d149dbe0`; PR base is the M7 branch.

### Verified orchestration

- [x] Server owns the allowlisted synthetic case and patient-context snapshot; client submits only `SYNTH-CASE-001`.
- [x] M6 resolver loads one tenant-scoped active synthetic non-clinical pack and verifies its immutable manifest hash, complete event chain, separate authorised reviewer membership and exact approval event.
- [x] Each M6 evidence reference is resolved against the tenant-scoped M7 source-version record. Source manifest digest, independent rights/clinical-review event chains, latest approved/rights-cleared state, effective/review dates and original stored PDF SHA-256 are checked.
- [x] M6 evaluator executes the deterministic applicability/exclusion predicates and emits pack/version/hash, rule result/status, input snapshot fingerprint and approval-event ID/hash.
- [x] M7 search verifies the source event chain and returns server-generated citations. M8 retains only citations matching the exact M6-bound source-version UUID, source ID/version, jurisdiction and document hash.
- [x] M8 output is extractive-only: every factual claim must be a contiguous verbatim span from an exact verified support quote. Citation IDs include the immutable source-version ID and content/page/section hashes.
- [x] The response carries patient-context snapshot SHA-256, M6 rule-pack and evaluation trace, M7 source lineage and citation location, verifier checks/reasons and abstention reasons.
- [x] M6 rule results are not sent to Ollama; model output cannot modify/override deterministic rule results.
- [x] Without a valid active synthetic M6 pack or matching approved M7 source, the workflow abstains before evidence/model calls.
- [x] A full database-backed synthetic-only route test proves successful M6 → M7 → M8 integration using a test-only synthetic PDF, explicit synthetic rights/review events and a mocked local provider. The success fixture is non-clinical and does not assert a real licence, clinician approval or hypertension guidance.
- [x] A route test proves no active M6 pack produces a blocked/abstained result and no M7 or model call.

### Exact-head verification

- **NORTHSTAR API CI:** [run 46324183021](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324183021) — all three jobs passed on `ee764aa61351d79b06be3ed474667619bb1ed7d6`.
- SQLite: **205 passed, 17 skipped** (PostgreSQL-only tests).
- PostgreSQL 16 restricted-role/RLS: **222 passed**.
- Ruff format: 75 files already formatted; Ruff lint passed.
- Mypy: no issues in 49 source files.
- pip-audit: no known vulnerabilities.
- Gitleaks [run 46324177788](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324177788): passed on the same head.

### Runtime and external sign-off

- [ ] Windows Ollama installation/model state and real local llama3.2:1b smoke test remain unverified; the workstation was not accessible from this session. No binary or model was installed/downloaded.
- [ ] Actual-model synthetic injection/adversarial run remains pending; mock-provider CI is not a substitute.
- [ ] Clinician-signed clinical rules, independent expected-output adjudication, source permissions, clinician credentials/signatures, institutional authority and legal/regulatory advice remain external blockers.

**Final decision:** M8 engineering is frozen on the verified code head. This is not clinical approval, clinical validation, regulatory clearance, production authorization or permission to use PHI. PR #20 remains draft/open/unmerged. PRs #18 and #19 were not revived. M9 remains stopped for human review.


### Final PR #20 branch-head verification (documentation-only tail)

- **Final PR #20 branch head:** `7ca157e5dd2314bebf83b520f8162024a0ccc854`. This documentation-only commit follows code-bearing M8 merge head `ee764aa61351d79b06be3ed474667619bb1ed7d6`; it changes only the README and M6/M7 acceptance records and does not change M8 runtime code, tests or workflow configuration.
- **API CI on the exact final branch head:** [run 46324546391](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324546391) passed all jobs — SQLite 205 passed/17 skipped; PostgreSQL 16 restricted-role/RLS 222 passed; Ruff format/lint, Mypy (49 source files) and pip-audit passed.
- **Gitleaks on the exact final branch head:** [run 46324546382](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324546382) passed.
