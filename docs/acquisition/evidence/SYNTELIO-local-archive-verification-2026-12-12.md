# SYNTELIO local source-archive and clean-install verification

**Verification date:** 12 December 2026  
**Verification environment:** Owner's Windows 10 workstation (build 19041.1)  
**Status:** Passed for the immutable source snapshot below; this does not create a version tag or GitHub Release.

## Immutable source under test

- Repository: `arslankhanwazir/clinical-intelligence-platform`
- Commit: `4867ca64ef67782cb96bd6c037ab092cba7a116a`
- Git tree: `a311ca40716f277d61647c24cc41b562e48fb036`
- Inventory: 423 tracked files, 70 directories, 4,417,372 aggregate file bytes (493 recursive tree entries; tree was not truncated).
- Downloaded immutable commit archive SHA-256: `9afdca3f16762fcb672899e7ae622e2953caffc1fd8706ff66a889568e2458ab`
- Mirror: `F:\clinical-intelligence-platform-backup-20261212.git`; `git fsck --full` passed (7,664 objects). The verification script checked mirror `refs/heads/main` against the expected source commit before moving the mirror outside the working repository.
- The working source repository remains at `F:\clinical-intelligence-platform`; the verification and clean environment ran in a separate extraction/work directory.

## Environment

- Windows: 10.0.19041.1
- Python: 3.13 (the script's version assertion passed)
- Node.js: v24.16.0
- npm: 11.13.0
- Next.js build: 16.4.6

## Results

| Check | Result |
|---|---|
| Immutable archive download and SHA-256 | Passed |
| Extracted paths, Git blob identifiers and sizes against manifest | Passed; all 423 tracked files matched |
| Python virtual environment and API dependencies | Installed successfully |
| Ruff formatting | Passed; 111 files already formatted |
| Ruff lint | Passed |
| Mypy | Passed; 65 source files |
| pip-audit | No known vulnerabilities reported |
| Alembic clean SQLite migrations | Passed through migration `0017_m12_draft_body` |
| API SQLite test suite | 335 passed, 24 skipped, 11 warnings |
| Web `npm ci` | Passed; 376 packages installed |
| Web TypeScript check | Passed |
| Web ESLint | Passed |
| Next.js production build | Passed |

### Local test skips and warnings

The 24 skipped tests were not failures:
- 22 PostgreSQL RLS/privilege integration tests require a configured PostgreSQL service. The protected GitHub API CI separately passed the PostgreSQL 16 restricted-role/RLS job.
- 2 public FHIR server tests require `NORTHSTAR_FHIR_TEST_BASE_URL` to be configured.

The run emitted deprecation warnings from dependency/test interfaces and npm warned that the pinned ESLint 9.39.1 release is deprecated/unsupported. These did not fail the checks. Dependencies and lockfiles were not changed during verification.

## CI evidence is separate from this local run

The following remote evidence was already green:
- API CI on PR #95 final head: [run 48971277213](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48971277213) — SQLite, PostgreSQL restricted-role/RLS and quality jobs.
- M10 on application baseline `6856f7d`: [run 48972233196](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48972233196).
- M11 on application baseline `6856f7d`: [run 48972233205](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48972233205).
- PR #101 API CI and Gitleaks: [API run 48977463108](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977463108) and [Gitleaks run 48977463117](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977463117).
- Latest main secret scan: [run 48977676666](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977676666).

These checks have different commit scopes: application-code checks are on `6856f7d` / PR #95 head, documentation PR checks are on their PR heads, and the local clean-install evidence is on immutable source commit `4867ca6`. Do not describe them as all running on one final release SHA.

## Remaining release conditions

- No acquisition version tag or GitHub Release has been created.
- Re-run all required workflows on the final release commit after the release baseline is frozen.
- Complete the owner/counsel IP, contributor, third-party asset and licence review.
- Complete the synthetic buyer-demo recording/screenshots and independent replay.
- Complete repository access/visibility review and seller approval before external circulation.

This record proves the archive download, source-tree match and clean local API/web build/test path for the immutable snapshot. It does not prove clinical validation, a live EHR integration, production deployment, regulatory approval, independent penetration testing, or buyer acceptance.
