"""M12 item 16/20 step: persisted clinician review of one AI draft decision run."""

from datetime import datetime
from typing import Literal
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKeyConstraint, String, Text, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.ai_gateway.models import DecisionRun
from app.db.base import Base
from app.evidence.models import utc_now

ReviewDecision = Literal["accepted", "rejected", "edited"]


class DraftReview(Base):
    """Append-only clinician decision on one draft run. At most one per run and tenant."""

    __tablename__ = "ai_draft_reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "run_id"],
            ["decision_runs.tenant_id", "decision_runs.id"],
            ondelete="RESTRICT",
            name="fk_ai_draft_reviews_tenant_run",
        ),
        UniqueConstraint("tenant_id", "run_id", name="uq_ai_draft_reviews_tenant_run"),
        UniqueConstraint("tenant_id", "id", name="uq_ai_draft_reviews_tenant_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    run_id: Mapped[str] = mapped_column(String(36), nullable=False)
    reviewer_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    request_id: Mapped[str] = mapped_column(String(80), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    reviewed_draft_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    edited_text_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class ReviewError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def record_draft_review(
    db: Session,
    *,
    tenant_id: str,
    reviewer_sub: str,
    request_id: str,
    run_id: str,
    decision: ReviewDecision,
    rationale: str,
    edited_text_sha256: str | None,
) -> DraftReview:
    run = db.scalars(
        select(DecisionRun).where(DecisionRun.tenant_id == tenant_id, DecisionRun.id == run_id)
    ).one_or_none()
    if run is None:
        raise ReviewError(404, "Decision run not found")
    if run.outcome != "draft":
        raise ReviewError(409, "Only a generated draft can be reviewed; this run abstained")
    if decision == "edited" and not edited_text_sha256:
        raise ReviewError(422, "An edited decision requires the SHA-256 of the edited text")
    if decision != "edited" and edited_text_sha256:
        raise ReviewError(422, "edited_text_sha256 is only allowed for an edited decision")
    existing = db.scalars(
        select(DraftReview.id).where(
            DraftReview.tenant_id == tenant_id, DraftReview.run_id == run_id
        )
    ).one_or_none()
    if existing is not None:
        raise ReviewError(409, "This draft already has a recorded clinician review")
    review = DraftReview(
        id=str(uuid4()),
        tenant_id=tenant_id,
        run_id=run_id,
        reviewer_sub=reviewer_sub,
        request_id=request_id,
        decision=decision,
        rationale=rationale,
        reviewed_draft_sha256=run.draft_sha256,
        edited_text_sha256=edited_text_sha256,
        created_at=utc_now(),
    )
    db.add(review)
    db.flush()
    return review


def finalisation_blocker(db: Session, *, tenant_id: str, run_id: str) -> str | None:
    """Return why a draft cannot be finalised yet, or None when a clinician has accepted or edited it.

    No finalisation endpoint exists yet; this gate is what it must call.
    """
    review = db.scalars(
        select(DraftReview).where(DraftReview.tenant_id == tenant_id, DraftReview.run_id == run_id)
    ).one_or_none()
    if review is None:
        return "clinician_review_required"
    if review.decision == "rejected":
        return "draft_rejected_by_clinician"
    return None
