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
    if not events or not verify_source_event_chain(events):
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
    # event remains the latest rights decision. A client-supplied metadata claim is never enough.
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
