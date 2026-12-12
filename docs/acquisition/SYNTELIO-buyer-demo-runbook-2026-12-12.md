# SYNTELIO buyer demonstration — operator script and evidence checklist

**Prepared:** 12 December 2026  
**Product:** SYNTELIO clinical-intelligence engineering platform  
**Repository:** `arslankhanwazir/clinical-intelligence-platform`  
**Audience:** strategic HIS/EHR, healthcare IT, clinical-AI and healthcare software buyers  
**Demo mode:** local, unauthenticated, synthetic fixture mode only  
**Status:** script prepared; clean local run, screenshots, recording and independent replay remain outstanding.

## 1. Purpose and positioning

This is an engineering-asset demonstration, not a clinical-product demonstration. The buyer sees the implemented workspace, traceable synthetic facts, evidence provenance interface, explicit rule execution gates, draft display, human-review boundaries and governance screens. It must also make unfinished productisation work visible.

**Opening statement (use verbatim):**

> SYNTELIO is a preclinical clinical-intelligence engineering foundation intended to complement an existing HIS/EHR. Today I am demonstrating its synthetic-only workflow and engineering controls: patient-context quality, evidence provenance, rule gating, structured draft display, human-review boundaries and audit visibility. It is not approved for patient care, does not use real patient data, and is not connected to a production hospital system.

## 2. Safe local setup

Use the exact source snapshot only after downloading and verifying it under the WP5 source runbook. The current source manifest is provisional: no downloaded archive checksum or clean-install report has been recorded. Do not claim a reproducible release until those steps are completed.

### Environment

- Node.js 24, matching the repository M10 CI configuration.
- npm and the committed `web/package-lock.json`.
- Desktop browser, preferably 1440 × 900.
- No real clinic account, patient data, PHI, live API token or production credential.
- No backend URL and no live OIDC identity provider for this scripted fallback demo.

### Windows CMD

From the extracted repository root:

```cmd
cd /d <SYNTELIO-source-root>\web
set NEXT_PUBLIC_API_BASE_URL=
npm ci
npm run dev
```

Open `http://localhost:3000` when Next.js reports that the local server is ready.

Confirm that `NEXT_PUBLIC_API_BASE_URL` is not populated by a terminal variable, a `.env.local` file or another local configuration. Do not copy a production `.env` file into the demo. Do not connect Keycloak or a hospital endpoint.

When the API is unconfigured or there is no authenticated session, the client deliberately returns synthetic fixtures for the draft, evidence, rule, audit and status views. The draft fallback is fixed to `SYNTH-CASE-001`, has `is_synthetic_fixture: true`, and explicitly states that live Ollama inference and the live verifier were not executed. In this mode review actions update browser-local state only.

### Preflight checklist

- [ ] Browser URL is local `localhost:3000`.
- [ ] No API URL, OIDC client, access token or clinic credential is configured.
- [ ] Command Center displays the synthetic demonstration / no live patient data footnote.
- [ ] Platform health shows API not configured / synthetic state, not a live service.
- [ ] Encounter draft identifies `SYNTH-CASE-001`; model shows configured but unavailable locally.
- [ ] No live decision-run ID or backend lineage panel is expected in unauthenticated fallback mode.
- [ ] Browser network log confirms no unexpected external API calls.
- [ ] No personal tabs, notifications, secrets, PHI or private account details are visible.

Stop the demo if any screen unexpectedly displays live data.

## 3. Two-minute acquisition introduction

| Time | Screen / action | Narration |
|---|---|---|
| 0:00–0:20 | Command Center `/` | “This is the synthetic workspace overview. The queue and seven-day chart are demonstration fixtures, not hospital activity or measured outcomes. The health panel distinguishes an unconfigured API from a connected service.” |
| 0:20–0:45 | Patients `/patients`; open Mira Chen, `SYNTH-P-1042` | “The patient-context interface surfaces source, timestamp, units and quality state. This fixture shows a missing serum-creatinine value and an observation needing review. The system should preserve gaps rather than invent values.” Do not interpret the values or recommend care. |
| 0:45–1:20 | Open encounter `SYNTH-E-104` | “The workspace separates supplied facts, missing fields, citations, structured draft and human-review controls. The displayed draft is a prebuilt response for a fixed synthetic case; no live model inference, verifier execution or patient-specific AI connection occurs in this fallback demo.” |
| 1:20–1:45 | Inspect the evidence citation | “The interface exposes source ID, version, page/section locator and document/chunk hashes. These are synthetic documents. Hashes establish technical integrity of the fixture, not medical authenticity, publisher rights or clinical approval.” |
| 1:45–2:00 | Rule Packs `/rule-packs` | “The rule-execution gate is closed. No clinician-approved clinical rule pack or threshold set is active. This is an explicit safety boundary.” |

**Close:** “The asset is the engineering foundation and its governance boundaries. The acquiring organisation would own clinical workflow definition, qualified clinical validation, approved evidence and rules, institutional identity/integration and its regulatory pathway.”

## 4. Seven-minute technical walkthrough

### 0:00–0:45 — Product shell and work queue

Route: `/`

Show the Command Center, four synthetic encounters, review queue links, synthetic source list and human-in-the-loop overview. Point out that the weekly chart is labelled synthetic/illustrative and that health indicators distinguish runtime probes from fallback data.

Do not present the chart as throughput, patient volume, outcomes or customer usage.

### 0:45–1:45 — Patient context and data quality

Routes: `/patients` then `/patients/SYNTH-P-1042`

Use the synthetic patient Mira Chen and linked demonstration encounter `SYNTH-E-104`. Show source IDs, timestamps, units and quality flags. Highlight the missing serum-creatinine field and an observation requiring review.

The value proposition is organising supplied context and exposing missing/conflicted data. It does not mean clinical input mapping has been approved or that the system interprets the facts.

### 1:45–3:45 — Encounter, draft and human-review boundary

Route: `/encounters/SYNTH-E-104`

Show the synthetic encounter, draft summary and claims, missing-field list, clinician questions, citation locators and explicit model-unavailable disclosure.

State these limitations clearly:

- The UI requests fixed case `SYNTH-CASE-001`, independently of the selected synthetic patient record.
- The unauthenticated fallback response is a prebuilt fixture, not a live `llama3.2:3b` inference.
- No live verifier is executed in this mode.
- The AI draft is not linked to the selected patient; the backend invariant remains `patient_link: not_linked`.
- Review/edit/accept/reject interactions in this mode update local browser state only. No server attestation, persisted audit event or EHR write-back occurs.

Do not click Accept, Attest or Finalise as though carrying out a real clinician decision. Demonstrate the control boundary, not a care decision.

### 3:45–4:30 — Evidence provenance

Route: `/evidence-library`

Open a source row and, if useful, the illustrative version comparison. Show source ID, version, publisher, licence/rights state, freshness/review date, document hash and page/section metadata.

All displayed records and document text are synthetic fixtures. The version comparison is illustrative, not a publisher's genuine revision history. No third-party clinical guideline corpus or clinical approval is included.

### 4:30–5:05 — Rule governance

Route: `/rule-packs`

Show “Clinical Rule Execution Blocked”, the candidate interface and the software-tests-only fixture count. Explain that the deterministic rule-engine foundation exists, but no clinician-approved clinical rule pack or threshold set is available for patient care.

Do not invent, enable or imply an active clinical rule or treatment threshold.

### 5:05–5:45 — Review queue

Route: `/review-queue`

Show the synthetic task list and individual-review policy. The page states that review interactions in this fallback demo update local browser state only and do not write back to an EHR. Keep the walkthrough read-only.

### 5:45–6:25 — Audit and evaluation honesty

Routes: `/audit-security`, then `/evaluation`

The Audit Explorer is populated with synthetic records. Its browser-side verification compares stored-hash links in the displayed newest-first window; it does not recompute SHA-256 or prove server-side database immutability. Backend audit/RLS behaviour is supported separately by API/PostgreSQL CI evidence.

The Evaluation Console is a catalogue of five synthetic candidate cases. Formal clinical evaluation has not been performed. M10 is a software security/evaluation workflow, not clinical validation. The recorded model result of 8/9 with `POS-CTRL-001` failing is engineering evidence, not a clinical accuracy score.

### 6:25–7:00 — Integrations and close

Route: `/integrations`

Show the disclosure that FHIR R4 and CDS Hooks are interface specifications/adapters and no production EHR feed is connected. The service-account rows are illustrative and not provisioned. No live customer FHIR/HIS integration, live Keycloak/MFA/ACR, service tokens, client certificates or vendor account should be implied.

Close by describing the source asset, current commit and CI evidence, and the clinical/productisation work that remains for the buyer.

## 5. Authenticated M12 replay and decision-lineage path — not yet demonstrable in fallback mode

The source contains a further technical workflow which a strategic buyer should understand, but it must not be passed off as already demonstrated in the local unauthenticated fallback:

- The multi-patient synthetic context explorer is rendered only when the web session is authenticated **and** the API base URL is configured.
- The explorer requests only synthetic patients that the API says are accessible under an explicit active grant. It shows the context fingerprint, resource counts and quality flags.
- With a properly authorised non-production API/OIDC session, the intended sequence is: select an authorised synthetic patient; select a linked encounter; capture an immutable context replay; reopen the saved replay; show the `verified` integrity state and stored snapshot SHA-256; compare it with current context; show added/changed/missing/ambiguous/unchanged counts; and reopen the saved comparison receipt/hash from history.
- The replay envelope explicitly shows **AI decision not linked**. It preserves a patient/encounter context envelope only; the AI route remains a separate fixed `SYNTH-CASE-001` test case. E8 input mapping remains NOT APPROVED and clinical draft generation from selected patient context is disabled.
- The read-only decision-lineage panel is rendered only when an authenticated request has produced a stored decision-run ID. It can show the run's model/digest, rule/evidence references, review/finalisation records, stored draft body and integrity result. PR #90's API integration test verifies create-to-lineage body readback and SHA-256 recomputation; the synthetic AI patient link remains `not_linked`.

**Current limitation:** the repository does not include a live Keycloak realm or a configured institutional OIDC identity. The standard local fallback demo therefore cannot truthfully show the authenticated context explorer or a live decision-lineage panel. Do not manufacture an unsigned token, enable test auth in a demo build, or imply that these authenticated surfaces were shown during the fallback recording. The backend integration test and merged CI are engineering evidence, not a video of the authenticated UI.

To demonstrate this path later, the owner/buyer must provision an isolated non-production identity provider and disposable synthetic API/database, issue legitimate signed test identities with explicit patient grants, run the M12 flows, capture the resulting actual screenshots/recording and tear down the environment. Until then, mark this segment **implemented in source/API tests; live authenticated demo evidence outstanding**.

## 5. Screens not to present as live services

- **Administration:** non-operational governance specification. The policy and session examples do not prove a configured Keycloak realm, actual MFA enforcement, live institutional identity or operational break-glass access.
- **Integrations:** synthetic specification/fixture view; no external production EHR feed or provisioned service account is represented.
- **Evaluation:** synthetic candidate-case catalogue, not a clinical evaluation report.
- **Audit Explorer:** local synthetic fixture window, not proof of a live server ledger.
- Animated indicators and green badges do not prove a running service. Read the accompanying status and the CI record.

## 6. Screenshot and recording plan

Capture only after the local preflight and a clean, repeatable run. Recommended actual screenshots:

1. `01-command-center.png` — synthetic footnote and unconfigured health state visible.
2. `02-patient-directory.png` — synthetic patient list.
3. `03-patient-profile.png` — source and missing-data context.
4. `04-encounter-workspace.png` — fixed synthetic case and model-unavailable disclosure.
5. `05-evidence-provenance.png` — synthetic source/version/hash details.
6. `06-rule-execution-blocked.png` — explicit clinical execution gate.
7. `07-review-queue.png` — individual-review / no EHR write-back policy.
8. `08-audit-evaluation.png` — synthetic audit and clinical evaluation not performed.

Record one two-minute introduction and one five-to-seven-minute technical walkthrough. Use a neutral browser profile, a consistent viewport, and hide bookmarks, notifications and personal account details. Do not fabricate screenshots, demo results or a hosted URL.

**Evidence status:** scripts and capture plan are prepared. Screenshots, recordings, clean-run logs and independent reviewer replay are still outstanding. Mark them complete only after the files and actual run logs exist.

## 7. Buyer questions — approved answers

| Buyer question | Accurate answer |
|---|---|
| Does it use live patient data? | No. The scripted demo uses project-authored synthetic fixtures; no PHI is used. |
| Does the AI draft use the selected patient? | No. It uses fixed case `SYNTH-CASE-001`; the AI path remains unlinked to selected/stored patient context. |
| Is the model running live? | Not in this fallback demo. The displayed model is configured but unavailable locally; no live inference or verifier runs. |
| Are the guidelines real and approved? | No. The displayed evidence is synthetic; no approved clinical guideline corpus is included. |
| Are clinical rules active? | No. Clinical rule execution is blocked pending qualified clinician approval. |
| Is a hospital EHR connected? | No. FHIR adapter work exists, but no external production EHR feed is connected. |
| Is MFA/Keycloak live? | No. The UI contains a reference policy only; live Keycloak/MFA/ACR has not been verified. |
| Is the audit chain independently certified immutable? | No. Automated tests cover the tested backend scope; the browser fixture check only compares stored hashes in the displayed window. |
| Is it clinically validated or DRAP-approved? | No. No clinical validation, DRAP authorisation, production approval or patient-care use is claimed. |
| What is being offered? | The source/software and documented engineering assets in the agreed asset schedule, subject to third-party rights, ownership diligence, exclusions and a counsel-reviewed agreement. |

## 8. Completion checklist

- [ ] Owner runs the actual source snapshot locally with API/OIDC unset.
- [ ] Network log confirms no unintended live API calls.
- [ ] The two-minute and five-to-seven-minute scripts are rehearsed without overstating capability.
- [ ] Screenshots 01–08 are captured from the actual app.
- [ ] Both recordings are captured and reviewed for PHI, secrets and false claims.
- [ ] A second person replays the demo from this runbook with a clean browser profile.
- [ ] Exact commit, OS, Node/npm versions and `npm ci`, lint, typecheck, build and e2e results are stored beside the evidence.
- [ ] Actual evidence files are committed under `docs/acquisition/demo-evidence/` only after capture.
- [ ] Buyer materials link to these artefacts and retain the synthetic/preclinical disclaimers.

**WP6 status:** PARTIAL. Script and UI disclosure corrections are prepared; the actual local run, screenshots, recordings and independent replay remain outstanding.
