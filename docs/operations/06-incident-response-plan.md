# Incident response plan (DRAFT)

> **DRAFT, NOT APPROVED.** Engineering template. Not for use until the named owner and the clinic sign it. No clinical validity, certification or regulator approval is implied.

## Severity
- **Critical:** possible patient harm, wrong-patient data shown, or confirmed data exposure.
- **High:** unsafe or unsupported draft content reached a user; audit ledger verification fails.
- **Medium:** service degraded; draft unavailable.
- **Low:** cosmetic or documentation error.

## Steps
1. Detect and record (time, reporter, what was seen). Do not paste patient data into tickets.
2. Contain: stop affected use, disable the draft feature if needed, and preserve audit logs.
3. Assess severity and notify the clinical lead, security owner and, where required, the regulator or data protection authority. [TO FILL: contacts and deadlines]
4. Fix and verify with a test that reproduces the failure.
5. Review and record lessons learned.

## Records
Keep the incident record, actions and notifications in the audit trail. Do not include patient identifiers in engineering tickets.

**Approval:** [TO FILL: security owner, date] (not yet approved)
