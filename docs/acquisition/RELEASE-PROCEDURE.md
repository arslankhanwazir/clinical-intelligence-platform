# Acquisition release procedure (DRAFT)

**Status:** procedure only. No release commit has been selected, no final archive/manifest has been generated, and no acquisition tag or GitHub Release exists.

**Latest repository state observed:** `main` at `9ca84e13418ca2df44e0b03eacdd18b4ee0d71cf` after PR #106. PR #106 changed acquisition/M10 documentation only; it did not change application code, dependencies, schemas or clinical logic. This SHA is not yet a frozen release baseline.

## Rules
1. Freeze documentation and development. Choose one release commit only after every intended release document is merged. Record its full 40-character SHA and confirm the branch is clean at that commit.
2. Do not cite a moving `main` reference as the release. Cite the frozen full SHA in the manifest and buyer materials.
3. On that exact SHA, run and confirm all four release workflows: API CI, M10 security/evaluation, M11 operational validation, and Gitleaks secret scan. Save the four run URLs and confirm each run's `head_sha` equals the selected SHA.
4. Generate the source archive from that SHA. On Windows (PowerShell), use:

   ```powershell
   git archive --format=tar.gz --prefix=syntelio-<SHA7>/ --output=syntelio-<SHA7>.tar.gz <SHA>
   Get-FileHash .\syntelio-<SHA7>.tar.gz -Algorithm SHA256
   ```

   Git Bash alternative: `sha256sum syntelio-<SHA7>.tar.gz`. Record the exact archive byte size and SHA-256. Do not use a moving branch name in the archive command.
5. Write a release manifest listing: full source SHA, Git tree SHA, archive filename and byte size, SHA-256, four workflow URLs and their exact head SHAs, test counts with their suite/scope labels, and the licence/SBOM inventory filenames. Retain the raw workflow artifacts that support the summary.
6. Create an annotated tag such as `acquisition-candidate-<SHA7>` pointing to the frozen SHA, verify the tag target, then publish a GitHub Release attaching the archive and manifest. Do not delete branches, rewrite history, or remove backups.

## Owner-only steps and disclosure gate
- Selecting/freezing the release SHA, running the exact-SHA release workflows, generating and verifying the archive/checksum, creating the tag/release, and deciding repository visibility require owner access.
- The repository was still public at the 12 December audit. Make it private and review authorised collaborators before any buyer is given source access or confidential diligence material. Do not share credentials or unrestricted source access before qualification and counsel-approved controls.
- Counsel must review title, contributor/AI-assisted contributions, licences, third-party assets, transfer scope and transaction documents. This procedure is not legal clearance.

## Automated exact-SHA source package artifact

The repository now includes `.github/workflows/acquisition-source-package.yml` ("SYNTELIO Acquisition Source Package"). On relevant pushes to `main`, it waits until API CI, M10, M11 and Gitleaks have all completed successfully for the same exact `head_sha`. It then:
- Creates `syntelio-<SHA7>.tar.gz` from that commit with `git archive`.
- Verifies the archive can be listed and that its file count matches the commit's tracked Git tree.
- Computes SHA-256 and writes a JSON manifest containing the full source/tree SHA, archive byte size/hash and the four exact-SHA workflow run IDs/URLs.
- Uploads the archive, manifest, SHA-256 file, tracked-file inventory and workflow evidence as artifact `syntelio-acquisition-source-<SHA7>` (30-day retention).

Download the artifact promptly and store it in the seller-controlled release folder. The artifact is a reproducible candidate package, not a GitHub Release or annotated tag. The workflow does not change repository visibility or grant buyer access. Do not distribute it until the repository is private, access is reviewed and counsel has approved the title/licence/asset disclosures. If any later commit is made, its source SHA and package artifact must be regenerated.

## Browser test-count labels (use the scope and date with every number)
- Historical M10 acceptance baseline (30 November 2026): **84 passed** on the original M10 feature-branch snapshot. This is a historical result, not the latest browser count.
- Latest M10 CI observation (12 December 2026, main `9ca84e1`, run [48989624812](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989624812)): **248 passed** across the selected file patterns `tests/m9`, `tests/m12` and `tests/oidc-pkce.spec.ts` — breakdown: 236 M9, 4 M12 synthetic replay and 8 OIDC/PKCE executions. The Playwright configuration uses four Chromium viewport projects. These are reporter executions, not a count of unique test definitions or a clinical-validation result.
- Do not call the 236 M9 executions the "full local browser suite". The available archive-verification record for commit `4867ca6` reports the local API SQLite result (335 passed / 24 skipped) and web install/typecheck/lint/build; it does not record a local full-browser-suite total.
- Backend local evidence: API SQLite `pytest` 335 passed / 24 skipped on immutable provisional source commit `4867ca64ef67782cb96bd6c037ab092cba7a116a` (see the local archive-verification record). The 22 PostgreSQL-only skips were covered by separate PostgreSQL 16 CI on a different commit; do not combine these into same-SHA release evidence.
