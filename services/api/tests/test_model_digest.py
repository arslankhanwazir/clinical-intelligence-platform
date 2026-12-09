"""M12 E4: the model digest is read from Ollama for the exact tag, and recorded as None when unreadable."""

import asyncio
from datetime import date, timedelta
from uuid import uuid4

import httpx
from sqlalchemy import select

from app.ai_gateway.models import DecisionRun
from app.ai_gateway.orchestration import SyntheticRuleResolution
from app.ai_gateway.providers import OllamaChatProvider, ProviderCompletion
from app.ai_gateway.schemas import (
    DraftClaim,
    EvidenceSupport,
    M6RuleEvaluationTrace,
    ModelDraftOutput,
    RuleSourceLineage,
)
from app.ai_gateway.verifier import evidence_citation_id
from app.core.config import Settings, get_settings
from app.core.security import get_current_principal
from app.evidence.schemas import EvidenceCitation, EvidenceLibrarySearchResult
from app.main import app
from conftest import principal_for, tenant_scoped_session


def _provider_with(handler):
    provider = OllamaChatProvider(
        base_url="http://127.0.0.1:11434", model="llama3.2:1b", timeout_seconds=5
    )
    provider._client = lambda: httpx.AsyncClient(
        base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler), trust_env=False
    )
    return provider


def _tags(models):
    return lambda request: httpx.Response(200, json={"models": models})


def test_digest_is_read_for_the_exact_model_tag():
    provider = _provider_with(
        _tags(
            [
                {"name": "llama3.2:3b", "digest": "sha256:bbb"},
                {"name": "llama3.2:1b", "digest": "sha256:aaa"},
            ]
        )
    )
    assert asyncio.run(provider.model_digest("llama3.2:1b")) == "sha256:aaa"


def test_digest_is_none_when_the_tag_is_missing_or_has_no_digest():
    provider = _provider_with(_tags([{"name": "llama3.2:3b"}]))
    assert asyncio.run(provider.model_digest("llama3.2:1b")) is None
    assert asyncio.run(provider.model_digest("llama3.2:3b")) is None


def test_digest_is_none_when_ollama_is_unreachable():
    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    provider = _provider_with(refuse)
    assert asyncio.run(provider.model_digest("llama3.2:1b")) is None


def test_decision_run_has_a_nullable_model_digest_column():
    column = DecisionRun.__table__.c.model_digest
    assert column.nullable is True


def _run_draft_and_read_decision_run(
    client,
    tenant_id: str,
    monkeypatch,
    *,
    completion_content: str,
    digest: str,
) -> tuple[dict, DecisionRun]:
    from app.api.routes import ai as ai_route

    today = date.today()
    source_version_id = str(uuid4())
    doc_sha = "a" * 64
    citation = EvidenceCitation(
        source_id="synthetic.m7.digest-test",
        source_version_id=source_version_id,
        title="Synthetic Schedule Note",
        version="1.0",
        jurisdiction="ZZ",
        document_sha256=doc_sha,
        page_number=1,
        section_title="Schedule",
        section_locator="p1#schedule",
        chunk_index=1,
        chunk_sha256="b" * 64,
        snippet="Synthetic quarterly schedule lists quarterly visits in sample entries.",
        matched_terms=("synthetic", "quarterly", "schedule"),
        publisher="NORTHSTAR synthetic fixture",
        licence="Test-only synthetic fixture",
        effective_from=today,
        effective_to=today + timedelta(days=30),
        review_due_date=today + timedelta(days=30),
    )
    resolution = SyntheticRuleResolution(
        trace=M6RuleEvaluationTrace(
            status="applicable",
            pack_id="synthetic.nonclinical-workflow-demo",
            pack_version="1.0.0",
            pack_sha256="c" * 64,
            rule_id="synthetic.category-route",
            result_code="synthetic_ok",
            input_snapshot_sha256="d" * 64,
            approval_event_id=str(uuid4()),
            approval_event_sha256="e" * 64,
            evidence_sources=(
                RuleSourceLineage(
                    source_id=citation.source_id,
                    source_version_id=source_version_id,
                    document_sha256=doc_sha,
                    title=citation.title,
                    version=citation.version,
                    jurisdiction=citation.jurisdiction,
                    locator="fixture://digest-test",
                ),
            ),
            reason_codes=("applicability_passed_no_exclusion_matched",),
        ),
        patient_context_snapshot_sha256="f" * 64,
        eligible_for_draft=True,
        source_version_ids=(source_version_id,),
    )
    search_result = EvidenceLibrarySearchResult(
        status="available",
        jurisdiction="ZZ",
        as_of=today,
        citations=(citation,),
    )

    class FakeProvider:
        async def generate(self, **_kwargs):
            return ProviderCompletion(
                content=completion_content,
                model="synthetic-test:1b",
                elapsed_ms=4,
            )

        async def model_digest(self, model: str) -> str | None:
            return digest if model == "synthetic-test:1b" else None

    settings = Settings(
        _env_file=None,
        app_env="test",
        ai_gateway_enabled=True,
        ollama_model="synthetic-test:1b",
    )
    original_settings = app.dependency_overrides.get(get_settings)
    original_principal = app.dependency_overrides.get(get_current_principal)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_current_principal] = lambda: principal_for(tenant_id)
    monkeypatch.setattr(
        ai_route, "resolve_server_owned_synthetic_rule", lambda *a, **kw: resolution
    )
    monkeypatch.setattr(ai_route, "search_approved_evidence", lambda *a, **kw: search_result)
    monkeypatch.setattr(ai_route, "get_provider", lambda _s: FakeProvider())

    try:
        response = client.post(
            "/api/v1/ai/drafts",
            headers={"X-Tenant-ID": tenant_id},
            json={"case_id": "SYNTH-CASE-001"},
        )
    finally:
        if original_settings is None:
            app.dependency_overrides.pop(get_settings, None)
        else:
            app.dependency_overrides[get_settings] = original_settings
        if original_principal is None:
            app.dependency_overrides.pop(get_current_principal, None)
        else:
            app.dependency_overrides[get_current_principal] = original_principal

    assert response.status_code == 200, response.text
    payload = response.json()
    db = tenant_scoped_session(tenant_id)
    try:
        run = db.scalars(
            select(DecisionRun).where(
                DecisionRun.tenant_id == tenant_id,
                DecisionRun.id == payload["decision_run_id"],
            )
        ).one()
        return payload, run
    finally:
        db.close()


def test_digest_is_stored_on_model_output_invalid_run(client, tenant_id, monkeypatch):
    digest = "sha256:" + "1" * 64
    payload, run = _run_draft_and_read_decision_run(
        client,
        tenant_id,
        monkeypatch,
        completion_content="not valid json",
        digest=digest,
    )
    assert payload["status"] == "abstained"
    assert payload["reason_codes"] == ["model_output_invalid"]
    assert run.verification_status == "rejected"
    assert run.model_digest == digest


def test_digest_is_stored_on_verifier_rejected_output_run(client, tenant_id, monkeypatch):
    digest = "sha256:" + "2" * 64
    # Schema-valid output whose citation_id does not match any retrieved citation -> verifier rejects.
    invalid_citation_output = ModelDraftOutput(
        decision="draft",
        claims=(
            DraftClaim(
                text="Synthetic quarterly schedule lists quarterly visits.",
                evidence_support=(
                    EvidenceSupport(
                        citation_id="ev_" + "9" * 64,
                        exact_quote="Synthetic quarterly schedule lists quarterly visits",
                    ),
                ),
            ),
        ),
    )
    assert evidence_citation_id  # keep verifier helper exercised as contract anchor
    payload, run = _run_draft_and_read_decision_run(
        client,
        tenant_id,
        monkeypatch,
        completion_content=invalid_citation_output.model_dump_json(),
        digest=digest,
    )
    assert payload["status"] == "abstained"
    assert payload["reason_codes"] == ["verifier_rejected_output"]
    assert run.verification_status == "rejected"
    assert run.model_digest == digest
