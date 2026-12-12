# SYNTELIO — Strategic Buyer FAQ

**Prepared:** 12 December 2026 · Seller-review draft

### What is SYNTELIO?

A preclinical clinical-intelligence engineering foundation intended to complement an existing HIS/EHR. It combines a web workspace and API with tenant-aware data access, synthetic context replay/comparison, evidence provenance, deterministic rule governance, AI draft/verification boundaries, decision lineage and audit/operations tooling.

### Is it a finished clinical product?

No. It is not approved for patient care and is not represented as a production hospital system, an autonomous clinician or a validated clinical decision-support product.

### Does it contain real patient data?

No. Development, tests and the scripted demo use synthetic fixtures only. No PHI or customer patient database is included.

### Does the AI draft use the selected patient?

No. The AI draft path is fixed to server-owned synthetic case `SYNTH-CASE-001`. The patient link remains `not_linked`; selected/stored patient context is not passed into the AI route.

### Is the local model running?

Not in the unauthenticated fallback demo. The model is configured but unavailable locally there; no live inference or verifier execution is claimed.

### Are clinical rules active?

No. Rule-pack infrastructure and lifecycle are implemented, but clinical execution is blocked. No clinician-approved clinical rule pack or threshold set is included.

### Are the evidence documents genuine clinical guidelines?

No. Demonstration evidence documents are synthetic fixtures. The asset does not include an approved clinical guideline corpus or third-party clinical source rights.

### Is a hospital EHR connected?

No. Read-only FHIR R4 adapter work and interface specifications exist; no production EHR feed or customer HIS integration is connected. CDS Hooks is not a live production connection.

### Is Keycloak/MFA operational?

No. The source contains OIDC boundary logic and tests, but no live Keycloak realm, production MFA/ACR mapping or institutional identity lifecycle has been verified.

### What security evidence is available?

API SQLite/PostgreSQL 16 restricted-role/RLS and quality checks, secret scanning, M10 security automation, synthetic safety regression and M11 deployment/restore CI exist within their tested scope. No independent penetration test, SOC 2 or ISO 27001 certification is claimed.

### Can the buyer install it today?

The immutable source snapshot `4867ca6` was downloaded and verified on the owner's Windows workstation: 423 files, 70 directories, exact manifest inventory match, archive SHA-256 `9afdca3f16762fcb672899e7ae622e2953caffc1fd8706ff66a889568e2458ab`; clean Python API and web install/build checks passed. It remains a provisional snapshot, not a published acquisition release. A final tag/GitHub Release and same-SHA API/M10/M11/Gitleaks results are the remaining release gate.

### What exactly is being sold?

The proposed asset is the agreed source tree, original project code, documentation and specifically scheduled assets, subject to chain-of-title and third-party licence review. The final definitive asset schedule will state inclusions and exclusions. Vendor accounts, subscriptions, model weights, licensed guidelines, patient data and third-party components are not automatically included.

### What must the buyer fund after acquisition?

Qualified clinical intended-use definition and validation, E8 mapping, approved rules/evidence, regulatory/privacy route, live identity/MFA, customer EHR/FHIR integration, target-host recovery, independent security assessment, production operations and distribution.

### What transaction is proposed?

Preferred outright acquisition of the agreed software/IP asset under counsel-reviewed documents with payment/escrow protections. A buyer-funded productisation arrangement with meaningful upfront payment and a contracted purchase/assignment or exclusive-rights mechanism is an alternative. Open-ended unpaid engineering is not proposed.

### Is there an asking price or valuation?

No price or market valuation is stated in this FAQ. Any seller price parameters are private and should be discussed only after a qualified buyer is identified and scope/rights/diligence are understood.

### Who is the seller contact?

Arslan Khan, SYNTELIO founder/creator. Insert a verified business email or profile URL before external distribution; do not circulate a placeholder.
