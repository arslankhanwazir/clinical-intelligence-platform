# M12 patient/encounter context replay

Status: engineering implementation on feature branch; CI verification required before acceptance.

## What this increment adds

- An encounter-scoped synthetic context capture built from server-stored patient, encounter, observation, medication statement, allergy and condition records.
- Encounter-linked records are explicitly separated from patient-level records that do not carry an encounter association.
- The full snapshot is stored as an immutable, tenant-scoped database row with a canonical SHA-256 digest and schema version.
- A replay can be reopened from its stored snapshot after source records change; it is not silently reconstructed from the current chart.
- Creation, listing and read events are appended to the existing tenant audit chain.
- Current explicit patient grants are rechecked for listing and reopening. Revoked access blocks later reads.
- The new table uses forced PostgreSQL row-level security and database-level update/delete prevention.

## Deliberate boundary

This is a synthetic, non-clinical context capture only. It does not create an AI draft, interpret facts, select a clinical rule, retrieve clinical evidence, or make a care recommendation. The E8 input mapping remains NOT APPROVED and clinical draft generation remains disabled. The capture is not yet a complete AI Decision Replay; it is the immutable patient/encounter context foundation needed before an approved clinical workflow can be linked.
