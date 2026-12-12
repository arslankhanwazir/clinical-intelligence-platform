# Acquisition release procedure (DRAFT)

**Status:** procedure only. No release commit has been selected and no archive has been generated.

## Rules
1. Freeze development. Choose one release commit: the last commit on `main` after all documentation changes are merged. Record its full SHA.
2. Do not cite `main` by commit in any document. Cite only the frozen release SHA.
3. Confirm, in the GitHub Actions tab for that SHA, that these pass: API CI, M10 security and evaluation, M11 operational validation, secret scan. Save each run URL.
4. Generate the source archive for that SHA with `git archive --format=tar.gz --prefix=syntelio-<SHA7>/ <SHA>`. Compute `sha256sum` and record it.
5. Write a release manifest listing: SHA, archive name, SHA-256, workflow run URLs, test counts with their suite names, and the licence inventory file names.
6. Create an annotated tag, for example `acquisition-candidate-<SHA7>`, on the release SHA. Publish a GitHub Release that attaches the archive and manifest. Do not delete or rewrite any branch.

## Owner-only steps
- Steps 3, 4, 6 require your GitHub and local access.
- The repository must be private before the release is shared with any buyer.

## Test-count labels (must appear wherever a count is quoted)
- Backend: `pytest` suite, SQLite (PostgreSQL tests run in CI).
- Browser, full local suite: 236 tests.
- Browser, M10 CI subset (`tests/m9`): 84 tests.
