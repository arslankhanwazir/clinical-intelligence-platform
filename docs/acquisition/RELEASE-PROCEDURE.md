# Acquisition release procedure (DRAFT)

**Status:** verified untagged source-package candidate generated for `b7c20ac` (details below). No acquisition tag or GitHub Release has been created; this candidate is not approved for external circulation.

**Verified package candidate observed:** `main` at `b7c20ac6ac0209c87cc8d19093ab19a3b28a9d61` (tree `ec01abc2efaf0751362f24dc8a4b98b064e4da6c`), after PRs #107–#109. PR #107 reconciled M10/browser/acquisition documentation; PR #108 aligned workflow push triggers; PR #109 added the exact-SHA source-packaging workflow. No application source, runtime dependencies, schemas, migrations or clinical logic changed. A verified untagged package candidate exists for this commit; see the evidence record. Any subsequent main commit requires using the artifact generated for that exact newer SHA.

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

## Verified package candidate — main `b7c20ac` (12 December 2026)

The exact main commit `b7c20ac6ac0209c87cc8d19093ab19a3b28a9d61` passed all four required workflows on the same `head_sha`: API CI 3/3 (run `48994332221`), M10 8/8 (run `48994332237`), M11 5/5 (run `48994332182`) and Gitleaks (run `48994332262`). The package workflow [run 48994332260](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332260) succeeded and uploaded artifact `synt elio-acquisition-source-b7c20ac` (ID `16625412191`; artifact ZIP SHA-256 `8539115c1e64b7db7f99f9df2f9dccbcf9fb968e10c4725cbbfef042ada08fec`). The inner `synt elio-b7c20ac.tar.gz` is 2,041,550 bytes; SHA-256 `e5d91b40e0d7485dee4e86fdc08a2900c2a090f79ee7f47c0489fa4c8c74e1a6`. It contains 428 tracked files, matching the archive entries. GitHub artifact retention ends 11 January 2027, 16:01:33 UTC; download and store a controlled backup.

This is an **untagged acquisition candidate**, not a published GitHub Release or a legal/clinical clearance. The repository remains public and external sharing is blocked until the owner completes access/privacy review, counsel reviews title and licences, and seller/demo gates are satisfied. If a later main commit is made, use the package artifact whose manifest names that exact new SHA; this `b7c20ac` package becomes a historical snapshot.

## Automated exact-SHA source package artifact

The repository now includes `.github/workflows/acquisition-source-package.yml` ("SYNTELIO Acquisition Source Package"). On relevant pushes to `main`, it waits until API CI, M10, M11 and Gitleaks have all completed successfully for the same exact `head_sha`. It then:
- Creates `syntelio-<SHA7>.tar.gz` from that commit with `git archive`.
- Verifies the archive can be listed and that its file count matches the commit's tracked Git tree.
- Computes SHA-256 and writes a JSON manifest containing the full source/tree SHA, archive byte size/hash and the four exact-SHA workflow run IDs/URLs.
- Uploads the archive, manifest, SHA-256 file, tracked-file inventory and workflow evidence as artifact `syntelio-acquisition-source-<SHA7>` (30-day retention).

Download the artifact promptly and store it in the seller-controlled release folder. The artifact is a reproducible candidate package, not a GitHub Release or annotated tag. The workflow does not change repository visibility or grant buyer access. Do not distribute it until the repository is private, access is reviewed and counsel has approved the title/licence/asset disclosures. If any later commit is made, its source SHA and package artifact must be regenerated.

## Browser test-count labels (use the scope and date with every number)
- Historical M10 acceptance baseline (30 November 2026): **84 passed** on the original M10 feature-branch snapshot. This is a historical result, not the latest browser count.
- Latest M10 CI observation (12 December 2026, exact main candidate `b7c20ac`, run [48994332237](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332237)): **248 passed** in 4.9 minutes across the selected file patterns `tests/m9`, `tests/m12` and `tests/oidc-pkce.spec.ts` — breakdown: 236 M9, 4 M12 synthetic replay and 8 OIDC/PKCE executions. The Playwright configuration uses four Chromium viewport projects. These are reporter executions, not a count of unique test definitions or a clinical-validation result.
- Do not call the 236 M9 executions the "full local browser suite". The available archive-verification record for commit `4867ca6` reports the local API SQLite result (335 passed / 24 skipped) and web install/typecheck/lint/build; it does not record a local full-browser-suite total.
- Backend local evidence: API SQLite `pytest` 335 passed / 24 skipped on immutable provisional source commit `4867ca64ef67782cb96bd6c037ab092cba7a116a` (see the local archive-verification record). The 22 PostgreSQL-only skips were covered by separate PostgreSQL 16 CI on a different commit; do not combine these into same-SHA release evidence.
