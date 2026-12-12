# Counsel brief: licence, title and transfer questions (DRAFT, for counsel review)

**Purpose.** A specific list of questions for Pakistani counsel before any buyer receives source access or a transaction document. This brief does not give legal advice and does not establish title. It records what engineering has verified and what counsel must decide.

## 1. Repository facts and evidence scope (latest main observed: `9ca84e1`)
- Root `LICENSE`: proprietary, all rights reserved, copyright stated as Arslan Khan. This is the repository's assertion, not proof of title.
- Commit authorship: the earlier provenance export reviewed at main `5ff32fe` recorded 59 commits attributed to Arslan Khan under a personal address, about 590 to the owner's GitHub no-reply address, and 58 to `Claude <claude@example.com>`. Re-run the attribution export against the final release SHA before counsel signs off. Git metadata is not a legal record of who created the code.
- Direct Python dependencies: 15 unique pins in `services/api/requirements*.txt`. Registry metadata reports licences including MIT, BSD-3-Clause, Apache-2.0, MPL-2.0 (Hypothesis) and LGPL-3.0-only for `psycopg` and `psycopg-binary`.
- The committed inventory is not, by itself, a complete transfer-ready licence clearance. The lockfile and CI-generated Python transitive licence report must be reviewed together with actual distributable files, notices, wheels, bundled assets and the final release package; attach the exact reports from the release SHA.
- Direct npm dependencies: 21 (10 runtime and 11 development/test). Direct licence declarations include MIT, Apache-2.0 and ISC; `@axe-core/playwright` is declared MPL-2.0. Apache-2.0 (including `oidc-client-ts`) is a permissive licence, not a copyleft exception. The transitive npm lockfile also contains MPL, LGPL, CC-BY and composite licence expressions; see the full inventory and obtain counsel's distribution-aware review.

## 2. Questions for counsel
1. **Title.** Is the owner able to assign the complete software and IP to a buyer? What employment, contractor, invention-assignment, prior-work or NDA obligations must be checked first?
2. **AI-assisted contributions.** How should the 58 commits attributed to an AI tool be classified for title and warranty purposes?
3. **LGPL-3.0 (`psycopg`).** Does distributing the software with `psycopg` as a dependency require any notice, source offer, or linking condition? Does the buyer's use change the answer?
4. **MPL-2.0 (test-only `@axe-core/playwright`, `hypothesis`).** Does any file-level copyleft obligation apply if these are not redistributed?
5. **Third-party action licence.** The secret-scanning action used in CI has licence terms that depend on account type. Which terms apply to the owner's account, and do they transfer?
6. **Trademarks and domains.** The product name SYNTELIO has not been cleared. Which domains or accounts are included in the asset schedule?
7. **Transaction structure.** Asset purchase or share purchase? Which document set (NDA, LOI, asset schedule, IP assignment, escrow) is required, and what tax treatment applies to cross-border payment?
8. **Regulatory language.** Does any public description of the software need review to avoid unintended medical-device or clinical-claim characterisation?

## 3. Items counsel should not be asked to decide
- The commercial price and payment terms (owner decision).
- Whether any clinical use is authorised (not applicable; not authorised).

## 4. Documents to send with this brief
- Root `LICENSE`, `docs/project/ownership-and-contributions.md`, `docs/security/software-license-and-provenance-inventory.md`, the commit-authorship export, `docs/acquisition/buyer-package/03-proposed-asset-schedule.md`, and `docs/acquisition/buyer-package/06-nonbinding-transaction-outline.md`.

**Status:** not reviewed by counsel. No legal conclusion is recorded in this repository.
