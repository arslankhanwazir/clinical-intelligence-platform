# M9 API compatibility note — M8 close-out

**M9 branch:** `feature/m9-clinical-workspace`  
**M9 head when checked:** `c618d39534eb1ba78186f3112e5bc99e20296a0e`  
**Canonical M8:** PR #20, `feature/m8-ai-synthesis-verifier-closeout`.

M9 was not edited or rebased in the M6–M8 close-out.

## What already matches

- M9's API client targets `GET /api/v1/ai/status` and `POST /api/v1/ai/drafts`.
- It uses the same Ollama provider name and the same draft/abstained top-level states.
- M9 API requests already use tenant authorization headers through the shared API client.

## Required request change before integration

M9 currently defines `AiDraftRequest` with a case ID, jurisdiction, client-supplied evidence query, facts and missing fields. Canonical M8 intentionally rejects these extra fields and loads all context from a server-owned synthetic fixture.

Replace the frontend request type with the literal case selector only:

```ts
export interface AiDraftRequest {
  case_id: "SYNTH-CASE-001";
}
```

Request body example:

```json
{ "case_id": "SYNTH-CASE-001" }
```

Do not add client-side fact values, patient observations, missing-field records, evidence text, citation objects, source IDs, page numbers or hashes.

## Required response type expansion

M9's current `AiDraftResponse` is incomplete. When the frontend is next worked on, align it with the backend `SyntheticDraftResponse` schema and include:
- `verification.status`, `verification.checks` and `verification.reason_codes`;
- `missing_fields` and `clinician_questions`;
- `provider`, `model`, `prompt_version`, `reason_codes` and `disclaimer`;
- retrieved evidence objects with citation ID and exact source/version/jurisdiction/page/section/chunk/original/chunk hash metadata;
- claim fact support and exact evidence support.

Keep the `rule_results_status` literal `not_provided`; M8 does not send M6 rule results to the model.

## Sequence

This note is a compatibility record only. No frontend files were changed in the close-out. Rebase M9 onto PR #20 after the canonical PR is accepted, then make these contract updates as part of M9—not in the M6–M8 close-out.
