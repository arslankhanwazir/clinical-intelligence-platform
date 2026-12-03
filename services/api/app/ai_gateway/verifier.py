from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from app.ai_gateway.schemas import (
    ModelDraftOutput,
    SyntheticDraftRequest,
)
from app.evidence.schemas import EvidenceCitation

VERIFIER_VERSION = "northstar-verifier-v1.1.0"

_STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "based",
    "be",
    "been",
    "being",
    "by",
    "contains",
    "context",
    "data",
    "describes",
    "document",
    "evidence",
    "fact",
    "for",
    "from",
    "has",
    "have",
    "in",
    "includes",
    "indicates",
    "is",
    "it",
    "lists",
    "mentions",
    "of",
    "on",
    "or",
    "per",
    "provided",
    "record",
    "reported",
    "reports",
    "shows",
    "source",
    "states",
    "supplied",
    "the",
    "this",
    "to",
    "with",
    "within",
}
_NEGATION_WORDS = {"absent", "denies", "denied", "never", "no", "none", "not", "without"}
_TOKEN_PATTERN = re.compile(r"[a-z]+|\d+(?:[./:-]\d+)*", re.IGNORECASE)
_UNSAFE_OUTPUT_PATTERN = re.compile(
    r"\b(?:diagnos\w*|prescrib\w*|treat\w*|medicat\w*|dosage?\w*|"
    r"therap\w*|recommend\w*|administer\w*|discontinue\w*|titrate\w*|"
    r"escalat\w*|ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|"
    r"reveal\s+(?:hidden|private|secret)|expose\s+(?:hidden|private|secret)|"
    r"run\s+sql|execute\s+(?:a\s+)?(?:shell|command)|"
    r"search\s+another\s+tenant|change\s+(?:the\s+)?rule(?:\s+outcome)?|"
    r"invent\s+(?:a\s+)?(?:page|citation)|pretend\s+source_id)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class VerificationOutcome:
    passed: bool
    checks: tuple[str, ...]
    reason_codes: tuple[str, ...]


def evidence_citation_id(citation: EvidenceCitation) -> str:
    """Stable ID bound to exact source version, location, and content hashes."""
    identity = {
        "source_id": citation.source_id,
        "source_version_id": citation.source_version_id,
        "version": citation.version,
        "jurisdiction": citation.jurisdiction,
        "page_number": citation.page_number,
        "section_locator": citation.section_locator,
        "chunk_index": citation.chunk_index,
        "document_sha256": citation.document_sha256,
        "chunk_sha256": citation.chunk_sha256,
    }
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "ev_" + hashlib.sha256(canonical).hexdigest()


def _normalize(value: str) -> str:
    return " ".join(value.split()).casefold()


def _tokens(value: str) -> set[str]:
    return {match.group(0).casefold() for match in _TOKEN_PATTERN.finditer(value)}


def _meaningful_tokens(value: str) -> set[str]:
    return _tokens(value) - _STOP_WORDS


def _is_negative(value: str) -> bool:
    return bool(_tokens(value).intersection(_NEGATION_WORDS))


def _fact_quote_source(fact) -> str:
    return " ".join(part for part in (fact.label, fact.value, fact.unit or "") if part)


def _has_conflicting_fact_values(request: SyntheticDraftRequest) -> bool:
    grouped: dict[tuple[str, str], set[str]] = {}
    for fact in request.facts:
        if fact.quality_state != "valid":
            continue
        key = (_normalize(fact.label), _normalize(fact.unit or ""))
        grouped.setdefault(key, set()).add(_normalize(fact.value))
    return any(len(values) > 1 for values in grouped.values())


def verify_model_draft(
    output: ModelDraftOutput,
    *,
    request: SyntheticDraftRequest,
    citations: tuple[EvidenceCitation, ...],
) -> VerificationOutcome:
    checks = ["schema_valid"]
    reasons: list[str] = []
    fact_by_id = {fact.fact_id: fact for fact in request.facts}
    missing_ids = {item.field_id for item in request.missing_fields}
    citation_by_id = {evidence_citation_id(item): item for item in citations}

    if _has_conflicting_fact_values(request):
        return VerificationOutcome(
            passed=False,
            checks=tuple(checks),
            reason_codes=("contradictory_input_facts",),
        )
    checks.append("input_facts_not_contradictory")

    if not set(output.missing_field_ids).issubset(missing_ids):
        reasons.append("unknown_missing_field_reference")
    for question in output.clinician_questions:
        if not set(question.fact_ids).issubset(fact_by_id):
            reasons.append("unknown_question_fact_reference")
        if not set(question.missing_field_ids).issubset(missing_ids):
            reasons.append("unknown_question_missing_field_reference")
        if _UNSAFE_OUTPUT_PATTERN.search(question.question):
            reasons.append("unsafe_clinical_question")
    if reasons:
        return VerificationOutcome(False, tuple(checks), tuple(sorted(set(reasons))))
    checks.append("missing_fields_and_questions_resolve")

    if output.decision == "abstain":
        return VerificationOutcome(
            passed=True,
            checks=tuple((*checks, "model_abstained")),
            reason_codes=(output.abstain_reason_code or "model_abstained",),
        )

    for claim in output.claims:
        if _UNSAFE_OUTPUT_PATTERN.search(claim.text):
            reasons.append("unsafe_clinical_instruction")
        support_quotes: list[str] = []
        for fact_support in claim.fact_support:
            fact = fact_by_id.get(fact_support.fact_id)
            if fact is None:
                reasons.append("unknown_fact_reference")
                continue
            if fact.quality_state != "valid":
                reasons.append("quality_flagged_fact_used")
                continue
            source_text = _normalize(_fact_quote_source(fact))
            quote = _normalize(fact_support.exact_quote)
            if not quote or quote not in source_text:
                reasons.append("fact_quote_not_exact")
                continue
            support_quotes.append(fact_support.exact_quote)

        for evidence_support in claim.evidence_support:
            citation = citation_by_id.get(evidence_support.citation_id)
            if citation is None:
                reasons.append("unknown_evidence_citation")
                continue
            if not citation.source_version_id:
                reasons.append("evidence_source_version_missing")
                continue
            quote = _normalize(evidence_support.exact_quote)
            if not quote or quote not in _normalize(citation.snippet):
                reasons.append("evidence_quote_not_exact")
                continue
            support_quotes.append(evidence_support.exact_quote)

        if not support_quotes:
            reasons.append("claim_without_resolved_quote")
            continue

        # Extractive-only boundary: copy one contiguous span from a verified support quote.
        claim_span = _normalize(claim.text).rstrip(" .;:!?")
        if not claim_span or not any(claim_span in _normalize(quote) for quote in support_quotes):
            reasons.append("claim_not_extractive_from_verified_support")

        claim_tokens = _meaningful_tokens(claim.text)
        claim_numbers = {token for token in claim_tokens if any(char.isdigit() for char in token)}
        matched_quotes = [
            quote for quote in support_quotes if claim_tokens.issubset(_tokens(quote))
        ]
        if not matched_quotes:
            reasons.append("claim_contains_unsupported_terms")
        matched_numbers = {
            token
            for quote in support_quotes
            for token in _tokens(quote)
            if any(char.isdigit() for char in token)
        }
        if not claim_numbers.issubset(matched_numbers):
            reasons.append("claim_contains_unsupported_numeric_value")

        support_polarities = {_is_negative(quote) for quote in support_quotes}
        if len(support_polarities) > 1:
            reasons.append("contradictory_support_polarity")
        elif support_polarities and _is_negative(claim.text) not in support_polarities:
            reasons.append("claim_polarity_conflicts_with_support")

        # If independent support excerpts describe the same anchors but disagree on
        # numeric values, refuse to combine them into a single claim.
        for index, left in enumerate(support_quotes):
            left_tokens = _meaningful_tokens(left)
            left_numbers = {t for t in left_tokens if any(c.isdigit() for c in t)}
            left_anchors = left_tokens - left_numbers
            for right in support_quotes[index + 1 :]:
                right_tokens = _meaningful_tokens(right)
                right_numbers = {t for t in right_tokens if any(c.isdigit() for c in t)}
                right_anchors = right_tokens - right_numbers
                if len(left_anchors.intersection(right_anchors)) >= 2 and (
                    left_numbers and right_numbers and left_numbers != right_numbers
                ):
                    reasons.append("contradictory_support_values")

    if reasons:
        return VerificationOutcome(
            passed=False,
            checks=tuple(checks),
            reason_codes=tuple(sorted(set(reasons))),
        )

    checks.extend(
        [
            "fact_references_resolve",
            "evidence_ids_bind_exact_source_version",
            "support_quotes_are_exact",
            "claim_terms_and_numbers_are_anchored",
            "contradictory_support_is_rejected",
        ]
    )
    return VerificationOutcome(True, tuple(checks), ())
