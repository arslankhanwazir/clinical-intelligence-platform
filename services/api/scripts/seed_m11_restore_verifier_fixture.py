"""Seed deterministic synthetic inputs for the M11 restore integrity verifier.

This utility is CI-only. It is blocked unless APP_ENV=test and writes only to an
explicit evidence fixture directory. It does not restore a physical PostgreSQL
cluster or produce an RTO/RPO measurement.
"""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.audit import append_audit_event
from app.db.models import AuditEvent, Tenant
from app.evidence.models import EvidenceDocumentBlob, EvidenceSourceVersion

TENANT_IDS = ("northstar-ci-tenant", "northstar-ci-tenant-secondary")
SOURCE_VERSION_ID = "70000000-0000-4000-8000-000000000001"
EVIDENCE_BLOB_ID = "70000000-0000-4000-8000-000000000002"
EVIDENCE_FILENAME = "synthetic-restore-fixture.pdf"
EVENT_ACTION = "m11.ci.restore_verifier_fixture"
EVENT_RESOURCE_ID = "two-tenant-evidence-fixture"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_sha256(value: Any) -> str:
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return _sha256(encoded)


def seed_fixture(database_url: str, evidence_dir: Path) -> dict[str, Any]:
    """Create two audited tenants and one database-linked synthetic evidence PDF."""
    evidence_root = evidence_dir.resolve()
    evidence_root.mkdir(parents=True, exist_ok=True)

    pdf_bytes = (
        b"%PDF-1.4\n"
        b"% NORTHSTAR synthetic restore-verifier fixture; not clinical guidance\n"
        b"1 0 obj << /Type /Catalog >> endobj\n"
        b"%%EOF\n"
    )
    document_sha256 = _sha256(pdf_bytes)
    document_path = evidence_root / EVIDENCE_FILENAME
    document_path.write_bytes(pdf_bytes)

    manifest = {"checksums": {EVIDENCE_FILENAME: document_sha256}}
    (evidence_root / "manifest.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )

    today = date(2026, 12, 11)
    source_manifest = {
        "source_id": "synthetic.restore-verifier-ci",
        "version": "fixture-1",
        "publisher": "NORTHSTAR automated test fixture",
        "title": "Synthetic restore verification document",
        "jurisdiction": "ZZ",
        "language": "en",
        "publication_date": today.isoformat(),
        "licence": "Synthetic CI fixture; no third-party rights asserted",
        "source_locator": "fixture://northstar-m11-restore/synthetic-restore-fixture.pdf",
        "document_sha256": document_sha256,
        "synthetic_fixture_only": True,
    }
    source_manifest_sha256 = _canonical_sha256(source_manifest)

    engine = create_engine(database_url)
    try:
        with Session(engine) as session:
            for tenant_id in TENANT_IDS:
                tenant = session.get(Tenant, tenant_id)
                if tenant is None:
                    session.add(
                        Tenant(
                            id=tenant_id,
                            name=f"Synthetic M11 Restore Verification {tenant_id}",
                            status="active",
                        )
                    )
                    session.flush()

                existing_event = session.scalar(
                    select(AuditEvent.id).where(
                        AuditEvent.tenant_id == tenant_id,
                        AuditEvent.action == EVENT_ACTION,
                        AuditEvent.resource_id == EVENT_RESOURCE_ID,
                    )
                )
                if existing_event is None:
                    append_audit_event(
                        session,
                        tenant_id=tenant_id,
                        actor_sub="northstar-m11-ci",
                        action=EVENT_ACTION,
                        resource_type="ci_fixture",
                        resource_id=EVENT_RESOURCE_ID,
                        outcome="success",
                        correlation_id=f"{tenant_id}-restore-verifier-ci",
                    )

            source = session.get(EvidenceSourceVersion, SOURCE_VERSION_ID)
            if source is None:
                session.add(
                    EvidenceSourceVersion(
                        id=SOURCE_VERSION_ID,
                        tenant_id=TENANT_IDS[0],
                        source_id="synthetic.restore-verifier-ci",
                        version="fixture-1",
                        publisher="NORTHSTAR automated test fixture",
                        title="Synthetic restore verification document",
                        jurisdiction="ZZ",
                        language="en",
                        publication_date=today,
                        effective_from=today,
                        effective_to=None,
                        review_due_date=today,
                        licence="Synthetic CI fixture; no third-party rights asserted",
                        source_locator=source_manifest["source_locator"],
                        rights_state="unreviewed",
                        review_state="draft",
                        document_sha256=document_sha256,
                        synthetic_fixture_only=True,
                        manifest_sha256=source_manifest_sha256,
                        manifest_json=source_manifest,
                        created_by="northstar-m11-ci",
                    )
                )
                session.flush()
            elif (
                source.tenant_id != TENANT_IDS[0]
                or source.document_sha256 != document_sha256
                or source.manifest_sha256 != source_manifest_sha256
            ):
                raise RuntimeError("Existing synthetic evidence source fixture does not match")

            blob = session.get(EvidenceDocumentBlob, EVIDENCE_BLOB_ID)
            if blob is None:
                session.add(
                    EvidenceDocumentBlob(
                        id=EVIDENCE_BLOB_ID,
                        tenant_id=TENANT_IDS[0],
                        source_version_id=SOURCE_VERSION_ID,
                        storage_key=EVIDENCE_FILENAME,
                        media_type="application/pdf",
                        content_sha256=document_sha256,
                        byte_size=len(pdf_bytes),
                        page_count=1,
                        ingested_by="northstar-m11-ci",
                    )
                )
            elif (
                blob.tenant_id != TENANT_IDS[0]
                or blob.content_sha256 != document_sha256
                or blob.storage_key != EVIDENCE_FILENAME
            ):
                raise RuntimeError("Existing synthetic evidence blob fixture does not match")

            session.commit()
    finally:
        engine.dispose()

    return {
        "status": "seeded",
        "tenant_ids": list(TENANT_IDS),
        "audit_ledgers": len(TENANT_IDS),
        "evidence_files": 1,
        "evidence_blob_records": 1,
        "evidence_sha256": document_sha256,
        "scope": "synthetic_ci_only",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--evidence-dir",
        required=True,
        type=Path,
        help="Separate synthetic evidence snapshot directory for the verifier",
    )
    args = parser.parse_args()

    if os.environ.get("APP_ENV") != "test":
        parser.error("This fixture seeder is restricted to APP_ENV=test")
    database_url = os.environ.get("NORTHSTAR_TEST_ADMIN_DATABASE_URL")
    if not database_url:
        parser.error("NORTHSTAR_TEST_ADMIN_DATABASE_URL is required")

    print(json.dumps(seed_fixture(database_url, args.evidence_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
