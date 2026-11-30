from datetime import date
import re
from hashlib import sha256
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.identity import Principal
from app.core.security import get_current_principal
from app.core.tenant import TenantContext, get_tenant_context
from app.db.audit import append_audit_event
from app.db.dependencies import active_memberships, get_tenant_db_session
from app.evidence.models import (
    EvidenceDocumentBlob,
    EvidenceSection,
    EvidenceSourceVersion,
    EvidenceSourceWorkflowEvent,
)
from app.evidence.pdf_ingestion import ingest_pdf_document
from app.evidence.repository import (
    append_source_workflow_event,
    latest_source_workflow_event,
    list_source_versions,
    list_source_workflow_events,
    verify_source_event_chain,
)
from app.evidence.schemas import (
    EvidenceDocumentManifest,
    EvidenceLibrarySearchResult,
    EvidenceReviewDecision,
    EvidenceReviewState,
    EvidenceRightsDecision,
    EvidenceRightsState,
    EvidenceSourceDraftCreate,
    EvidenceSourceVersionResponse,
    EvidenceSupersedeRequest,
    EvidenceWorkflowEventResponse,
    EvidenceWithdrawalRequest,
)
from app.evidence.storage import LocalEvidenceStorage

router = APIRouter(prefix="/api/v1/evidence", tags=["evidence"])
_EVIDENCE_MANAGER_ROLES = {
    "tenant_admin",
    "clinical_safety_reviewer",
    "source_rights_reviewer",
}
_RIGHTS_REVIEWER_ROLES = {"tenant_admin", "source_rights_reviewer"}
_CLINICAL_REVIEWER_ROLES = {"clinical_safety_reviewer"}
_EVIDENCE_READER_ROLES = _EVIDENCE_MANAGER_ROLES | {"clinician"}


def _effective_tenant_roles(
    db: Session, tenant: TenantContext, principal: Principal
) -> tuple[set[str], bool]:
    memberships = active_memberships(db, tenant, principal)
    effective_roles = {membership.role for membership in memberships} & set(principal.roles)
    tenant_level = any(
        membership.site_id is None and membership.role in effective_roles
        for membership in memberships
    )
    return effective_roles, tenant_level


def require_evidence_registry_manager(
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
) -> Principal:
    effective_roles, tenant_level = _effective_tenant_roles(db, tenant, principal)
    if not effective_roles.intersection(_EVIDENCE_MANAGER_ROLES) or not tenant_level:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="evidence.registry_manager.authorization_denied",
            resource_type="EvidenceRegistry",
            resource_id=None,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A tenant-level evidence manager role is required",
        )
    return principal


def _require_role(
    db: Session,
    tenant: TenantContext,
    principal: Principal,
    allowed: set[str],
    *,
    tenant_level_required: bool = True,
) -> None:
    roles, tenant_level = _effective_tenant_roles(db, tenant, principal)
    if not roles.intersection(allowed) or (tenant_level_required and not tenant_level):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The required tenant-level evidence review role is not assigned",
        )


def _source_or_404(db: Session, tenant_id: str, source_version_id: str) -> EvidenceSourceVersion:
    row = db.scalar(
        select(EvidenceSourceVersion).where(
            EvidenceSourceVersion.tenant_id == tenant_id,
            EvidenceSourceVersion.id == source_version_id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Evidence source version not found")
    return row


def _blob_or_none(db: Session, tenant_id: str, source_version_id: str):
    return db.scalar(
        select(EvidenceDocumentBlob).where(
            EvidenceDocumentBlob.tenant_id == tenant_id,
            EvidenceDocumentBlob.source_version_id == source_version_id,
        )
    )


def _audit_failed_write(
    db: Session,
    *,
    tenant_id: str,
    actor_sub: str,
    correlation_id: str,
    action: str,
) -> None:
    db.rollback()
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )
    append_audit_event(
        db,
        tenant_id=tenant_id,
        actor_sub=actor_sub,
        action=action,
        resource_type="EvidenceRegistry",
        resource_id=None,
        outcome="denied",
        correlation_id=correlation_id,
    )
    db.commit()


@router.get("/sources")
def list_evidence_source_versions(
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_evidence_registry_manager),
    db: Session = Depends(get_tenant_db_session),
    limit: int = Query(default=50, ge=1, le=100),
):
    rows = list_source_versions(db, tenant_id=tenant.tenant_id, limit=limit)
    items = []
    today = date.today()
    for row in rows:
        latest = latest_source_workflow_event(
            db, tenant_id=tenant.tenant_id, source_version_id=row.id
        )
        state = latest.state if latest else "draft"
        rights = latest.rights_state if latest else "unreviewed"
        freshness = "current"
        if row.effective_to is not None and row.effective_to < today:
            freshness = "expired"
        elif row.effective_from is not None and row.effective_from > today:
            freshness = "not_yet_effective"
        elif row.review_due_date < today:
            freshness = "review_overdue"
        items.append(
            {
                **EvidenceSourceVersionResponse.model_validate(row).model_dump(mode="json"),
                "workflow_state": state,
                "workflow_rights_state": rights,
                "freshness_state": freshness,
            }
        )
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="evidence.source_versions.list",
        resource_type="EvidenceRegistry",
        resource_id=None,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {"items": items}


@router.post(
    "/sources",
    response_model=EvidenceSourceVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_evidence_source_draft(
    source: EvidenceSourceDraftCreate,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_evidence_registry_manager),
    db: Session = Depends(get_tenant_db_session),
):
    from app.evidence.repository import create_draft_source_version

    try:
        row = create_draft_source_version(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            request=source,
        )
        db.commit()
        return row
    except IntegrityError as exc:
        _audit_failed_write(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            action="evidence.source_version.create_conflict",
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A source version with this identifier already exists",
        ) from exc


@router.post("/sources/{source_version_id}/rights-review", status_code=status.HTTP_201_CREATED)
def record_source_rights_decision(
    source_version_id: str,
    decision: EvidenceRightsDecision,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_evidence_registry_manager),
    db: Session = Depends(get_tenant_db_session),
):
    _require_role(db, tenant, principal, _RIGHTS_REVIEWER_ROLES)
    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    latest = latest_source_workflow_event(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    if latest and latest.state not in {"rights_rejected"}:
        raise HTTPException(
            status_code=409, detail="Rights decision already recorded or review has advanced"
        )
    if source.created_by == principal.subject:
        raise HTTPException(
            status_code=403, detail="The source author cannot review their own rights evidence"
        )

    cleared = decision.decision == "cleared"
    event = append_source_workflow_event(
        db,
        tenant_id=tenant.tenant_id,
        source_version_id=source.id,
        event_type="rights_cleared" if cleared else "rights_rejected",
        state="rights_cleared" if cleared else "rights_rejected",
        rights_state="cleared" if cleared else "not_permitted",
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        evidence_reference=decision.evidence_reference,
        approval_sha256=decision.approval_sha256,
    )
    db.commit()
    return EvidenceWorkflowEventResponse.model_validate(event)


@router.post("/sources/{source_version_id}/document", status_code=status.HTTP_201_CREATED)
async def upload_evidence_pdf(
    source_version_id: str,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_evidence_registry_manager),
    db: Session = Depends(get_tenant_db_session),
):
    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    latest = latest_source_workflow_event(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    if latest is None or latest.state != "rights_cleared" or latest.rights_state != "cleared":
        raise HTTPException(
            status_code=409, detail="A recorded rights-clearance decision is required before upload"
        )
    if _blob_or_none(db, tenant.tenant_id, source.id) is not None:
        raise HTTPException(
            status_code=409, detail="This immutable source version already has a document"
        )

    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/pdf":
        raise HTTPException(status_code=415, detail="Upload must use application/pdf")
    settings = get_settings()
    raw_length = request.headers.get("content-length")
    if raw_length:
        try:
            if int(raw_length) > settings.evidence_max_upload_bytes:
                raise HTTPException(
                    status_code=413, detail="Evidence PDF exceeds the configured size limit"
                )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid Content-Length header") from exc

    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > settings.evidence_max_upload_bytes:
            raise HTTPException(
                status_code=413, detail="Evidence PDF exceeds the configured size limit"
            )
        chunks.append(chunk)
    pdf_bytes = b"".join(chunks)
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Evidence PDF is empty")

    manifest = EvidenceDocumentManifest(
        source_id=source.source_id,
        publisher=source.publisher,
        title=source.title,
        jurisdiction=source.jurisdiction,
        language=source.language,
        version=source.version,
        publication_date=source.publication_date,
        effective_from=source.effective_from,
        effective_to=source.effective_to,
        review_due_date=source.review_due_date,
        licence=source.licence,
        rights_state=EvidenceRightsState.CLEARED,
        rights_evidence_reference=latest.evidence_reference,
        review_state=EvidenceReviewState.DRAFT,
        synthetic_fixture_only=source.synthetic_fixture_only,
    )
    try:
        document = ingest_pdf_document(
            manifest,
            pdf_bytes,
            ingested_at=date.today(),
            max_file_bytes=settings.evidence_max_upload_bytes,
            max_pages=settings.evidence_max_pages,
            max_chunk_chars=settings.evidence_max_chunk_chars,
            allow_pending_review=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    storage = LocalEvidenceStorage(settings.evidence_storage_dir)
    try:
        storage_key = storage.store_pdf(tenant.tenant_id, source.id, pdf_bytes)
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Evidence document storage failed") from exc

    blob = EvidenceDocumentBlob(
        id=str(uuid4()),
        tenant_id=tenant.tenant_id,
        source_version_id=source.id,
        storage_key=storage_key,
        media_type="application/pdf",
        content_sha256=sha256(pdf_bytes).hexdigest(),
        byte_size=len(pdf_bytes),
        page_count=len({section.page_number for section in document.sections}),
        ingested_by=principal.subject,
    )
    db.add(blob)
    for section in document.sections:
        db.add(
            EvidenceSection(
                id=str(uuid4()),
                tenant_id=tenant.tenant_id,
                source_version_id=source.id,
                page_number=section.page_number,
                section_title=section.section_title,
                section_locator=section.section_locator,
                chunk_index=section.chunk_index,
                text=section.text,
                chunk_sha256=section.chunk_sha256,
            )
        )
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="evidence.document.ingested",
        resource_type="evidence_source_version",
        resource_id=source.id,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        storage.delete_pdf(storage_key)
        _audit_failed_write(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            action="evidence.document.ingest_conflict",
        )
        raise HTTPException(
            status_code=409,
            detail="Evidence document already exists or source version is invalid",
        ) from exc
    except Exception:
        db.rollback()
        storage.delete_pdf(storage_key)
        raise

    return {
        "source_version_id": source.id,
        "document_sha256": document.document_sha256,
        "byte_size": len(pdf_bytes),
        "page_count": blob.page_count,
        "section_count": len(document.sections),
        "state": "staged_not_searchable_until_clinical_review",
    }


@router.get("/sources/{source_version_id}/document")
def download_evidence_pdf(
    source_version_id: str,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
):
    roles, _ = _effective_tenant_roles(db, tenant, principal)
    if not roles.intersection(_EVIDENCE_READER_ROLES):
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="evidence.document.download_authorization_denied",
            resource_type="evidence_source_version",
            resource_id=source_version_id,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(status_code=403, detail="Evidence document access is not permitted")

    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    events = list_source_workflow_events(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    if not events:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="evidence.document.download_history_missing",
            resource_type="evidence_source_version",
            resource_id=source.id,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(status_code=404, detail="Original evidence document not found")
    if not verify_source_event_chain(events):
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="evidence.document.download_integrity_failed",
            resource_type="evidence_source_version",
            resource_id=source.id,
            outcome="integrity_failure",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(
            status_code=503, detail="Evidence approval history failed integrity verification"
        )

    latest = events[-1]
    is_manager = bool(roles.intersection(_EVIDENCE_MANAGER_ROLES))
    # Reviewers/admins may inspect a staged original, but only while a trusted rights-clearance
    # event remains the latest rights decision. Client-supplied metadata is never enough.
    if latest.rights_state != "cleared":
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="evidence.document.download_rights_denied",
            resource_type="evidence_source_version",
            resource_id=source.id,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(status_code=404, detail="Original evidence document not found")

    if not is_manager:
        today = date.today()
        source_is_current = (
            (source.effective_from is None or source.effective_from <= today)
            and (source.effective_to is None or source.effective_to >= today)
            and source.review_due_date >= today
        )
        if latest.state != "approved" or not source_is_current:
            append_audit_event(
                db,
                tenant_id=tenant.tenant_id,
                actor_sub=principal.subject,
                action="evidence.document.download_unapproved_denied",
                resource_type="evidence_source_version",
                resource_id=source.id,
                outcome="denied",
                correlation_id=request.state.request_id,
            )
            db.commit()
            raise HTTPException(status_code=404, detail="Original evidence document not found")

    blob = _blob_or_none(db, tenant.tenant_id, source.id)
    if blob is None:
        raise HTTPException(status_code=404, detail="Original evidence document not found")
    try:
        pdf_bytes = LocalEvidenceStorage(get_settings().evidence_storage_dir).read_pdf(
            blob.storage_key
        )
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=503, detail="Original evidence document is unavailable"
        ) from exc
    if sha256(pdf_bytes).hexdigest() != blob.content_sha256:
        raise HTTPException(status_code=503, detail="Original evidence integrity check failed")
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="evidence.document.downloaded",
        resource_type="evidence_source_version",
        resource_id=source.id,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="evidence-{source.id}.pdf"'},
    )


@router.post("/sources/{source_version_id}/submit-review", status_code=status.HTTP_201_CREATED)
def submit_source_for_clinical_review(
    source_version_id: str,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_evidence_registry_manager),
    db: Session = Depends(get_tenant_db_session),
):
    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    latest = latest_source_workflow_event(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    if (
        latest is None
        or latest.state not in {"rights_cleared", "rejected"}
        or latest.rights_state != "cleared"
    ):
        raise HTTPException(status_code=409, detail="Rights must be cleared before clinical review")
    prior_events = list_source_workflow_events(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    if not verify_source_event_chain(prior_events):
        raise HTTPException(
            status_code=409, detail="Evidence source review history failed integrity verification"
        )
    rights_reviewers = {
        event.actor_sub
        for event in prior_events
        if event.event_type in {"rights_cleared", "rights_rejected"}
    }
    if principal.subject == source.created_by or principal.subject in rights_reviewers:
        raise HTTPException(
            status_code=403,
            detail="Author and rights reviewer cannot submit the source as its independent reviewer",
        )
    blob = _blob_or_none(db, tenant.tenant_id, source.id)
    section_count = db.scalar(
        select(func.count(EvidenceSection.id)).where(
            EvidenceSection.tenant_id == tenant.tenant_id,
            EvidenceSection.source_version_id == source.id,
        )
    )
    if blob is None or not section_count:
        raise HTTPException(
            status_code=409, detail="Upload and extract the original document before review"
        )
    event = append_source_workflow_event(
        db,
        tenant_id=tenant.tenant_id,
        source_version_id=source.id,
        event_type="review_submitted",
        state="in_review",
        rights_state="cleared",
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        evidence_reference="submitted-for-independent-clinical-review",
    )
    db.commit()
    return EvidenceWorkflowEventResponse.model_validate(event)


@router.post("/sources/{source_version_id}/review", status_code=status.HTTP_201_CREATED)
def record_source_clinical_review(
    source_version_id: str,
    decision: EvidenceReviewDecision,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
):
    _require_role(db, tenant, principal, _CLINICAL_REVIEWER_ROLES)
    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    events = list_source_workflow_events(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    latest = events[-1] if events else None
    if latest is None or latest.state != "in_review" or latest.rights_state != "cleared":
        raise HTTPException(status_code=409, detail="Source is not awaiting clinical review")
    rights_reviewers = {
        event.actor_sub
        for event in events
        if event.event_type in {"rights_cleared", "rights_rejected"}
    }
    submitters = {event.actor_sub for event in events if event.event_type == "review_submitted"}
    if (
        principal.subject == source.created_by
        or principal.subject in rights_reviewers
        or principal.subject in submitters
    ):
        raise HTTPException(
            status_code=403,
            detail="Clinical approval requires a reviewer independent of author, rights reviewer and submitter",
        )
    if not verify_source_event_chain(events):
        raise HTTPException(
            status_code=409, detail="Evidence source review history failed integrity verification"
        )
    if _blob_or_none(db, tenant.tenant_id, source.id) is None:
        raise HTTPException(status_code=409, detail="Original evidence document is missing")
    target_state = "approved" if decision.decision == "approved" else "rejected"
    event = append_source_workflow_event(
        db,
        tenant_id=tenant.tenant_id,
        source_version_id=source.id,
        event_type=target_state,
        state=target_state,
        rights_state="cleared",
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        evidence_reference=decision.evidence_reference,
        approval_sha256=decision.approval_sha256,
    )
    db.commit()
    return EvidenceWorkflowEventResponse.model_validate(event)


@router.post("/sources/{source_version_id}/withdraw", status_code=status.HTTP_201_CREATED)
def withdraw_evidence_source(
    source_version_id: str,
    decision: EvidenceWithdrawalRequest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
):
    _require_role(db, tenant, principal, _CLINICAL_REVIEWER_ROLES | {"tenant_admin"})
    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    latest = latest_source_workflow_event(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    if latest is None or latest.state not in {"approved", "in_review"}:
        raise HTTPException(
            status_code=409, detail="Only reviewed or in-review sources may be withdrawn"
        )
    event = append_source_workflow_event(
        db,
        tenant_id=tenant.tenant_id,
        source_version_id=source.id,
        event_type="withdrawn",
        state="withdrawn",
        rights_state=latest.rights_state,
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        evidence_reference=decision.evidence_reference,
        approval_sha256=decision.approval_sha256,
    )
    db.commit()
    return EvidenceWorkflowEventResponse.model_validate(event)


@router.post("/sources/{source_version_id}/supersede", status_code=status.HTTP_201_CREATED)
def supersede_evidence_source(
    source_version_id: str,
    decision: EvidenceSupersedeRequest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
):
    _require_role(db, tenant, principal, _CLINICAL_REVIEWER_ROLES | {"tenant_admin"})
    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    replacement = _source_or_404(db, tenant.tenant_id, decision.replacement_source_version_id)
    if replacement.source_id != source.source_id or replacement.id == source.id:
        raise HTTPException(
            status_code=422, detail="Replacement must be another version of the same source"
        )
    latest_old = latest_source_workflow_event(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    latest_new = latest_source_workflow_event(
        db, tenant_id=tenant.tenant_id, source_version_id=replacement.id
    )
    if latest_old is None or latest_old.state != "approved":
        raise HTTPException(
            status_code=409, detail="Only an approved source version can be superseded"
        )
    if latest_new is None or latest_new.state != "approved" or latest_new.rights_state != "cleared":
        raise HTTPException(
            status_code=409, detail="Replacement version must be independently approved"
        )
    event = append_source_workflow_event(
        db,
        tenant_id=tenant.tenant_id,
        source_version_id=source.id,
        event_type="superseded",
        state="superseded",
        rights_state=latest_old.rights_state,
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        evidence_reference=decision.evidence_reference,
        approval_sha256=decision.approval_sha256,
        related_source_version_id=replacement.id,
    )
    db.commit()
    return EvidenceWorkflowEventResponse.model_validate(event)


@router.get("/sources/{source_version_id}/history")
def get_evidence_source_history(
    source_version_id: str,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_evidence_registry_manager),
    db: Session = Depends(get_tenant_db_session),
):
    source = _source_or_404(db, tenant.tenant_id, source_version_id)
    events = list_source_workflow_events(
        db, tenant_id=tenant.tenant_id, source_version_id=source.id
    )
    integrity_valid = verify_source_event_chain(events)
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="evidence.source_workflow.history",
        resource_type="evidence_source_version",
        resource_id=source.id,
        outcome="success" if integrity_valid else "integrity_failure",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {
        "source_version_id": source.id,
        "integrity_valid": integrity_valid,
        "events": [
            EvidenceWorkflowEventResponse.model_validate(e).model_dump(mode="json") for e in events
        ],
    }


@router.get("/search", response_model=EvidenceLibrarySearchResult)
def search_approved_evidence(
    request: Request,
    q: str = Query(min_length=1, max_length=500),
    jurisdiction: str = Query(min_length=2, max_length=120),
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
    limit: int = Query(default=5, ge=1, le=20),
):
    roles, _ = _effective_tenant_roles(db, tenant, principal)
    if not roles.intersection(_EVIDENCE_READER_ROLES):
        raise HTTPException(
            status_code=403, detail="Evidence search is not permitted for this role"
        )
    as_of = date.today()
    terms = set(re.findall(r"[a-z0-9]+", q.casefold()))
    if not terms:
        return EvidenceLibrarySearchResult(
            status="not_found",
            reason_codes=("query_has_no_searchable_terms",),
            jurisdiction=jurisdiction,
            as_of=as_of,
        )

    latest_sequence = (
        select(func.max(EvidenceSourceWorkflowEvent.sequence_no))
        .where(
            EvidenceSourceWorkflowEvent.tenant_id == tenant.tenant_id,
            EvidenceSourceWorkflowEvent.source_version_id == EvidenceSourceVersion.id,
        )
        .correlate(EvidenceSourceVersion)
        .scalar_subquery()
    )
    base = (
        select(EvidenceSection, EvidenceSourceVersion, EvidenceDocumentBlob)
        .join(
            EvidenceSourceVersion,
            (EvidenceSection.tenant_id == EvidenceSourceVersion.tenant_id)
            & (EvidenceSection.source_version_id == EvidenceSourceVersion.id),
        )
        .join(
            EvidenceDocumentBlob,
            (EvidenceDocumentBlob.tenant_id == EvidenceSourceVersion.tenant_id)
            & (EvidenceDocumentBlob.source_version_id == EvidenceSourceVersion.id),
        )
        .join(
            EvidenceSourceWorkflowEvent,
            (EvidenceSourceWorkflowEvent.tenant_id == EvidenceSourceVersion.tenant_id)
            & (EvidenceSourceWorkflowEvent.source_version_id == EvidenceSourceVersion.id)
            & (EvidenceSourceWorkflowEvent.sequence_no == latest_sequence),
        )
        .where(
            EvidenceSection.tenant_id == tenant.tenant_id,
            EvidenceSourceVersion.jurisdiction == jurisdiction,
            EvidenceSourceWorkflowEvent.state == "approved",
            EvidenceSourceWorkflowEvent.rights_state == "cleared",
            or_(
                EvidenceSourceVersion.effective_from.is_(None),
                EvidenceSourceVersion.effective_from <= as_of,
            ),
            or_(
                EvidenceSourceVersion.effective_to.is_(None),
                EvidenceSourceVersion.effective_to >= as_of,
            ),
            EvidenceSourceVersion.review_due_date >= as_of,
        )
    )

    citations = []
    if db.get_bind().dialect.name == "postgresql":
        vector = func.to_tsvector("simple", EvidenceSection.text)
        tsquery = func.plainto_tsquery("simple", q)
        rows = db.execute(
            base.where(vector.op("@@")(tsquery))
            .order_by(
                func.ts_rank(vector, tsquery).desc(),
                EvidenceSection.page_number.asc(),
                EvidenceSection.section_locator.asc(),
                EvidenceSection.chunk_index.asc(),
            )
            .limit(limit)
        ).all()
        for section, source, blob in rows:
            citations.append((section, source, blob, len(terms)))
    else:
        rows = db.execute(
            base.order_by(
                EvidenceSection.page_number.asc(),
                EvidenceSection.section_locator.asc(),
                EvidenceSection.chunk_index.asc(),
            ).limit(5000)
        ).all()
        matching = []
        for section, source, blob in rows:
            text_terms = set(re.findall(r"[a-z0-9]+", section.text.casefold()))
            matched = terms.intersection(text_terms)
            if terms.issubset(text_terms):
                matching.append(
                    (
                        len(matched),
                        section.page_number,
                        section.section_locator,
                        section.chunk_index,
                        section,
                        source,
                        blob,
                    )
                )
        matching.sort(key=lambda item: (-item[0], item[1], item[2], item[3]))
        citations = [(item[4], item[5], item[6], item[0]) for item in matching[:limit]]

    # Approval state is not enough: validate the complete immutable event chain
    # before allowing any source version to contribute a citation.
    checked_source_ids: set[str] = set()
    integrity_failed_source_ids: set[str] = set()
    for section, source, blob in rows:
        if source.id not in checked_source_ids:
            source_events = list_source_workflow_events(
                db, tenant_id=tenant.tenant_id, source_version_id=source.id
            )
            if not verify_source_event_chain(source_events):
                integrity_failed_source_ids.add(source.id)
            checked_source_ids.add(source.id)
    # Rebuild output list separately so no mutable global state is used.
    evidence_citations = []
    from app.evidence.schemas import EvidenceCitation

    for section, source, blob, _score in citations:
        if source.id in integrity_failed_source_ids:
            continue
        evidence_citations.append(
            EvidenceCitation(
                source_id=source.source_id,
                source_version_id=source.id,
                title=source.title,
                version=source.version,
                jurisdiction=source.jurisdiction,
                document_sha256=blob.content_sha256,
                page_number=section.page_number,
                section_title=section.section_title,
                section_locator=section.section_locator,
                chunk_index=section.chunk_index,
                chunk_sha256=section.chunk_sha256,
                snippet=section.text,
                matched_terms=tuple(sorted(terms)),
                publisher=source.publisher,
                licence=source.licence,
                effective_from=source.effective_from,
                effective_to=source.effective_to,
                review_due_date=source.review_due_date,
            )
        )
    integrity_failed = bool(integrity_failed_source_ids)
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="evidence.search",
        resource_type="EvidenceLibrary",
        resource_id=None,
        outcome=(
            "integrity_failure"
            if integrity_failed
            else ("success" if evidence_citations else "not_found")
        ),
        correlation_id=request.state.request_id if request is not None else "evidence-search",
    )
    db.commit()
    reason_codes = []
    if integrity_failed:
        reason_codes.append("source_workflow_history_integrity_failed")
    if not evidence_citations and not integrity_failed:
        reason_codes.append("no_approved_evidence_match")
    return EvidenceLibrarySearchResult(
        status="available" if evidence_citations else "not_found",
        reason_codes=tuple(reason_codes),
        jurisdiction=jurisdiction,
        as_of=as_of,
        citations=tuple(evidence_citations),
    )
