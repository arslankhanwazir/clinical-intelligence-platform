# API dependency vulnerability audit

## Automated check

The API CI workflow runs `pip-audit` against `services/api/requirements-dev.txt`. Runtime dependencies are directly pinned in `requirements.txt`; the development tools are pinned in `requirements-dev.txt`. The audit resolves the declared dependency set and checks package versions against the Python packaging advisory database.

## Finding triage

1. Treat every reported vulnerability as an open finding; do not suppress or ignore it to make CI green.
2. Check the affected package, installed/resolved version, advisory ID, affected version range, fix version and whether the package is in the runtime or development dependency set.
3. Prefer upgrading to a fixed compatible version, update the exact pin, then rerun the audit, API tests, Ruff and Mypy.
4. If no fix is available, block release use of the affected component, document the exposure and mitigation, and obtain an explicit owner decision. Do not mark the finding resolved by deleting the audit step or adding an ignore rule without a documented risk decision.
5. Re-run the audit on every API dependency change and in the pull-request workflow.

## Scope and limitations

This is an advisory-database check of declared Python packages, not malware detection, software provenance verification, a complete SBOM, container scanning or an independent security assessment. It does not authorize PHI, production deployment or clinical use.
