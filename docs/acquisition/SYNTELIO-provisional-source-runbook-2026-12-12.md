# SYNTELIO provisional acquisition-source snapshot runbook

**Status:** provisional internal snapshot; **not a published release**  
**Snapshot commit:** `4867ca64ef67782cb96bd6c037ab092cba7a116a`  
**Application-code validation baseline:** `6856f7d245339901d207d561c6bfd2f9d05c724d`  
**Git tree:** `a311ca40716f277d61647c24cc41b562e48fb036`  
**Tracked inventory:** 423 files, 70 directories, 4,417,372 aggregate file bytes; recursive Git tree contains 493 entries and is not truncated.

## Current verification baseline — 12 December 2026

The provisional manifest pins immutable source snapshot commit `4867ca64ef67782cb96bd6c037ab092cba7a116a` and its complete Git tree. PR #100 subsequently updated only acquisition documentation; its merge commit is `7f250bb9e5fbc6c0bcc85324b7ac116179c40207`. Application-code verification is based on merged PR #95 and the latest documentation-only PR #99:
- [API CI on PR #95 final head](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48971277213) — SQLite, PostgreSQL restricted-role/RLS and quality passed.
- [M10 on post-merge application baseline `6856f7d`](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48972233196) — SBOM, npm audit, Semgrep, Trivy, ZAP, synthetic safety and responsive/axe Playwright passed.
- [M11 on post-merge application baseline `6856f7d`](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48972233205) — backend, Linux packaging, Next build/lint, PostgreSQL RLS/audit and disposable pgBackRest restore passed.
- [Main secret scan after the PR #100 documentation-only merge `7f250bb`](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48977147998) — passed.
- PR #99 documentation-only reconciliation passed [API CI](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48973136988) and [Gitleaks](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48973136977).

The final source ZIP download, SHA-256 calculation and clean extraction/install remain **not verified**. In this working runtime, the GitHub archive host could not be resolved; Git tree and Git blob identifiers are not a substitute for an archive digest. Complete those checks from the owner's Windows environment before tagging or circulating a transfer package.

## Purpose and release status

This runbook supports repeatable preparation of the source snapshot used for buyer technical diligence. The current manifest binds the snapshot to an immutable Git commit and records each tracked file's Git blob SHA-1 and size.

This is **not yet an acquisition release**. No version tag or GitHub Release has been created, no source archive SHA-256 has been computed, and a clean install from the downloaded archive has not been independently verified. Do not send this snapshot as a final transfer package or imply that it is a production-ready clinical application.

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

Record the archive byte length and SHA-256 in the release manifest. Preserve the archive unchanged. Extract it into a new clean directory and compare its paths/files against the manifest. A Git blob SHA-1 in the manifest is a Git object identifier; it is **not** the SHA-256 of the downloaded ZIP archive.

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

- [ ] downloaded source archive and SHA-256 checksum, tied to the exact commit above;
- [ ] clean extraction and clean install/build/test report, with operating system and tool versions;
- [ ] fresh API, PostgreSQL restricted-role/RLS, frontend, M10, M11 and secret-scan reports on the final release commit;
- [ ] updated CycloneDX SBOM and third-party licence/notice bundle for the exact release commit;
- [ ] final asset schedule and exclusions, including all model, font, image, icon and document provenance;
- [ ] owner-approved repository backup, visibility and collaborator/access review;
- [ ] owner/counsel classification of the Claude author/committer Git records and legal title/assignment review;
- [ ] counsel-approved transaction and IP-transfer conditions before any source transfer.

## 7. What the buyer must not infer

SYNTELIO remains a preclinical, synthetic-data engineering demonstrator. It is not approved for patient care. No clinician-approved clinical rule pack, approved clinical guideline corpus, clinical validation, production hospital deployment, live patient-specific AI draft path, DRAP approval, SOC 2 / ISO certification or independent penetration-test conclusion is represented. The AI draft path is fixed to `SYNTH-CASE-001` and `patient_link: not_linked`.
