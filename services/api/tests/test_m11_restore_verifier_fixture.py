from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.core.restore_verifier import verify_restored_database
from app.db.models import AuditEvent, Base, Tenant
from app.evidence.models import EvidenceDocumentBlob, EvidenceSourceVersion
from scripts.seed_m11_restore_verifier_fixture import (
    EVIDENCE_BLOB_ID,
    EVIDENCE_FILENAME,
    SOURCE_VERSION_ID,
    TENANT_IDS,
    seed_fixture,
)


def test_two_tenant_restore_verifier_fixture_is_repeatable_and_verifiable(
    tmp_path: Path,
) -> None:
    database_file = tmp_path / "m11-restore-verifier.sqlite3"
    database_url = f"sqlite:///{database_file.as_posix()}"
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)

    evidence_dir = tmp_path / "restored-evidence"

    first = seed_fixture(database_url, evidence_dir)
    second = seed_fixture(database_url, evidence_dir)
    assert first["tenant_ids"] == list(TENANT_IDS)
    assert second["audit_ledgers"] == 2
    assert second["evidence_blob_records"] == 1

    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Tenant)) == 2
        assert (
            session.scalar(
                select(func.count()).select_from(AuditEvent).where(
                    AuditEvent.action == "m11.ci.restore_verifier_fixture"
                )
            )
            == 2
        )
        assert session.get(EvidenceSourceVersion, SOURCE_VERSION_ID) is not None
        assert session.get(EvidenceDocumentBlob, EVIDENCE_BLOB_ID) is not None

    result = verify_restored_database(
        database_url,
        evidence_dir=evidence_dir,
        tenant_ids=list(TENANT_IDS),
    )
    # SQLite cannot prove PostgreSQL RLS; every other integrity check must pass.
    assert result["status"] == "incomplete"
    assert result["checks"]["database_connection"] is True
    assert result["checks"]["schema_version_present"] is True
    assert result["checks"]["foreign_key_integrity"] is True
    assert result["checks"]["tenant_records_exist"] is True
    assert result["checks"]["tenant_isolation_enforced"] is None
    assert result["checks"]["audit_hash_chain_valid"] is True
    assert result["checks"]["evidence_manifest_digest_match"] is True
    assert result["details"]["tenant_count"] == 2
    assert result["details"]["evidence_verified_files"] == 2

    # The verifier must fail if either the exported file or the stored hash is wrong.
    (evidence_dir / EVIDENCE_FILENAME).write_bytes(b"tampered synthetic evidence")
    tampered = verify_restored_database(
        database_url,
        evidence_dir=evidence_dir,
        tenant_ids=list(TENANT_IDS),
    )
    assert tampered["status"] == "failed"
    assert tampered["checks"]["evidence_manifest_digest_match"] is False

    engine.dispose()
