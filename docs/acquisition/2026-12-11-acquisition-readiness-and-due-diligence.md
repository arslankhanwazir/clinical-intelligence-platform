# SYNTELIO acquisition asset and technical-diligence register

**As-of date:** 12 December 2026  
**Verified untagged source-package candidate:** `main` `b7c20ac6ac0209c87cc8d19093ab19a3b28a9d61` (tree `ec01abc2efaf0751362f24dc8a4b98b064e4da6c`); **archive:** `syntelio-b7c20ac.tar.gz` (2,041,550 bytes; SHA-256 `e5d91b40e0d7485dee4e86fdc08a2900c2a090f79ee7f47c0489fa4c8c74e1a6`); **tracked files:** 428 (428 archive entries); **GitHub Actions artifact:** `syntelio-acquisition-source-b7c20ac` (ID `16625412191`; ZIP SHA-256 `8539115c1e64b7db7f99f9df2f9dccbcf9fb968e10c4725cbbfef042ada08fec`; expires 11 Jan 2027); **application-code validation baseline:** `6856f7d245339901d207d561c6bfd2f9d05c724d`. This is a verified untagged package candidate, not a GitHub Release or external-disclosure approval.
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

- [Machine-readable source manifest](SYNTELIO-provisional-source-manifest-2026-12-12.json) — immutable source snapshot `4867ca64ef67782cb96bd6c037ab092cba7a116a`, tree `a311ca40716f277d61647c24cc41b562e48fb036`, 423 tracked files and 70 directories.
- [Source download, checksum and clean-install runbook](SYNTELIO-provisional-source-runbook-2026-12-12.md).
- No acquisition version tag or GitHub Release has been published. A reproducible untagged source-package candidate now exists for main `b7c20ac6ac0209c87cc8d19093ab19a3b28a9d61`; the exact-SHA package manifest, archive, checksum and four same-SHA run references are in GitHub Actions artifact `16625412191` and the [package verification note](evidence/SYNTELIO-main-b7c20ac-source-package-verification-2026-12-12.md). This is not for external circulation before privacy/access and counsel gates. The previous `4867ca6` archive is historical/provisional.
- PRs #100–#109 after immutable source snapshot `4867ca6` were documentation-only or CI-workflow-only. PR #106 added release/counsel drafts; PR #107 reconciled M10 browser evidence and acquisition docs; PR #108 aligned existing workflow push triggers; PR #109 introduced exact-SHA archive/manifest automation. No application source, runtime dependencies, schemas, migrations or clinical logic changed. The application-code validation baseline remains `6856f7d245339901d207d561c6bfd2f9d05c724d`.
- PR #88 adds a read-only display of the saved draft body and a database-level membership-suspension test.
- PR #89 applies the SYNTELIO display name to the app shell, synthetic publisher labels and README title.
- PR #90 verifies the existing successful synthetic draft creation can be read back through the lineage endpoint, the exact stored body matches the create response, the SHA-256 recomputes and integrity reports `verified`; it also asserts the patient link remains `not_linked`.
- PR #91 reconciles the current SYNTELIO brand and buyer-facing documents, updates the FastAPI display title and sample environment labels, and corrects the architecture, M11, M12, ownership, ruleset and evidence documentation. It deliberately preserves compatibility-sensitive database, OIDC, package, service, metric and migration identifiers.
- PR #92 adds a detailed software licence/provenance inventory, separates vulnerability scanning from licence clearance and synchronises the README/acquisition baseline.
- PR #93 adds the full commit-attribution appendix for records with Claude author/committer metadata; it is a factual provenance disclosure, not a legal ownership conclusion.
- PR #96 adds the seller-review acquisition teaser, technical diligence brief, proposed asset schedule, risk register, buyer FAQ and non-binding transaction outline. The 10-slide strategic acquisition deck is linked from `docs/acquisition/buyer-package/README.md`; slides 7, 9 and 10 were corrected on 12 Dec 2026 and the revised PowerPoint export is indexed there. These materials are not authorised for external circulation until seller and counsel review, verified contact details and final-release checks are complete.
- The provisional source snapshot manifest and runbook identify the exact `4867ca6` commit/tree and 423 tracked file blobs; PR #99's latest documentation reconciliation is included in this snapshot.
- The PR #90 API workflow passed all three required checks: SQLite tests, PostgreSQL restricted-role/RLS security tests and quality checks. The SQLite run reported 335 passed and 24 skipped. [Run evidence](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48964681386).
- PR #91 passed API CI, M10 security/evaluation (including frontend responsive/axe regression, npm audit, SBOM, Semgrep, Trivy, ZAP and synthetic safety) and M11 Linux operational validation. [M10 run](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48965361344); [M11 run](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48965361380).
- Main ruleset ID `29063587` was verified active: pull requests and `sqlite-tests`, `quality-checks`, `postgres-security-tests` are required; branch deletion and non-fast-forward updates are blocked. The ruleset requires zero independent approvals.
- Repository visibility remains **public**. Owner-controlled private conversion, collaborator authorisation and historical-secret exposure/rotation review remain open before confidential technical diligence.
- Exact-SHA candidate `b7c20ac` checks all passed: API CI [48994332221](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332221) (3/3), M10 [48994332237](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332237) (8/8), M11 [48994332182](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332182) (5/5), Gitleaks [48994332262](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332262). Package workflow [48994332260](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332260) succeeded and created artifact `16625412191`; M10 Playwright reported 248 executions (236 M9, 4 M12 synthetic replay, 8 OIDC/PKCE).
- Latest post-PR #106 main M10 workflow [run 48989624812](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989624812) passed all 8 jobs; its Playwright step recorded 248 executions (236 M9, 4 M12 synthetic replay, 8 OIDC/PKCE). Main Gitleaks [run 48989624835](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989624835) passed. API CI passed on PR #106 head `40606ef` ([run 48989120185](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989120185)); the API workflow's push path filter did not trigger on the documentation-only merge. M11's last main run before PR #106 was on `5ff32fe` ([run 48987158973](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48987158973), 5/5 jobs); its path filter did not trigger on PR #106. These are **not** four workflow passes on one common SHA. Dispatch all four workflows against the final frozen release SHA and record the exact `head_sha` before publishing a release.
- The remote branch inventory was not exhaustively classified; no branch deletion or history rewrite is authorised by this register.
- No current acquisition release/tag, reproducible release manifest or published checksum set was present at this snapshot. The local archive `4867ca6` remains provisional; it is not the latest main source and must not be represented as the final deliverable.

## 5. Ownership, provenance and dependency licensing

The repository's proprietary `LICENSE` states an all-rights-reserved position for Arslan Khan. The ownership/contributions document contains the owner's development/contribution statement. Neither file is an independent legal opinion or conclusive proof of title.

Before any transfer, qualified counsel must reconcile contributor and commit history, AI-assisted contributions, employment/contractor and prior-work obligations, assignments, confidentiality duties, third-party assets, transfer warranties, jurisdiction and tax/payment terms.

Dependency review is not complete:
- Python dependency files pin direct runtime/development packages, but no complete transitive Python lock/licence schedule is present.
- The npm lockfile contains licence metadata for its package records, but individual licences and notices still require review for distributed runtime assets.
- The PR #91 CycloneDX 1.7 SBOM generated by Syft 1.57.2 contains 108 components; 71 have a licence value and 37 have no licence value in the SBOM. Missing SBOM metadata does not by itself mean a component is unlicensed. See the current [software licence and provenance inventory](../security/software-license-and-provenance-inventory.md) for exact npm lockfile counts, direct Python pins, missing-component groups, SBOM artifact checksum and unresolved actions.
- LGPL, MPL, CC-BY and other non-MIT obligations require item-specific legal review. PyPI/npm metadata are declarations from package publishers, not legal advice.
- Do not represent the source code as free of third-party obligations or transfer rights that the seller does not own.

## Provisional source snapshot refresh — 12 December 2026

The provisional source manifest pins immutable source snapshot commit `4867ca64ef67782cb96bd6c037ab092cba7a116a`, tree `a311ca40716f277d61647c24cc41b562e48fb036`. The complete recursive tree records 423 files, 70 directories and 4,417,372 aggregate file bytes (493 total tree entries; not truncated).

**This remains a provisional Git-tree manifest, not a published release.** Owner-side verification on Windows has now downloaded the immutable commit archive, calculated SHA-256 `9afdca3f16762fcb672899e7ae622e2953caffc1fd8706ff66a889568e2458ab`, matched all 423 tracked files and aggregate 4,417,372 bytes against the manifest, and completed clean API/web installation, tests and production build. See [local verification evidence](evidence/SYNTELIO-local-archive-verification-2026-12-12.md). No acquisition version tag or GitHub Release has yet been created; final-release workflow runs and owner/counsel release conditions remain open.

## Buyer demonstration status — 12 December 2026

The [buyer walkthrough runbook](SYNTELIO-buyer-demo-runbook-2026-12-12.md) defines the synthetic-only fallback, two-minute introduction, seven-minute technical walkthrough, screenshot plan, buyer Q&A and explicit limitations for authenticated M12 replay/decision-lineage. PR #95 merged as `6856f7d245339901d207d561c6bfd2f9d05c724d`, correcting misleading Administration, Integration and Evaluation labels. API CI passed on PR #95 final head; post-merge M10 (including ZAP and responsive/axe), M11 and secret scan passed on `6856f7d`. PR #99's documentation-only acquisition-register update passed API CI and Gitleaks. The main secret scan also passed after the PR #100 documentation-only merge at `7f250bb9e5fbc6c0bcc85324b7ac116179c40207` ([run](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977147998)).

The local source archive clean-install verification is complete, but the actual synthetic buyer walkthrough, buyer-safe screenshots/video recordings and independent replay remain outstanding. No hosted demo or actual recording is represented.

## Strategic buyer pipeline status — 12 December 2026

The initial eight-company research pass was merged in PR #97. PR #98 expanded the first-pass research to **20 organisations** and added four further tailored first-contact drafts; PR #98 merged as `dea3542da8d97e0fad07e65d79bf1da654e6ae2c`; PR #99 subsequently merged the acquisition-register reconciliation as `4867ca64ef67782cb96bd6c037ab092cba7a116a`. The pipeline distinguishes strategic product adjacency from actual acquisition evidence and includes explicit fit barriers and public contact routes.

**No outreach has been sent, no NDA is signed and no target has expressed interest.** The 20 names are research targets, not qualified buyers. Before first contact, the seller must approve the teaser/deck and select the first wave; use only a verified public contact route and do not send source code on first contact.

See [buyer-pipeline/README.md](buyer-pipeline/README.md), [strategic buyer target pipeline](buyer-pipeline/strategic-buyer-target-pipeline-2026-12-12.md) and [first-contact drafts](buyer-pipeline/first-contact-outreach-drafts-2026-12-12.md).

## Buyer-package status — 12 December 2026

The confidential seller-review package is indexed at [buyer-package/README.md](buyer-package/README.md). It contains a one-page teaser, technical diligence brief, proposed asset schedule, known-limitations/risk register, buyer FAQ and non-binding transaction outline. The strategic acquisition deck is a 10-slide Gamma draft: [SYNTELIO — Strategic Acquisition Overview](https://gamma.app/docs/hzo0ujwuv6mwshm?source=mcp&client=chatgpt).

**External circulation is not yet authorised.** Seller review, verified contact details, final tagged/checksummed release, final-release workflow evidence, repository access decision and counsel review remain required. The archive SHA-256 and clean local install are now verified for the immutable provisional snapshot; the transaction outline remains non-binding and is not a legal agreement.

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
