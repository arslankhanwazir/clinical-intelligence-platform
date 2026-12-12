# SYNTELIO source-package verification — main `b7c20ac`

**Verification date:** 12 December 2026  
**Repository:** `arslankhanwazir/clinical-intelligence-platform`  
**Verified source commit:** `b7c20ac6ac0209c87cc8d19093ab19a3b28a9d61`  
**Git tree:** `ec01abc2efaf0751362f24dc8a4b98b064e4da6c`

## Exact-SHA release checks

All four workflows completed successfully on the same source commit:

| Workflow | Result | Run |
|---|---:|---|
| NORTHSTAR API CI | 3/3 jobs passed (quality, SQLite, PostgreSQL restricted-role/RLS) | [48994332221](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332221) |
| NORTHSTAR M10 Evaluation and Security QA | 8/8 jobs passed | [48994332237](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332237) |
| NORTHSTAR M11 Linux Deployment and Operational Validation | 5/5 jobs passed, including PostgreSQL RLS/audit, encrypted pgBackRest restore, Linux package checks and standalone web build | [48994332182](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332182) |
| Secret scan (Gitleaks) | Passed | [48994332262](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332262) |

The M10 Playwright command completed **248 passed executions** in 4.9 minutes: 236 `tests/m9-*`, 4 `tests/m12-synthetic-context-replay.spec.ts`, and 8 `tests/oidc-pkce.spec.ts`. The Playwright configuration uses four Chromium viewport projects (desktop 1440, laptop 1024, tablet 768 and mobile 390). These are executions across the configured projects, not 248 unique test definitions or a clinical validation result. The historical 84-pass M10 acceptance baseline from 30 November remains separate.

## Generated source archive and manifest

The repository's `SYNTELIO Acquisition Source Package` workflow waited for the four exact-SHA checks above, rechecked that `main` still pointed to the selected commit, then created and uploaded the package.

- Workflow run: [48994332260](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48994332260) — succeeded.
- GitHub Actions artifact: `syntelio-acquisition-source-b7c20ac`
- Artifact ID: `16625412191`
- Artifact ZIP size: 2,059,006 bytes
- Artifact ZIP SHA-256: `8539115c1e64b7db7f99f9df2f9dccbcf9fb968e10c4725cbbfef042ada08fec`
- Inner source archive: `syntelio-b7c20ac.tar.gz`
- Inner archive size: 2,041,550 bytes
- Inner archive SHA-256: `e5d91b40e0d7485dee4e86fdc08a2900c2a090f79ee7f47c0489fa4c8c74e1a6`
- Tracked file inventory: 428 entries; tar archive: 428 file entries. Independently checked locally against the included inventory.
- Included files: source archive, `.sha256`, `manifest.json`, `tracked-files.txt`, and `workflow-runs.json`.

The artifact is retained by GitHub until **11 January 2027, 16:01:33 UTC**. Download it and store it in the seller-controlled release folder before expiry. Do not rely on the temporary Actions artifact as the only copy.

## Release boundary and open gates

This is a verified **source-package candidate**, not an acquisition tag or GitHub Release. The repository remains public. No tag, published release, buyer disclosure, legal title clearance, licence clearance, clinical approval, buyer demo recording, outreach, offer, payment or transfer is claimed.

Before any external buyer disclosure, the owner must decide repository privacy and collaborator access, preserve the source package in a controlled backup, complete historical-secret/access review, obtain counsel review of title/contributor/AI-assisted work/licences/third-party assets and transaction documents, approve the rendered buyer deck and contact route, and complete the actual synthetic demo/replay. Do not circulate this package or provide source credentials while those gates remain open.

Any later change to the source creates a different source SHA. The automated workflow is configured to generate a fresh package candidate for the resulting main commit after all four required workflows pass on that same SHA. Always use the artifact whose manifest SHA matches the exact commit being transferred.
