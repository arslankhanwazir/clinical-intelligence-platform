# SYNTELIO — Proposed Asset Schedule

**Status:** Draft for negotiation and legal review · not an executed transfer schedule  
**Prepared:** 12 December 2026

This schedule identifies candidate items for an outright software/IP acquisition. The final schedule must be agreed against a frozen release SHA, verified archive, complete file inventory and counsel-reviewed chain of title. Listing an item here does not establish that every embedded third-party element is owned or transferable.

## A. Candidate included assets (subject to title/rights review)

| Asset group | Candidate inclusions | Verification / conditions |
|---|---|---|
| Source repository | `clinical-intelligence-platform` source tree, API, web workspace, migrations, tests, scripts and configuration templates | Transfer only the exact frozen/tagged commit identified in the definitive agreement |
| Backend | FastAPI/Python source, schemas, models, migrations, services, API tests and deployment interface | Third-party packages remain under their own licences |
| Frontend | Next.js/TypeScript source, components, routes, styles, tests and build configuration | Review fonts, icons, images, illustrations and generated assets for origin/licence |
| Synthetic workflow fixtures | Synthetic patient/encounter, evidence, rules, AI draft, audit and evaluation fixture code/data | Synthetic examples only; no PHI/customer data |
| Context/replay | Explicit-grant synthetic context, snapshot/replay, comparison, receipts and audit-linked metadata | No E8-approved clinical mapping or patient-specific AI link |
| AI/lineage | Fixed-case draft gateway, verifier/abstention interfaces, decision-run and read-only lineage code | Model weights, provider accounts, prompts or third-party assets only if separately identified and transferable |
| Evidence/rule governance | Evidence registry/provenance code, rule-pack registry/lifecycle/gating and related tests | No third-party guideline corpus or clinician-approved clinical rules included |
| Operations | Linux deployment scripts, systemd/NGINX templates, monitoring, backup/restore, release and rollback tooling | Target-customer environment and secrets excluded |
| Documentation | Architecture, API, engineering, security, runbooks, evidence maps and current acquisition documentation | Exclude any third-party documents not licensed for assignment |
| Brand/design material | SYNTELIO product identity files and repository-authored visual assets | Trademark/domain ownership/clearance not established; list only specifically verified rights |

## B. Express exclusions unless separately proven and named

- Real patient data, PHI, customer information, clinic records or private datasets.
- Customer systems, tenant environments, databases, backups, production credentials, keys, certificates or secrets.
- GitHub/cloud/vendor accounts, subscriptions, model-provider accounts or other non-transferable service accounts.
- Third-party model weights, model binaries or model-service rights not separately identified and legally transferable.
- Third-party clinical guidelines, textbooks, licensed source documents or external evidence corpus.
- Fonts, images, icons, stock assets or other materials whose rights do not permit assignment/sublicensing.
- Open-source dependencies beyond the licences and rights actually granted by their respective authors.
- Trademark registration, domain names or corporate entities unless explicitly listed with evidence of ownership and transferability.
- Any assets belonging to an employer, client, contractor, collaborator or other third party.

## C. Required schedules before signing

1. Final frozen release tag, commit SHA, archive SHA-256, file manifest and exclusions.
2. Current SBOM, direct and transitive dependency/licence inventory, shipped notices and third-party obligations.
3. File-by-file or asset-class provenance for fonts, icons, images, source documents, models and generated materials.
4. Contributor/commit/AI-assisted contribution review and employment/contract/invention-assignment reconciliation.
5. Domain/brand/trademark ownership and clearance record, if those rights are included.
6. Explicit list of transition assistance and any retained rights or exclusions.

## D. Buyer acknowledgement

Buyer should acknowledge in writing that the asset is a preclinical engineering demonstrator, synthetic-only, not clinically validated or regulator-approved, has no production customer deployment, and requires buyer-funded clinical, regulatory, integration, identity, security and operational work.

*This schedule is a discussion draft. It must be completed and approved by qualified counsel and signed by both parties before it forms part of a transaction.*
