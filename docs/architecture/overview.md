# Architecture overview — implemented engineering baseline

**Repository:** `clinical-intelligence-platform`  
**Product name:** SYNTELIO  
**Status boundary:** preclinical, synthetic-data engineering demonstrator; not approved for patient care.

## Architectural style

The platform uses a **modular monolith** with explicit backend and frontend boundaries. The repository does not require microservices, multi-agent orchestration or distributed infrastructure for its current engineering scope.

## Implemented components

- **Web:** Next.js and TypeScript clinician-oriented workspace with 12 application routes, authentication/session client code, workspace and synthetic-data screens, responsive and accessibility regression coverage.
- **API:** Python, FastAPI and Pydantic modular backend; SQLAlchemy models and Alembic migrations; server-side validation and authorization.
- **Identity and authorization:** OIDC access-token validation, tenant/site scope enforcement, RBAC and privileged-route assurance gates. The browser Authorization Code + PKCE S256 client has mocked-provider CI coverage; a live Keycloak realm, real MFA/ACR mapping and institutional end-to-end deployment are not verified.
- **Data and isolation:** relational persistence with PostgreSQL row-level security and restricted-role CI tests; local SQLite is used for synthetic development/testing.
- **Patient/encounter context:** grant-scoped synthetic patient/encounter context, immutable snapshots, hash-verified replay, current-record comparison and saved audit-linked comparison receipts. These are context-engineering functions, not clinical interpretation.
- **Deterministic rule infrastructure:** versioned rule-pack schemas, lifecycle/approval metadata and deterministic execution/gating. No clinician-approved clinical rule pack or clinical threshold set exists.
- **Evidence governance:** source/evidence registry, PDF ingestion, provenance, citation and freshness/rights/review workflow. Current evidence fixtures are synthetic; no approved clinical guideline corpus or third-party clinical source licence is represented.
- **AI gateway:** replaceable local model-provider boundary, structured synthetic draft output, verification and abstention, immutable decision-run records and read-only lineage. Draft generation accepts only server-owned `SYNTH-CASE-001`; it does not consume a selected/stored patient's context. Preserve `patient_link: not_linked`.
- **Audit and lineage:** append-only tenant audit events, linked AI decision-run/review/finalisation records, canonical SHA-256 checks and read-only lineage history. The ledger is tamper-evident by design, not described as tamper-proof or independently certified.
- **Interoperability:** read-only FHIR R4 adapter with validation and tests; a live customer FHIR/HIS integration is not proven.
- **Operations:** Linux systemd/NGINX deployment package, monitoring/metrics, backup/restore, release/rollback and restore-verification tooling. Encrypted physical restore is proven in disposable CI; target-host RTO/RPO remains open.
- **Quality:** API SQLite/PostgreSQL CI, formatting/lint/type checks, security/dependency scans, SBOM, synthetic safety evaluation, Playwright and accessibility automation within their tested scope.

## Separate data and AI flows

Stored patient/encounter context supports synthetic context viewing, replay and comparison under explicit grants. It is **not** automatically passed to the AI gateway.

The AI draft flow separately selects the fixed server-owned synthetic case, applies the available synthetic rule/evidence gates, invokes the configured local model adapter in an allowed development/test environment, verifies the structured result and stores its lineage. Any future clinical connection requires written E8 approval by a qualified clinician, implementation of the approved mapping, clinical safety assessment and the relevant legal/regulatory gates.

## Deployment boundary

The software includes customer-controlled on-premises/private-cloud deployment tooling as an engineering foundation. No production customer deployment or live hospital environment is represented. Public marketing/demo surfaces must use synthetic data only. Do not send PHI to an unreviewed hosting provider, external model provider, analytics service, log pipeline or development tool.

## Open integration and acceptance decisions

- Live institutional OIDC/Keycloak, MFA/ACR, production HTTPS/CORS and identity lifecycle.
- Customer-specific PostgreSQL/backup operations, target-host restore and measured RTO/RPO.
- Actual read-only FHIR/HIS connectivity and customer data mapping.
- Qualified clinical intended use, E8 mapping, clinician-approved rule/evidence content, hazard review and clinical evaluation.
- Jurisdiction-specific regulatory/privacy determination and independent security testing.
- Hosting/key-management and operational support model for an authorised customer deployment.

See the ADRs, E8 proposal, production-readiness checklist and evidence register for the current detail. Do not treat this architecture overview as clinical approval or a production deployment certification.
