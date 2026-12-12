# GitHub ruleset and access controls — `main`

**Repository:** `arslankhanwazir/clinical-intelligence-platform`  
**Verified:** 12 December 2026  
**Visibility at verification:** Public  
**Active ruleset:** ID `29063587`, name `main`, applies to the default branch.

## Effective main ruleset

The GitHub Rulesets API confirmed that the active ruleset:

- Requires changes to enter `main` through a pull request.
- Requires the following status checks: `sqlite-tests`, `quality-checks`, and `postgres-security-tests`.
- Blocks deletion of the protected branch and non-fast-forward updates.
- Has no configured bypass actor; current-user bypass is reported as `never`.

**Important limitation:** the ruleset currently requires **zero independent approving reviews**. Strict up-to-date checks are disabled. As the repository owner/sole maintainer, the owner can merge after the required checks without an independent reviewer. Do not describe this as independent code review. The owner should decide whether to require independent approval before granting a buyer or external contributor write access.

## Visibility and access

The repository was still public during the 12 December inspection. This was deliberately left unchanged until the owner confirms inspection is complete. Public visibility means code may already have been cloned, forked, cached or downloaded; a later private conversion cannot recall copies.

The connected GitHub integration could not retrieve the authorised collaborator list. Verify collaborators, outside collaborators, deploy keys, GitHub Apps and access tokens directly in repository settings before confidential buyer diligence. No buyer has been granted access by this document.

## Manual branch and pull-request policy

1. Keep `main` as the default branch and do not work directly on it.
2. Use a dedicated branch and pull request for each change.
3. Inspect the entire diff and wait for all required checks before merge.
4. Record owner self-review accurately; do not imply it is independent review.
5. Do not force-push, rewrite shared history, delete branches or bypass failed required checks.
6. Keep development, demos and automated tests synthetic-data-only.
7. Classify historical branches before any archive/delete action; preserve unique work.

## Evidence and re-verification

The effective ruleset was read through the GitHub Rulesets API (ruleset ID `29063587`). The legacy branch-protection endpoint did not provide an additional view through the connected integration; the ruleset API is the source for the verified controls above. Re-check GitHub settings before the final acquisition release and before any access/visibility change.
