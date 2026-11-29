<!-- page: 1 -->
# Purpose
This synthetic document exists only to demonstrate a technical evidence pipeline. It contains no healthcare, patient, diagnosis, medicine, treatment or guideline content.

## Source lineage
Every indexed section retains its original document checksum, source identifier, source version, page number, section locator and chunk checksum. The citation points back to this exact synthetic source version.

## Retrieval behavior
The first demonstration uses deterministic keyword matching. A result is returned only when every query term is present in the section text and the source passes its review, rights and freshness gates.

<!-- page: 2 -->
# Review and freshness
An evidence source has a review due date. A source whose review date has passed is withheld from retrieval until its metadata is reviewed and a new approved version is recorded.

## Rights gate
A source without documented reuse permission is withheld from retrieval. The synthetic fixture is authored for this repository and is not a guideline or external publication.

## Unsupported query
When no section supports the complete query, the evidence pipeline returns not_found and does not fabricate a citation.
