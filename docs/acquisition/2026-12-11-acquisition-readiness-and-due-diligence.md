# NORTHSTAR acquisition readiness and technical due-diligence register

**As-of date:** 12 December 2026  
**Verified baseline:** `main` — `b738ef6afa75f16cad02d14247d60ca4e726cc7e` (11 Dec 2026)  
**Asset type:** Preclinical, synthetic-data clinical-intelligence engineering demonstrator and software/IP foundation.  
**Commercial target discussed by the owner:** USD 39,000 asking-price target. This is **not** an independent valuation or a price supported by completed transactions, customer revenue or a buyer offer.

## 1. What is being offered

NORTHSTAR (internal codename; SYNTELIO workspace / NORTHSTAR API in the repository) is a clinician-oriented clinical-intelligence engineering foundation intended to sit alongside an existing HIS/EHR. It is not an EHR replacement, autonomous clinician, approved clinical decision-support product or production hospital deployment.

A buyer could acquire the codebase and associated engineering artefacts to accelerate its own productisation, subject to legal title, third-party licence, contributor and transfer review.

### Included engineering assets

| Asset | Current evidence/status | Transfer description |
|---|---|---|
| FastAPI backend and modular monolith | Repository code, migrations and API tests; CI includes SQLite and PostgreSQL 16 restricted-role tests | Source code, service boundaries, data models and test suite |
| Next.js clinician workspace | 12 routes, responsive interaction and automated accessibility/keyboard/reduced-motion checks | Frontend source and design implementation; no production user base is claimed |
| Tenant/access controls | RBAC and tenant-scoped PostgreSQL RLS code with restricted-role CI tests | Engineering implementation, not a security certification |
| Patient-context pipeline | Synthetic FHIR-compatible import, source provenance, data-quality flags, unmatched-data quarantine and access grants | Patient/encounter data model and non-clinical synthetic context workflows |
| Multi-patient explorer | Merged PR #61 | Grant-scoped synthetic patient selection and context fingerprinting |
| Encounter context replay | Merged PR #62 | Immutable, versioned, tenant-scoped synthetic context capture/reopen with SHA-256 integrity verification; **not a full AI Decision Replay** |
| Patient-specific context comparison | Merged PR #69 | Compares a saved synthetic encounter snapshot to current source records; classifies added, changed, missing, ambiguous and unchanged records without clinical interpretation |
| Persisted comparison artifacts | Merged PR #70 | Appends bounded comparison payload and digest to the tenant audit chain; grant-checked readback verifies the stored comparison SHA-256 |
| Multi-patient / multi-encounter regression | Merged PR #72 | SQLite and PostgreSQL CI proves isolation for two patients and three encounters, mismatch denial and independent grant revocation |
| Saved comparison history | Merged PR #73 | Lists receipt/count metadata for a replay and allows the clinician to reopen a saved comparison after reload; no resource payload in the list |

| Deterministic rule engine | Generic/versioned rule-pack infrastructure and approval history | Rule-engine foundation only; no clinician-approved clinical rules |
| Evidence registry | Versioned source/evidence metadata, rights/review/freshness gates and citation structures | Governance framework and synthetic fixtures; no approved clinical guideline library or third-party source licence is claimed |
| Model gateway and verifier | Local Ollama gateway, fixed synthetic draft workflow, structured-output and verifier checks | Replaceable model boundary and tests; not patient-specific clinical AI |
| Human review/finalisation | API/UI review and finalisation gates with step-up ACR code/tests | Workflow foundation; live enterprise identity provider not complete |
| Audit and replay records | Append-only AI decision-run/review records; separate immutable synthetic context replay | Audit data model and replay foundation; not a claim of regulator-grade certification |
| Deployment and operations | Linux systemd/NGINX packaging, backup/restore scripts, release/rollback and restore verifier | Install/ops code and runbooks; target-host operations still need execution |
| Security/evaluation automation | Latest PR #73 CI includes API quality/tests, Semgrep, Trivy, ZAP API scan, SBOM, dependency audit, Gitleaks, synthetic safety and responsive Playwright/axe; SQLite `322 passed, 24 skipped`; PostgreSQL 16 restricted-role `344 passed, 2 skipped` | Repeatable engineering controls; CI scope is not a penetration test or certification |

### What is expressly excluded

No real-patient dataset, hospital account, live customer deployment, revenue stream, clinician-approved clinical rule set, approved guideline corpus, regulatory authorisation, certification, independent penetration-test report, clinical-outcomes evidence or target-host service-level commitment is represented as part of this asset.

No rights to competitor code, confidential material, third-party guidelines or vendor model weights are included.

## 2. Exact current maturity and claims boundary

| Topic | Current state | Buyer-facing wording |
|---|---|---|
| Patient-specific synthetic context | Implemented for explicitly granted synthetic patients and encounter-scoped replays; current-state comparison and saved comparison history are merged | “Synthetic multi-patient context explorer with provenance, fingerprinted replay, non-clinical record comparison and retrievable audit-linked comparison receipts.” |
| Encounter replay and comparison | Immutable snapshots, source-record comparison and saved comparison history implemented for synthetic data; multi-patient/encounter isolation tested | “Replayable, hash-verified synthetic encounter context with current-record comparison and saved artifact history.” Do **not** call it a complete clinical AI Decision Replay. |
| Patient-specific AI draft | Not implemented; current AI path accepts only server-owned `SYNTH-CASE-001` | “Patient-specific clinical draft generation is gated and not enabled.” |
| E8 input mapping | Draft / NOT APPROVED | “Requires a qualified clinician's written mapping approval before stored context can become clinical rule inputs.” |
| Clinical rule content | Generic engine implemented; no clinician-approved rule pack | “Rule-engine infrastructure is present; no clinical rules are approved.” |
| Evidence | Registry and ingestion/citation infrastructure implemented with synthetic fixtures | “Evidence governance framework implemented; clinical source rights and clinical approval remain open.” |
| Model benchmark | Current recorded `llama3.2:3b` synthetic adversarial result: 8/9; `POS-CTRL-001` fails; safety scenarios passed in that run | Publish the 8/9 result and failure. Do not call the model fully passing, clinically validated or accurate. |
| Live identity | OIDC Authorization Code + PKCE S256 browser client and mocked-provider callback test implemented; API still verifies signature/issuer/audience/ACR. No real Keycloak realm or live MFA/ACR mapping is configured. | “OIDC PKCE client implemented and mocked in CI; live enterprise identity-provider deployment and MFA verification remain an integration task.” |
| Interoperability | Read-only FHIR R4 adapter and tests; no verified production EHR connection | “FHIR R4 read adapter; live customer integration not proven.” |
| Security | Automated code/dependency/API scans and PostgreSQL RLS tests pass in the tested CI scope | “Automated security checks run in CI; independent penetration test and certification are not complete.” |
| Performance | First owner-run target-PC v2 measurement captured 12 Dec 2026: 20/20 successful synthetic requests at concurrency 2; p50 6.17 s, p95 7.01 s, 0.33 requests/s; CPU mean 92.1%, peak 100%; minimum available RAM 511 MB. Raw report and hardware inventory are preserved in the M11 runbook and `artifacts/`. Repeat runs remain open. | “One owner-run synthetic local-inference benchmark has been captured on the target laptop; repeatability and capacity assessment remain open. This is not a clinical performance result or production-capacity claim.” |
| Restore | PR #64 runs a two-tenant audit/evidence integrity verifier against PostgreSQL as a restricted application role in CI | “Automated restore-verifier integration passes in CI; no physical restore drill or measured target-host RTO/RPO is complete.” |
| Clinical/pilot status | No clinician-approved scope, signed E8 mapping, clinic sponsor, ethics/governance go/no-go or authorised pilot | “Not approved for clinical use or patient care.” |

### Clinical input mapping gate (E8)

Engineering must not decide which raw clinical fields are rule inputs. A qualified clinical reviewer must define, in writing, the fields, terminology/code systems, units and conversions, freshness windows, missing-value behaviour, conflict handling, intended population/exclusions and sign-off authority. Until that approval is recorded, the multi-patient explorer and replay stay **non-clinical context previews** and the patient-specific clinical draft path stays disabled.

The current fixed-case synthetic AI workflow must remain separate. Do not remove its case restrictions or wire arbitrary observations/medication records into clinical reasoning merely to make a sales demo appear broader.

## 3. Competitive position and realistic buyer fit

The detailed benchmark is in [2026-12-11-product-benchmark.md](../competitive-research/2026-12-11-product-benchmark.md). The synthetic M12 comparison, immutable artifact and history work is in PRs #69, #70 and #73; multi-patient isolation is in PR #72.

ChironAI, Ambience and Abridge publicly describe broader clinician-facing workflow and EHR integration than NORTHSTAR currently delivers. OpenEvidence has a more mature evidence-Q&A position and published evaluation literature. NORTHSTAR should therefore be sold on the potential value of its **governance, provenance, deterministic control and replay foundations**, not on feature parity or clinical outcomes.

Likely strategic buyer profiles:
- An existing HIS/EHR or digital-health software vendor that wants an auditable clinical-intelligence module.
- A healthcare IT integrator that wants to own and adapt a FHIR-connected clinical workflow.
- A clinical AI company seeking a rule/evidence governance, verification and audit substrate.
- An institutional technology group willing to fund clinical validation and product integration.

These are buyer hypotheses, not identified prospects or evidence of demand.

## 4. Demo that can be shown without overstating clinical capability

Recommended buyer demonstration flow:

1. Open the synthetic patient directory and show that only explicitly granted synthetic patients are selectable.
2. Select a patient and inspect source records, data-quality flags and the patient-specific context fingerprint.
3. Select an encounter and capture a synthetic context replay.
4. Reopen the stored replay and show the integrity status, snapshot hash and source provenance.
5. Show that the stored replay is immutable and is not silently regenerated from current records.
6. Show the audit trail for capture/read events.
7. Separately show the fixed `SYNTH-CASE-001` AI workflow and its current model/verifier status; do not imply that it generated a draft for the selected patient.
8. End with the mapping gate, clinical approval requirements and known model limitation visible.

The demonstration should contain synthetic fixtures only. No fabricated clinical result, unapproved guideline, hidden mock/live distinction or made-up performance metric should be used.

## 5. Priority gap register

### P0 — Required before presenting the asset as acquisition-ready

| Gap | Evidence now | Close-out required |
|---|---|---|
| IP/title and contributor chain | Proprietary licence and owner statement exist; there is no independent legal opinion in the repository | Prepare a file/dependency/model licence inventory; reconcile all contributors, employment/contractor obligations, assignments and third-party rights with qualified counsel |
| Repository confidentiality | Repository is publicly visible even though its licence says proprietary | Decide to make the repo private before confidential buyer diligence; the licence text does not make a public repository confidential |
| Branch rules | GitHub branch API on 11 Dec reported `protected=true`, but protection details showed enforcement disabled and no required status contexts | Configure an active ruleset requiring pull requests and the relevant CI checks; re-query and record the actual enforced rule |
| Acquisition package | Competitor benchmark merged in PR #66; this register adds the detailed acquisition due-diligence and transfer record | Assemble a versioned release manifest, architecture/data-flow diagrams, API inventory, synthetic demo script, install guide, tests/reports, SBOM, limitations and asset schedule |
| Target hardware results | PR #63 tooling is merged; first owner-run v2 report is preserved as `artifacts/m11-hardware-benchmark-v2-target-pc-2026-12-12.json`, with manual Windows hardware inventory in the M11 runbook. One run only; repeatability remains open. | Repeat the same v2 configuration up to three times where practical; retain all raw reports, record background load/thermal effects, and assess the concurrency-2 memory pressure before making any capacity claim |
| Physical restore evidence | PR #64 automated verifier integration passes; existing restore drill evidence is explicitly incomplete | Run the isolated physical restore procedure on a clean target host and record actual RTO/RPO, database checks, tenant isolation and evidence hashes |

### P1 — Needed for a credible buyer productisation plan; may be buyer-funded after transfer

| Gap | Why it matters |
|---|---|
| Qualified clinician's signed intended use and E8 input mapping | Determines whether any stored patient fields can become clinical inputs; engineering must not invent it |
| Clinician-approved, rights-cleared guideline and rule content | Needed before real clinical evidence selection or rules are enabled |
| Clinician-adjudicated evaluation and hazard review | Measures omissions, unsupported claims, contradictions, abstentions, dangerous misses and reviewer edits on defined cases |
| Live OIDC/PKCE/MFA and institutional identity integration | Browser PKCE client is implemented; a real Keycloak realm, audience/tenant/role mappers, MFA/ACR values, deployed HTTPS/CORS and live API end-to-end evidence remain outstanding |
| Independent penetration test | Automated ZAP/semgrep/scanner jobs do not replace authenticated, deployment-aware external testing |
| Real FHIR/HIS integration proof | Read-only adapter tests do not prove successful mapping, identity matching, data quality or operational integration at a customer |
| Jurisdiction-specific legal/regulatory/privacy assessment | Requirements depend on intended use, market, deployment and data flows; no approval is claimed |
| Pilot governance and operations | Needs clinic sponsor, ethics/institutional decision, contracts, training, downtime procedures, incident response, support and written go/no-go |

A buyer may choose to fund P1 clinical, legal, regulatory and deployment work after acquiring the engineering asset. That does not permit NORTHSTAR to advertise those gates as already satisfied.

## 6. USD 39,000 asking-price discipline

USD 39,000 is an **owner-selected asking target**, not an independent valuation. The current record does not contain a comparable completed acquisition, recurring revenue, paying customer, clinical deployment, signed pilot, independent clinical validation or a buyer offer from which to substantiate that figure.

A defensible sale process should therefore present:
- The code/IP and engineering assets actually included.
- The current verified commit and reproducible CI evidence.
- The buyer's expected engineering work and external costs after transfer.
- All limitations and excluded approvals.
- The rights/ownership documents needed to establish clean title.
- A buyer-specific rationale for why acquiring this foundation saves time or reduces implementation risk compared with building it.

Do not represent the asking target as market value, pre-money valuation, guaranteed sale price or evidence of a $39k buyer demand. The price should be tested through qualified buyer conversations and independent valuation support where appropriate.

## 7. Release and transfer checklist

- [ ] Confirm final IP title, assignments and contributor rights with counsel.
- [ ] Complete dependency/model/source licence inventory and preserve the SBOM.
- [ ] Decide repository visibility and buyer access method.
- [ ] Enable and verify enforced branch protection/rulesets.
- [ ] Tag a versioned source release and publish checksums.
- [ ] Reproduce all required CI checks from the release commit.
- [x] Capture the first owner-run target-PC benchmark and include the raw v2 report.
- [ ] Repeat the same configuration up to three runs where practical; document variability and reassess CPU/RAM pressure.
- [ ] Complete physical restore drill and attach signed evidence.
- [ ] Include architecture, database/data-flow, API and deployment diagrams.
- [ ] Include 5–10 minute synthetic demo script and screenshots with no PHI.
- [ ] Include this competitive benchmark, readiness register, risk register and limitations.
- [ ] Prepare asset purchase agreement, IP assignment, warranties/disclaimers and data-handling terms with counsel.
- [ ] Ensure the buyer understands that clinical, regulatory, security and customer deployment gates remain open.

## 8. Alignment to the approved M0–M13 milestone plan

The acquisition objective does not override the three approved project specifications. Milestones M12 and M13 are governance gates, not engineering-only checkboxes.

| Milestone | Verified engineering position as of 11 Dec 2026 | Remaining exit condition |
|---|---|---|
| M10 — Clinical evaluation and security QA | Synthetic benchmark and security/accessibility automation run in CI; PR #66 and earlier CI checks passed | Clinician-adjudicated benchmark, reviewer-set acceptance thresholds, hazard review and independent penetration test are external gates |
| M11 — Deployment and integration hardening | Linux deployment package, CI validation, concurrent benchmark tooling, two-tenant PostgreSQL restore verifier and first owner-run target-laptop benchmark (20 synthetic requests at concurrency 2) are captured | Repeat target-machine measurements and isolated physical restore drill with actual RTO/RPO and evidence-file recovery remain open |
| M12 — Pilot readiness | Synthetic multi-patient context replay, current-record comparison, persistent audit-linked comparison artifacts, saved history and multi-patient isolation tests are implemented (PR #61–#73); pilot protocol, intended-use and operational runbooks remain drafts | E8 clinician input mapping, clinical reviewer, institutional sponsor, legal/privacy, security and regulatory approvals; training, consent/data terms, support and written go/no-go |
| M13 — Controlled pilot and public launch | Not started or authorised | May begin only after all applicable G0–G6 gates are passed and a bounded supervised protocol is approved |

**Release invariant:** until the required written approvals exist, the product stays synthetic-only. The buyer may acquire and continue the software foundation, but the sale must disclose that clinical validation, regulatory review, external security testing and site deployment remain unfinished.

## 9. Decision

As of the verified baseline, NORTHSTAR is a **substantial preclinical engineering demonstrator**, not a finished clinical product. PRs #61–#75 materially improve the synthetic multi-patient/encounter workflow, immutable replay, saved comparison history, regression coverage, OIDC browser client, performance tooling and restore-verifier automation. The first owner-run M11 target-laptop benchmark is now preserved; repeat runs and physical target-host restore evidence remain open. The next value increase is proof and transferability: establish clean title, enforce repository controls, produce target-machine operational evidence and make the codebase exceptionally easy for a buyer to diligence and run.

Do not build patient-specific clinical reasoning until the qualified E8 mapping exists. Do not spend the remaining effort imitating the breadth of ChironAI. Deliver a narrow, reproducible and honest transfer asset.
