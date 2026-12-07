# Step S2 evidence: one linked decision-run record per AI draft (M12 item 15)

Branch: feature/m12-decision-run (base: feature/m11-deployment-hardening)
Status: DONE in engineering; awaiting owner verification.

## What changed
- `services/api/app/ai_gateway/models.py`: append-only `DecisionRun` (context hash, rule-pack hash and input snapshot, evidence chunk references, model, prompt version, verifier version, verification outcome, reason codes, draft hash).
- `services/api/app/ai_gateway/decision_run.py`: canonical draft hash (sorted-key JSON, SHA-256) and the record builder.
- `services/api/app/api/routes/ai.py`: every draft path (abstained or draft) writes one run row in the same transaction as its audit event; the audit metadata now carries `decision_run_id`, `patient_context_snapshot_sha256`, `rule_pack_sha256`, `draft_sha256`, `verifier_version`.
- `services/api/app/ai_gateway/verifier.py`: `VERIFIER_VERSION` constant.
- `services/api/migrations/versions/0012_m12_decision_runs.py`: table, tenant row-level security with FORCE (PostgreSQL), update/delete rejected (PostgreSQL trigger; SQLite triggers).
- `.github/workflows/m11-linux-validation.yml`: application role granted SELECT/INSERT on `decision_runs`.

## Verification (run in the sandbox on 3 Dec 2026)
| Check | Command | Result |
|---|---|---|
| Migrations (SQLite) | `alembic upgrade head` | OK, 0012 applied |
| Full backend suite (SQLite, CI path) | `pytest services/api/tests -q` | 276 passed, 19 skipped (was 273 passed, 18 skipped before this step; the 19th skip is the PostgreSQL-only cross-tenant test, which runs on PostgreSQL: 44 passed there) |
| AI gateway + decision-run tests (SQLite) | `pytest test_decision_run.py test_ai_gateway.py` | 25 passed |
| Migrations (PostgreSQL 16) | `alembic upgrade head` as admin | OK, 0012 applied |
| PostgreSQL tests as restricted role | `pytest test_decision_run.py test_postgres_rls.py test_ai_gateway.py` | 43 passed before the RLS addition; RLS file then 19 passed |
| Format | `ruff format --check app tests` | 98 files already formatted |
| Lint | `ruff check app tests` | All checks passed |
| Types | `mypy app` | No issues in 61 source files |

## What the tests prove
- Abstained draft writes exactly one run whose fields equal the response (snapshot hash, rule-pack hash, status, prompt, verifier, reason codes, draft hash, evidence chunk hashes).
- The successful draft path (M6 rule applicable, M7 evidence, verifier passed) writes the same linked record; the test is in `test_ai_gateway.py`.
- The draft hash is canonical: key order does not change it; any change to the response does.
- Run rows cannot be updated or deleted (verified on PostgreSQL and SQLite).
- The application role cannot see another tenant's runs (PostgreSQL RLS).

## What this does not prove
- It does not record the Ollama model digest; only the configured model name is stored. Recording the digest is a follow-up (needs the owner's Ollama instance).
- It does not add the clinician review (that is S3).
- No clinical content was created or changed.
