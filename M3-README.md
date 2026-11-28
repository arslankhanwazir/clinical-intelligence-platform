# NORTHSTAR M3 architecture and security design package

This package records the M3 Architecture & Security Design baseline from the approved milestone plan and engineering blueprint.

## M3 design artifacts

- System-context architecture and Mermaid diagram.
- Data-flow and trust-boundary diagram.
- Initial STRIDE threat model (not formally risk-rated).
- Preliminary roles/permissions matrix.
- Privacy-impact question set (not a legal assessment).
- Customer-controlled deployment proposal.
- ADRs for identity, tenant isolation, audit and model boundary.
- OWASP/NIST control reference map.
- Tool/agent workflow, M3 acceptance checklist and product-owner decision record.

## Current implementation boundary

M3 is accepted by the product owner as a **design baseline for synthetic-only development**. M4 has since implemented part of that baseline in the FastAPI secure API foundation, including OIDC/JWKS token validation, tenant/site membership checks, PostgreSQL RLS context, append-only audit controls and rate limiting. See `docs/project/m4-implementation-record.md` for the implemented subset and test evidence.

The architecture diagrams and ADRs remain design records; they are not proof that every proposed module, integration or production control exists. No real Keycloak realm, customer deployment, PHI processing, clinical rules or clinical use is authorized.

## Review instructions

1. Treat the accepted ADRs as the current design baseline unless a later reviewed ADR supersedes them.
2. Keep clinical rules and evidence functions disabled until M1/M2 clinical, source-rights and regulatory gates are satisfied.
3. Do not enter real patient data or connect real clinic systems during synthetic development.
4. Independent security and privacy/legal review remain necessary before any PHI environment, customer pilot or production deployment.
