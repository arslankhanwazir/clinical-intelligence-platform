# Step S3 evidence: clinician review of AI drafts (M12 item 20)

Branch: feature/m12-review-event (base: origin/main, which includes PR #24 merged)
Status: engineering DONE; owner verification after push.

## What changed
- `services/api/app/ai_gateway/review.py`: append-only `DraftReview` (one per run and tenant), recording service, and `finalisation_blocker` gate.
- `services/api/app/api/routes/ai.py`: `POST /api/v1/ai/drafts/{run_id}/reviews` (201) and `GET /api/v1/ai/drafts/{run_id}/review`. Clinician role only. Audit event `ai.draft.reviewed`.
- `services/api/migrations/versions/0013_m12_draft_reviews.py`: table, foreign key to the run in the same tenant, tenant row-level security with FORCE (PostgreSQL), update and delete rejected.
- `.github/workflows/m11-linux-validation.yml`: application role granted SELECT/INSERT on `ai_draft_reviews`.

## Rules enforced
- Only a generated draft (`outcome=draft`) can be reviewed; abstained runs return 409.
- One review per run; a second attempt returns 409.
- `edited` requires the SHA-256 of the edited text; other decisions must not carry it (422).
- Unknown run returns 404 (tenant-scoped).
- Non-clinician principals get 403.
- The review stores the run's draft hash, so a review cannot silently attach to a different draft.

## Verification (sandbox, this step)
| Check | Result |
|---|---|
| Migrations SQLite (to 0013) and PostgreSQL 16 | OK |
| Full backend suite, SQLite (CI path) | 282 passed, 20 skipped |
| Review tests on SQLite | 6 passed |
| PostgreSQL as restricted role: review, decision-run, RLS, AI | 51 passed (includes cross-tenant check for reviews) |
| `ruff format --check`, `ruff check`, `mypy app` | Clean |

## Not in this step (honest limits)
- No finalisation endpoint exists yet. `finalisation_blocker` is the gate it must call; it is tested but nothing calls it yet.
- The frontend "Accept and Attest" control is still simulated. Wiring it to this API is step 6.
- The review text is not stored, only its hash, for edits; the rationale is stored (max 2000 characters).
