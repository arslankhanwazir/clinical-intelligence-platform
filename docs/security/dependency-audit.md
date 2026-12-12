# Software dependency and vulnerability audit

The technical third-party licence and provenance inventory is maintained in [software-license-and-provenance-inventory.md](software-license-and-provenance-inventory.md). This file describes the separate vulnerability-scanning process.

## Automated checks

- The API CI workflow runs `pip-audit` against `services/api/requirements-dev.txt`. Runtime dependencies are directly pinned in `requirements.txt`; development/test tools are pinned in `requirements-dev.txt`.
- The M10 workflow runs npm audit, Trivy repository/dependency scanning, Semgrep, ZAP against an isolated synthetic API and emits a CycloneDX SBOM.
- These workflows run on the pull-request and main paths configured in `.github/workflows/`. The PR result and exact commit SHA must be checked before external use.

## Finding triage

1. Treat every reported vulnerability as an open finding; do not suppress or ignore it to make CI green.
2. Check the affected package, resolved version, advisory ID, affected version range, fix version and whether the component is runtime, development, optional or CI-only.
3. Prefer upgrading to a fixed compatible version, update the exact pin/lock, then rerun the audit, API tests, Ruff, Mypy and frontend checks.
4. If no fix is available, block release use of the affected component, document the exposure and mitigation, and obtain an explicit owner decision. Do not mark the finding resolved by deleting the audit step or adding an ignore rule without a documented risk decision.
5. Re-run the audit on every API or web dependency change and for each candidate release.

## Scope and limitations

Vulnerability/advisory checks are not malware detection, full package-provenance verification, licence compliance, copyright clearance, a complete SBOM, a penetration test or an independent security assessment. A clean vulnerability scan does not establish ownership, distribution permission or compliance with third-party licence notice/source obligations.

These checks do not authorise PHI, production deployment or clinical use.
