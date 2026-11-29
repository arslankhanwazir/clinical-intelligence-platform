# NORTHSTAR — M1/M2 remote close-out and evidence pack

**Review date:** 29 November 2026  
**Purpose:** Complete the M1/M2 project-team work that can be completed remotely, consolidate current public evidence, and prepare the external review route without claiming approvals that have not occurred.  
**Boundary:** Remote participation only; synthetic fixtures only; no PHI; no clinical use; clean-room independent work.

## 1. Decision summary

The product-owner decisions recorded on 28 November 2026 remain the baseline and are not reopened here.

- **M1 owner-controlled deliverables:** prepared and owner-approved. They include the narrow product thesis, draft intended use, requirements, proposed workflow, personas, non-goals, market hypothesis, risks and measurement definitions.
- **M1 external exit:** still open. There is no authorised target-site workflow review/observation and no qualified clinician sign-off. A proposed workflow is not an observed clinic workflow.
- **M2 project-team work:** source research, rights screening, scope exclusions, approval workflow, preliminary 13-item hazard list, safety-case outline, reviewer forms and counsel brief are prepared. This revision adds current remote referral routes, source-rights decisions, updated public regulatory evidence and concrete reviewer outputs.
- **M2 external exit:** still open. No clinician is engaged; no source has commercial reuse permission; hazards are not rated or accepted; no Pakistan regulatory counsel opinion or DRAP determination exists.
- **M6 dependency:** no hypertension rules may be implemented or activated until M1/M2 approvals exist. M6 neutral technical engineering may continue on a feature branch.

A contact listing, email draft, public credential page or research note is not proof of acceptance, qualification, review or approval.

## 2. M1 — final product-owner definition

### 2.1 Fixed product hypothesis

**Product:** NORTHSTAR, an independent clinician-facing clinical intelligence workspace.

**Narrow first workflow hypothesis:** assist a qualified clinician with follow-up review of an adult patient with a previously established hypertension diagnosis in primary care by organizing authorised longitudinal context, preserving source provenance, surfacing technical data-quality issues, and preparing a source-linked draft for clinician review.

This is a product hypothesis, not a statement of observed Pakistani clinic practice or validated market demand.

### 2.2 Owner-approved boundaries carried forward

- A completeness indicator is a technical data-quality display only. It must not be described as clinical sufficiency or safety.
- NORTHSTAR review/attestation is internal to NORTHSTAR. It does not sign, finalise or write back to the official HIS/EHR.
- Pakistan private clinics/hospitals remain an initial market hypothesis, not validated demand or willingness to pay.
- No autonomous diagnosis, prescribing, medication initiation/titration/change, emergency triage, patient messaging or autonomous treatment decision in version 1.
- No live records, PHI, live integrations or patient-care use in the prototype.
- No public claim of clinical accuracy, time saving, better outcomes, DRAP status or clinician endorsement without appropriate evidence.

### 2.3 M1 owner-controlled deliverable status

| Deliverable | Existing evidence | Status |
|---|---|---|
| Product brief / narrow workflow | docs/product/product-brief.md | Prepared; owner-approved |
| Requirements and roles | docs/product/requirements.md | Prepared; owner-approved at scope level |
| Intended-use draft | docs/product/intended-use-draft.md | Prepared; owner-approved as draft only |
| Proposed workflow | docs/product/workflow-map.md | Prepared; not clinic-observed or clinician-approved |
| Personas, non-goals, metrics, preliminary product risks | docs/product/ | Prepared |
| Product-owner approval record | docs/product/product-owner-approval.md | Recorded 28 Nov 2026 |
| Clinic walkthrough / clinician review / baseline templates | docs/product/ | Prepared |
| Actual current-state clinic workflow | None | BLOCKED; site permission and remote interview required |
| Clinician approval of intended use and exclusions | None | BLOCKED; qualified reviewer signature required |

### 2.4 Remote workflow discovery protocol

A target-site workflow review can be conducted by video call or screen-shared walkthrough if the institution authorises it. A physical visit is not required for initial discovery. A recording is not required; written notes can be confirmed by the participant after the call.

**Before the call**
1. Obtain written permission from the clinic/department authority to conduct a remote workflow interview.
2. Confirm the participant's role and credentials; verify current PM&DC licence and registered qualifications in the official practitioner register.
3. Explain the independent-project purpose, proposed scope, non-endorsement status and that no patient data will be requested.
4. Use only a fictional scenario or institution-approved de-identified process description. Do not request screenshots, exports, notes or identifiable examples.
5. Confirm whether the participant speaks personally or is authorised to represent the institution.

**During the call — collect actual steps, not desired software features**
1. What event causes a hypertension follow-up to be booked or initiated?
2. Which roles prepare the visit, measure BP, reconcile records, review the patient and schedule follow-up?
3. Which paper/electronic systems and records are consulted, and which system is the system of record?
4. Which data are usually available before the visit and which are commonly missing, stale, conflicting or not comparable?
5. How are clinic, home and ambulatory readings distinguished? Which source, time, device, unit and context are retained?
6. How are medications, allergies, comorbidities and prior plans reconciled? Who may change each record?
7. What happens when patient identity, encounter, measurement, unit or source is uncertain?
8. What causes handoffs, delay, duplicate entry, rework or missed follow-up?
9. What information does the clinician need to review, and what decisions remain exclusively with the clinician?
10. How is the official encounter note finalised, and where is the final record stored?
11. Who owns follow-up scheduling and the response to missed/overdue follow-up?
12. What would make a proposed software workflow unsafe, disruptive or unacceptable?

**After the call**
- Write a current-state swimlane showing role, input, action, decision, output, system and failure/handoff.
- Separate participant statements from analyst interpretation.
- Return notes and map to the participant for correction.
- Record permission, review date and exact scope of approval.
- Only then revise the proposed workflow and baseline measures.

**M1 exit evidence:** named site; site permission; actual workflow review; current-state map confirmed by the participant; verified clinician details; signed intended-use/requirements/exclusion review; product-owner acceptance of resulting changes.

## 3. Remote clinician reviewer routes — prospects, not approvals

### 3.1 Pakistan Society of Internal Medicine (PSIM)

PSIM's official contact page lists info@psim.org.pk and phone contacts +92 321 405 5243 / +92 346 405 5243. It describes itself as a society for internal-medicine experts. Request a referral to a currently practising adult internal-medicine/primary-care physician with hypertension experience who is willing to conduct independent remote review.

- Official contact: https://psim.org.pk/index.php/contact-us/
- A request email has been saved as an unsent Gmail draft.
- Do not imply PSIM endorses NORTHSTAR or has agreed to nominate a reviewer.

### 3.2 Pakistan Hypertension League (PHL)

PHL's official pages list Peshawar chapter coordinators Dr Adnan Mahmood Gul and Dr Amber Ashraf. Its contact page lists the PHL Secretariat and telephone +92-21-35641615 and provides a web message form.

- Chapters: https://phlpk.org/chapters/
- Secretariat/contact form: https://phlpk.org/contact/
- Ask for a referral or the proper process for independent remote review of local hypertension source selection and scope.
- A PHL listing does not establish an individual's current PM&DC licence, current role, availability or consent.
- A message is not recorded as sent; no permission has been granted.

### 3.3 Local Peshawar clinical department route

Khyber Teaching Hospital's official Cardiology page lists Dr Amber Ashraf as Professor & Chairperson, Cardiology, and gives the hospital contact number +92 91 9224400. This is a potential remote reviewer/referral route, not a selected reviewer or agreed pilot site.

- Department page: https://kth.edu.pk/cardiology/
- Hospital contact: https://kth.edu.pk/contact-us/
- Ask the department administration whether an individual clinician may participate in a remote independent software workflow review, and how institutional permission is obtained.
- The initial target-market hypothesis is private clinics/hospitals. A tertiary public-hospital walkthrough may inform a different workflow and must not be described as representative of private primary care.
- Verify the individual's current registration and qualifications through PM&DC before recording them as a qualified reviewer.

### 3.4 Credential verification protocol

Official PM&DC practitioner register: https://pmdc.pk/

PM&DC states that practitioners can be searched by registration number, full name or father's name to see licence validity and registered qualifications. Before a reviewer is accepted, save a dated record with:
- exact full name and PM&DC registration number;
- active licence/validity result on the check date;
- registered qualifications and recognised specialty, if listed;
- source URL and date checked;
- declared current post and relevant clinical experience;
- conflict-of-interest statement;
- agreed review scope and fee/terms;
- written consent to be identified in project records.

A hospital/society listing is not a substitute for PM&DC verification. No candidate is marked verified in this document.

## 4. M2 — candidate sources and rights disposition

| Source | Possible reviewer use | Rights/status | Decision |
|---|---|---|---|
| Pakistan Hypertension League, 4th National Hypertension Guidelines (2023) | First candidate for local Pakistan-specific reviewer assessment | Guideline disclaimer identifies PHL/committee copyright and permits academic/non-commercial use without permission. Journal-wide open-access wording creates an unresolved licence interpretation for this supplement. | CANDIDATE ONLY. No commercial ingestion, reproduction, adaptation, rule extraction or embedding until written rights clarification/permission. Confirm issue/version metadata with JPMA. |
| WHO, Guideline for the pharmacological treatment of hypertension in adults (2021) | Contextual reference only; pharmacological content exceeds the current medication-change exclusion | CC BY-NC-SA 3.0 IGO; WHO says commercial use requires permission. Third-party materials may have separate terms. | BLOCKED for commercial reuse without permission; not a default v1 rule source. |
| International Society of Hypertension, 2026 Global Hypertension Practice Guidelines | Global comparator for reviewer assessment | Online-ahead-of-print record dated 20 Oct 2026; PubMed issue date 1 Dec 2026 is after this review date. Exact commercial reuse permission not established. | CANDIDATE / RIGHTS UNKNOWN. Verify final version, corrections and rights; not a Pakistan national protocol. |
| ESC 2024 / AHA-ACC 2025 / VA-DoD 2026 | Optional jurisdiction-labelled comparisons only if reviewer says relevant | Existing research notes record rights or jurisdiction limitations; recheck exact versions and terms. | Do not ingest, reproduce or derive product rules without source-specific rights review and clinical selection. |
| DRAP statutes, notices and guidance | Regulatory research for Pakistan counsel | Official public regulatory sources; check current consolidated status, amendments and quotation/reproduction permissions. | Cite exact instruments and dates; no project-team classification opinion. |

### 4.1 Required written permission scope

A licence/permission must explicitly cover the commercial uses actually intended, as applicable: storing a copy/checksum; indexing/chunking/retrieval; displaying page/section references and excerpts; quoting tables/figures/algorithms; summarising/translating/transforming; deriving structured software rules; use in tests/docs/demos/distribution; territory, users, attribution, fees, duration, updates and termination.

Publicly downloadable, free-to-read or open-access does not automatically establish permission for commercial software reuse. Exclude any source for which suitable permission is not secured.

### 4.2 PHL bibliographic and rights question

The PHL guideline PDF and JPMA issue landing page have inconsistent volume/issue labels in the existing source register. Preserve the discrepancy. Ask JPMA/PHL to confirm the authoritative citation and the rights holder/licence applying specifically to the supplement. Do not silently resolve it.

## 5. M2 — Pakistan regulatory review update

### 5.1 Public evidence reviewed

- DRAP's “Is It a Medical Device?” page and the Medical Devices Rules, 2017 are the starting point for intended-purpose and software-classification analysis.
- Schedule A includes standalone software that falls within the medical-device definition as an active device to be classified in its own right under the Rules. This does not establish NORTHSTAR's intended-purpose status or class.
- DRAP's combined 136th–139th Medical Device Board decision set (28 Aug 2026) was reviewed. The 136th set includes a web-based digital slide viewer (Aperio WebViewer DX) listed as Class A. A text search of the 137th–139th decision files did not surface a software/CDSS entry. This is a limited document search, not proof that no other relevant precedent exists.
- The software case is not clinically comparable to NORTHSTAR and does not establish its classification.
- No formal DRAP classification, exemption, pre-submission response or written determination is held in the project record.

Official links:
- DRAP device-definition page: https://www.dra.gov.pk/therapeutic-goods/medical-devices/is-it-a-medical-device/
- Medical Devices Rules, 2017: https://www.dra.gov.pk/wp-content/uploads/2022/02/FFMedicalDevicesRules2017Notifiedon16-01-2018-1.pdf
- MDB 136th–139th decisions: https://www.dra.gov.pk/publications/meeting_minutes/mdmc/decisions-of-136th137th138th-139th-meeting-of-the-medical-device-board-mdb/
- DRAP contact page: https://www.dra.gov.pk/about-us/contact-us/

### 5.2 Counsel must answer

Engage a Pakistan-admitted lawyer with demonstrable medical-device/DRAP regulatory experience. The opinion must assess the actual intended purpose and functionality, not just the product label.

1. Whether NORTHSTAR falls within the medical-device definition, including standalone software/SaMD.
2. Which classification rules apply and what product changes/claims would alter the result.
3. Which registration/enlistment, establishment licence, QMS, technical-file, labelling, clinical/performance evaluation and post-market duties apply.
4. What is permitted for synthetic demonstration, supervised non-clinical evaluation and any future clinical pilot.
5. Which current consolidated rules, amendments, MDB decisions and federal/provincial privacy, health-sector and institutional requirements apply.
6. Whether formal DRAP/MDB clarification or pre-submission consultation is advisable.

A regulatory consultancy may assist with documentation but must not be described as legal counsel unless a properly qualified lawyer is responsible for the written opinion.

A scoped enquiry to Cepal & Co.'s published healthcare/life-sciences contact has been saved as an unsent Gmail draft. Their public site describes healthcare/pharmaceutical legal work and publishes Contact@cepal.pk; their ability to advise on software/SaMD specifically is not yet confirmed.

## 6. M2 — preliminary hazards and clinical safety case

The existing 13-item hazard register is retained. This revision assigns no severity, likelihood, acceptability or residual-risk scores. Those decisions require the selected clinical safety reviewer and an approved institutional method.

Before any hazard is marked accepted, the reviewer must:
- approve intended use and use environment;
- approve risk method, severity/likelihood definitions and acceptability criteria;
- confirm each hazard cause/sequence, foreseeable harm and affected users;
- identify preventive, detective and recovery controls;
- specify verification evidence and residual-risk rationale;
- identify the authority allowed to accept each residual risk;
- sign and date the exact reviewed version.

A safety-case claim must not be marked substantiated solely because a control is planned or a software test passes.

## 7. M2/M6 — clinical rule specification package

For every proposed rule, the clinician must independently supply or approve:
- clinical question and intended meaning;
- exact population, setting, inclusion and exclusion criteria;
- exact source, edition/version, effective date and page/section/table;
- required input definitions, provenance, time context, type and unit;
- any allowed conversions and supporting source;
- missing, stale, conflicting, implausible, unmapped and out-of-scope behaviour;
- boundary values and expected outcomes;
- prohibited outputs and fallback to ordinary clinical workflow;
- independently reviewed synthetic test cases with expected outputs signed by the reviewer;
- limitations, review interval and withdrawal triggers.

Engineering translates only the signed specification into a versioned deterministic implementation. Engineering or an LLM must not invent clinical thresholds, targets, medication choices, titration rules, emergency rules or clinical expected outputs.

## 8. Remote engagement tracker

| Route | Public route | Action prepared | Status |
|---|---|---|---|
| PSIM | info@psim.org.pk; official contact page and phone | Request referral to qualified adult internal-medicine/primary-care clinician | Gmail draft saved; NOT SENT |
| PHL | Official contact form; +92-21-35641615; Peshawar chapter listed | Request reviewer referral and guideline rights-clarification route | Web-form wording prepared below; NOT SUBMITTED |
| KTH Cardiology | Official department page and main hospital contact | Ask administration for remote independent review permission route | NOT CONTACTED |
| PM&DC | Official practitioner register | Verify nominee's current licence/qualifications | NOT STARTED; no nominee |
| Pakistan regulatory counsel | Cepal & Co. published healthcare/life-sciences contact | Request scope, named responsible lawyer, credentials, fee and written opinion | Gmail draft saved; NOT SENT |
| DRAP/MDB | Official DRAP contact page/public decision set | Ask counsel if formal clarification is required | NOT STARTED |

### PHL web-form wording

> Assalam-o-Alaikum. I am independently developing NORTHSTAR, an early-stage, synthetic-only clinician-facing software project for organising longitudinal records in adult primary-care hypertension follow-up. No patient data or clinical recommendations are used. I am seeking the correct route to request a remote review by a currently PM&DC-registered physician with relevant hypertension/adult primary-care experience, and written clarification of the licence/permission applying to the PHL 4th National Hypertension Guidelines supplement for potential commercial software use (storage, indexing/retrieval, excerpts, summaries and derived structured rules). This is not a request for PHL endorsement. No material will be used commercially without written permission. Please advise the appropriate contact and process. Regards, Arslan Khan, Peshawar.

## 9. M1/M2 close-out status

### Project-team work now complete
- [x] Product-owner approval and scope clarifications recorded.
- [x] Product-owner-controlled M1 artefacts prepared.
- [x] Proposed workflow clearly distinguished from an observed clinic workflow.
- [x] Remote interview, permission and participant-validation protocol prepared.
- [x] Current public reviewer/referral routes identified.
- [x] Candidate credential-verification process defined.
- [x] Clinical source and rights screening updated.
- [x] Public DRAP/MDB evidence screen updated with limits recorded.
- [x] Regulatory counsel brief and remote legal enquiry prepared.
- [x] 13 preliminary hazards and safety-case outline retained without invented risk ratings.
- [x] Clinical rule specification and independent expected-case signoff requirements documented.
- [x] Remote outreach drafts prepared in Gmail; drafts remain unsent.

### External exit gates still open
- [ ] M1: authorised site agrees to a remote walkthrough and confirms actual current-state workflow.
- [ ] M1/M2: qualified physician nominated; PM&DC licence/qualifications verified; intended use/exclusions signed.
- [ ] M2: clinician approves exact source/version/sections and the rule-approval workflow.
- [ ] M2: commercial rights holder provides written permission or source is excluded.
- [ ] M2: clinician/institution rates hazards and accepts residual-risk decisions.
- [ ] M2: Pakistan-admitted regulatory lawyer issues written opinion and any advised DRAP/MDB response is received.
- [ ] M2: signed scope, source/version policy, exclusions, approval workflow and hazard record exist.

Do not mark M1/M2 fully complete until the external items are evidenced. A project owner or software agent cannot sign on behalf of a clinician, clinic, rights holder, lawyer or regulator.

## 10. Controlled execution order

1. Send the prepared PSIM clinical reviewer request and scoped legal enquiry; submit the PHL request through its official form. Record replies/dates; do not assume acceptance.
2. If a physician is nominated, verify PM&DC status and experience before granting reviewer status.
3. Obtain a clinic/department's written permission for a remote workflow interview; complete the M1 protocol and have the participant confirm the current-state map.
4. Obtain clinician review of M1 scope/exclusions and M2 source list; secure exact commercial source rights or formally exclude restricted sources.
5. Have the clinician approve rule-by-rule specifications and independent synthetic expected cases; have Pakistan regulatory counsel assess intended purpose and required DRAP route.
6. Only then implement and test actual deterministic clinical logic in M6. Until then, keep the evaluator neutral, synthetic and non-clinical.

**Status on 29 November 2026:** M1 owner-controlled package complete; M1 clinic/clinician exit gate open. M2 project-team research/packaging complete; M2 clinical, rights and regulatory exit gates open. No M7 work is undertaken by this close-out record.


### 3.5 Stronger private-hospital workflow discovery prospect: Peshawar General Hospital (PGH)

PGH's official General Internal Medicine service describes adult acute, complex and chronic-condition care with regular consultant outpatient services. Its official contacts/directory list contact@pgh.com.pk and the hospital call centre. This makes PGH a more directly relevant prospective site for a private-hospital adult follow-up workflow interview than a public tertiary hospital, although its processes must not be assumed to represent all private clinics.

- General Internal Medicine: https://pgh.com.pk/general-medicine/
- Official contact: https://pgh.com.pk/contact-us/
- Request route: contact@pgh.com.pk
- A remote-only, no-patient-data workflow-interview request has been saved as an unsent Gmail draft.
- The request asks administration to nominate an authorised participant and advise whether a formal institutional/research permission route applies.
- No department permission, participant, workflow interview or institutional endorsement has been received.
- Do not contact any listed clinician directly as a product reviewer until the institution authorises the engagement and PM&DC verification is complete.

This is the primary private-hospital discovery route to pursue first. KTH/LRH remain potential teaching-hospital comparison/referral routes, not substitutes for the target private-site process.
