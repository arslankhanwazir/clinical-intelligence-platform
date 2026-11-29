# NORTHSTAR competitive, clinical-workflow and evidence review

**Review date:** 29 November 2026  
**Evidence basis:** Public vendor disclosures, public product documentation, official clinical guidance, standards and regulator publications.  
**Purpose:** Inform original NORTHSTAR requirements and the next synthetic-development sprint. This is not a clinical approval, regulatory opinion, source licence, independent product validation or claim of superiority.

## 1. Executive decision

NORTHSTAR should not try to become a broader “AI doctor”, ambient scribe, general-purpose clinical chatbot or full hospital information system. Those categories already have capable products. The stronger first wedge remains:

> **A Pakistan-first, vendor-neutral hypertension follow-up intelligence workspace that turns fragmented longitudinal records into a quality-checked, provenance-preserving clinician brief, makes guideline differences visible, and keeps clinician-owned review and follow-up explicit.**

The product thesis is to win on **trust in the patient context and workflow**, not on the number of agents or the breadth of generated text.

The existing M5 implementation is the foundation for this position: it preserves original source payloads, source identifiers and versions, timestamps, hashes, transformation versions and import batches; it distinguishes conflicting snapshots; and it raises technical missing/stale/implausible/unmapped flags. M5 is complete for its synthetic-only scope. It does not yet provide clinical normalization, approved clinical rules, evidence ingestion, AI synthesis, a clinical UI or clinical-use authorization.

### Product decisions

1. Keep the first workflow narrow: adult primary-care follow-up for a previously established hypertension diagnosis, subject to the approved intended-use boundary.
2. Make provenance and data quality visible before any AI summary.
3. Keep clinical rules deterministic, versioned, jurisdiction-specific and separate from model output.
4. Show source and guideline conflicts; never silently merge conflicting recommendations.
5. Make on-premises/customer-controlled deployment and a low-resource operating profile first-class design goals, not late add-ons.
6. Build M6 technical infrastructure and M7 evidence metadata now. Do not activate clinical rules or present guideline-derived recommendations until the actual rule source, rights, intended use and governance are resolved.
7. Build the synthetic UI and repeatable test harness in parallel. External replies are not a blocker to synthetic engineering; they remain a release gate for real clinical rules and patient-care use.

## 2. Current repository position

Checked against the live GitHub `main` branch on 29 November 2026:

- HEAD: `f8c0d250e808855417b1438e1d19699557ff4a7b`.
- M0: foundation complete, with repository protection/visibility caveats recorded in the roadmap.
- M1: product documentation prepared; real clinic workflow observation and qualified clinical approval remain open.
- M2: public-source desk research and registers prepared; qualified clinical approval, commercial source rights and Pakistan regulatory assessment remain open.
- M3: architecture accepted for synthetic-only development.
- M4: secure API foundation and CI quality gates complete for synthetic development.
- M5: synthetic patient context and constrained FHIR R4 ingestion complete on `main`.
- M6–M13: not started.

The M5 acceptance record explicitly excludes PHI, live EHR/FHIR integration, write-back, clinical rules, evidence ingestion, model synthesis and production use. Do not reinterpret M5 engineering acceptance as clinical validation.

## 3. Competitor map — what they are actually building

Competitor statements below are attributed to the relevant vendor unless an independent benchmark is identified. A public website or product demo is not proof of deployment scale, clinical effectiveness or local regulatory status.

| Product | Publicly described strength | What the evidence says | NORTHSTAR response |
|---|---|---|---|
| **ChironAI / MindHYVE** | Agentic encounter workflow: find patient, read chart, retrieve labs, run safety checks, reason, draft assessment/plan and require clinician review/attestation. Visible tool calls and source-linked drafts are central product claims. | Chiron’s own disclosures state it is not FDA-cleared, does not currently publish peer-reviewed clinical-accuracy percentages, and is not currently SOC 2 or ISO 27001 certified. These are the vendor’s disclosures, not an independent audit of the system. | Do not compete on “more agentic.” Compete on a narrower local workflow, robust patient-context reconciliation, jurisdiction-labelled evidence, reproducible tests and transparent assurance. |
| **Glass Health** | Clinical literature/guideline retrieval, patient-context Q&A, citations, structured reasoning and scribing/API capabilities. | ARISE’s MAST preview leaderboard lists Glass 5.6 Max RAG at 79.7% on First Do NOHARM v2 and 88.1% CPC. MAST warns that preview scores may change. These scores are model/product evaluation results on defined benchmarks, not proof of safe use in a Pakistani clinic. Glass also describes its own 900-question internal evaluation. | Do not build a generic literature-answer clone. Create a better governed local evidence/rule workflow around a defined follow-up task. Build our own transparent synthetic and, later, clinician-adjudicated benchmark. |
| **OpenEvidence** | Clinician medical knowledge search with sourced and cited answers. | Its Trust Center, updated 7 November 2026, lists SOC 2 Type 2 and HIPAA status. Its platform-use and adoption statements are vendor-reported. | Treat trustworthy literature access and visible citations as table stakes. Our wedge is the structured longitudinal record, quality reconciliation and follow-up workflow—not medical web search. |
| **Elation Health + Claude Clinical Insights** | AI summaries of longitudinal primary-care chart data, citing back to problem lists, medications, visit notes, labs, vitals and immunizations inside an EHR. | Elation/Anthropic reported a 61% reduction in time-to-first-insights after migration. This is a vendor-reported impact figure, not an independently established NORTHSTAR benchmark. | A summary alone is not differentiation. We must show exactly which source records were included, excluded, stale, conflicting or unmapped, and why. |
| **Nabla** | Ambient documentation with front-end and back-end EHR integration options; generated notes and structured content can be exported into EHR fields. | Public integration documentation describes the available integration patterns. | Do not enter the scribe race in version 1. Interoperate with documentation tools later if a real workflow requires it. |
| **Abridge** | Pre-visit context, in-visit conversation capture and post-visit notes, coding, orders and summaries for care teams. | Public product positioning spans the full visit lifecycle. | Do not duplicate the ambient scribe category. Prioritize the clinical context and follow-up control layer. |
| **IHS / SEHAT PLUS** | Public Pakistan Smart Clinic walkthrough describes patient, doctor and clinic-partner journeys, digital medical history, and AI-assisted heart/stroke/breast-cancer risk demonstrations. | The walkthrough labels itself a prototype demonstration and says the tools support, rather than replace, clinician decisions. Public company claims are not independent performance evidence. | This is a local ecosystem/Smart Clinic comparator, not proof that every claimed module is clinically validated. Stay clean-room: use only public facts, never non-public IHS materials, internal contacts, code, prompts, rules or data. |

### Competitive conclusion

The competitors already cover broad clinical reasoning, chart summaries, scribing, evidence search and agentic encounter execution. Repeating those feature lists will not create a moat.

The most defensible NORTHSTAR position is the combination of:

- **Patient-context integrity:** preserve source snapshots, source version, effective/recorded/received times, hashes and transformation history.
- **Data-quality-aware workflow:** make missing, stale, conflicting, implausible and unmapped data actionable without pretending those technical flags are diagnoses.
- **Jurisdiction-aware evidence:** show which guideline, population, version, date and licence a rule comes from; expose disagreement rather than flattening it.
- **Deterministic governance:** approved rule-pack lifecycle, regression tests, exact rule-pack hash and clinician attestation.
- **Customer-controlled deployment:** private/on-premises path, tenant isolation, local model option, and no required external model call for deterministic data-quality checks.
- **Measured outcomes:** report workflow time, completeness, provenance coverage, conflict detection and test performance. Do not claim better clinical outcomes without a suitable study.

## 4. Clinical-workflow research from public guidance

This is a desk-researched reference workflow derived from public guidance. It is **not** an observed workflow at a particular Pakistani clinic or hospital.

### Reference workflow

**A. Before the follow-up visit**
- Resolve the authorised patient identity and encounter context.
- Assemble the previous clinician plan, relevant conditions/comorbidities, medication and medication-statement history, allergies, laboratory results, prior blood-pressure readings and their measurement source.
- Retain whether a reading is clinic, home or ambulatory; preserve time, unit, device/source and the original reading.
- Show missing, stale, conflicting, unmapped or technically invalid data before generating a summary.

**B. During the encounter**
- Let the care team verify the measurement and its context rather than assuming every recorded value is comparable.
- Present the patient's longitudinal trend and the source for each displayed value.
- Capture patient values/preferences, adherence context, lifestyle discussion and clinician-entered decisions as structured encounter facts.
- Keep the clinician in control of diagnosis, treatment, medication changes, referrals and the follow-up interval.

**C. Before the clinician closes the encounter**
- Display the evidence/rule version used, exact section references and any source or guideline disagreement.
- Separate observed facts, imported facts, derived calculations and model-generated text.
- Require clinician review/edit/attestation before any clinical artefact is final or exported.
- Record the clinician-selected follow-up plan and due date; operational reminders can follow that explicit plan without inventing a clinical interval.

**D. Between visits**
- Show clinician-set follow-up due status, missed follow-up and newly imported readings as workflow items.
- Track home blood-pressure monitoring where the clinician has requested it.
- Re-open the patient's context with provenance and freshness state intact.

The AHRQ “Five Rights” model is a useful design test: right information, right person, right format, right channel and right time in workflow. NHS England's CDS implementation guidance adds practical integration and interpretability considerations. WHO HEARTS also emphasizes standardized protocols, team-based care and monitoring systems in primary care.

## 5. Important local clinical evidence — and a rights conflict

### Pakistan source

The Pakistan Hypertension League's **4th National Hypertension Guidelines (August 2023)** is the key local candidate located in this review. The document's follow-up section (S-58) describes follow-up every 4–6 weeks early during titration, then 3–6 months depending on local logistics, adherence confidence and BP control; it also describes shorter windows for severe hypertension and an initial 24–72-hour follow-up after an emergency once initial treatment settles.

**Critical rights finding:** the same guideline's S-78 disclaimer says the contents are copyrighted by PHL and the writing committee and can be used without permission for academic and non-commercial activities. That is not a commercial software licence. Therefore:
- do not copy the guideline text into a commercial knowledge base;
- do not ship a rule pack that reproduces its protected content without a documented commercial licence;
- retain the source as a candidate/reference record with the rights status marked `commercial_permission_required`;
- do not claim PHL endorsement or approval.

### Cross-jurisdiction comparison

The VA/DoD 2026 hypertension guideline is newer and describes regular follow-up (for example, monthly) until BP is at goal and the treatment regimen is optimized, then at least annual or more frequent follow-up depending on characteristics and comorbidities. It also discusses home BP monitoring and pharmacist-/nurse-/dietitian-led co-interventions.

This is a US VA/DoD guideline, not a Pakistan protocol. The PHL and VA/DoD examples demonstrate why NORTHSTAR must not combine intervals or targets into one generic rule. Each item must be tied to its jurisdiction, target population, effective date, source rights and approval state.

### What we can safely design now

- Capture and preserve source readings, measurement context, units and dates.
- Provide trend visualisation with no diagnostic label.
- Track a follow-up date selected by the clinician.
- Compare guideline metadata and show conflicts in the Evidence Ledger.
- Implement a rule engine that returns `not_evaluable` if the required source, version, inputs or governance state is absent.
- Keep all actual clinical thresholds, targets, emergency rules, drug classes and dose rules disabled until the source and approval state permit them.

## 6. Clinical evaluation: what “validated” should mean

The IMDRF SaMD clinical-evaluation framework separates:
1. **Valid clinical association:** does the output relate to the intended clinical condition/use?
2. **Analytical validation:** does the software correctly and reliably process inputs and produce the expected technical output?
3. **Clinical validation:** does that output achieve the intended purpose in the target population and care setting?

NORTHSTAR can build and test the second layer for synthetic software behaviour now. It can assemble public evidence relevant to the first layer. It cannot honestly report clinical validation from synthetic tests or desk research alone.

The MAST methodology is a useful external model-benchmark reference, but MAST itself says its composites do not measure regulatory, billing, scribing or operational workflow tasks such as cost, latency at scale and EHR integration outside the evaluated FHIR task. We therefore need two benchmark tracks:
- **Model/clinical knowledge benchmark:** only when a model is being evaluated, with clearly named dataset, version, prompt, scoring and limitations.
- **NORTHSTAR workflow/engineering benchmark:** source traceability, conflict detection, missing-data abstention, context completeness, access control, import fidelity, latency on target hardware and task completion.

Do not report a synthetic workflow benchmark as proof of clinical accuracy or safety in patients.

## 7. Product specification changes recommended

These are product requirements proposed from public evidence, not changes to the approved clinical intended use.

### Add to the Evidence Ledger

Each evidence item should display:
- source title and issuing body;
- jurisdiction and target population;
- exact version, publication/effective date and next review date;
- page/section/table reference;
- rights/permission state;
- whether it is a guideline, systematic review, regulator source, product claim or benchmark;
- rule(s) that depend on it;
- approval state and approver role;
- conflicting sources, with the reason no automatic winner was selected.

### Add a Patient Context Quality Panel

- source-by-source timeline;
- clinic/home/ambulatory reading type;
- original value and unit, never silent unit conversion;
- effective, recorded, received and last-updated timestamps;
- source version/hash/import batch;
- duplicate, conflict, stale, missing and unmapped flags;
- clear “not enough reliable data” state.

### Add a clinician-owned follow-up tracker

- clinician-set next review date and reason;
- due/overdue status as an operational state, not a disease-risk score;
- scheduled, completed, missed and rescheduled history;
- optional home-reading capture;
- no autonomous patient messaging or medication adjustment in version 1.

### Add an explainable draft composer

- every fact links to its source record;
- each derived item declares its calculation/method;
- each guideline-based statement links to an approved source section and rule version;
- unsupported statements are rejected or removed;
- missing/conflicting inputs appear as explicit uncertainty;
- finalisation requires a clinician attestation event.

## 8. M6–M9 build plan — no waiting for email

### Sprint 1 — M6 technical rule engine (build now; no active clinical rules)

Implement:
- rule-pack schema: id, version, jurisdiction, care pathway, status, valid dates, source references, rights state, content hash and approval metadata;
- rule lifecycle: draft → reviewed → approved → retired;
- typed input contracts and applicability conditions;
- rule evaluation result states: `evaluated`, `not_applicable`, `not_evaluable`, `blocked`;
- block evaluation unless the pack is approved, in-date and rights-cleared;
- no evaluation when mandatory source/input is missing, stale, conflicted, unmapped or has an unsupported unit;
- deterministic evaluation only; the LLM cannot invent, edit or execute rules;
- every result records the exact rule-pack version/hash, input source references and audit event;
- explicit clinician attestation for any eventual clinical artefact.

M6 technical tests can use neutral fixture rules (for example, checking presence of a required field or demonstrating version-state blocking). Do not encode BP thresholds, drug choices, diagnoses, dose calculations or clinical urgency until a permitted clinical source and approval exist.

### Sprint 2 — M7 evidence metadata and source controls

Implement source records, exact page/section locators, jurisdiction, version/effective date, rights status, review date, evidence type, conflict grouping, approval state and source-to-rule references. Do not ingest restricted full text when the licence does not allow it.

### Sprint 3 — M9 synthetic workspace in parallel

Use the existing frontend blueprint:
- command centre for assigned follow-ups and work queues;
- patient timeline;
- three-column encounter workspace;
- patient-context quality panel;
- Evidence Ledger;
- draft/review/attestation flow.

All screens and data remain conspicuously synthetic.

### Sprint 4 — M8 bounded synthesis after contracts stabilize

The model may summarize supplied, authorized patient facts and list missing/conflicting items. It must cite record identifiers and approved evidence references, return structured output, abstain on unsupported facts and never become the clinical rule engine or final decision-maker.

## 9. NORTHSTAR acceptance metrics

Use these as engineering targets to build a measurable product. They are not achieved results.

| Measure | Initial synthetic acceptance target |
|---|---|
| Provenance of displayed patient facts | 100% link to a stored source record/version |
| Reproducible imports | Same input and idempotency key returns same batch/result |
| Planted source-conflict detection | 100% of defined synthetic conflict cases surfaced |
| Unsupported unit conversion | Zero; preserve original unit unless a reviewed mapping exists |
| Inactive/unapproved rule pack | 100% blocked from clinical evaluation |
| Missing required input | 100% produces `not_evaluable`, not a guessed output |
| Out-of-date/retired rule pack | 100% blocked |
| Source-to-claim traceability in generated summaries | 100% of factual claims have a source pointer or are omitted |
| Cross-tenant/site access | Zero successful negative-test cases |
| Clinician workflow time | Measure on scripted tasks before setting a reduction claim |
| Clinical correctness and patient outcomes | Not scored/claimed until an appropriate clinician-adjudicated study exists |

## 10. Regulatory and claims boundary

DRAP's public medical-device definition explicitly includes software intended for medical purposes such as diagnosis, monitoring or treatment. Pakistan's Medical Devices Rules 2017 address standalone software that falls within the medical-device definition as an active device. A “decision support” label by itself does not settle classification; intended purpose and actual function matter.

Keep the intended-use draft and public claims aligned with actual functionality. Before live patient use, obtain a jurisdiction-specific regulatory assessment and complete the relevant clinical, security, privacy and institutional release gates. This should not stop synthetic development.

## 11. Research sources

All accessed 29 November 2026 unless a specific publication date is shown.

### Competitor and benchmark sources
- ChironAI product: https://mindhyve.ai/digital-employees/chiron/
- ChironAI workflow: https://www.chirongrid.ai/how-it-works/
- ChironAI trust disclosures: https://www.chirongrid.ai/trust/disclosures/
- Glass Health API and benchmark claims: https://glass.health/api-documentation
- Glass 5.6 Max benchmark explanation: https://glass.health/resources/clinical-ai-api-benchmarks
- ARISE MAST technical leaderboard: https://www.arise-ai.org/mast/technical
- ARISE MAST methodology: https://arise-ai.org/mast/methodology
- OpenEvidence Trust Center (updated 7 November 2026): https://trust.openevidence.com/
- Elation/Anthropic Clinical Insights announcement: https://www.elationhealth.com/resources/blogs/elation-health-and-anthropic-team-to-power-clinical-insights-for-primary-care/
- Nabla EHR integration documentation: https://docs.nabla.com/core-api/guides/ehr-integration
- Abridge public workflow description: https://www.abridge.com/
- IHS/SEHAT PLUS public product walkthrough (21 August 2026): https://www.youtube.com/watch?v=SVz2B23WSEM
- IHS public company page: https://pk.linkedin.com/company/ihs-sehatplus

### Clinical and workflow sources
- Pakistan Hypertension League, 4th National Hypertension Guidelines (August 2023): https://phlpk.org/wp-content/uploads/2024/05/phlpk2134231324444444444444_compressed.pdf
- VA/DoD Diagnosis and Management of Hypertension in Primary Care (August 2026): https://www.healthquality.va.gov/HEALTHQUALITY/guidelines/CD/htn/HTN-CPG_2026-Guideline_final_20261027.pdf
- VA/DoD guideline landing page: https://www.healthquality.va.gov/guidelines/cd/htn/
- WHO HEARTS hypertension protocol package: https://www.who.int/publications/i/item/WHO-NMH-NVI-19-8
- AHRQ CDS Five Rights Model: https://www.ahrq.gov/ncepcr/reports/primary-care-research/results.html
- NHS England CDS implementation guide: https://www.england.nhs.uk/long-read/supporting-clinical-decisions-with-health-information-technology/
- IMDRF SaMD Clinical Evaluation N41: https://www.imdrf.org/documents/software-medical-device-samd-clinical-evaluation

### Technical and regulatory sources
- HL7 FHIR R4 Provenance: https://hl7.org/fhir/R4/provenance.html
- HL7 FHIR R4 AuditEvent: https://hl7.org/fhir/R4/auditevent.html
- DRAP — Is it a Medical Device? (last updated 1 July 2025): https://www.dra.gov.pk/therapeutic-goods/medical-devices/is-it-a-medical-device/
- Pakistan Medical Devices Rules 2017: https://www.dra.gov.pk/wp-content/uploads/2022/02/FFMedicalDevicesRules2017Notifiedon16-01-2018-1.pdf
- DRAP medical-device guidance index (last updated 5 May 2026): https://www.dra.gov.pk/publications/guidelines/medical-devices/

## 12. Final recommendation

Proceed with **M6 technical rule-engine infrastructure and M7 evidence metadata**, while producing the M9 synthetic workspace in parallel once the API contracts are stable. The product must show its work: original sources, data quality, source versions, guideline jurisdiction, conflicts, rule-pack identity and clinician review state.

Do not wait for clinic emails to build that foundation. Do not disguise public-source desk research as an observed hospital workflow or a physician's sign-off. Keep clinical rules inactive until sources, rights and governance are in place. That is how NORTHSTAR can move fast without building a clinically untrustworthy product.
