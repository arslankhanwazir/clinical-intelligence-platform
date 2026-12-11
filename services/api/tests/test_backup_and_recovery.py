from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.restore_verifier import sanitize_connection_error, verify_restored_database
from app.db.audit import append_audit_event
from app.db.models import Base, Tenant
import app.evidence.models  # noqa: F401 -- register evidence tables in the test metadata

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKUP_DIR = REPO_ROOT / "deploy" / "linux" / "backup"


def test_pgbackrest_configuration_syntax_and_encryption():
    conf_file = BACKUP_DIR / "pgbackrest.conf"
    assert conf_file.exists()
    content = conf_file.read_text(encoding="utf-8")

    assert "[global]" in content
    assert "[northstar]" in content
    assert "repo1-path=/var/lib/northstar/backup/pgbackrest" in content
    assert "repo1-cipher-type=aes-256-cbc" in content
    assert "repo1-retention-full=14" in content
    assert "repo1-retention-diff=7" in content
    assert "compress-type=lz4" in content
    assert "pg1-path=/var/lib/postgresql/16/main" in content


def test_backup_scripts_safety_guards_and_disclaimers():
    backup_create = (BACKUP_DIR / "backup_create.sh").read_text(encoding="utf-8")
    assert "flock" in backup_create
    assert "full|diff|incr" in backup_create
    assert "NORTHSTAR_BACKUP_LOCK_DIR" in backup_create or "/run/northstar-backup" in backup_create
    assert "last_backup_status.json" in backup_create

    logical_export = (BACKUP_DIR / "logical_export.sh").read_text(encoding="utf-8")
    assert "CANNOT be used as a physical base backup" in logical_export
    assert "Point-In-Time Recovery" in logical_export
    assert "pg_dump" in logical_export

    restore_drill = (BACKUP_DIR / "restore_drill.sh").read_text(encoding="utf-8")
    assert 'PORT == "5432"' in restore_drill or "Port 5432 is reserved" in restore_drill
    assert "pgbackrest" in restore_drill
    assert "pg_ctl" in restore_drill
    assert "restore_verifier" in restore_drill
    assert "trap cleanup EXIT" in restore_drill
    assert "--recovery-target-time" in restore_drill
    assert "NORTHSTAR_API_ENV_FILE" in restore_drill
    assert "NORTHSTAR_RESTORE_DATABASE_URL" in restore_drill
    assert 'cd "${API_DIR}"' in restore_drill
    assert 'EVIDENCE_DIR=""' in restore_drill
    assert '"--evidence-dir is required' in restore_drill
    assert 'RESTORED_EVIDENCE_DIR="$(realpath -e -- "${EVIDENCE_DIR}")"' in restore_drill
    assert (
        'ACTIVE_EVIDENCE_DIR="$(realpath -m -- "${EVIDENCE_STORAGE_DIR:-/var/lib/northstar/evidence}")"'
        in restore_drill
    )
    assert '"${PYTHON_BIN}" -m app.core.restore_verifier' in restore_drill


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

    # Create dummy evidence file and manifest in tmp_path / "evidence"
    evidence_dir = tmp_path / "evidence"
    evidence_dir.mkdir()
    doc_file = evidence_dir / "guideline.pdf"
    doc_file.write_bytes(b"%PDF-1.4 synthetic clinical guideline")
    expected_hash = hashlib.sha256(doc_file.read_bytes()).hexdigest()

    manifest_file = evidence_dir / "manifest.json"
    manifest_file.write_text(
        json.dumps({"checksums": {"guideline.pdf": expected_hash}}),
        encoding="utf-8",
    )

    # Run restore verifier with evidence_dir
    result = verify_restored_database(db_url, evidence_dir=evidence_dir)
    assert result["status"] == "incomplete"  # SQLite cannot verify PostgreSQL RLS.
    assert result["checks"]["database_connection"] is True
    assert result["checks"]["foreign_key_integrity"] is True
    assert result["checks"]["tenant_records_exist"] is True
    assert result["checks"]["tenant_isolation_enforced"] is None
    assert result["checks"]["audit_hash_chain_valid"] is True
    assert result["checks"]["evidence_manifest_digest_match"] is True
    assert result["details"]["tenant_count"] == 1
    assert result["details"]["evidence_verified_files"] == 1


def test_restore_verifier_omits_unexecuted_checks_when_evidence_dir_none(tmp_path: Path):
    db_file = tmp_path / "synthetic_restore_no_evidence.sqlite3"
    db_url = f"sqlite:///{db_file.as_posix()}"

    engine = create_engine(db_url)
    Base.metadata.create_all(engine)

    tenant_id = f"tenant_{uuid4().hex[:8]}"
    with Session(engine) as session:
        session.add(Tenant(id=tenant_id, name="Test Tenant"))
        session.commit()

    result = verify_restored_database(db_url, evidence_dir=None)
    assert result["status"] == "incomplete"
    # Skipped checks are explicit and cannot be mistaken for successful checks.
    assert result["checks"]["evidence_manifest_digest_match"] is None
    assert result["checks"]["tenant_isolation_enforced"] is None
    assert "skipped" in result["details"]["evidence_verification"]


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


def test_restore_verifier_sanitizes_credentials_in_connection_errors():
    secret_pw = "SUPER_SECRET_COMPLEX_PASSWORD_123!"
    raw_error_str = f"could not connect to server: Connection refused at postgresql://northstar_user:{secret_pw}@127.0.0.1:5432/db"
    sanitized = sanitize_connection_error(raw_error_str)
    assert secret_pw not in sanitized
    assert ":***@" in sanitized

    unreachable_url = (
        f"postgresql+psycopg://northstar_user:{secret_pw}@127.0.0.1:5439/test_db?connect_timeout=1"
    )
    result = verify_restored_database(unreachable_url)
    assert result["status"] == "failed"
    assert result["checks"]["database_connection"] is False

    serialized_result = json.dumps(result)
    assert secret_pw not in serialized_result
    assert "SUPER_SECRET" not in serialized_result


def test_restore_verifier_detects_foreign_key_violations(tmp_path: Path):
    db_file = tmp_path / "fk_violation.sqlite3"
    db_url = f"sqlite:///{db_file.as_posix()}"

    engine = create_engine(db_url)
    Base.metadata.create_all(engine)

    # Insert an orphaned UserMembership referencing non-existent tenant
    with engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys = OFF"))
        conn.execute(
            text(
                "INSERT INTO user_memberships (id, tenant_id, subject, role, status, created_at) "
                "VALUES ('m-1', 'nonexistent_tenant_999', 'sub-1', 'clinician', 'active', '2026-11-30 12:00:00')"
            )
        )
        conn.commit()

    result = verify_restored_database(db_url)
    assert result["checks"]["foreign_key_integrity"] is False
    assert result["details"]["fk_violations"] > 0


def _find_bash_executable() -> str | None:
    if os.name == "nt":
        git_exe = shutil.which("git")
        if git_exe:
            git_root = Path(git_exe).resolve().parents[1]
            for sub in [Path("bin/bash.exe"), Path("usr/bin/bash.exe")]:
                candidate = git_root / sub
                if candidate.is_file():
                    return str(candidate)
    for c in ["bash", "sh"]:
        found = shutil.which(c)
        if found and "system32" not in found.lower():
            return found
    return None



def test_ci_physical_pgbackrest_restore_script_refuses_non_ci_execution():
    bash_bin = _find_bash_executable()
    if not bash_bin:
        pytest.skip("Bash executable is not available in the test environment")

    script = (
        REPO_ROOT
        / "services"
        / "api"
        / "scripts"
        / "run_m11_pgbackrest_physical_restore_ci.sh"
    )
    env = os.environ.copy()
    env.pop("APP_ENV", None)
    env.pop("CI", None)
    result = subprocess.run(
        [bash_bin, str(script)],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 2
    assert (
        "Refusing physical restore CI drill outside APP_ENV=test and CI=true."
        in result.stderr
    )



def test_restore_drill_evidence_guard_behaviour(tmp_path: Path):
    bash_bin = _find_bash_executable()
    if not bash_bin:
        pytest.skip("Bash executable is not available in the test environment")

    restore_drill_script = BACKUP_DIR / "restore_drill.sh"
    target_drill_dir = tmp_path / "staging_restore_target"
    active_evidence_dir = tmp_path / "active_evidence"
    active_evidence_dir.mkdir(parents=True)
    restored_evidence_dir = tmp_path / "restored_evidence_snapshot"
    restored_evidence_dir.mkdir(parents=True)

    base_env = os.environ.copy()
    base_env["APP_ENV"] = "test"
    base_env["EVIDENCE_STORAGE_DIR"] = str(active_evidence_dir.as_posix())

    # 1. Missing --evidence-dir must fail before restore/DB operations
    res_missing = subprocess.run(
        [
            bash_bin,
            str(restore_drill_script.as_posix()),
            f"--target-dir={target_drill_dir.as_posix()}",
            "--port=5433",
            "--skip-pgbackrest-restore",
        ],
        capture_output=True,
        text=True,
        env=base_env,
    )
    assert res_missing.returncode != 0
    assert "--evidence-dir is required" in res_missing.stderr
    assert "Starting isolated temporary PostgreSQL instance" not in res_missing.stdout
    assert "Invoking pgBackRest" not in res_missing.stdout

    # 2. Evidence path resolving to active production evidence directory must fail
    res_active = subprocess.run(
        [
            bash_bin,
            str(restore_drill_script.as_posix()),
            f"--target-dir={target_drill_dir.as_posix()}",
            "--port=5433",
            f"--evidence-dir={active_evidence_dir.as_posix()}",
            "--skip-pgbackrest-restore",
        ],
        capture_output=True,
        text=True,
        env=base_env,
    )
    assert res_active.returncode != 0
    assert "resolves to the active production evidence directory" in res_active.stderr
    assert "Starting isolated temporary PostgreSQL instance" not in res_active.stdout
    assert "Invoking pgBackRest" not in res_active.stdout

    # 3. Separate restored evidence snapshot must be accepted by the path guard
    res_accepted = subprocess.run(
        [
            bash_bin,
            str(restore_drill_script.as_posix()),
            f"--target-dir={target_drill_dir.as_posix()}",
            "--port=5433",
            f"--evidence-dir={restored_evidence_dir.as_posix()}",
            "--skip-pgbackrest-restore",
        ],
        capture_output=True,
        text=True,
        env=base_env,
    )
    # The evidence guard must accept the separate snapshot and proceed past Section 1:
    assert "--evidence-dir is required" not in res_accepted.stderr
    assert "resolves to the active production evidence directory" not in res_accepted.stderr
    assert "Starting NORTHSTAR Disaster Recovery Restore Drill" in res_accepted.stdout
