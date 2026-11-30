from datetime import date, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EvidenceReviewState(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    EXPIRED = "expired"
    WITHDRAWN = "withdrawn"


class EvidenceRightsState(StrEnum):
    UNREVIEWED = "unreviewed"
    PERMISSION_REQUIRED = "permission_required"
    NOT_PERMITTED = "not_permitted"
    CLEARED = "cleared"


class EvidenceDocumentManifest(BaseModel):
    """Metadata contract; it does not verify external approvals or legal permissions."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str = Field(min_length=2, max_length=120)
    publisher: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=300)
    jurisdiction: str = Field(min_length=2, max_length=120)
    language: str = Field(min_length=2, max_length=40)
    version: str = Field(min_length=1, max_length=120)
    publication_date: date
    effective_from: date | None = None
    effective_to: date | None = None
    review_due_date: date
    licence: str = Field(min_length=1, max_length=200)
    rights_state: EvidenceRightsState = EvidenceRightsState.UNREVIEWED
    rights_evidence_reference: str | None = Field(default=None, max_length=500)
    review_state: EvidenceReviewState = EvidenceReviewState.DRAFT
    reviewed_by: str | None = Field(default=None, max_length=255)
    reviewed_at: date | None = None
    review_reference: str | None = Field(default=None, max_length=500)
    synthetic_fixture_only: bool = False

    @model_validator(mode="after")
    def validate_manifest(self) -> "EvidenceDocumentManifest":
        if (
            self.effective_from is not None
            and self.effective_to is not None
            and self.effective_to < self.effective_from
        ):
            raise ValueError("effective_to must be on or after effective_from")
        if self.review_due_date < self.publication_date:
            raise ValueError("review_due_date cannot precede publication_date")
        if self.rights_state == EvidenceRightsState.CLEARED and not self.rights_evidence_reference:
            raise ValueError("cleared rights require a permission/licence evidence reference")
        if self.review_state == EvidenceReviewState.APPROVED and not all(
            (self.reviewed_by, self.reviewed_at, self.review_reference)
        ):
            raise ValueError("approved evidence requires reviewer identity, date and reference")
        if self.synthetic_fixture_only and self.jurisdiction != "ZZ":
            raise ValueError("synthetic fixture jurisdiction must be ZZ")
        return self


class EvidenceSection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    page_number: int = Field(ge=1)
    section_title: str = Field(min_length=1, max_length=300)
    section_locator: str = Field(min_length=1, max_length=400)
    chunk_index: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=20000)
    chunk_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class EvidenceDocument(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    manifest: EvidenceDocumentManifest
    document_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    ingested_at: date
    sections: tuple[EvidenceSection, ...] = Field(min_length=1, max_length=10000)


class EvidenceCitation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str
    source_version_id: str | None = Field(default=None, min_length=36, max_length=36)
    title: str
    version: str
    jurisdiction: str
    document_sha256: str
    page_number: int
    section_title: str
    section_locator: str
    chunk_index: int
    chunk_sha256: str
    snippet: str
    matched_terms: tuple[str, ...]
    publisher: str | None = None
    licence: str | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    review_due_date: date | None = None


class EvidenceSearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    reason_codes: tuple[str, ...] = ()
    source_id: str
    version: str
    document_sha256: str
    citations: tuple[EvidenceCitation, ...] = ()


class EvidenceSourceDraftCreate(BaseModel):
    """Client may register source metadata only; rights and approval states are server-owned."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str = Field(min_length=2, max_length=120, pattern=r"^[A-Za-z0-9._:-]+$")
    version: str = Field(min_length=1, max_length=120)
    publisher: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=300)
    jurisdiction: str = Field(min_length=2, max_length=120)
    language: str = Field(min_length=2, max_length=40)
    publication_date: date
    effective_from: date | None = None
    effective_to: date | None = None
    review_due_date: date
    licence: str = Field(min_length=1, max_length=200)
    source_locator: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def validate_source_dates(self) -> "EvidenceSourceDraftCreate":
        if (
            self.effective_from is not None
            and self.effective_to is not None
            and self.effective_to < self.effective_from
        ):
            raise ValueError("effective_to must be on or after effective_from")
        if self.review_due_date < self.publication_date:
            raise ValueError("review_due_date cannot precede publication_date")
        return self


class EvidenceSourceVersionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    source_id: str
    version: str
    publisher: str
    title: str
    jurisdiction: str
    language: str
    publication_date: date
    effective_from: date | None
    effective_to: date | None
    review_due_date: date
    licence: str
    source_locator: str
    rights_state: EvidenceRightsState
    review_state: EvidenceReviewState
    document_sha256: str | None
    manifest_sha256: str
    created_by: str
    created_at: datetime


class EvidenceRightsDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: Literal["cleared", "not_permitted"]
    evidence_reference: str = Field(min_length=1, max_length=1000)
    approval_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class EvidenceReviewDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: Literal["approved", "rejected"]
    evidence_reference: str = Field(min_length=1, max_length=1000)
    approval_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class EvidenceWithdrawalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_reference: str = Field(min_length=1, max_length=1000)
    approval_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class EvidenceSupersedeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    replacement_source_version_id: str = Field(min_length=36, max_length=36)
    evidence_reference: str = Field(min_length=1, max_length=1000)
    approval_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class EvidenceWorkflowEventResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    source_version_id: str
    sequence_no: int
    event_type: str
    state: str
    rights_state: str
    actor_sub: str
    evidence_reference: str | None
    approval_sha256: str | None
    related_source_version_id: str | None
    previous_event_sha256: str
    event_sha256: str
    occurred_at: datetime


class EvidenceLibrarySearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["available", "not_found"]
    reason_codes: tuple[str, ...] = ()
    jurisdiction: str
    as_of: date
    citations: tuple[EvidenceCitation, ...] = ()
