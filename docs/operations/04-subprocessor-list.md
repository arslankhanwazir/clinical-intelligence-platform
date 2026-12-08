# Subprocessor and model provider list (DRAFT)

> **DRAFT, NOT APPROVED.** Engineering template. Not for use until the named owner and the clinic sign it. No clinical validity, certification or regulator approval is implied.

| Component | Purpose | Location | Patient data sent? | Status |
|---|---|---|---|---|
| Local Ollama model (default) | Draft generation on the clinic's own machine | Clinic host | Only authorised, minimised context | Used in demonstration |
| Keycloak (OIDC) | Sign-in and MFA | [TO FILL] | Identity attributes only | Not yet connected at a site |
| PostgreSQL | Clinical records and audit ledger | Clinic host | Yes (on the clinic's infrastructure) | Tested in CI |
| [TO FILL: any hosting, backup or support provider] | [TO FILL] | [TO FILL] | [TO FILL] | Not selected |

Any external model provider must be added here, reviewed for data flow, and approved before any patient data is sent to it. None is approved today.

**Approval:** [TO FILL: privacy or legal reviewer, date] (not yet approved)
