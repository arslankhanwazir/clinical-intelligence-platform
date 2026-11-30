from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.restore_verifier import verify_restored_database
from app.db.audit import append_audit_event
from app.db.models import Base, Tenant

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKUP_DIR = REPO_ROOT / "deploy" / "linux" / "backup"


def test_pgbackrest_configuration_syntax_and_encryption():
    conf_file = BACKUP_DIR / "pgbackrest.conf"
    assert conf_file.exists()
    content = conf_file.read_text(encoding="utf-8")

    assert "[global]" in content
    assert "[northstar]" in content
    assert "repo1-cipher-type=aes-256-cbc" in content
    assert "repo1-retention-full=14" in content
    assert "repo1-retention-diff=7" in content
    assert "compress-type=lz4" in content
    assert "pg1-path=" in content


def test_backup_scripts_safety_guards_and_disclaimers():
    backup_create = (BACKUP_DIR / "backup_create.sh").read_text(encoding="utf-8")
    assert "flock" in backup_create
    assert "full|diff|incr" in backup_create

    logical_export = (BACKUP_DIR / "logical_export.sh").read_text(encoding="utf-8")
    # Must warn that logical exports cannot be used for WAL replay or PITR
    assert "CANNOT be used as a physical base backup" in logical_export
    assert "Point-In-Time Recovery" in logical_export
    assert "pg_dump" in logical_export

    restore_drill = (BACKUP_DIR / "restore_drill.sh").read_text(encoding="utf-8")
    assert "5432/northstar_db" in restore_drill  # Safety check preventing run against production


def test_restore_verifier_runs_cleanly_on_synthetic_database(tmp_path: Path):
    db_file = tmp_path / "synthetic_restore_target.sqlite3"
    db_url = f"sqlite:///{db_file.as_posix()}"

    engine = create_engine(db_url)
    Base.metadata.create_all(engine)

    # Seed synthetic tenant and valid audit chain
    tenant_id = f"tenant_{uuid4().hex[:8]}"
    with Session(engine) as session:
        tenant = Tenant(id=tenant_id, name="Synthetic DR Test Tenant")
        session.add(tenant)
        session.flush()

        append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="admin_tester",
            action="dr_drill_init",
            resource_type="tenant",
            resource_id=tenant_id,
            outcome="success",
            correlation_id=str(uuid4()),
        )
        append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="admin_tester",
            action="dr_drill_checkpoint",
            resource_type="tenant",
            resource_id=tenant_id,
            outcome="success",
            correlation_id=str(uuid4()),
        )
        session.commit()

    # Run restore verifier
    result = verify_restored_database(db_url, evidence_dir=tmp_path)
    assert result["status"] == "passed"
    assert result["checks"]["database_connection"] is True
    assert result["checks"]["foreign_key_integrity"] is True
    assert result["checks"]["tenant_records_exist"] is True
    assert result["checks"]["audit_hash_chain_valid"] is True
    assert result["details"]["tenant_count"] == 1


def test_restore_verifier_flags_tampered_audit_chain(tmp_path: Path):
    db_file = tmp_path / "tampered_restore_target.sqlite3"
    db_url = f"sqlite:///{db_file.as_posix()}"

    engine = create_engine(db_url)
    Base.metadata.create_all(engine)

    tenant_id = f"tenant_{uuid4().hex[:8]}"
    with Session(engine) as session:
        tenant = Tenant(id=tenant_id, name="Synthetic Tamper Tenant")
        session.add(tenant)
        session.flush()

        event1 = append_audit_event(
            session,
            tenant_id=tenant_id,
            actor_sub="tester",
            action="action_1",
            resource_type="test",
            resource_id="1",
            outcome="success",
            correlation_id=str(uuid4()),
        )
        session.commit()

        # Maliciously tamper with event_hash
        event1.event_hash = "f" * 64
        session.commit()

    result = verify_restored_database(db_url)
    assert result["status"] == "failed"
    assert result["checks"]["audit_hash_chain_valid"] is False
