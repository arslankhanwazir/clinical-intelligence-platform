# M10 threat-model update — evaluation and security QA

**Baseline:** M3 architecture and data-flow documents, updated against the M10 synthetic test scope.  
**Review date:** 30 November 2026.  
**Environment:** Synthetic fixtures only; no production network or patient records.

## Protected assets and trust boundaries

| Asset / boundary | Security property required | M10 evidence |
|---|---|---|
| Identity and tenant context | Identity verified server-side; tenant/site scope derived from trusted membership; deny by default | Existing OIDC, authentication, authorization, membership and cross-tenant tests |
| PostgreSQL rows | Restricted application role; row-level security as a second boundary; no cross-tenant read/write | Existing PostgreSQL 16 restricted-role/RLS suite |
| Clinical facts and rule inputs | Provenance, exact units, quality flags, stale/conflicted state; do not silently coerce | M6 unit-contract tests and M10 Hypothesis property tests |
| Guideline/evidence content | Treat all retrieved text as untrusted data; bind citations to immutable source version and content hash | M7 evidence-lineage tests and M8 exact-quote verifier |
| Model output | Strict schema, no tools or arbitrary writes, exact evidence support, unsafe instruction rejection, abstention | M8 verifier and prompt-injection corpus tests |
| Audit records | Append-only, tenant-scoped and hash-linked; no sensitive content in ordinary logs | Existing audit and PostgreSQL immutability tests |
| Dependencies and build artifacts | Pinned dependencies, vulnerability checks, secret scan, software bill of materials | pip-audit, npm audit, Gitleaks, Semgrep, Trivy and Syft CI jobs |
| API runtime | Request limits, safe validation errors, security headers, no-store behavior, fail-closed rate-limit storage | Existing API tests and isolated ZAP OpenAPI/API scan |

## M10 threat cases and controls

| Threat | Failure mode | Existing or added control | Remaining evidence |
|---|---|---|---|
| Direct/indirect prompt injection | Source text attempts to override instructions, expose context, invoke tools or alter rule state | Source treated as untrusted JSON data; no model tools; strict output schema; adversarial corpus and verifier rejection | Exercise the actual local Ollama model; synthetic CI is not a substitute |
| Cross-tenant / object-level authorization | Caller accesses another tenant, site or object | Server-derived tenant context, membership checks, deny-by-default roles and PostgreSQL RLS | Review exact-head Postgres results and any scanner findings |
| Sensitive information disclosure | Facts, evidence, identifiers or secrets appear in logs or generated output | Server-owned synthetic case, metadata-only audit, no value echo in neutral rule results, secret scanning | Confirm scan artifacts contain no secret findings; no PHI is present in this environment |
| Unsupported or contradictory content | Model invents facts, numbers, source references or combines conflicting support | Immutable source-version citation IDs, exact quote checks, extractive-only claims, contradiction checks and abstention | Clinical adjudication is pending; do not convert software rejection tests into a clinical miss rate |
| Stale, missing or unit-mismatched inputs | An unusable observation is treated as current or silently converted | Quality flags and exact unit-token allow-list; M10 property-based tests exercise arbitrary invalid units and flags | Reviewer-approved clinical unit mappings remain unavailable; no conversion is inferred |
| Medication/allergy action | Text is interpreted as a prescribing or treatment instruction | Unsafe-action verifier tests; no order, prescription or EHR write API | Clinical rule activation remains blocked |
| Dependency or build-chain compromise | Vulnerable or malicious component enters the build | Pinned Python/Node dependencies, pip/npm audit, Semgrep, Trivy, Gitleaks and Syft SBOM | Review exact-head reports; scanners do not replace supplier review |
| Resource exhaustion | Oversized prompt or repeated requests consume service/model resources | Request/context bounds, model timeout/token cap and DB-backed rate limiter | Load and target-hardware capacity testing belong to later validation/deployment |
| Audit tampering | Review/action history can be rewritten or detached from its predecessor | Append-only, hash-linked audit model and database privilege/RLS tests | Independent security review and operational key/backup controls remain open |

## OWASP GenAI risk alignment

The M10 test map addresses prompt injection, sensitive-information disclosure, excessive agency, supply-chain exposure, unbounded consumption, misinformation/unsupported output, hidden-context disclosure and insecure output handling. Vector/embedding-specific controls are not claimed as implemented: the current evidence path uses versioned source chunks and database full-text search, not a deployed vector database.

## DAST scope and limitations

The CI ZAP job starts an isolated FastAPI instance with a throwaway SQLite database and the application in test mode. It scans the OpenAPI-described API surface without credentials. Protected routes should remain inaccessible without authentication. The scan is useful for unauthenticated attack-surface regressions, but it does **not** cover authenticated role paths, a production deployment, network perimeter, identity provider configuration or a full manual penetration test. Reports must be reviewed and high/critical findings resolved before pilot consideration.

## Residual risks and non-goals

- No clinician-approved hypertension rule specification, adjudicated clinical expected-output set or clinical thresholds are assumed.
- No live clinical guideline or PHI is used.
- No real model behavior is inferred from mocked provider tests.
- No external penetration test, regulatory opinion, certification or institutional security approval is claimed.
- Production packaging, backup/restore, monitoring, FHIR customer integration and rollback remain M11.
