# ADR-0007: Canonical frontend line

Status: ACCEPTED (owner to accept or reject by changing this line to ACCEPTED or REJECTED)
Date: 8 Dec 2026
Roadmap step: S1 (called "ADR-0001" in the SYNTELIO roadmap; renumbered because
ADR-0001 to ADR-0006 already exist in `docs/decisions/`)

## Context

Two frontend lines exist:

- `feature/syntelio-frontend-finish` (head `2f36618`): base of draft PR #23.
- `feature/syntelio-v2-command-center`: the redesigned, animated line. It carries the
  SYNTELIO pearl/lavender identity, the supplied wordmark and crystal logo, the hero sphere,
  the shared motion system (route transitions, sliding nav highlight, chart draw-in, pause
  control), 3D tilt Evidence Library cards, electric-wire lineage connectors, and the
  redesigned Review Queue, Rule Packs, Integrations, Evaluation Console, Audit & Security
  and Administration routes.

The plan forbids overlapping writers on one frontend tree.

As of 8 Dec 2026 the command-center line also contains the merged backend work for S2, S3,
S4 and S4b (PR #25, merge commit `0ed1e8a`) and the S5, S8 and S9 documents (PR #26).
The owner has run the line locally and confirmed the visuals are as intended.

## Decision (ACCEPTED)

Use `feature/syntelio-v2-command-center` as the canonical frontend line.

1. Do not replace, restyle or remove any existing component, animation, logo or design token.
   New screens and states reuse the existing components and the shared motion system.
2. Record the last commits on `feature/syntelio-frontend-finish`. Port any route-level change
   that is better into the canonical line, one route at a time, by merge or cherry-pick.
   Never rebase, force-push or reset the canonical line.
3. Keep PR #23 as a draft until the port is complete, then close it with a link to the
   canonical line.
4. The tag `backup-ui-70b3be0` is the restore point for the approved visuals.
5. The owner merges. Nothing is force-pushed.

## Consequences

- One place to review routes, route by route.
- All agent tasks run on the canonical line only, from this ADR's acceptance.
- Remaining frontend work on this line (S6): axe contrast, keyboard and reduced-motion
  checks, a web CI workflow, and CI recorded on the exact final head. These are not done yet.
- This ADR records a decision about branches. It makes no clinical or safety claim.

## Reversal

If the owner prefers PR #23, reverse the port direction. Nothing is deleted before the
owner's acceptance, and `backup-ui-70b3be0` preserves the current line.
