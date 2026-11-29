from datetime import date
import hashlib
import json

from app.synthesis.prompt import PROMPT_VERSION
from app.synthesis.schemas import (
    FactQuality,
    ModelSelection,
    QuestionCode,
    RenderedEvidence,
    RenderedFact,
    SynthesisContext,
    SynthesisDraftResult,
    SynthesisEvidence,
)

VERIFIER_VERSION = "m8-deterministic-extractive-verifier/1.0.0"

_QUESTION_TEXT = {
    QuestionCode.CONFIRM_SYNTHETIC_CONTEXT: "Confirm this synthetic context before accepting the draft.",
    QuestionCode.REVIEW_MISSING_INFORMATION: "Review the missing information before proceeding.",
    QuestionCode.REVIEW_EVIDENCE_APPLICABILITY: "Confirm that the cited source applies to this context.",
}


def canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_json(value: object) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def context_blockers(context: SynthesisContext) -> tuple[str, ...]:
    reasons: list[str] = []
    if context.data_classification != "synthetic" or context.jurisdiction != "ZZ":
        reasons.append("non_synthetic_context_not_supported")
    if context.missing_information_codes:
        reasons.append("required_information_missing")
    if context.conflict_codes:
        reasons.append("conflicting_information_present")

    required_facts = [fact for fact in context.facts if fact.required_for_draft]
    fact_values_by_label: dict[str, set[str]] = {}
    for fact in context.facts:
        normalized_label = " ".join(fact.label.casefold().split())
        fact_values_by_label.setdefault(normalized_label, set()).add(
            json.dumps(fact.value, sort_keys=True, ensure_ascii=False)
        )
    if any(len(values) > 1 for values in fact_values_by_label.values()):
        reasons.append("duplicate_fact_label_conflict")
    if not required_facts:
        reasons.append("required_fact_set_empty")
    for fact in required_facts:
        if fact.quality == FactQuality.MISSING:
            reasons.append("required_fact_missing")
        elif fact.quality == FactQuality.STALE:
            reasons.append("required_fact_stale")
        elif fact.quality == FactQuality.CONFLICTING:
            reasons.append("required_fact_conflicting")
        elif fact.quality == FactQuality.INVALID:
            reasons.append("required_fact_invalid")

    if not context.rule_results:
        reasons.append("deterministic_rule_result_missing")
    for result in context.rule_results:
        if result.status != "applicable":
            reasons.append("deterministic_rule_gate_not_applicable")

    if not context.evidence:
        reasons.append("approved_evidence_not_found")
    for evidence in context.evidence:
        reasons.extend(
            _evidence_blockers(evidence, jurisdiction=context.jurisdiction, as_of=context.as_of)
        )

    return tuple(dict.fromkeys(reasons))


def _evidence_blockers(
    evidence: SynthesisEvidence,
    *,
    jurisdiction: str,
    as_of: date,
) -> tuple[str, ...]:
    reasons: list[str] = []
    chunk_hash = hashlib.sha256(evidence.snippet.encode("utf-8")).hexdigest()
    if chunk_hash != evidence.chunk_sha256:
        reasons.append("evidence_chunk_hash_mismatch")
    evidence_identity = "|".join(
        (
            evidence.source_id,
            evidence.version,
            str(evidence.page_number),
            evidence.section_locator,
            evidence.chunk_sha256,
        )
    )
    reference_hash = hashlib.sha256(evidence_identity.encode("utf-8")).hexdigest()
    if reference_hash != evidence.evidence_ref_id:
        reasons.append("evidence_reference_hash_mismatch")
    if evidence.rights_state != "cleared":
        reasons.append("source_rights_not_cleared")
    if evidence.review_state != "approved":
        reasons.append("source_not_approved")
    if evidence.jurisdiction != jurisdiction:
        reasons.append("source_jurisdiction_mismatch")
    if evidence.effective_from is not None and as_of < evidence.effective_from:
        reasons.append("source_not_yet_effective")
    if evidence.effective_to is not None and as_of > evidence.effective_to:
        reasons.append("source_expired")
    if as_of > evidence.review_due_date:
        reasons.append("source_review_overdue")
    return tuple(reasons)


def _selection_blockers(
    context: SynthesisContext,
    selection: ModelSelection,
) -> tuple[str, ...]:
    reasons: list[str] = []
    facts = {fact.fact_id: fact for fact in context.facts}
    evidence_items = {item.evidence_ref_id: item for item in context.evidence}

    if not selection.selected_fact_ids:
        reasons.append("model_selected_no_facts")
    selected_fact_ids = set(selection.selected_fact_ids)
    required_fact_ids = {fact.fact_id for fact in context.facts if fact.required_for_draft}
    if not required_fact_ids.issubset(selected_fact_ids):
        reasons.append("required_fact_not_selected")
    if not selection.selected_evidence:
        reasons.append("model_selected_no_evidence")

    for fact_id in selection.selected_fact_ids:
        fact = facts.get(fact_id)
        if fact is None:
            reasons.append("unknown_fact_reference")
        elif fact.quality != FactQuality.VALID:
            reasons.append("selected_fact_not_valid")

    for chosen in selection.selected_evidence:
        evidence = evidence_items.get(chosen.evidence_ref_id)
        if evidence is None:
            reasons.append("unknown_evidence_reference")
            continue
        if chosen.exact_quote not in evidence.snippet:
            reasons.append("evidence_quote_not_exact")
        if evidence.jurisdiction != context.jurisdiction:
            reasons.append("source_jurisdiction_mismatch")
        reasons.extend(
            _evidence_blockers(
                evidence,
                jurisdiction=context.jurisdiction,
                as_of=context.as_of,
            )
        )

    return tuple(dict.fromkeys(reasons))


def _render_facts(context: SynthesisContext, selection: ModelSelection) -> tuple[RenderedFact, ...]:
    facts = {fact.fact_id: fact for fact in context.facts}
    return tuple(
        RenderedFact(fact_id=fact_id, statement=facts[fact_id].display_value())
        for fact_id in selection.selected_fact_ids
    )


def _render_evidence(
    context: SynthesisContext,
    selection: ModelSelection,
) -> tuple[RenderedEvidence, ...]:
    evidence_items = {item.evidence_ref_id: item for item in context.evidence}
    rendered: list[RenderedEvidence] = []
    for chosen in selection.selected_evidence:
        item = evidence_items[chosen.evidence_ref_id]
        rendered.append(
            RenderedEvidence(
                evidence_ref_id=item.evidence_ref_id,
                exact_quote=chosen.exact_quote,
                source_id=item.source_id,
                title=item.title,
                version=item.version,
                jurisdiction=item.jurisdiction,
                page_number=item.page_number,
                section_title=item.section_title,
                section_locator=item.section_locator,
                document_sha256=item.document_sha256,
                chunk_sha256=item.chunk_sha256,
                publisher=item.publisher,
                licence=item.licence,
                effective_from=item.effective_from,
                effective_to=item.effective_to,
                review_due_date=item.review_due_date,
            )
        )
    return tuple(rendered)


def _summary_text(
    facts: tuple[RenderedFact, ...],
    evidence: tuple[RenderedEvidence, ...],
    context: SynthesisContext,
) -> str:
    lines = [
        "Draft - clinician review required.",
        "Synthetic extract only. No clinical assessment, treatment instruction or autonomous action is generated.",
        "",
        "Recorded facts:",
    ]
    lines.extend(f"- {fact.statement} [{fact.fact_id}]" for fact in facts)
    lines.extend(["", "Exact evidence excerpts:"])
    for item in evidence:
        lines.append(
            f'- "{item.exact_quote}" — {item.title}, version {item.version}, '
            f"page {item.page_number}, {item.section_locator} "
            f"(publisher {item.publisher}; source {item.source_id}; evidence ref {item.evidence_ref_id})."
        )

    lines.extend(["", "Deterministic rule results:"])
    lines.extend(
        f"- {rule.rule_id}: {rule.status} "
        f"(pack {rule.pack_id} {rule.pack_version}; {rule.pack_sha256})."
        for rule in context.rule_results
    )
    lines.extend(["", "Conflicts:"])
    if context.conflict_codes:
        lines.extend(f"- {code}" for code in context.conflict_codes)
    else:
        lines.append("- None recorded in this synthetic test case.")
    lines.extend(["", "Missing information:"])
    if context.missing_information_codes:
        lines.extend(f"- {code}" for code in context.missing_information_codes)
    else:
        lines.append("- None recorded in this synthetic test case.")
    return "\n".join(lines)


def abstain_result(
    context: SynthesisContext,
    *,
    reason_codes: tuple[str, ...],
    model_name: str | None = None,
    input_context_sha256: str | None = None,
    model_output_sha256: str | None = None,
) -> SynthesisDraftResult:
    input_hash = input_context_sha256 or sha256_json(context.model_dump(mode="json"))
    result = SynthesisDraftResult(
        status="abstain",
        reason_codes=tuple(dict.fromkeys(reason_codes)),
        case_id=context.case_id,
        data_classification="synthetic",
        summary_text=None,
        facts=(),
        evidence=(),
        missing_information_codes=context.missing_information_codes,
        conflict_codes=context.conflict_codes,
        rule_results=context.rule_results,
        clinician_questions=(),
        model_name=model_name,
        prompt_version=PROMPT_VERSION,
        input_context_sha256=input_hash,
        model_output_sha256=model_output_sha256,
        verifier_version=VERIFIER_VERSION,
        draft_sha256=None,
    )
    digest = sha256_json(result.model_dump(mode="json", exclude={"draft_sha256"}))
    return result.model_copy(update={"draft_sha256": digest})


def verify_and_render(
    context: SynthesisContext,
    selection: ModelSelection,
    *,
    model_name: str,
    input_context_sha256: str,
    model_output_sha256: str,
) -> SynthesisDraftResult:
    """Accept only exact references and source excerpts; never accept model-authored prose."""
    blockers = context_blockers(context) + _selection_blockers(context, selection)
    if blockers:
        return abstain_result(
            context,
            reason_codes=tuple(dict.fromkeys(blockers)),
            model_name=model_name,
            input_context_sha256=input_context_sha256,
            model_output_sha256=model_output_sha256,
        )

    facts = _render_facts(context, selection)
    evidence = _render_evidence(context, selection)
    summary = _summary_text(facts, evidence, context)
    questions = tuple(_QUESTION_TEXT[code] for code in selection.question_codes)
    result = SynthesisDraftResult(
        status="draft_clinician_review_required",
        reason_codes=(),
        case_id=context.case_id,
        data_classification="synthetic",
        summary_text=summary,
        facts=facts,
        evidence=evidence,
        missing_information_codes=context.missing_information_codes,
        conflict_codes=context.conflict_codes,
        rule_results=context.rule_results,
        clinician_questions=questions,
        model_name=model_name,
        prompt_version=PROMPT_VERSION,
        input_context_sha256=input_context_sha256,
        model_output_sha256=model_output_sha256,
        verifier_version=VERIFIER_VERSION,
        draft_sha256=None,
    )
    digest = sha256_json(result.model_dump(mode="json", exclude={"draft_sha256"}))
    return result.model_copy(update={"draft_sha256": digest})
