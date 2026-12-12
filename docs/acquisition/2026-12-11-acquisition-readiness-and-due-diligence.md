# SYNTELIO acquisition asset and technical-diligence register

**As-of date:** 12 December 2026  
**Verified repository baseline:** `main` — `dea3542da8d97e0fad07e65d79bf1da654e6ae2c` (PR #95 application/UI corrections passed API, M10, M11 and secret-scan evidence; PR #96 seller-review acquisition package and PR #97–#98 buyer-research documents followed as documentation-only changes)  
**Repository:** [arslankhanwazir/clinical-intelligence-platform](https://github.com/arslankhanwazir/clinical-intelligence-platform)  
**Asset type:** preclinical, synthetic-data clinical-intelligence engineering foundation  
**Document purpose:** factual repository and technical-diligence summary; not a valuation, offer, legal opinion, clinical approval or guarantee of a transaction.

> This document replaces the earlier NORTHSTAR/M4-era snapshot. Use SYNTELIO as the product name. The seller's M14 acquisition execution checklist is maintained separately; this register records repository facts and technical limitations only.

## 1. Asset summary

SYNTELIO is a clinician-oriented clinical-intelligence engineering foundation intended to sit alongside an existing HIS/EHR. The repository contains a FastAPI modular backend, a Next.js workspace, tenant/access controls, deterministic rule-pack infrastructure, evidence provenance, synthetic patient-context workflows, AI verification and decision lineage, audit records, and deployment/operations tooling.

The asset is offered for potential acquisition and further productisation by an established healthcare technology organisation. It is **not** an approved clinical decision-support product, an EHR replacement, an autonomous clinician or a production hospital deployment.

## 2. Engineering components present

| Component | Repository evidence | Accurate transfer description |
|---|---|---|
| FastAPI backend | `services/api/`, SQLAlchemy models, Alembic migrations and API tests | Backend source, API contracts, data models and tests |
| Next.js workspace | `web/`; 12 application routes and responsive/browser test coverage | Frontend source and implemented workspace |
| Tenant and access controls | RBAC, tenant-scoped data access and PostgreSQL RLS restricted-role CI tests | Engineering implementation; not a security certification |
| Patient and encounter context | Synthetic patient/encounter context, grants, snapshots, replay, comparison and audit-linked receipts | Non-clinical synthetic context workflows; not patient-specific AI reasoning |
| Deterministic rules | Versioned rule-pack schemas, approval workflow and execution/gating foundation | Rule-engine infrastructure only; no clinician-approved clinical rule pack |
| Evidence library | PDF ingestion, versioned provenance, citation structures, freshness and rights/review workflows | Evidence governance foundation with synthetic fixtures; no approved clinical guideline corpus or acquired third-party source rights |
| AI gateway and verifier | Local-provider boundary, fixed synthetic case, structured output and verification/abstention | Synthetic engineering demonstration; not clinically validated or patient-specific AI |
| Decision-run lineage | Read-only lineage endpoint and stored draft-body/hash record; PR #88 adds body display; PR #90 adds successful create-to-lineage readback/hash assertions | Read-only provenance and integrity foundation; synthetic run remains `patient_link: not_linked` |
| Human review/finalisation | API/UI review and finalisation gates with step-up assurance checks | Workflow implementation; live institutional identity integration remains open |
| Deployment and operations | Linux systemd/NGINX package, backup/restore scripts, release/rollback and restore-verifier tooling | Reusable deployment/operations code; target-customer deployment is not represented |
| Security/evaluation automation | API CI, PostgreSQL RLS, secret scanning, M10 security/evaluation and M11 operational workflows | Automated checks within their tested scope; not independent penetration testing or certification |

## 3. Non-negotiable clinical and product limitations

- Development, demos and recorded evidence are synthetic-only. Do not use real patient data or PHI.
- The AI draft API accepts only the server-owned synthetic case `SYNTH-CASE-001`. It is not linked to a selected or stored patient; preserve `patient_link: not_linked`.
- E8 clinical input mapping is **NOT APPROVED**. No qualified clinician has approved the fields, terminology, units, freshness rules, missing/conflicting-data handling, intended population or sign-off authority required to connect stored patient context to clinical decision inputs.
- The deterministic engine exists, but no clinician-approved clinical rule pack, threshold set or treatment protocol exists.
- Evidence ingestion/provenance infrastructure exists, but clinical guideline approval and third-party source-rights clearance have not been completed.
- No clinical efficacy, patient outcome, safety-in-use or clinician-adjudicated validation claim is established.
- No DRAP or other regulatory authorisation, registration or certification is claimed.
- No live customer HIS/EHR/FHIR deployment, production hospital use, paying customer, revenue stream or authorised pilot is represented.
- No live Keycloak realm, production MFA/ACR mapping or institutional identity deployment is verified.
- No independent, deployment-aware penetration test, SOC 2 or ISO 27001 certification is claimed.

### Specific recorded engineering limitations

| Topic | Evidence-based statement |
|---|---|
| Model evaluation | The recorded `llama3.2:3b` synthetic adversarial evaluation is 8/9; `POS-CTRL-001` fails. Safety scenarios passed in that run. This is not clinical validation. |
| Local performance | One owner-run synthetic target-PC run recorded 20/20 requests at concurrency 2, p50 6.17 s, p95 7.01 s, 0.33 requests/s, mean CPU 92.1%, peak CPU 100%, and minimum available RAM 511 MB. Repeatability and capacity remain unproven. |
| Backup and restore | Encrypted pgBackRest physical backup/restore has been exercised on a disposable GitHub CI host. A target-host restore drill with measured RTO/RPO remains open. |
| Interoperability | A read-only FHIR R4 adapter and tests exist; a live customer integration is not proven. |
| Security | PostgreSQL 16 restricted-role/RLS and automated code/dependency/API checks pass in the recorded CI scope. They do not replace independent security testing or certify a deployment. |

## 4. Repository baseline and controls

### Provisional source snapshot (not a release)

- [Machine-readable source manifest](SYNTELIO-provisional-source-manifest-2026-12-12.json) — immutable commit `ba4902a`, tree `071f77a`, 410 tracked files and 68 directories.
- [Source download, checksum and clean-install runbook](SYNTELIO-provisional-source-runbook-2026-12-12.md).
- No tag, GitHub Release, downloaded archive checksum or clean-install report is present. Do not describe the manifest as a release or transfer package.


- Verified `main` baseline: `b47ec42ed0d1df1958ee66700b973f6cec1b9d2a`, after PRs [#88](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/88), [#89](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/89), [#90](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/90) and [#91](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/91) were merged.
- PR #88 adds a read-only display of the saved draft body and a database-level membership-suspension test.
- PR #89 applies the SYNTELIO display name to the app shell, synthetic publisher labels and README title.
- PR #90 verifies the existing successful synthetic draft creation can be read back through the lineage endpoint, the exact stored body matches the create response, the SHA-256 recomputes and integrity reports `verified`; it also asserts the patient link remains `not_linked`.
- PR #91 reconciles the current SYNTELIO brand and buyer-facing documents, updates the FastAPI display title and sample environment labels, and corrects the architecture, M11, M12, ownership, ruleset and evidence documentation. It deliberately preserves compatibility-sensitive database, OIDC, package, service, metric and migration identifiers.
- PR #92 adds a detailed software licence/provenance inventory, separates vulnerability scanning from licence clearance and synchronises the README/acquisition baseline.
- PR #93 adds the full commit-attribution appendix for records with Claude author/committer metadata; it is a factual provenance disclosure, not a legal ownership conclusion.
- PR #96 adds the seller-review acquisition teaser, technical diligence brief, proposed asset schedule, risk register, buyer FAQ and non-binding transaction outline. The 10-slide strategic acquisition deck is linked from `docs/acquisition/buyer-package/README.md`. These materials are not authorised for external circulation until seller and counsel review, verified contact details and final-release checks are complete.
- The provisional source snapshot manifest and runbook identify the exact `ba4902a` commit/tree and 410 tracked file blobs. They remain provisional: no release tag exists, the archive SHA-256 is not computed, and clean-install verification is outstanding.
- The PR #90 API workflow passed all three required checks: SQLite tests, PostgreSQL restricted-role/RLS security tests and quality checks. The SQLite run reported 335 passed and 24 skipped. [Run evidence](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48964681386).
- PR #91 passed API CI, M10 security/evaluation (including frontend responsive/axe regression, npm audit, SBOM, Semgrep, Trivy, ZAP and synthetic safety) and M11 Linux operational validation. [M10 run](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48965361344); [M11 run](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48965361380).
- Main ruleset ID `29063587` was verified active: pull requests and `sqlite-tests`, `quality-checks`, `postgres-security-tests` are required; branch deletion and non-fast-forward updates are blocked. The ruleset requires zero independent approvals.
- Repository visibility was public at this audit snapshot. Owner-controlled private conversion and access review remain open before confidential technical diligence.
- The remote branch inventory was not exhaustively classified; no branch deletion or history rewrite is authorised by this register.
- No current acquisition release/tag, reproducible release manifest or published checksum set was present at this snapshot.

## 5. Ownership, provenance and dependency licensing

The repository's proprietary `LICENSE` states an all-rights-reserved position for Arslan Khan. The ownership/contributions document contains the owner's development/contribution statement. Neither file is an independent legal opinion or conclusive proof of title.

Before any transfer, qualified counsel must reconcile contributor and commit history, AI-assisted contributions, employment/contractor and prior-work obligations, assignments, confidentiality duties, third-party assets, transfer warranties, jurisdiction and tax/payment terms.

Dependency review is not complete:
- Python dependency files pin direct runtime/development packages, but no complete transitive Python lock/licence schedule is present.
- The npm lockfile contains licence metadata for its package records, but individual licences and notices still require review for distributed runtime assets.
- The PR #91 CycloneDX 1.7 SBOM generated by Syft 1.57.2 contains 108 components; 71 have a licence value and 37 have no licence value in the SBOM. Missing SBOM metadata does not by itself mean a component is unlicensed. See the current [software licence and provenance inventory](../security/software-license-and-provenance-inventory.md) for exact npm lockfile counts, direct Python pins, missing-component groups, archive digest and unresolved actions.
- LGPL, MPL, CC-BY and other non-MIT obligations require item-specific legal review. PyPI/npm metadata are declarations from package publishers, not legal advice.
- Do not represent the source code as free of third-party obligations or transfer rights that the seller does not own.

## Provisional source snapshot refresh — 12 December 2026

The provisional source manifest has been regenerated for current `main` commit `dea3542da8d97e0fad07e65d79bf1da654e6ae2c`, tree `eec6c4209ddf3da3d37126ae978183c1dcb066a3`. The complete recursive tree records 423 files, 70 directories and 4,416,044 aggregate file bytes.

**This remains a Git-tree manifest, not a release.** No tag, GitHub Release, source archive SHA-256, clean archive extraction or clean install is claimed. The archive download could not be completed in the current working runtime because the GitHub archive host did not resolve. Use the updated source runbook to download the immutable commit archive from the owner's Windows environment and finish the checksum/clean-install steps before creating the acquisition tag.

## Buyer demonstration status — 12 December 2026

The [buyer walkthrough runbook](SYNTELIO-buyer-demo-runbook-2026-12-12.md) defines the synthetic-only fallback, two-minute introduction, seven-minute technical walkthrough, screenshot plan, buyer Q&A and explicit limitations for authenticated M12 replay/decision-lineage. PR #95 merged as `6856f7d245339901d207d561c6bfd2f9d05c724d`, correcting Administration tenant/MFA/session labels, Integration service-account provisioning labels and Evaluation clinical-evaluation status. Its final PR head passed API CI, M10 (including responsive/axe Playwright and ZAP), M11 and Gitleaks. Post-merge main M10, M11 and secret scan also passed on `6856f7d`.

The script is prepared, but actual clean local execution, screenshots, video recordings and independent replay remain outstanding. No hosted demo or actual recording is represented.

## Strategic buyer pipeline status — 12 December 2026

The initial eight-company research pass was merged in PR #97. PR #98 expanded the first-pass research to **20 organisations** and added four further tailored first-contact drafts; PR #98 merged as `dea3542da8d97e0fad07e65d79bf1da654e6ae2c`. The pipeline distinguishes strategic product adjacency from actual acquisition evidence and includes explicit fit barriers and public contact routes.

**No outreach has been sent, no NDA is signed and no target has expressed interest.** The 20 names are research targets, not qualified buyers. Before first contact, the seller must approve the teaser/deck and select the first wave; use only a verified public contact route and do not send source code on first contact.

See [buyer-pipeline/README.md](buyer-pipeline/README.md), [strategic buyer target pipeline](buyer-pipeline/strategic-buyer-target-pipeline-2026-12-12.md) and [first-contact drafts](buyer-pipeline/first-contact-outreach-drafts-2026-12-12.md).

## Buyer-package status — 12 December 2026

The confidential seller-review package is indexed at [buyer-package/README.md](buyer-package/README.md). It contains a one-page teaser, technical diligence brief, proposed asset schedule, known-limitations/risk register, buyer FAQ and non-binding transaction outline. The strategic acquisition deck is a 10-slide Gamma draft: [SYNTELIO — Strategic Acquisition Overview](https://gamma.app/docs/hzo0ujwuv6mwshm?source=mcp&client=chatgpt).

**External circulation is not yet authorised.** Seller review, verified contact details, final tagged/checksummed release, clean archive/install evidence, repository access decision and counsel review remain required. The transaction outline is non-binding and not a legal agreement.

## 6. Buyer diligence and transfer conditions

A strategic buyer should receive a bounded, synthetic-only demonstration and the relevant source/test/architecture/licence evidence through an agreed diligence process. Before transfer, establish the exact asset schedule and legal title; identify exclusions and non-transferable third-party accounts; agree the treatment of repositories, domains and credentials; and use counsel-reviewed confidentiality, transaction, IP-assignment and payment documents.

No unrestricted production credentials, real patient data or unreviewed secrets should be shared. Source access must be staged and contractually controlled. Do not transfer the agreed ownership or only critical copy before the payment/escrow conditions in the signed agreement are satisfied.

## 7. Verification references

- [Repository](https://github.com/arslankhanwazir/clinical-intelligence-platform)
- [PR #88 — lineage display and membership suspension test](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/88)
- [PR #89 — SYNTELIO visible name](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/89)
- [PR #90 — lineage stored-body/hash verification](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/90)
- [PR #90 required API CI checks](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48964681386)
- [Product naming and technical-identifier policy](../project/product-name.md)
- [Proprietary licence](../../LICENSE)
- [Ownership and contributions statement](../project/ownership-and-contributions.md)
