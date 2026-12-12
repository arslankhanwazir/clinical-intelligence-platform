# SYNTELIO software licence and provenance inventory

**Inventory date:** 12 December 2026  
**Repository baseline:** `main` — `b47ec42ed0d1df1958ee66700b973f6cec1b9d2a`  
**SBOM source commit:** PR #91 head `f59a201ec03ea487936b3df77a00f09f3e69d3de` (dependency manifests unchanged by the squash merge)  
**Purpose:** technical inventory for buyer and legal diligence. This is not a legal opinion, complete licence clearance, ownership opinion or warranty of non-infringement.

## 1. Executive finding

The repository contains an owner-authored proprietary licence for original project materials and third-party dependencies under their own licences. The direct dependencies and npm lockfile have useful licence declarations, and an automated CycloneDX SBOM is generated in CI. However, the available evidence is **not yet a complete transfer-ready open-source compliance register**.

Key facts from the 12 December snapshot:

- Python requirements pin **15 unique direct packages** across runtime and development sets (the shared `httpx` entry is counted once). There is no complete committed transitive Python lockfile.
- The npm lockfile has **456 package records**: the private root workspace plus **455 dependency records**. Each of the 455 dependency records has a declared licence field; the root workspace itself has no SPDX licence field and is marked `private: true`.
- The PR #91 CycloneDX SBOM contains **108 components**. Its licence data covers 71 components; **37 components have no licence value in that SBOM**. Missing SBOM metadata does not by itself mean those components are unlicensed.
- The lockfile and SBOM include non-MIT and composite licence declarations requiring distribution-aware review, especially LGPL, MPL, CC-BY, Apache/LGPL combinations, Blue Oak, BSD and other notices.
- Dependency vulnerability scans and licence compliance answer different questions. A green npm/pip audit, Trivy, Semgrep or ZAP job is not proof of licence compliance or ownership.

**Disposition:** partial inventory completed; no counsel-approved licence clearance or clean IP-title opinion is present.

## 2. Proprietary project materials and asset boundary

The repository root `LICENSE` states:

- Copyright (c) 2026 Arslan Khan, all rights reserved.
- No licence to use, copy, modify, distribute, host, deploy or otherwise exploit original repository materials is granted except by a separate written agreement.
- Third-party components remain under their own licences.

That is the repository owner's licence statement. It is **not** independent proof that every file, design, font, icon, image, model, document or contribution is owned by the seller or can be assigned without restriction. An acquisition agreement must not purport to assign rights in third-party components beyond the rights actually held.

The web workspace package `@northstar/clinical-workspace@0.1.0` is marked `private: true`; the legacy package name is a build identifier, not the product brand. It has no SPDX licence entry in the CycloneDX record. The repository-level proprietary licence is the intended statement for original project code; the package metadata should be reconciled before any external package distribution.

No trademark/domain clearance is recorded for the SYNTELIO name. The codebase does not convey rights to external vendor accounts, model weights, third-party clinical guidelines or paid service subscriptions unless specifically listed and legally transferable.

## 3. Python direct dependencies

Source files: `services/api/requirements.txt` and `services/api/requirements-dev.txt`. These are direct version pins, not a complete lock of resolved transitive packages.

### Runtime requirements

| Package | Pinned version | Registry-declared licence |
|---|---:|---|
| FastAPI | 0.165.0 | MIT |
| Uvicorn | 0.54.0 | BSD-3-Clause |
| Pydantic | 2.14.4 | MIT |
| pydantic-settings | 2.16.3 | MIT |
| SQLAlchemy | 2.1.9 | MIT |
| Alembic | 1.20.1 | MIT |
| PyJWT[crypto] | 2.15.1 | MIT |
| psycopg[binary] | 3.3.8 | LGPL-3.0-only |
| pypdf | 7.2.0 | BSD-3-Clause |
| httpx | 0.29.0 | BSD-3-Clause |

### Development and test requirements

| Package | Pinned version | Registry-declared licence |
|---|---:|---|
| pytest | 9.2.0 | MIT |
| Ruff | 0.17.6 | MIT |
| Mypy | 2.4.1 | MIT |
| pip-audit | 2.10.1 | Apache-2.0 (the package metadata also notes reused example code under ISC) |
| Hypothesis | 6.170.24 | MPL-2.0 |

`httpx` is repeated in the development requirements but counted only once in the 15-package unique set. The `psycopg[binary]` extra also installs the `psycopg-binary` distribution; review the actual wheel and applicable LGPL obligations, not only the extra declaration.

These licence values are package-maintainer declarations displayed by PyPI for the listed releases. PyPI's own metadata documentation explains that it displays the publisher-supplied SPDX expression or legacy licence metadata and does **not** verify that the declaration matches the actual distribution. Verify the actual sdist/wheel contents, licence text, notices and transitive package set before signing a transfer agreement.

Official package metadata references:
- [FastAPI 0.165.0](https://pypi.org/project/fastapi/0.165.0/)
- [Uvicorn 0.54.0](https://pypi.org/project/uvicorn/0.54.0/)
- [Pydantic 2.14.4](https://pypi.org/project/pydantic/2.14.4/)
- [pydantic-settings 2.16.3](https://pypi.org/project/pydantic-settings/2.16.3/)
- [SQLAlchemy 2.1.9](https://pypi.org/project/SQLAlchemy/2.1.9/)
- [Alembic 1.20.1](https://pypi.org/project/alembic/1.20.1/)
- [PyJWT 2.15.1](https://pypi.org/project/PyJWT/2.15.1/)
- [psycopg 3.3.8](https://pypi.org/project/psycopg/3.3.8/)
- [pypdf 7.2.0](https://pypi.org/project/pypdf/7.2.0/)
- [HTTPX 0.29.0](https://pypi.org/project/httpx/0.29.0/)
- [pytest 9.2.0](https://pypi.org/project/pytest/9.2.0/)
- [Ruff](https://pypi.org/project/ruff/0.17.6/)
- [Mypy](https://pypi.org/project/mypy/2.4.1/)
- [pip-audit](https://pypi.org/project/pip-audit/2.10.1/)
- [Hypothesis](https://pypi.org/project/hypothesis/6.170.24/)
- [PyPI project metadata and SPDX declaration policy](https://docs.pypi.org/project_metadata/)

## 4. npm direct dependencies

Source files: `web/package.json` and `web/package-lock.json`. Versions below are exact direct dependencies in the current lock.

### Runtime dependencies

| Package | Version | Lockfile licence |
|---|---:|---|
| lucide-react | 1.84.0 | ISC |
| motion | 14.14.0 | MIT |
| next | 16.4.6 | MIT |
| react | 19.3.1 | MIT |
| react-dom | 19.3.1 | MIT |
| @radix-ui/react-slot | 1.2.4 | MIT |
| class-variance-authority | 0.7.1 | Apache-2.0 |
| clsx | 2.1.1 | MIT |
| tailwind-merge | 3.5.0 | MIT |
| oidc-client-ts | 3.5.0 | Apache-2.0 |

### Development and test dependencies

| Package | Version | Lockfile licence |
|---|---:|---|
| @axe-core/playwright | 4.10.2 | MPL-2.0 |
| @playwright/test | 1.65.1 | Apache-2.0 |
| @tailwindcss/postcss | 4.3.5 | MIT |
| @types/node | 24.10.0 | MIT |
| @types/react | 19.3.3 | MIT |
| @types/react-dom | 19.3.0 | MIT |
| eslint | 9.39.1 | MIT |
| eslint-config-next | 16.4.6 | MIT |
| postcss | 8.5.34 | MIT |
| tailwindcss | 4.3.5 | MIT |
| typescript | 5.9.3 | Apache-2.0 |

## 5. npm lockfile declared licence summary

The 455 dependency entries in `web/package-lock.json` declare the following licence values. The counts refer to lockfile package records, not unique copyright holders, source files, bundled assets or packages proven to ship in the final runtime image.

| SPDX value / expression | Package records |
|---|---:|
| MIT | 354 |
| Apache-2.0 | 39 |
| ISC | 17 |
| MPL-2.0 | 14 |
| LGPL-3.0-or-later | 10 |
| Apache-2.0 AND LGPL-3.0-or-later | 3 |
| Apache-2.0 AND LGPL-3.0-or-later AND MIT | 1 |
| BlueOak-1.0.0 | 3 |
| BSD-2-Clause | 7 |
| BSD-3-Clause | 2 |
| 0BSD | 2 |
| Python-2.0 | 1 |
| CC-BY-4.0 | 1 |
| CC0-1.0 | 1 |
| **Total dependency records** | **455** |

The root workspace record is additional to these 455 package records and contains no licence field. It is a private internal package; reconcile it against the repository's proprietary licence and transfer terms.

### Packages and licences needing explicit distribution/notice review

- **LGPL family:** the lock contains ten `@img/sharp-libvips-*` platform packages at 1.3.5 with `LGPL-3.0-or-later`, plus `@img/sharp-wasm32` and the `@img/sharp-win32-*` variants at 0.35.6 with composite Apache/LGPL declarations. Confirm which platform binaries are installed, bundled or distributed and how the LGPL requirements apply to the actual build.
- **MPL-2.0:** `@axe-core/playwright@4.10.2`, `axe-core@4.10.3`, and `lightningcss@1.33.0` plus platform binaries. Establish whether test-only code is excluded from customer delivery; preserve required source/notice obligations for any shipped MPL files.
- **CC-BY-4.0:** `caniuse-lite@1.0.30001829`. Check required attribution/notice treatment in the built product and documentation.
- **Python-2.0:** `argparse@2.0.1`. Verify the exact dependency distribution and notice requirements.
- **BlueOak-1.0.0, 0BSD, ISC, BSD-2-Clause, BSD-3-Clause and CC0-1.0:** retain the underlying licence texts and package attribution records; do not collapse the entire dependency tree into a single “MIT” claim.
- **Composite SPDX expressions:** preserve the complete expression. Do not pick only one of the licences or assume the most permissive term governs the whole package.

The package lock is useful evidence, but it does not by itself prove which optional/platform package files are actually installed on each target, which files survive production bundling, which notices are emitted, or whether a licence's conditions are satisfied. A release-candidate distribution scan and notice bundle are still required.

## 6. Current CycloneDX SBOM

The latest inspected SBOM was produced by the M10 workflow for PR #91 head `f59a201ec03ea487936b3df77a00f09f3e69d3de`. PR #91 changes did not alter dependency manifests; the post-merge `main` baseline is `b47ec42`.

| Field | Value |
|---|---|
| Workflow | [M10 Evaluation and Security QA, run 48965361344](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48965361344) |
| GitHub artifact | `northstar-m10-cyclonedx-sbom` (artifact ID `16612807152`) |
| Artifact archive SHA-256 | `d20e723e2cb2872dd2e569ab80d4d3fa8d4f33fe67648562670f9b1ace10cf29` |
| Generated | 12 Dec 2026, 10:51:30 UTC |
| Generator | Syft 1.57.2 |
| Format | CycloneDX 1.7 |
| Components | 108 |

SBOM licence fields:

| SPDX value / expression | Components |
|---|---:|
| MIT | 30 |
| Apache-2.0 | 21 |
| LGPL-3.0-or-later | 10 |
| Apache-2.0 AND LGPL-3.0-or-later | 3 |
| ISC | 3 |
| Apache-2.0 AND LGPL-3.0-or-later AND MIT | 1 |
| CC-BY-4.0 | 1 |
| BSD-3-Clause | 1 |
| 0BSD | 1 |
| **No licence value present in SBOM** | **37** |
| **Total** | **108** |

The 37 components with no licence field in the SBOM include:
- the private root package `@northstar/clinical-workspace`;
- Python direct packages (including Alembic, FastAPI, HTTPX, Hypothesis, Mypy, pip-audit, psycopg, Pydantic, PyJWT, pypdf, pytest, Ruff, SQLAlchemy and Uvicorn);
- GitHub Actions references (`actions/checkout`, `actions/setup-node`, `actions/setup-python`, `actions/upload-artifact`, `aquasecurity/trivy-action` and `gitleaks/gitleaks-action`);
- four workflow source files and the requirements/package-lock manifest files.

For Python packages, PyPI release metadata supplies some direct-project licence declarations listed in section 3; this means “no licence field in this SBOM” is **not** the same as “the publisher has not declared a licence”. The generated SBOM must be reconciled with package metadata and actual distributions. GitHub Actions licences, repository workflow files, root workspace terms and the transitive Python tree still need explicit review.

The SBOM archive is retained as a CI artifact, not committed into the repository. Download and preserve the exact artifact with the final acquisition release and record its checksum in the release manifest.

### Latest PR #105 candidate SBOM inspection — 12 Dec 2026

The M10 run on PR #105 candidate head `e6ee1f259d43acbfe89aacdad1736f96b5b30da8` generated a fresh CycloneDX 1.7 SBOM with 108 components. The downloaded GitHub artifact was inspected directly:

- Workflow run: [M10 run 48985136104](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48985136104).
- Artifact: `northstar-m10-cyclonedx-sbom`, artifact ID `16620933536`.
- Downloaded ZIP SHA-256: `cfaa16e6e7fe437d5455d3b5e1c51ca5694c1d106dce1ca035ea3a8d3795f3a1`.
- SBOM components: 108; components with no SPDX licence field: 37.

The 37 blank SBOM licence fields classify as follows:

| Component class | SBOM records | Interpretation |
|---|---:|---|
| Python packages | 16 | 15 unique direct pinned packages; HTTPX appears twice. Their PyPI declarations are listed in section 3, but full transitive Python closure is separate. |
| GitHub Actions | 13 | CI-only actions, not SYNTELIO runtime libraries; their upstream licence/terms must still be recorded for buyer operation of the workflows. |
| Private root workspace | 1 | `@northstar/clinical-workspace@0.1.0`; internal `private: true` package governed as original project material by the repository licence, subject to counsel. |
| File records | 7 | Four workflow files plus two requirements files and the npm lockfile; they are inventory entries, not third-party package components. |
| **Total** | **37** | **Not 37 unknown third-party dependencies.** |

### Latest installed Python environment report — PR #105 M10, 12 Dec 2026

A new M10 job used Python's standard-library `importlib.metadata` to inventory the complete installed API development/test environment (including transitive distributions), plus `pip freeze --all`.

- Workflow: [M10 PR #105 run 48986283787](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48986283787).
- Artifact: `northstar-m10-python-transitive-licences`, artifact ID `16621477431`.
- Downloaded ZIP SHA-256: `73aee4fecb32d72a57c05c7b255737bf9776c814af0884b6afb5048a800a3ce3`.
- Installed distributions recorded: **66**, including the virtual environment's `pip` tool and development/test packages; this is not the product's runtime-only dependency set.
- Licence metadata breakdown: **45** SPDX expressions, **16** legacy `License` metadata values, **5** OSI licence classifiers only, and **0** distributions with all three declaration fields absent.
- The resolved freeze contains **66** versioned distribution lines. It is a runner/environment snapshot, not a cross-platform hash lock for every customer deployment.

Two installed distributions did not expose a LICENSE/COPYING/NOTICE file path in their installed wheel:
- `packageurl-python==0.17.6`: declares MIT in package metadata/classifier; the upstream repository includes `mit.LICENSE` (MIT text).
- `pip-requirements-parser==32.0.1`: declares MIT in package metadata; the installed distribution exposed no licence-file path. PyPI release metadata identifies SPDX MIT and the current upstream AboutCode repository identifies MIT. Preserve the source distribution/notice evidence or counsel confirmation in the release notice bundle.

Additional expressions needing a distribution-aware review include `cryptography` (`Apache-2.0 OR BSD-3-Clause`), `packaging` (`Apache-2.0 OR BSD-2-Clause`), `psycopg` and `psycopg-binary` (`LGPL-3.0-only`), and `certifi` / `hypothesis` (`MPL-2.0`). This report captures maintainer-provided metadata; it does not verify the legal status of each shipped source file or determine obligations for the final runtime bundle.

### GitHub Actions licence and transfer notes

The 13 action references resolve to six upstream projects:

| Upstream action | Referenced tags in the repository | Upstream licence / terms |
|---|---|---|
| `actions/checkout` | v4, v6, v7.0.1 | MIT |
| `actions/setup-node` | v4, v7.0.0 | MIT |
| `actions/setup-python` | v5, v6, v7.1.0 | MIT |
| `actions/upload-artifact` | v4, v7.0.2 | MIT |
| `aquasecurity/trivy-action` | v0.36.0 | Apache-2.0 |
| `gitleaks/gitleaks-action` | v3.0.0 | Gitleaks Action EULA; not an SPDX open-source licence |

**Material buyer note — Gitleaks Action:** the current repository is owned by a GitHub Personal Account, for which the published EULA states that no licence key is required. The same EULA says an Organization Account requires a licence key; its grant is non-exclusive, non-transferable and non-sublicensable, and assignment requires prior written consent. The EULA also restricts redistribution and use as part of a product. The Gitleaks Action is a CI workflow dependency, not part of SYNTELIO's runtime application. A corporate acquirer should obtain its own appropriate entitlement or replace this CI action with a separately approved secret-scanning method before using the workflow in an Organization Account. This is a buyer/counsel/vendor-terms review item, not evidence that the current personal-account CI run is unlicensed.

Upstream licence references:
- [actions/checkout LICENSE](https://github.com/actions/checkout/blob/main/LICENSE)
- [actions/setup-node LICENSE](https://github.com/actions/setup-node/blob/main/LICENSE)
- [actions/setup-python LICENSE](https://github.com/actions/setup-python/blob/main/LICENSE)
- [actions/upload-artifact LICENSE](https://github.com/actions/upload-artifact/blob/main/LICENSE)
- [aquasecurity/trivy-action LICENSE](https://github.com/aquasecurity/trivy-action/blob/master/LICENSE)
- [gitleaks/gitleaks-action EULA](https://github.com/gitleaks/gitleaks-action/blob/master/LICENSE.txt)

PR #105 adds an isolated Python transitive inventory job to M10 using the Python standard library's `importlib.metadata` against the fully installed, pinned API development/test environment. It records every installed distribution/version, declared SPDX expression or legacy licence text, licence classifiers, project URLs, author metadata, and available LICENSE/COPYING/NOTICE file paths, alongside a complete `pip freeze --all` environment snapshot. The reporting code has no additional third-party runtime dependency. The report is maintainer/package metadata, not legal clearance; packages without a declared licence remain explicitly flagged for review.

## 7. Vulnerability scanning is not licence clearance

The PR #91 M10 workflow recorded successful runs for CycloneDX generation, npm audit, Trivy, Semgrep, ZAP API scan and the synthetic safety benchmark. The PR's required API CI passed SQLite tests, PostgreSQL restricted-role/RLS tests and quality checks. These results concern the tested code/security scope.

They do **not** demonstrate:
- complete third-party licence identification;
- reproduction or validation of package authors' SPDX metadata;
- compliance with LGPL/MPL/CC-BY attribution, source offer or notice obligations;
- ownership of every bundled image, font, icon, model weight, prompt or clinical source;
- complete Python transitive dependency inventory;
- freedom to operate, non-infringement or chain of title.

## 8. Open actions before a sale or IP assignment

- [ ] Generate a fully resolved, reproducible Python dependency lock from the approved runtime/test environment; include platform markers and extras; record every transitive distribution/version/hash.
- [ ] Generate a complete third-party licence report for that Python environment and reconcile the 37 no-licence SBOM entries against the authoritative package distributions.
- [ ] Run an npm production-install/build inventory for each supported target platform; identify the exact dependencies and files embedded in the deliverable rather than assuming all 455 lock entries ship.
- [ ] Collect and preserve LICENSE, COPYING, NOTICE and required attribution/source files for every shipped package, including LGPL, MPL and CC-BY components.
- [ ] Review all GitHub Actions and reusable workflow dependencies, their pinned commits/tags and licences; distinguish CI-only actions from product runtime dependencies.
- [ ] Inspect frontend public assets, fonts, logos, icons, illustrations, demo documents, screenshots, model assets and any copied/generated material. Record origin, licence, creator, hash and whether it is included in the sale.
- [ ] Record model/provider provenance: model family/version, exact weight digest where applicable, upstream model licence/terms, source URL and whether any model weights/accounts are actually included or transferable. Do not assume an Ollama model or vendor account is part of the sale.
- [ ] Confirm no third-party clinical guideline corpus, licensed source document, external customer data or vendor model weight is being represented as owned project IP.
- [ ] Reconcile contributor/commit/PR and AI-assisted contribution records, employment/contractor/invention assignment, confidentiality, prior-work and third-party source rights with qualified counsel.
- [ ] Have counsel review the proprietary licence, third-party notices, asset schedule, warranties/disclaimers, transfer language and the distinction between original project IP and components governed by their own licences.

## 9. Current WP3 status

**PARTIAL — improved, not legally cleared.** Direct Python pins and declared licences are listed; the latest 108-component CycloneDX SBOM's 37 blank fields are classified into Python packages, CI actions, internal project metadata and file records; upstream GitHub Action licences and the Gitleaks Action EULA have been inspected; PR #105 adds an M10 standard-library report of 66 installed Python distributions; the downloaded report records 45 SPDX expressions, 16 legacy licence text values, five classifier-only records and zero packages with all licence declaration fields absent. Final transitive report review, shipped-file notice bundle, actual built-file attribution, model/asset provenance and qualified legal review remain open. No representation that all code or assets can be assigned without third-party conditions is authorised by this inventory.


## 10. Git commit and pull-request attribution review — 12 December 2026

A read-only review of the complete default-branch commit list returned **709 commit records** across eight pages (earliest commit returned: 27 November 2026). The observed Git author fields were:

| Git author metadata | Count |
|---|---:|
| `arslankhanwazir <67641193+arslankhanwazir@users.noreply.github.com>` | 592 |
| `Arslan Khan <arslankhanwazir@gmail.com>` | 59 |
| `Claude <claude@example.com>` | 58 |
| **Total** | **709** |

The committer metadata shows 59 commits with `Claude <claude@example.com>` as committer. Of these, 58 also have the Claude author identity; one has Arslan Khan as author and Claude as committer. In the 709-record result, 79 commits were reported as signature-verified and 630 as unsigned. Unsigned status alone is not evidence of improper authorship; GitHub web-flow merge commits account for the verified group in this snapshot.

The GitHub pull-request list returned 92 PRs and all 92 PR records list `arslankhanwazir` as the PR author. PR ownership is not the same thing as authorship of every commit within a PR.

A row-by-row CSV of the 59 commits where either author or committer metadata matches Claude is preserved at [git-commit-provenance-review-2026-12-12.csv](git-commit-provenance-review-2026-12-12.csv). It records the SHA, timestamps, commit subject, Git author/committer names and emails, linked GitHub identities, signature status and commit URL.

**Interpretation limit:** this is Git metadata, not an adjudication of who conceived, wrote, reviewed or legally owns each change. The `Claude` identity is a strong indication that AI-assisted tooling may have authored/committed those changes, but the owner must confirm the tool/workflow and reconcile relevant prompts, agent sessions, human review, employer/contract restrictions and any contributor terms with counsel. Do not amend historical commits to disguise or remove the attribution. The transfer schedule must disclose AI-assisted contributions and preserve the underlying provenance.
