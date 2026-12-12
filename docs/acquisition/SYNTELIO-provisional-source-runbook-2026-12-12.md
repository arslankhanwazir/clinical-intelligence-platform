# SYNTELIO provisional acquisition-source snapshot runbook

**Status:** provisional internal snapshot; owner-side archive download, checksum, extraction inventory and clean API/web verification **passed**; **not a published release**  
**Pre-final-verification main baseline:** `2e7eb05f9d8d56263300c9758c7530304b37a1a2`; PR #105 is the release-verification candidate (see current M14 tracker for its final merge SHA)  
**Snapshot commit:** `4867ca64ef67782cb96bd6c037ab092cba7a116a`  
**Application-code validation baseline:** `6856f7d245339901d207d561c6bfd2f9d05c724d`  
**Git tree:** `a311ca40716f277d61647c24cc41b562e48fb036`  
**Tracked inventory:** 423 files, 70 directories, 4,417,372 aggregate file bytes; recursive Git tree contains 493 entries and is not truncated.

## Current verification baseline — 12 December 2026

The provisional manifest pins immutable source snapshot commit `4867ca64ef67782cb96bd6c037ab092cba7a116a` and its complete Git tree. PRs #100–#104 added acquisition documentation and buyer-package/CI workflow close-out only; no application clinical logic changed. PR #105 prepares API, M10 and M11 same-SHA release verification. The latest application-code validation baseline remains PR #95 at `6856f7d245339901d207d561c6bfd2f9d05c724d`. The PR #102/#103 API CI and Gitleaks jobs passed; PR #105 has API/M10/M11/Gitleaks checks running against its exact head;
- [API CI on PR #95 final head](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48971277213) — SQLite, PostgreSQL restricted-role/RLS and quality passed.
- [M10 on post-merge application baseline `6856f7d`](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48972233196) — SBOM, npm audit, Semgrep, Trivy, ZAP, synthetic safety and responsive/axe Playwright passed.
- [M11 on post-merge application baseline `6856f7d`](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48972233205) — backend, Linux packaging, Next build/lint, PostgreSQL RLS/audit and disposable pgBackRest restore passed.
- [Main secret scan after the PR #100 documentation-only merge `7f250bb`](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977147998) — passed.
- PR #99 documentation-only reconciliation passed [API CI](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48973136988) and [Gitleaks](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48973136977).
- PR #101 documentation-only correction passed [API CI](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977463108) and [Gitleaks](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977463117); latest main secret scan [passed](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977676666).

**Owner-side archive verification — passed 12 Dec 2026:** the immutable commit archive was downloaded on Windows, SHA-256 calculated as `9afdca3f16762fcb672899e7ae622e2953caffc1fd8706ff66a889568e2458ab`, extracted inventory matched all 423 manifest file records and the aggregate 4,417,372 bytes, and a clean API/web environment passed. The local API suite reported 335 passed / 24 skipped; the 22 PostgreSQL integration tests were skipped because no local PostgreSQL service was configured, and the two public FHIR tests were skipped because no external test URL was configured. PostgreSQL restricted-role/RLS is covered by the separate passing protected GitHub CI. See [local archive verification evidence](evidence/SYNTELIO-local-archive-verification-2026-12-12.md).

This is still **not a published acquisition release**: no version tag or GitHub Release exists, and the final release-SHA workflow rerun is still required. The local verification report is retained at `F:\SYNTELIO-acquisition-verification-20261212\verification-report.json` on the owner's workstation.

## Purpose and release status

This runbook supports repeatable preparation of the source snapshot used for buyer technical diligence. The current manifest binds the snapshot to an immutable Git commit and records each tracked file's Git blob SHA-1 and size.

This is **not yet a published acquisition release**. The owner has verified the downloaded source archive SHA-256 and performed a clean extraction/install/build/test on Windows for the immutable snapshot. However, no version tag or GitHub Release has been created, and the complete workflow set has not yet been rerun on one final release SHA. Do not send this snapshot as a final transfer package or imply that it is a production-ready clinical application.

The GitHub repository remains public pending the owner's inspection/access decision. A source archive can be copied by a recipient; it cannot be made copy-proof by later changing visibility.

## 1. Download and hash the exact source snapshot

Use the immutable commit URL, not a moving branch name:

`https://github.com/arslankhanwazir/clinical-intelligence-platform/archive/4867ca64ef67782cb96bd6c037ab092cba7a116a.zip`

On Windows PowerShell:

```powershell
$Commit = "4867ca64ef67782cb96bd6c037ab092cba7a116a"
$Url = "https://github.com/arslankhanwazir/clinical-intelligence-platform/archive/$Commit.zip"
$Archive = "SYNTELIO-$Commit.zip"

Invoke-WebRequest -Uri $Url -OutFile $Archive
Get-FileHash -Path $Archive -Algorithm SHA256
```

**Verified archive SHA-256:** `9afdca3f16762fcb672899e7ae622e2953caffc1fd8706ff66a889568e2458ab`. The owner-side download, SHA-256 calculation and extraction inventory comparison passed on 12 Dec 2026. Preserve the archive unchanged and retain the verification report. The SHA-256 above is the archive digest; Git blob SHA-1 values in the manifest are Git object identifiers and are **not** substitutes for the ZIP digest.

## 2. Verify the clean environment before building

The API dependency declarations are pinned in `services/api/requirements.txt` and `services/api/requirements-dev.txt`. They do not form a complete transitive Python lock. The web application uses the committed npm lockfile; use `npm ci`, not an unpinned install.

The checked-in scripts are:
- `npm run dev`: `next dev`
- `npm run build`: `next build`
- `npm run start`: `next start`
- `npm run lint`: `eslint .`
- `npm run typecheck`: `tsc --noEmit`
- `npm run test:e2e`: `playwright test`

Use Python 3.13 for the API as documented in `services/api/README.md`. Use a compatible Node.js version satisfying the pinned Next.js 16 / package requirements and the npm version used for the lockfile. Do not substitute unpinned dependencies or update lockfiles during an acquisition reproducibility test.

## 3. API installation and test sequence

From the repository root:

```powershell
py -3.13 -m venv services/api/.venv
services/api/.venv/Scripts/python.exe -m pip install --upgrade pip
services/api/.venv/Scripts/python.exe -m pip install -r services/api/requirements.txt
services/api/.venv/Scripts/python.exe -m pip install -r services/api/requirements-dev.txt
```

The API README explains environment variables, local SQLite, PostgreSQL, Alembic and test execution. Use only synthetic fixtures. The PostgreSQL restricted-role/RLS CI workflow is the authoritative current evidence for the security test path; a local SQLite-only run is not a replacement.

## 4. Web install and build sequence

```powershell
cd web
npm ci
npm run lint
npm run build
```

Run the Playwright test scripts declared in `web/package.json` with the required local services and browser dependencies. Preserve the complete output and environment versions. Do not interpret a successful local build as independent accessibility certification.

## 5. Database, identity and operational checks

- Use PostgreSQL 16 for the protected RLS/restricted-role test path.
- Apply the documented Alembic migration sequence to a disposable test database only.
- The live institutional Keycloak realm, MFA/ACR mapping and production identity lifecycle are not verified.
- M11 proves an encrypted physical backup/restore in a disposable CI runner. It does not prove target-customer RTO/RPO or a target-host restore drill.
- FHIR tests do not establish a live customer HIS/EHR integration.
- Keep secrets out of the archive and logs; use placeholders from `.env.example`.

## 6. Required release artefacts before the acquisition tag

- [x] downloaded source archive and SHA-256 checksum, tied to the exact commit above (owner-side verification record linked above);
- [x] clean extraction and clean install/build/test report, with operating system and tool versions;
- [ ] fresh API, PostgreSQL restricted-role/RLS, frontend, M10, M11 and secret-scan reports on the final release commit;
- [ ] updated CycloneDX SBOM and third-party licence/notice bundle for the exact release commit;
- [ ] final asset schedule and exclusions, including all model, font, image, icon and document provenance;
- [ ] owner-approved repository backup, visibility and collaborator/access review;
- [ ] owner/counsel classification of the Claude author/committer Git records and legal title/assignment review;
- [ ] counsel-approved transaction and IP-transfer conditions before any source transfer.

## 7. What the buyer must not infer

SYNTELIO remains a preclinical, synthetic-data engineering demonstrator. It is not approved for patient care. No clinician-approved clinical rule pack, approved clinical guideline corpus, clinical validation, production hospital deployment, live patient-specific AI draft path, DRAP approval, SOC 2 / ISO certification or independent penetration-test conclusion is represented. The AI draft path is fixed to `SYNTH-CASE-001` and `patient_link: not_linked`.
