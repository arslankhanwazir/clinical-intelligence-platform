"""M12 item 20 (finalisation gate): one append-only finalisation record per reviewed AI draft."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKeyConstraint, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.ai_gateway.models import DecisionRun
from app.ai_gateway.review import DraftReview, ReviewError, finalisation_blocker
from app.db.base import Base
from app.evidence.models import utc_now


class DraftFinalisation(Base):
    """Append-only record that a clinician-reviewed draft was finalised. One per run and tenant.

    It records the decision only. It does not write to any chart or EHR.
    """

    __tablename__ = "ai_draft_finalisations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "run_id"],
            ["decision_runs.tenant_id", "decision_runs.id"],
            ondelete="RESTRICT",
            name="fk_ai_draft_finalisations_tenant_run",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "review_id"],
            ["ai_draft_reviews.tenant_id", "ai_draft_reviews.id"],
            ondelete="RESTRICT",
            name="fk_ai_draft_finalisations_tenant_review",
        ),
        UniqueConstraint("tenant_id", "run_id", name="uq_ai_draft_finalisations_tenant_run"),
        UniqueConstraint("tenant_id", "id", name="uq_ai_draft_finalisations_tenant_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    run_id: Mapped[str] = mapped_column(String(36), nullable=False)
    review_id: Mapped[str] = mapped_column(String(36), nullable=False)
    finaliser_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    request_id: Mapped[str] = mapped_column(String(80), nullable=False)
    finalised_draft_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


def finalise_draft(
    db: Session,
    *,
    tenant_id: str,
    finaliser_sub: str,
    request_id: str,
    run_id: str,
) -> DraftFinalisation:
    """Finalise a draft only if a clinician accepted or edited it. Adds the row; the caller commits."""
    run = db.scalars(
        select(DecisionRun).where(DecisionRun.tenant_id == tenant_id, DecisionRun.id == run_id)
    ).one_or_none()
    if run is None:
        raise ReviewError(404, "Decision run not found")
    if run.outcome != "draft":
        raise ReviewError(409, "Only a generated draft can be finalised; this run abstained")

    blocker = finalisation_blocker(db, tenant_id=tenant_id, run_id=run_id)
    if blocker is not None:
        raise ReviewError(409, blocker)

    review = db.scalars(
        select(DraftReview).where(DraftReview.tenant_id == tenant_id, DraftReview.run_id == run_id)
    ).one()
    if review.reviewed_draft_sha256 != run.draft_sha256:
        raise ReviewError(409, "review_does_not_match_draft")

    existing = db.scalars(
        select(DraftFinalisation.id).where(
            DraftFinalisation.tenant_id == tenant_id, DraftFinalisation.run_id == run_id
        )
    ).one_or_none()
    if existing is not None:
        raise ReviewError(409, "draft_already_finalised")

    row = DraftFinalisation(
        id=str(uuid4()),
        tenant_id=tenant_id,
        run_id=run_id,
        review_id=review.id,
        finaliser_sub=finaliser_sub,
        request_id=request_id,
        finalised_draft_sha256=run.draft_sha256,
        created_at=utc_now(),
    )
    db.add(row)
    db.flush()
    return row
